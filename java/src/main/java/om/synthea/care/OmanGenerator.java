package om.synthea.care;

import com.google.gson.Gson;
import java.io.File;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.LocalDate;
import java.time.ZoneOffset;
import java.time.format.DateTimeFormatter;
import org.mitre.synthea.engine.Generator;
import org.mitre.synthea.modules.LifecycleModule;
import org.mitre.synthea.export.CSVConstants;
import org.mitre.synthea.helpers.Config;
import org.mitre.synthea.helpers.RandomNumberGenerator;
import org.mitre.synthea.helpers.Utilities;
import java.util.Map;
import org.mitre.synthea.world.agents.Person;
import org.mitre.synthea.world.concepts.HealthRecord;
import java.util.HashSet;
import java.util.Set;
import java.util.UUID;

/** The normal Synthea generator with one additional, patient-local module. */
public final class OmanGenerator extends Generator {
  private final CareModule.Settings settings;

  private final PopulationProfile population;
  private final long reference;

  private OmanGenerator(GeneratorOptions options, CareModule.Settings settings,
                        PopulationProfile population) {
    super(options);
    this.population = population;
    this.reference = options.referenceTime;
    this.settings = settings;
    if (settings != null) {
      settings.prepare(options.clinicianSeed);
    }
  }

  @Override
  public Map<String, Object> randomDemographics(RandomNumberGenerator rng) {
    var attributes = super.randomDemographics(rng);
    population.apply(attributes, rng, reference);
    return attributes;
  }

  // Upstream currentEncounter(time) falls back to the most recent visit even
  // after it ends. Keep specialist visits visible in history but never make them
  // the fallback target for unrelated renewals from another disease module.
  static final class CareRecord extends HealthRecord {
    final transient Set<UUID> closedVisits = new HashSet<>();
    private final transient Person patient;
    private final transient CareModule.Settings settings;

    CareRecord(Person p, CareModule.Settings settings) {
      super(p);
      patient = p;
      this.settings = settings;
      HealthRecord base = p.record;
      encounters = base.encounters;
      present = base.present;
      provider = base.provider;
      death = base.death;
      demographicsAtRecordCreation = base.demographicsAtRecordCreation;
    }

    private final transient Measurements.Panel panel = new Measurements.Panel();

    @Override
    public Observation observation(long time, String type, Object value) {
      Observation obs = super.observation(time, type, value);
      panel.add(patient, currentEncounter(time), obs);
      return obs;
    }

    // Modules can process a backdated discontinuation after another module
    // has opened the same RxNorm code. Treat that order as cancelled at start.
    @Override
    public void medicationEnd(long time, String type, Code reason) {
      if (present.get(type) instanceof Medication med) {
        super.medicationEnd(Math.max(time, med.start), type, reason);
      }
    }

    @Override
    public void medicationEndByState(long time, String state, Code reason) {
      for (Entry e : present.values()) {
        if (e instanceof Medication && state.equals(e.name)) {
          medicationEnd(time, e.type, reason);
          return;
        }
      }
    }

    // At closure the reason and diagnoses are known. Route the actual encounter
    // before native billing and export, preserving dedicated referral visits.
    @Override
    public void encounterEnd(long time, EncounterType type) {
      if (settings != null && (type == EncounterType.AMBULATORY
          || type == EncounterType.OUTPATIENT || type == EncounterType.VIRTUAL)) {
        for (int i = encounters.size() - 1; i >= 0; i--) {
          Encounter e = encounters.get(i);
          if (!e.ended && EncounterType.fromString(e.type) == type) {
            if (!closedVisits.contains(e.uuid)) {
              assignLead(e, type);
            }
            break;
          }
        }
      }
      super.encounterEnd(time, type);
    }

    private String specialty(Code code, long time) {
      return code.system != null && code.system.toUpperCase(java.util.Locale.ROOT).contains("SNOMED")
          ? settings.lead(code.code, patient, time) : null;
    }

    private void assignLead(Encounter e, EncounterType type) {
      // A documented primary reason takes precedence over incidental diagnoses.
      String lead = e.reason == null ? null : specialty(e.reason, e.start);
      if (e.reason == null) {
        for (Entry condition : e.conditions) {
          if (condition.codes.isEmpty()) {
            continue;
          }
          String candidate = specialty(condition.codes.get(0), e.start);
          if (candidate != null) {
            if (lead != null && !lead.equals(candidate)) {
              return;
            }
            lead = candidate;
          }
        }
      }
      if (lead == null) {
        return;
      }
      var doctor = settings.select(patient, "HOSPITAL", lead);
      var site = doctor.getOrganization();
      if (e.clinician != doctor) {
        doctor.incrementEncounters();
      }
      if (e.provider != site) {
        site.incrementEncounters(type, Utilities.getYear(e.start));
      }
      for (Procedure procedure : e.procedures) {
        if (procedure.clinician == e.clinician && procedure.provider == e.provider) {
          procedure.clinician = doctor;
          procedure.provider = site;
        }
      }
      e.provider = site;
      e.clinician = doctor;
    }

