package om.synthea.care;

import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.concurrent.TimeUnit;
import org.mitre.synthea.engine.Module;
import org.mitre.synthea.engine.State;
import org.mitre.synthea.helpers.Utilities;
import org.mitre.synthea.world.agents.Clinician;
import org.mitre.synthea.world.agents.Person;
import org.mitre.synthea.world.agents.Provider;
import org.mitre.synthea.world.concepts.ClinicianSpecialty;
import org.mitre.synthea.world.concepts.HealthRecord.*;
import org.mitre.synthea.world.concepts.Names;
import org.mitre.synthea.world.concepts.VitalSign;

/** Runs after disease modules on each living patient's simulation step. */
public final class CareModule extends Module {
  private static final long DAY = TimeUnit.DAYS.toMillis(1);
  private static final long DURATION = TimeUnit.MINUTES.toMillis(30);
  private static final String TYPE2 = "44054006";
  private static final String ENDO = ClinicianSpecialty.ENDOCRINOLOGY;

  static final class Visit {
    String role, specialty, site, service;
    int delay_days, repeat_days;
    Double attendance;
    double referral_probability = 1.0;
  }

  static final class Pathway {
    String name, lead_specialty;
    List<String> codes;
    List<String> requires_any;
    List<Visit> visits;
    Visit adult_visit;
  }

  static final class Settings {
    double attendance, education_attendance_delta, transport_attendance_delta;
    double repeat_scale = 1;
    TreeMap<Integer, Double> hospital_attendance_by_wait = new TreeMap<>();
    Map<String, Integer> staffing;
    Map<String, Map<String, Integer>> clinic_visits_2025 = new TreeMap<>();
    Map<String, String> specialty_clinics = new TreeMap<>();
    Map<String, List<String>> encounter_specialties = new TreeMap<>();
    final Map<String, String> clinicalLeads = new HashMap<>();
    final Map<String, Integer> roster = new TreeMap<>();

    double probability(Referral r, long time) {
      if (r.visit.attendance != null) {
        return r.visit.attendance;
      }
      if ("HOSPITAL".equals(r.visit.site)) {
        int wait = (int) ((time - r.booked) / DAY);
        var band = hospital_attendance_by_wait.ceilingEntry(wait);
        if (band != null) {
          return band.getValue();
        }
      }
      return attendance;
    }
    int retry_days;
    boolean medication_review;
    List<Pathway> pathways;
    final Map<String, Pathway> byCode = new LinkedHashMap<>();
    final Map<String, List<Provider>> sites = new HashMap<>();

