package om.synthea.care;

import java.util.*;
import org.mitre.synthea.helpers.Utilities;
import org.mitre.synthea.world.agents.Clinician;
import org.mitre.synthea.world.agents.Person;
import org.mitre.synthea.world.agents.Provider;
import org.mitre.synthea.world.concepts.ClinicianSpecialty;
import org.mitre.synthea.world.concepts.HealthRecord.Encounter;
import org.mitre.synthea.world.concepts.HealthRecord.EncounterType;
import org.mitre.synthea.world.concepts.HealthRecord.Entry;
import org.mitre.synthea.world.concepts.HealthRecord.Procedure;
import org.mitre.synthea.world.concepts.Names;

/**
 * The MOH care network built by omansynth/build/network.py from the Annual Health Report:
 * institutions, their clinics, beds and clinician posts, and the code-to-clinic tables.
 * Every encounter is sent to the clinic that owns its problem and to a clinician of that
 * clinic. All choices are hashes of stable identifiers, never draws from the patient's
 * random stream, so routing cannot change the simulated disease course.
 */
final class Network {
  static final class Clinic {
    double weight;
    int beds;
    Map<String, Integer> posts = new TreeMap<>();
    String staff_of;
    Integer opened;
    transient String[] slots;
    transient int base;
  }

  static final class Facility {
    String name, level, governorate, wilayat;
    double lat, lon;
    Integer opened;
    Map<String, Clinic> services = new TreeMap<>();
    transient Provider provider;
  }

  static final class Service {
    String label, level, specialty;
    List<String> fallback = new ArrayList<>();
  }

  static final class Condition {
    String service, management, category, display;
    boolean chronic;
  }

  static final class Act {
    String service, setting;
  }

  static final class Routing {
    Map<String, Condition> conditions = new HashMap<>();
    Map<String, String> encounters = new HashMap<>();
    Map<String, Act> procedures = new HashMap<>();
  }

  static final class Rules {
    int paediatric_age_max;
    Map<String, Double> phc_share = new HashMap<>();
    Map<String, Double> referral_factor = new HashMap<>();
    Map<String, Double> pathway_share = new HashMap<>();
    Map<String, String> class_defaults = new HashMap<>();
    List<String> emergency_bypass = new ArrayList<>();
    List<String> procedure_first = new ArrayList<>();
    List<String> female_only = new ArrayList<>();
    Map<String, String> adult_equivalent = new HashMap<>();
    double travel_km = 30, emergency_km = 10;
    int team_active_years = 2;
    Map<String, String> inpatient_owner = new HashMap<>();
    Map<String, List<String>> paediatric_redirect = new HashMap<>();
  }

  /** Where one encounter was sent and why. */
  static final class Assignment {
    final Facility facility;
    final String service, level, rule;
    final Clinician clinician;

    Assignment(Facility facility, String service, String level, String rule, Clinician c) {
      this.facility = facility;
      this.service = service;
      this.level = level;
      this.rule = rule;
      this.clinician = c;
    }
  }

  private static final Set<String> PRIMARY = Set.of("health_centre", "extended_health_centre",
      "local_hospital");
  private static final Set<String> ADMISSION = Set.of("inpatient", "snf", "hospice");
  private static final int ANY_YEAR = Integer.MAX_VALUE;

  int tenure_years, earliest_year;
  double staffing_scale;
  Rules rules;
  Map<String, String> titles = new HashMap<>();
  Map<String, Service> services = new HashMap<>();
  List<Facility> facilities = new ArrayList<>();
  Routing routing;

  private transient Map<String, List<Facility>> byGovernorate, byWilayat;
  private transient Map<Long, Clinician> staff;
  private transient long seed;
  private transient int posts;
  final transient Map<String, Integer> roster = new TreeMap<>();