    // Some SNOMED codes occur both as a procedure and as a care plan. Synthea
    // indexes both by bare code in present. Keep the plan there while retaining
    // every procedure on the original encounter and claim.
    @Override
    public Procedure procedure(long time, String code) {
      Entry previous = present.get(code);
      Procedure result = super.procedure(time, code);
      if (previous instanceof CarePlan) {
        present.put(code, previous);
      }
      return result;
    }

    @Override
    public CarePlan careplanStart(long time, String code) {
      if (present.get(code) instanceof Procedure) {
        present.remove(code);
      }
      return super.careplanStart(time, code);
    }

    @Override
    public boolean careplanActive(String code) {
      return present.get(code) instanceof CarePlan && super.careplanActive(code);
    }

    @Override
    public void careplanEnd(long time, String code, Code reason) {
      if (present.get(code) instanceof CarePlan) {
        super.careplanEnd(time, code, reason);
      }
    }

    @Override
    public Encounter currentEncounter(long time) {
      Encounter result = super.currentEncounter(time);
      if (result != null && closedVisits.contains(result.uuid)) {
        for (int i = encounters.size() - 1; i >= 0; i--) {
          Encounter e = encounters.get(i);
          if (e.start <= time && !closedVisits.contains(e.uuid)) {
            return e;
          }
        }
      }
      return result;
    }
  }

  @Override
  public void updatePerson(Person person) {
    if (person.currentModules.stream().noneMatch(Measurements.class::isInstance)) {
      if (person.hasMultipleRecords || person.lossOfCareEnabled) {
        throw new IllegalStateException("Oman care requires a unified health record");
      }
      person.record = person.defaultRecord = new CareRecord(person, settings);
      int lifecycle = 0;
      while (lifecycle < person.currentModules.size()
          && !(person.currentModules.get(lifecycle) instanceof LifecycleModule)) {
        lifecycle++;
      }
      if (lifecycle == person.currentModules.size()) {
        throw new IllegalStateException("Missing Synthea lifecycle module");
      }
      person.currentModules.add(lifecycle + 1, new Measurements());
      if (settings != null) {
        person.currentModules.add(new CareModule(settings, stop));
      }
    }
    super.updatePerson(person);
    // The upstream export clock adds a whole step after the last update.
    // Bound the snapshot by the simulation end and existing coverage so the
    // C-CDA summary cannot create a claim in a subsequent insurance period.
    if (person.alive(stop - 1) && person.lastUpdated + timestep >= stop) {
      long end = Math.min(stop, person.coverage.getLastPlanRecord().getStopTime());
      person.lastUpdated = end - 1 - timestep;
    }
  }

  // Load configuration before initializing Generator and its static dependencies.
  public static final class Launcher {
    public static void main(String[] args) throws Exception {
      Config.load(new File(args[0]));
      GeneratorOptions options = new GeneratorOptions();
      options.state = "Oman";
      options.localModuleDir = new File(args[1]);
      options.population = Integer.parseInt(args[2]);
      options.seed = Long.parseLong(args[3]);
      options.clinicianSeed = Long.parseLong(args[4]);
      if (!args[5].isEmpty()) {
        LocalDate date = LocalDate.parse(args[5], DateTimeFormatter.BASIC_ISO_DATE);
        options.referenceTime = date.atStartOfDay(ZoneOffset.UTC).toInstant().toEpochMilli();
        options.endTime = date.plusDays(1).atStartOfDay(ZoneOffset.UTC).toInstant().toEpochMilli();
      }
      Config.set("oman.snapshot", Long.toString(options.endTime - 1));
      CareModule.Settings settings = args[6].isEmpty() ? null : new Gson().fromJson(
          Files.readString(Path.of(args[6])), CareModule.Settings.class);
      PopulationProfile population = new Gson().fromJson(Files.readString(
          Path.of(args[0]).resolveSibling("population_profile.json")), PopulationProfile.class);
      if (population.max_age != 84 + population.age85plus.length) {
        throw new IllegalArgumentException("Invalid age profile");
      }
      options.maxAge = population.max_age;
      OmanGenerator generator = new OmanGenerator(options, settings, population);
      Path output = Files.createDirectories(Path.of(Config.get("exporter.baseDirectory")));
      if (settings != null) {
        Files.writeString(output.resolve("care_roster.json"), new Gson().toJson(settings.roster));
      }
      generator.run();
      if (generator.stats.get("alive").get() != options.population) {
        throw new IllegalStateException("Incomplete population. Inspect the earlier engine errors.");
      }
      // The upstream exporter creates a table only on the first event. A small
      // cohort may have no events of a given kind. Preserve the engine schema
      // for those tables only. Missing patient, visit or billing files still fail.
      if (Config.getAsBoolean("exporter.csv.export", false)) {
        for (String table : Set.of("allergies", "devices", "imaging_studies", "immunizations",
            "medications", "procedures", "supplies", "careplans", "conditions", "observations")) {
          Path csv = output.resolve("csv").resolve(table + ".csv");
          if (Files.notExists(csv)) {
            String header = CSVConstants.HEADER_LINE_MAP.get(table);
            Files.writeString(csv, header.stripTrailing() + "\n",
                java.nio.file.StandardOpenOption.CREATE_NEW);
          }
        }
      }
    }
  }
}