    void prepare(long seed) {
      if (!(attendance >= 0 && attendance <= 1 && education_attendance_delta >= 0
          && education_attendance_delta <= 1) || retry_days < 1
          || Math.abs(transport_attendance_delta) > 1
          || !(repeat_scale > 0 && repeat_scale <= 10)
          || hospital_attendance_by_wait.entrySet().stream().anyMatch(e ->
              e.getKey() <= 0 || !(e.getValue() >= 0 && e.getValue() <= 1))) {
        throw new IllegalArgumentException("Invalid attendance or retry settings");
      }
      Map<String, Set<String>> staff = new TreeMap<>();
      for (var entry : encounter_specialties.entrySet()) {
        for (String code : entry.getValue()) {
          addLead(code, entry.getKey(), staff);
        }
      }
      for (Pathway path : pathways) {
        for (String code : path.codes) {
          if (byCode.put(code, path) != null) {
            throw new IllegalArgumentException("Duplicate diagnosis " + code);
          }
          if (path.lead_specialty != null) {
            addLead(code, path.lead_specialty, staff);
          }
        }
        Set<String> roles = new HashSet<>();
        List<Visit> allVisits = new ArrayList<>(path.visits);
        if (path.adult_visit != null) {
          if (!"HOSPITAL".equals(path.adult_visit.site) || path.adult_visit.repeat_days != 0
              || path.visits.stream().noneMatch(v -> v.specialty.equals(path.lead_specialty)
                  && v.repeat_days == 0)) {
            throw new IllegalArgumentException("Age transition requires a one-time assessment");
          }
          allVisits.add(path.adult_visit);
        }
        for (Visit visit : allVisits) {
          if ((visit.attendance != null && !(visit.attendance >= 0 && visit.attendance <= 1))
              || !(visit.referral_probability >= 0 && visit.referral_probability <= 1)
              || visit.delay_days < 1 || visit.repeat_days < 0 || !roles.add(visit.role)
              || !Arrays.asList(ClinicianSpecialty.getSpecialties()).contains(visit.specialty)) {
            throw new IllegalArgumentException("Invalid visit in " + path.name + ": " + visit.role);
          }
          staff.computeIfAbsent(visit.site, k -> new TreeSet<>()).add(visit.specialty);
        }
      }
      // Start with a minimum of one clinician per configured specialty. Synthea's CSV loader reuses
      // the same numeric identifier for position zero in different specialties.
      List<Provider> facilities = new ArrayList<>(Provider.getProviderList());
      facilities.sort(Comparator.comparing(Provider::getResourceID));
      int index = 10000000;
      for (Provider org : facilities) {
        String type = org.type.name();
        if (!staff.containsKey(type)) {
          continue;
        }
        sites.computeIfAbsent(type, k -> new ArrayList<>()).add(org);
        for (String specialty : staff.get(type)) {
          if ("HOSPITAL".equals(type) && !clinic_visits_2025.isEmpty()) {
            String clinic = specialty_clinics.get(specialty);
            if (clinic == null || !clinic_visits_2025.containsKey(clinic)) {
              throw new IllegalArgumentException("Missing clinic mapping for " + specialty);
            }
            if (clinic_visits_2025.get(clinic).getOrDefault(org.name, 0) <= 0) {
              continue;
            }
          }
          eligible.computeIfAbsent(type + ":" + specialty, k -> new ArrayList<>()).add(org);
          if (!org.clinicianMap.containsKey(specialty)) {
            Clinician c = clinician(org, specialty, seed, index++);
            org.clinicianMap.put(specialty, new ArrayList<>(List.of(c)));
          }
        }
      }
      staff.forEach((type, specialties) -> specialties.forEach(specialty -> {
        if (!eligible.containsKey(type + ":" + specialty)) {
          throw new IllegalArgumentException("No eligible " + type + " for " + specialty);
        }
      }));
      // Scale the workforce mix to the represented network, independent of sample size.
      if (staffing != null) {
        for (String key : List.of("gp", "specialists", "nurses")) {
          if (staffing.getOrDefault(key, 0) <= 0) {
            throw new IllegalArgumentException("Invalid staffing benchmark " + key);
          }
        }
        List<Provider> network = facilities.stream().filter(o -> sites.containsKey(o.type.name())).toList();
        String gp = ClinicianSpecialty.GENERAL_PRACTICE;
        String rn = ClinicianSpecialty.CLINICAL_NURSE_SPECIALIST;
        String rd = ClinicianSpecialty.REGISTERED_DIETITIAN_OR_NUTRITION_PROFESSIONAL;
        String dentist = ClinicianSpecialty.DENTIST;
        int specialists = network.stream().flatMap(o -> o.clinicianMap.entrySet().stream())
            .filter(e -> !Set.of(gp, rn, rd, dentist).contains(e.getKey()))
            .mapToInt(e -> e.getValue().size()).sum();
        int general = count(network, gp);
        int target = (int) Math.round(specialists * (double) staffing.get("gp") / staffing.get("specialists"));
        List<Provider> primary = sites.getOrDefault("PRIMARY", network);
        for (int i = 0; i < target - general; i++) {
          add(primary.get(i % primary.size()), gp, seed, index++);
        }
        general = count(network, gp);
        int doctors = general + specialists;
        int nurses = (int) Math.round(doctors * (double) staffing.get("nurses")
            / (staffing.get("gp") + staffing.get("specialists")));
        // Cumulative rounding preserves the network total across small sites.
        int cumulative = 0;
        for (Provider org : network) {
          int before = cumulative;
          org.clinicianMap.computeIfAbsent(rn, k -> new ArrayList<>());
          cumulative += org.clinicianMap.entrySet().stream()
              .filter(e -> !Set.of(rn, rd, dentist).contains(e.getKey()))
              .mapToInt(e -> e.getValue().size()).sum();
          long slots = Math.round(cumulative * (double) nurses / Math.max(1, doctors))
              - Math.round(before * (double) nurses / Math.max(1, doctors));
          while (org.clinicianMap.get(rn).size() < slots) {
            add(org, rn, seed, index++);
          }
        }
        roster.put("sites", network.size());
        roster.put("gp", general);
        roster.put("specialists", specialists);
        roster.put("nurses", count(network, rn));
        roster.put("dietitians", count(network, rd));
        roster.put("dentists", count(network, dentist));
      }
    }