  void prepare(long clinicianSeed) {
    seed = clinicianSeed;
    staff = new HashMap<>();
    byGovernorate = new HashMap<>();
    byWilayat = new HashMap<>();
    Map<String, Provider> named = new HashMap<>();
    for (Provider org : Provider.getProviderList()) {
      named.putIfAbsent(org.name, org);
    }
    Set<String> known = new HashSet<>(Arrays.asList(ClinicianSpecialty.getSpecialties()));
    for (Facility f : facilities) {
      f.provider = named.get(f.name);
      if (f.provider == null) {
        throw new IllegalArgumentException("Institution missing from the provider files: " + f.name);
      }
      byGovernorate.computeIfAbsent(f.governorate, k -> new ArrayList<>()).add(f);
      byWilayat.computeIfAbsent(f.wilayat, k -> new ArrayList<>()).add(f);
      for (Map.Entry<String, Clinic> item : f.services.entrySet()) {
        Clinic c = item.getValue();
        if (!services.containsKey(item.getKey())) {
          throw new IllegalArgumentException("Unknown clinic " + item.getKey() + " at " + f.name);
        }
        if (c.staff_of != null) {
          if (!f.services.containsKey(c.staff_of) || f.services.get(c.staff_of).staff_of != null) {
            throw new IllegalArgumentException("Unstaffed clinic " + item.getKey() + " at " + f.name);
          }
          continue;
        }
        List<String> slots = new ArrayList<>();
        for (Map.Entry<String, Integer> post : new TreeMap<>(c.posts).entrySet()) {
          if (!known.contains(post.getKey()) || post.getValue() < 1) {
            throw new IllegalArgumentException("Invalid post " + post.getKey() + " at " + f.name);
          }
          slots.addAll(Collections.nCopies(post.getValue(), post.getKey()));
          count(post.getKey(), post.getValue());
        }
        if (slots.isEmpty()) {
          throw new IllegalArgumentException("Clinic without staff: " + item.getKey() + " at " + f.name);
        }
        c.slots = slots.toArray(new String[0]);
        c.base = posts;
        posts += c.slots.length;
      }
    }
    roster.put("sites", facilities.size());
    for (String key : List.of("gp", "specialists", "nurses", "dietitians", "dentists", "therapists")) {
      roster.putIfAbsent(key, 0);
    }
    for (String sid : routing.conditions.values().stream().map(c -> c.service).toList()) {
      if (!"none".equals(sid) && !services.containsKey(sid)) {
        throw new IllegalArgumentException("Routing names an unknown clinic: " + sid);
      }
    }
  }

  private void count(String specialty, int n) {
    String key = specialty.equals(ClinicianSpecialty.GENERAL_PRACTICE)
        || specialty.equals(ClinicianSpecialty.FAMILY_PRACTICE) ? "gp"
        : specialty.equals(ClinicianSpecialty.CLINICAL_NURSE_SPECIALIST) ? "nurses"
        : specialty.equals(ClinicianSpecialty.REGISTERED_DIETITIAN_OR_NUTRITION_PROFESSIONAL)
        ? "dietitians" : specialty.equals(ClinicianSpecialty.DENTIST) ? "dentists"
        : specialty.equals(ClinicianSpecialty.PHYSICAL_THERAPY) ? "therapists" : "specialists";
    roster.merge(key, n, Integer::sum);
  }

  // ---- stable pseudo-random numbers -------------------------------------
  static double unit(Object... parts) {
    long h = 1125899906842597L;
    for (Object part : parts) {
      String s = String.valueOf(part);
      for (int i = 0; i < s.length(); i++) {
        h = 31 * h + s.charAt(i);
      }
      h = 31 * h + 0x1F;
    }
    h = (h ^ (h >>> 30)) * 0xBF58476D1CE4E5B9L;
    h = (h ^ (h >>> 27)) * 0x94D049BB133111EBL;
    h ^= h >>> 31;
    return (h >>> 11) * 0x1.0p-53;
  }

  // ---- facilities --------------------------------------------------------
  private boolean offers(Facility f, String sid, int year, boolean beds) {
    Clinic c = f.services.get(sid);
    return c != null && (beds ? c.beds > 0 : c.weight > 0)
        && (f.opened == null || f.opened <= year) && (c.opened == null || c.opened <= year);
  }

  private static double km(Person p, Facility f) {
    var at = p.getLonLat();
    double dx = (f.lon - at.x) * Math.cos(Math.toRadians(at.y)) * 111.0;
    double dy = (f.lat - at.y) * 111.0;
    return Math.sqrt(dx * dx + dy * dy);
  }

  /**
   * Choice among the clinics of a pool, in proportion to their reported volume and falling
   * with distance. Rendezvous hashing keeps a patient with the same clinic when another opens.
   */
  private Facility choose(Collection<Facility> pool, String sid, int year, boolean beds,
                          Person p, double reach) {
    Object who = p.attributes.get(Person.ID);
    Facility best = null;
    double low = Double.MAX_VALUE;
    for (Facility f : pool) {
      if (!offers(f, sid, year, beds)) {
        continue;
      }
      Clinic c = f.services.get(sid);
      double far = km(p, f) / reach;
      double pull = (beds ? c.beds : c.weight) / (1 + far * far);
      double score = -Math.log(Math.max(1e-12, unit(who, sid, f.name))) / pull;
      if (score < low) {
        low = score;
        best = f;
      }
    }
    return best;
  }

