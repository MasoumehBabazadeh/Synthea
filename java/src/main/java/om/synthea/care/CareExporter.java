package om.synthea.care;

import com.google.gson.Gson;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.*;
import java.util.*;
import org.mitre.synthea.export.Exporter.ExporterRuntimeOptions;
import org.mitre.synthea.export.PatientExporter;
import org.mitre.synthea.helpers.Config;
import org.mitre.synthea.world.agents.Person;

/** Emit only accepted patients and only encounters retained by the native history filter. */
public final class CareExporter implements PatientExporter {
  private static final Gson JSON = new Gson();

  @Override
  public synchronized void export(Person p, long stopTime, ExporterRuntimeOptions options) {
    for (var module : p.currentModules) {
      if (!(module instanceof CareModule care)) {
        continue;
      }
      Set<String> retained = new HashSet<>();
      p.record.encounters.forEach(e -> retained.add(e.uuid.toString()));
      List<CareModule.Referral> rows = new ArrayList<>();
      for (var r : care.referrals) {
        // The referral can be opened before the diagnosing encounter closes.
        r.referrer = r.source.clinician == null ? "" : r.source.clinician.getResourceID();
        r.encounters.retainAll(retained);
        r.times.keySet().retainAll(retained);
        r.closed = r.diagnosis.stop;
        if (p.attributes.get(Person.DEATHDATE) instanceof Long death && death <= stopTime
            && (r.closed == 0 || death < r.closed)) {
          r.closed = death;
        }
        if (options.yearsOfHistory > 0) {
          long cutoff = java.time.Instant.ofEpochMilli(stopTime).atZone(java.time.ZoneOffset.UTC)
              .minusYears(options.yearsOfHistory).toInstant().toEpochMilli();
          r.missed.removeIf(t -> t < cutoff);
        }
        if (retained.contains(r.origin) || !r.encounters.isEmpty() || !r.missed.isEmpty()) {
          rows.add(r);
        }
      }
      // Conditions without a referral still have a diagnosing encounter. Do
      // not infer additional participants or create billable follow-ups.
      Set<String> linked = new HashSet<>();
      rows.forEach(r -> linked.add(r.team));
      List<Map<String, Object>> diagnoses = new ArrayList<>();
      for (var e : p.record.encounters) {
        for (var dx : e.conditions) {
          if (dx.codes.isEmpty() || "314529007".equals(dx.codes.get(0).code)) {
            continue;
          }
          String team = CareModule.id("oman-team-" + dx.uuid);
          if (!linked.add(team)) {
            continue;
          }
          var code = dx.codes.get(0);
          long closed = dx.stop;
          if (p.attributes.get(Person.DEATHDATE) instanceof Long death && death <= stopTime
              && (closed == 0 || death < closed)) {
            closed = death;
          }
          diagnoses.add(Map.of("team", team, "origin", e.uuid.toString(),
              "pathway", Objects.toString(code.display, code.code), "code", code.code,
              "system", Objects.toString(code.system, ""), "ordered", dx.start,
              "closed", closed, "referrer", e.clinician == null ? "" : e.clinician.getResourceID()));
        }
      }
      Path file = Path.of(Config.get("exporter.baseDirectory"), "care_events.ndjson");
      try {
        Files.writeString(file, JSON.toJson(Map.of("patient", p.attributes.get(Person.ID),
            "referrals", rows, "diagnoses", diagnoses)) + "\n", StandardOpenOption.CREATE, StandardOpenOption.APPEND);
      } catch (IOException e) {
        throw new UncheckedIOException(e);
      }
    }
  }
}