    private final Map<String, List<Provider>> eligible = new HashMap<>();

    private void addLead(String code, String specialty, Map<String, Set<String>> staff) {
      if (!Arrays.asList(ClinicianSpecialty.getSpecialties()).contains(specialty)
          || clinicalLeads.put(code, specialty) != null) {
        throw new IllegalArgumentException("Invalid or duplicate clinical lead for " + code);
      }
      staff.computeIfAbsent("HOSPITAL", k -> new TreeSet<>()).add(specialty);
    }

    String lead(String code, Person patient, long time) {
      Pathway path = byCode.get(code);
      if (path != null && path.adult_visit != null && patient.ageInYears(time) >= 18) {
        return path.adult_visit.specialty;
      }
      return clinicalLeads.get(code);
    }

    Clinician select(Person p, String type, String specialty) {
      Provider site = eligible.get(type + ":" + specialty).stream()
          .min(Comparator.comparingDouble(o -> o.getLonLat().distanceSq(p.getLonLat())))
          .orElseThrow();
      List<Clinician> pool = site.clinicianMap.get(specialty);
      return pool.get(Math.floorMod(Objects.hash(p.attributes.get(Person.ID), specialty), pool.size()));
    }

    private int count(List<Provider> orgs, String specialty) {
      return orgs.stream().mapToInt(o -> o.clinicianMap.getOrDefault(specialty, new ArrayList<>()).size()).sum();
    }

    private void add(Provider site, String specialty, long seed, int index) {
      site.clinicianMap.computeIfAbsent(specialty, k -> new ArrayList<>())
          .add(clinician(site, specialty, seed, index));
    }

    private Clinician clinician(Provider org, String specialty, long seed, int id) {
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
      a.put(Clinician.NAME_PREFIX, specialty.contains("NURSE") ? "CNS"
          : specialty.contains("DIETITIAN") ? "RD" : "Dr.");
      a.put(Clinician.ADDRESS, org.address);
      a.put(Clinician.CITY, org.city);
      a.put(Clinician.STATE, org.state);
      a.put(Clinician.ZIP, org.zip);
      a.put(Person.COORDINATE, org.getLonLat());
      return c;
    }
  }

  static String id(String key) {
    return UUID.nameUUIDFromBytes(key.getBytes(StandardCharsets.UTF_8)).toString();
  }

  static final class Referral {
    final transient Entry diagnosis;
    final transient Encounter source;
    final transient Clinician clinician;
    final Visit visit;
    final String team, referral, pathway, code, origin, provider, organization;
    String referrer;
    final String providerName, facility;
    final long ordered;
    long closed;
    final Map<String, Long> times = new LinkedHashMap<>();
    transient long due, booked;
    final List<String> encounters = new ArrayList<>();
    final List<Long> missed = new ArrayList<>();

    Referral(Entry dx, Encounter source, Pathway path, Visit visit, long time, Clinician c) {
      diagnosis = dx;
      this.source = source;
      clinician = c;
      this.visit = visit;
      team = id("oman-team-" + dx.uuid);
      referral = id(team + "-" + visit.role);
      pathway = path.name;
      code = dx.type;
      origin = source.uuid.toString();
      provider = c.getResourceID();
      organization = c.getOrganization().getResourceID();
      providerName = (String) c.attributes.get(Clinician.NAME);
      facility = c.getOrganization().name;
      ordered = booked = time;
      due = time + visit.delay_days * DAY;
    }
  }

  final List<Referral> referrals = new ArrayList<>();
  private final Settings settings;
  private final long stop;
  private final Map<String, Entry> active = new HashMap<>();
  private final List<Referral> queue = new ArrayList<>();
  private boolean educated;