  private Facility nearest(Person p, String sid, int year, boolean beds) {
    Facility best = null;
    double low = Double.MAX_VALUE;
    for (Facility f : facilities) {
      if (offers(f, sid, year, beds) && km(p, f) < low) {
        low = km(p, f);
        best = f;
      }
    }
    return best;
  }

  private List<Facility> governorate(Person p) {
    return byGovernorate.getOrDefault((String) p.attributes.get(Person.COUNTY), List.of());
  }

  /**
   * Where a resident attends primary care clinic {@code sid}: the centres of the wilayat and
   * the hospitals of the governorate that run the clinic, else any centre of the governorate.
   * Primary care never leaves the governorate because a centre had not opened yet.
   */
  private Facility home(Person p, String sid, int year) {
    List<Facility> pool = new ArrayList<>();
    for (Facility f : byWilayat.getOrDefault((String) p.attributes.get(Person.CITY), List.of())) {
      if (PRIMARY.contains(f.level)) {
        pool.add(f);
      }
    }
    for (Facility f : governorate(p)) {
      if (!PRIMARY.contains(f.level)) {
        pool.add(f);
      }
    }
    Facility f = choose(pool, sid, year, false, p, rules.travel_km);
    if (f == null) {
      f = choose(governorate(p), sid, year, false, p, rules.travel_km);
    }
    // Only a clinic the governorate does not have at all is sought elsewhere.
    return f != null || year != ANY_YEAR ? f : nearest(p, sid, year, false);
  }

  private List<String> chain(String sid, int age) {
    List<String> out = new ArrayList<>();
    Deque<String> todo = new ArrayDeque<>(services.get(sid).fallback);
    while (!todo.isEmpty()) {
      String next = todo.poll();
      if (!out.contains(next) && !next.equals(sid)) {
        todo.addAll(services.get(next).fallback);
        // A substitute must suit the patient's age.
        String fit = child(adult(next, age), age);
        if (!out.contains(fit) && !fit.equals(sid)) {
          out.add(fit);
        }
      }
    }
    return out;
  }

  private Object[] place(Person p, String sid, int year, boolean beds, boolean referUp, int age) {
    double reach = rules.travel_km;
    List<Facility> local = governorate(p);
    Facility f = choose(local, sid, year, beds, p, reach);
    if (f != null) {
      return new Object[] {f, sid, ""};
    }
    List<String> chain = chain(sid, age);
    if (!referUp) {
      // Shared-care problems stay with the general clinic of the home governorate.
      for (String other : chain) {
        if (!"phc".equals(services.get(other).level)
            && (f = choose(local, other, year, beds, p, reach)) != null) {
          return new Object[] {f, other, "+local_substitute"};
        }
      }
    }
    if ((f = nearest(p, sid, year, beds)) != null) {
      return new Object[] {f, sid, "+referred_out"};
    }
    for (String other : chain) {
      if (beds && "phc".equals(services.get(other).level)) {
        continue;
      }
      f = "phc".equals(services.get(other).level) ? home(p, other, year)
          : Optional.ofNullable(choose(local, other, year, beds, p, reach))
              .orElse(nearest(p, other, year, beds));
      if (f != null) {
        return new Object[] {f, other, "+substitute"};
      }
    }
    return null;
  }

  // ---- clinicians --------------------------------------------------------
  private synchronized Clinician clinician(Facility f, String sid, long time, double u) {
    Clinic c = f.services.get(sid);
    if (c.staff_of != null) {
      c = f.services.get(c.staff_of);
    }
    int slot = Math.min(c.slots.length - 1, (int) (u * c.slots.length));
    int post = c.base + slot;
    // Posts turn over every tenure_years, each on its own calendar.
    int shift = (int) (unit("tenure", post) * tenure_years);
    // Counted from 1900 so that charts older than the network also see staff turnover.
    int generation = Math.max(0, (Utilities.getYear(time) - 1900 + shift) / tenure_years);
    long key = (long) generation * posts + post;
    Clinician found = staff.get(key);
    if (found == null) {
      found = hire(f.provider, c.slots[slot], 10_000_000L + key);
      staff.put(key, found);
      f.provider.clinicianMap.computeIfAbsent(c.slots[slot], k -> new ArrayList<>()).add(found);
    }
    return found;
  }

