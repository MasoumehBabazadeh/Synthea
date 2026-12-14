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
import org.mitre.synthea.world.concepts.VitalSign;

/** Runs after disease modules on each living patient's simulation step. */
public final class CareModule extends Module {
  private static final long DAY = TimeUnit.DAYS.toMillis(1);
  private static final long DURATION = TimeUnit.MINUTES.toMillis(30);
  private static final String TYPE2 = "44054006";
  private static final String ENDO = ClinicianSpecialty.ENDOCRINOLOGY;

  static final class Visit {
    String role, specialty, site, service, clinic;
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
    // National headcounts and hospital clinic visits of the report (Tables 4-6, 7-17, 7-18).
    // The care network holds the posts and clinics of every institution and places the visits;
    // these tables are kept for the audit and are checked against the network by the tests.
    Map<String, Integer> staffing;
    Map<String, Map<String, Integer>> clinic_visits_2025 = new TreeMap<>();
    Map<String, String> specialty_clinics = new TreeMap<>();
    Map<String, List<String>> encounter_specialties = new TreeMap<>();
    final Map<String, String> clinicalLeads = new HashMap<>();
    transient Network network;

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

    void prepare(long seed) {
      if (!(attendance >= 0 && attendance <= 1 && education_attendance_delta >= 0
          && education_attendance_delta <= 1) || retry_days < 1
          || Math.abs(transport_attendance_delta) > 1
          || !(repeat_scale > 0 && repeat_scale <= 10)
          || hospital_attendance_by_wait.entrySet().stream().anyMatch(e ->
              e.getKey() <= 0 || !(e.getValue() >= 0 && e.getValue() <= 1))) {
        throw new IllegalArgumentException("Invalid attendance or retry settings");
      }
      network.prepare(seed);
      for (var entry : encounter_specialties.entrySet()) {
        for (String code : entry.getValue()) {
          addLead(code, entry.getKey());
        }
      }
      for (Pathway path : pathways) {
        for (String code : path.codes) {
          if (byCode.put(code, path) != null) {
            throw new IllegalArgumentException("Duplicate diagnosis " + code);
          }
          if (path.lead_specialty != null) {
            addLead(code, path.lead_specialty);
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
              || !network.services.containsKey(visit.clinic)
              || !Arrays.asList(ClinicianSpecialty.getSpecialties()).contains(visit.specialty)) {
            throw new IllegalArgumentException("Invalid visit in " + path.name + ": " + visit.role);
          }
        }
      }
    }

    private void addLead(String code, String specialty) {
      if (!Arrays.asList(ClinicianSpecialty.getSpecialties()).contains(specialty)
          || clinicalLeads.put(code, specialty) != null) {
        throw new IllegalArgumentException("Invalid or duplicate clinical lead for " + code);
      }
      // The lead must be a clinic of the network, or nobody could head the team.
      if (network.services.values().stream().noneMatch(s -> specialty.equals(s.specialty))) {
        throw new IllegalArgumentException("No clinic of the network for " + specialty);
      }
    }

    /** Specialty that heads the care of a diagnosis, by age. */
    String lead(String code, Person patient, long time) {
      Pathway path = byCode.get(code);
      if (path != null && path.adult_visit != null && patient.ageInYears(time) >= 18) {
        return path.adult_visit.specialty;
      }
      return clinicalLeads.get(code);
    }

    /** The assessment a patient of this age is booked for (adult services from 18). */
    Visit forAge(Pathway path, Visit visit, Person patient, long time) {
      return path.adult_visit != null && visit.specialty.equals(path.lead_specialty)
          && patient.ageInYears(time) >= 18 ? path.adult_visit : visit;
    }
  }

  static String id(String key) {
    return UUID.nameUUIDFromBytes(key.getBytes(StandardCharsets.UTF_8)).toString();
  }

  /** One attended pathway visit. */
  static final class Seen {
    String encounter, provider, providerName, organization, facility, speciality, clinic, role;
    long time;
  }

  static final class Referral {
    final transient Entry diagnosis;
    final transient Encounter source;
    final Visit visit;
    final String team, referral, pathway, code, origin;
    String referrer = "", provider, organization, providerName, facility;
    final long ordered;
    long closed;
    transient long due, booked;
    final List<Seen> visits = new ArrayList<>();
    final List<Long> missed = new ArrayList<>();

    Referral(Entry dx, Encounter source, Pathway path, Visit visit, long time) {
      diagnosis = dx;
      this.source = source;
      this.visit = visit;
      team = id("oman-team-" + dx.uuid);
      referral = id(team + "-" + visit.role);
      pathway = path.name;
      code = dx.type;
      origin = source.uuid.toString();
      ordered = booked = time;
      due = time + visit.delay_days * DAY;
    }

    /** The clinic the order is addressed to; replaced by the clinician first seen. */
    void book(Clinician c) {
      provider = c.getResourceID();
      organization = c.getOrganization().getResourceID();
      providerName = (String) c.attributes.get(Clinician.NAME);
      facility = c.getOrganization().name;
    }
  }

  final List<Referral> referrals = new ArrayList<>();
  final Settings settings;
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
    Visit adult = settings.forAge(path, next.visit, p, time);
    if (adult != next.visit) {
      Referral replacement = new Referral(next.diagnosis, next.source, path, adult, next.ordered);
      replacement.book(settings.network.appoint(p, adult.clinic, adult.role, time).clinician);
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
      // The share of patients a specialist clinic follows is fitted to its reported visits.
      if (u >= visit.referral_probability
          * settings.network.rules.pathway_share.getOrDefault(visit.clinic, 1.0)) {
        continue;
      }
      visit = settings.forAge(path, visit, p, time);
      Referral r = new Referral(dx, origin, path, visit, time);
      r.book(settings.network.appoint(p, visit.clinic, visit.role, time).clinician);
      referrals.add(r);
      queue.add(r);
    }
  }

  private void attend(Person p, Referral r, long time) {
    if (!p.reserveCurrentEncounter(time, name)) {
      throw new IllegalStateException("Encounter already reserved");
    }
    // The post may have changed hands since the order was written.
    Network.Assignment seat = settings.network.appoint(p, r.visit.clinic, r.visit.role, time);
    Clinician doctor = seat.clinician;
    Provider site = seat.facility.provider;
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
      e.clinician = doctor;
      e.stop = time + DURATION;
      site.incrementEncounters(EncounterType.AMBULATORY, Utilities.getYear(time));
      doctor.incrementEncounters();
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
      OmanGenerator.CareRecord chart = (OmanGenerator.CareRecord) p.record;
      chart.closedVisits.add(e.uuid);
      chart.services.put(e.uuid, seat);
      p.record.encounterEnd(e.stop, EncounterType.AMBULATORY);
      if (r.visits.isEmpty()) {
        r.book(doctor);
      }
      Seen seen = new Seen();
      seen.encounter = e.uuid.toString();
      seen.time = e.start;
      seen.provider = doctor.getResourceID();
      seen.providerName = (String) doctor.attributes.get(Clinician.NAME);
      seen.organization = site.getResourceID();
      seen.facility = site.name;
      seen.speciality = (String) doctor.attributes.get(Clinician.SPECIALTY);
      seen.clinic = seat.service;
      // A substitute clinic is named for what it is (a child sees the paediatrician).
      seen.role = r.visit.specialty.equals(seen.speciality) ? r.visit.role
          : settings.network.title(doctor);
      r.visits.add(seen);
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