  CareModule(Settings settings, long stop) {
    this.settings = settings;
    this.stop = stop;
    name = "Oman multidisciplinary care";
  }

  @Override
  public boolean process(Person p, long time) {
    if (!p.alive(time)) {
      return true;
    }
    // Only chart entries trigger referrals. Never consult latent disease flags.
    for (Map.Entry<String, Pathway> item : settings.byCode.entrySet()) {
      String code = item.getKey();
      Entry dx = p.record.present.get(code);
      if (dx == null || dx.stop != 0 || dx.start > time || active.get(code) == dx) {
        continue;
      }
      // Some upstream kidney records predate recognition of diabetes.
      List<String> required = item.getValue().requires_any;
      if (required != null && required.stream().noneMatch(p.record::conditionActive)) {
        continue;
      }
      List<Encounter> history = p.record.encounters;
      for (int i = history.size() - 1; i >= 0; i--) {
        Encounter e = history.get(i);
        if (e.start <= time && e.conditions.contains(dx)) {
          refer(p, dx, e, item.getValue(), time);
          active.put(code, dx);
          break;
        }
      }
    }
    queue.removeIf(r -> r.diagnosis.stop != 0 || p.record.present.get(r.code) != r.diagnosis);
    if (queue.isEmpty() || p.hasCurrentEncounter() || time + DURATION >= stop
        || !p.alive(time + DURATION)) {
      return false;
    }
    List<Encounter> history = p.record.encounters;
    if (!history.isEmpty() && history.get(history.size() - 1).stop > time) {
      return false;
    }
    Referral next = null;
    for (Referral r : queue) {
      if (r.due <= time && (next == null || r.due < next.due)) {
        next = r;
      }
    }
    if (next == null) {
      return false;
    }
    // A delayed first assessment may cross the eighteenth birthday. Retain
    // earlier failed attempts and booking times with the reassigned order.
    Pathway path = settings.byCode.get(next.code);
    if (path.adult_visit != null && next.visit.specialty.equals(path.lead_specialty)
        && p.ageInYears(time) >= 18) {
      Visit adult = path.adult_visit;
      Referral replacement = new Referral(next.diagnosis, next.source, path, adult, next.ordered,
          settings.select(p, adult.site, adult.specialty));
      replacement.booked = next.booked;
      replacement.missed.addAll(next.missed);
      referrals.set(referrals.indexOf(next), replacement);
      queue.set(queue.indexOf(next), replacement);
      next = replacement;
    }
    double chance = settings.probability(next, time);
    next.booked = time;
    if (educated && isDiabetes(next.code)) {
      chance = Math.min(1, chance + settings.education_attendance_delta);
    }
    if (Boolean.TRUE.equals(p.attributes.get("no_vehicle_access"))) {
      chance = Math.max(0, Math.min(1, chance + settings.transport_attendance_delta));
    }
    if (chance < 1 && p.rand() >= chance) {
      next.missed.add(time);
      next.due = time + settings.retry_days * DAY;
      return false;
    }
    attend(p, next, time);
    if (next.visit.repeat_days == 0) {
      queue.remove(next);
    } else {
      next.due = time + Math.max(1, Math.round(next.visit.repeat_days * settings.repeat_scale)) * DAY;
    }
    return false;
  }

  private boolean isDiabetes(String code) {
    return TYPE2.equals(code) || "46635009".equals(code);
  }

  private void refer(Person p, Entry dx, Encounter origin, Pathway path, long time) {
    for (Visit visit : path.visits) {
      // Separate, stable episode-level draw. Rejected referrals are never retried.
      UUID draw = UUID.fromString(id(dx.uuid + "-" + visit.role));
      double u = (draw.getMostSignificantBits() >>> 11) * 0x1.0p-53;
      if (u >= visit.referral_probability) {
        continue;
      }
      if (path.adult_visit != null && visit.specialty.equals(path.lead_specialty)
          && p.ageInYears(time) >= 18) {
        visit = path.adult_visit;
      }
      Clinician c = settings.select(p, visit.site, visit.specialty);
      Referral r = new Referral(dx, origin, path, visit, time, c);
      referrals.add(r);
      queue.add(r);
    }
  }