  private Clinician hire(Provider org, String specialty, long id) {
    Person rng = new Person(seed ^ (id * 1000003L));
    Clinician c = new Clinician(seed, rng, id, org);
    String gender = rng.randBoolean() ? "F" : "M";
    String first = Names.fakeFirstName(gender, "english", rng);
    String last = Names.fakeLastName("english", rng);
    Map<String, Object> a = c.attributes;
    a.put(Clinician.FIRST_NAME, first);
    a.put(Clinician.LAST_NAME, last);
    a.put(Clinician.NAME, first + " " + last);
    a.put(Clinician.GENDER, gender);
    a.put(Clinician.SPECIALTY, specialty);
    a.put(Clinician.NAME_PREFIX, specialty.contains("NURSE") ? "RN"
        : specialty.contains("DIETITIAN") ? "RD" : specialty.contains("PHYSICAL") ? "PT" : "Dr.");
    a.put(Clinician.ADDRESS, org.address);
    a.put(Clinician.CITY, org.city);
    a.put(Clinician.STATE, org.state);
    a.put(Clinician.ZIP, org.zip);
    a.put(Person.COORDINATE, org.getLonLat());
    return c;
  }

  String title(Clinician c) {
    String specialty = (String) c.attributes.get(Clinician.SPECIALTY);
    return titles.getOrDefault(specialty, specialty);
  }

  // ---- routing -----------------------------------------------------------
  private String child(String sid, int age) {
    if (age <= rules.paediatric_age_max) {
      for (Map.Entry<String, List<String>> item : rules.paediatric_redirect.entrySet()) {
        if (item.getValue().contains(sid)) {
          return item.getKey();
        }
      }
    }
    return sid;
  }

  private String adult(String sid, int age) {
    return age > rules.paediatric_age_max ? rules.adult_equivalent.getOrDefault(sid, sid) : sid;
  }

  private Condition condition(String code) {
    Condition c = code == null ? null : routing.conditions.get(code);
    return c == null || "none".equals(c.service) ? null : c;
  }

  /** Clinic and clinician for an encounter the disease modules created. */
  Assignment route(Person p, Encounter e) {
    String cls = e.type == null ? "ambulatory" : e.type.toLowerCase(Locale.ROOT);
    String code = e.codes.isEmpty() ? "" : e.codes.get(0).code;
    String sid = routing.encounters.get(cls + "|" + code);
    // "@specialist": a visit after referral, seen by the clinic that owns the reason.
    boolean referred = "@specialist".equals(sid);
    if (referred) {
      sid = null;
    }
    String rule = "encounter_type", management = "specialist";
    // Sessions such as haemodialysis belong to the unit that delivers them, whatever the reason.
    for (Procedure done : e.procedures) {
      Act act = done.codes.isEmpty() ? null : routing.procedures.get(done.codes.get(0).code);
      if (act != null && rules.procedure_first.contains(act.service) && !ADMISSION.contains(cls)
          && !"emergency".equals(cls)) {
        sid = act.service;
        rule = "procedure";
        break;
      }
    }
    if (sid == null) {
      Condition c = condition(e.reason == null ? null : e.reason.code);
      rule = "reason";
      if (c == null) {
        rule = "diagnosis";
        for (Entry dx : e.conditions) {
          if (!dx.codes.isEmpty() && (c = condition(dx.codes.get(0).code)) != null) {
            break;
          }
        }
      }
      if (c != null) {
        sid = c.service;
        management = referred ? "specialist" : c.management;
        rule = referred ? "referral" : rule;
      } else {
        for (Procedure done : e.procedures) {
          Act act = done.codes.isEmpty() ? null : routing.procedures.get(done.codes.get(0).code);
          if (act != null && !"none".equals(act.service)) {
            sid = act.service;
            rule = "procedure";
            management = "phc".equals(act.setting) ? "always"
                : "either".equals(act.setting) ? "shared" : "specialist";
            break;
          }
        }
      }
    }
    if (sid != null && rules.female_only.contains(sid)
        && !"F".equals(p.attributes.get(Person.GENDER))) {
      sid = null;                       // a shared laboratory or examination code, not obstetrics
    }
    if (sid == null) {
      sid = rules.class_defaults.getOrDefault(cls, "gp");
      rule = "class_default";
      management = "specialist";
    }
    Assignment out = send(p, e, cls, sid, management, rule, Utilities.getYear(e.start));
    if (out == null) {      // before the first institutions opened
      out = send(p, e, cls, sid, management, rule + "+before_opening", ANY_YEAR);
    }
    if (out == null) {
      throw new IllegalStateException("No clinic for " + cls + " " + code + " (" + sid + ")");
    }
    return out;
  }

  private Assignment send(Person p, Encounter e, String cls, String sid, String management,
                          String rule, int year) {
    Object who = p.attributes.get(Person.ID);
    int age = p.ageInYears(e.start);
    sid = adult(sid, age);
    Facility f;
    String level;
    double u = unit(e.uuid, "clinician");
    if ("emergency".equals(cls)) {
      level = "emergency";
      if (rules.emergency_bypass.contains(sid)) {
        Object[] to = place(p, sid, year, true, true, age);
        if (to == null) {
          return null;
        }
        f = (Facility) to[0];
        sid = (String) to[1];
        rule += to[2];
      } else {
        // The A&E departments of the governorate, by reported volume and distance.
        sid = "emergency";
        f = choose(governorate(p), sid, year, false, p, rules.emergency_km);
        if (f == null && (f = nearest(p, sid, year, false)) != null) {
          rule += "+referred_out";
        }
      }
    } else if (ADMISSION.contains(cls)) {
      level = "inpatient";
      sid = child(rules.inpatient_owner.getOrDefault(sid, sid), age);
      Object[] to = place(p, sid, year, true, true, age);
      if (to == null && (to = place(p, child("general_medicine", age), year, true, true, age)) != null) {
        to[2] = "+substitute";
      }
      if (to == null) {
        return null;
      }
      f = (Facility) to[0];
      sid = (String) to[1];
      rule += to[2];
    } else {
      boolean phc = "phc".equals(services.get(sid).level);
      double share = rules.phc_share.getOrDefault(management, 0.0);
      if (share > 0 && share < 1) {
        // Fitted to the visits each specialist clinic reports (Tables 7-16 to 7-19).
        double referred = (1 - share) * rules.referral_factor.getOrDefault(sid, 1.0);
        share = 1 - Math.min(1.0, Math.max(0.0, referred));
      }
      if (!phc && share > 0 && unit(e.uuid, "level") < share) {
        sid = "gp";
        phc = true;
        rule += "+primary_care";
      }
      if (phc) {
        level = "primary";
        f = home(p, sid, year);
        if (f == null && !"gp".equals(sid)) {
          sid = "gp";
          f = home(p, sid, year);
          rule += "+substitute";
        }
        u = unit(who, sid, f == null ? "" : f.name);
      } else {
        level = "specialist";
        sid = child(sid, age);
        Object[] to = place(p, sid, year, false, "specialist".equals(management), age);
        if (to == null) {
          return null;
        }
        f = (Facility) to[0];
        sid = (String) to[1];
        rule += to[2];
        if ("phc".equals(services.get(sid).level)) {
          level = "primary";
        }
        u = unit(who, sid, f.name);
      }
    }
    return f == null ? null : new Assignment(f, sid, level, rule, clinician(f, sid, e.start, u));
  }

  /** Clinic and clinician for a visit booked by a care pathway. */
  Assignment appoint(Person p, String sid, String role, long time) {
    Object who = p.attributes.get(Person.ID);
    int age = p.ageInYears(time);
    sid = child(sid, age);
    for (int year : new int[] {Utilities.getYear(time), ANY_YEAR}) {
      Facility f = null;
      String clinic = sid, rule = "pathway";
      if ("phc".equals(services.get(sid).level)) {
        f = home(p, sid, year);
      } else {
        Object[] to = place(p, sid, year, false, true, age);
        if (to != null) {
          f = (Facility) to[0];
          clinic = (String) to[1];
          rule += to[2];
        }
      }
      if (f != null) {
        String level = "phc".equals(services.get(clinic).level) ? "primary" : "specialist";
        return new Assignment(f, clinic, level, year == ANY_YEAR ? rule + "+before_opening" : rule,
            clinician(f, clinic, time, unit(who, clinic, f.name, role)));
      }
    }
    throw new IllegalStateException("No clinic for pathway visit " + sid);
  }

  /** Attribute every encounter that no pathway booked. Called once, after the life is simulated. */
  void routeAll(Person p, Map<UUID, Assignment> done) {
    for (Encounter e : p.record.encounters) {
      if (done.containsKey(e.uuid)) {
        continue;
      }
      Assignment a = route(p, e);
      e.provider = a.facility.provider;
      e.clinician = a.clinician;
      // The engine lists an organisation and its staff only if it has recorded activity.
      e.provider.incrementEncounters(EncounterType.fromString(e.type), Utilities.getYear(e.start));
      a.clinician.incrementEncounters();
      for (Procedure act : e.procedures) {
        act.provider = e.provider;
        act.clinician = e.clinician;
        a.clinician.incrementProcedures();
      }
      done.put(e.uuid, a);
    }
  }
}