  private void attend(Person p, Referral r, long time) {
    if (!p.reserveCurrentEncounter(time, name)) {
      throw new IllegalStateException("Encounter already reserved");
    }
    Provider site = r.clinician.getOrganization();
    // In some Synthea builds addCurrentProvider only populates a new map.
    // Preserve all other module contexts and restore them when the visit ends.
    Object previous = p.attributes.remove(Person.CURRENTPROVIDER);
    p.addCurrentProvider(name, site);
    try {
      Encounter e = p.record.encounterStart(time, EncounterType.AMBULATORY);
      e.name = r.visit.service;
      e.codes.add(new Code("SNOMED-CT", "185349003", "Encounter for check up (procedure)"));
      e.reason = r.diagnosis.codes.get(0);
      e.provider = site;
      e.clinician = r.clinician;
      e.stop = time + DURATION;
      site.incrementEncounters(EncounterType.AMBULATORY, Utilities.getYear(time));
      r.clinician.incrementEncounters();
      Observation reason = p.record.observation(time, "29299-5", r.visit.service);
      reason.codes.add(new Code("LOINC", "29299-5", "Reason for visit Narrative"));
      reason.category = "survey";
      if (isDiabetes(r.code) && r.visit.specialty.equals(ClinicianSpecialty.CLINICAL_NURSE_SPECIALIST)) {
        educated = true;
        p.attributes.put("oman_diabetes_education", time);
      }
      if (r.visit.specialty.equals(ENDO) && TYPE2.equals(r.code)) {
        observe(p, time, VitalSign.BLOOD_GLUCOSE, "4548-4", "Hemoglobin A1c/Hemoglobin.total in Blood", "%", "laboratory");
        if (settings.medication_review && p.attributes.get("diabetes_stage") == r.diagnosis
            && p.attributes.get("diabetes_severity") instanceof Number) {
          reviewMedication(p, time);
        }
      } else if (r.visit.specialty.equals(ClinicianSpecialty.REGISTERED_DIETITIAN_OR_NUTRITION_PROFESSIONAL)) {
        observe(p, time, VitalSign.BMI, "39156-5", "Body mass index (BMI) [Ratio]", "kg/m2", "vital-signs");
      } else if ("59621000".equals(r.code)) {
        observe(p, time, VitalSign.SYSTOLIC_BLOOD_PRESSURE, "8480-6", "Systolic blood pressure", "mm[Hg]", "vital-signs");
        observe(p, time, VitalSign.DIASTOLIC_BLOOD_PRESSURE, "8462-4", "Diastolic blood pressure", "mm[Hg]", "vital-signs");
      }
      ((OmanGenerator.CareRecord) p.record).closedVisits.add(e.uuid);
      p.record.encounterEnd(e.stop, EncounterType.AMBULATORY);
      r.encounters.add(e.uuid.toString());
      r.times.put(e.uuid.toString(), e.start);
    } finally {
      p.attributes.remove(Person.CURRENTPROVIDER);
      if (previous != null) {
        p.attributes.put(Person.CURRENTPROVIDER, previous);
      }
      p.releaseCurrentEncounter(time, name);
    }
  }

  private void observe(Person p, long time, VitalSign sign, String code, String label,
                       String unit, String category) {
    Double value = p.getVitalSign(sign, time);
    if (value != null && Double.isFinite(value)) {
      Observation obs = p.record.observation(time, code, value);
      obs.codes.add(new Code("LOINC", code, label));
      obs.unit = unit;
      obs.category = category;
    }
  }

  // Reuse the engine's current severity, active medications and treatment logic.
  // Isolate state history from the wellness module that uses this same submodule.
  private void reviewMedication(Person p, long time) {
    Module meds = Module.getModuleByPath("metabolic_syndrome/medications");
    meds.name = name;
    meds.submoduleName = "Oman medication review";
    List<State> history = p.history;
    try {
      if (!meds.process(p, time)) {
        throw new IllegalStateException("Expected a synchronous medication submodule");
      }
      p.attributes.put("oman_last_diabetes_medication_review", time);
    } finally {
      p.attributes.remove(meds.submoduleName);
      p.history = history;
    }
  }
}
