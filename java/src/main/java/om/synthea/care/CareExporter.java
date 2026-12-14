package om.synthea.care;

import com.google.gson.Gson;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.*;
import java.util.*;
import org.mitre.synthea.export.Exporter.ExporterRuntimeOptions;
import org.mitre.synthea.export.PatientExporter;
import org.mitre.synthea.helpers.Config;
import org.mitre.synthea.world.agents.Clinician;
import org.mitre.synthea.world.agents.Person;
import org.mitre.synthea.world.concepts.HealthRecord.Encounter;
import org.mitre.synthea.world.concepts.HealthRecord.Entry;

/**
 * Emit, for accepted patients and the encounters kept by the native history filter:
 * the clinic that handled each encounter, the pathway referrals, and one care team per
 * long-term or pathway condition whose members are the clinicians who saw the patient for it.
 */
public final class CareExporter implements PatientExporter {
  private static final Gson JSON = new Gson();

  private static final class Member {
    final Map<String, Object> row = new LinkedHashMap<>();
    int encounters;
  }

  /**
   * Repeat prescriptions are renewed at whatever visit comes next, including dental and
   * casualty visits. Only the general practice and specialist clinics count as managing
   * a long-term condition on that evidence.
   */
  private static boolean managing(Network.Assignment a) {
    return a != null && ("gp".equals(a.service) || "specialist".equals(a.level));
  }

  /** A prescription or procedure of this visit names the condition as its reason. */
  private static boolean treats(List<? extends Entry> entries, String code) {
    for (Entry entry : entries) {
      List<org.mitre.synthea.world.concepts.HealthRecord.Code> reasons =
          entry instanceof org.mitre.synthea.world.concepts.HealthRecord.EntryWithReasons r
              ? r.reasons : null;
      if (reasons != null) {
        for (var reason : reasons) {
          if (code.equals(reason.code)) {
            return true;
          }
        }
      }
    }
    return false;
  }

  @Override
  public synchronized void export(Person p, long stopTime, ExporterRuntimeOptions options) {
    for (var module : p.currentModules) {
      if (!(module instanceof CareModule care)) {
        continue;
      }
      Network network = care.settings.network;
      Map<UUID, Network.Assignment> assigned = p.record instanceof OmanGenerator.CareRecord chart
          ? chart.services : Map.of();
      long death = p.attributes.get(Person.DEATHDATE) instanceof Long d && d <= stopTime ? d : 0;
      Set<String> retained = new HashSet<>();
      p.record.encounters.forEach(e -> retained.add(e.uuid.toString()));
      List<CareModule.Referral> rows = new ArrayList<>();
      Map<String, String> roles = new HashMap<>();
      for (var r : care.referrals) {
        r.visits.removeIf(v -> !retained.contains(v.encounter));
        r.visits.forEach(v -> roles.put(v.encounter, v.role));
        r.closed = r.diagnosis.stop;
        if (death != 0 && (r.closed == 0 || death < r.closed)) {
          r.closed = death;
        }
        // Read the referrer only now: the diagnosing encounter has its final clinician.
        r.referrer = r.source.clinician == null ? "" : r.source.clinician.getResourceID();
        if (options.yearsOfHistory > 0) {
          long cutoff = java.time.Instant.ofEpochMilli(stopTime).atZone(java.time.ZoneOffset.UTC)
              .minusYears(options.yearsOfHistory).toInstant().toEpochMilli();
          r.missed.removeIf(t -> t < cutoff);
        }
        if (retained.contains(r.origin) || !r.visits.isEmpty() || !r.missed.isEmpty()) {
          rows.add(r);
        }
      }
      List<Object[]> clinics = new ArrayList<>();
      for (Encounter e : p.record.encounters) {
        Network.Assignment a = assigned.get(e.uuid);
        if (a != null) {
          clinics.add(new Object[] {e.uuid.toString(), a.service, a.level, a.rule, a.facility.level});
        }
      }
      // One team per long-term or pathway condition episode.
      // The diagnosing encounter of a referred condition can precede a shortened
      // history window: its team is still exported, from the referral's own record.
      Map<UUID, Object[]> episodes = new LinkedHashMap<>();
      List<Encounter> history = p.record.encounters;
      for (Encounter e : history) {
        for (Entry dx : e.conditions) {
          episodes.putIfAbsent(dx.uuid, new Object[] {dx, e});
        }
      }
      for (var r : rows) {
        episodes.putIfAbsent(r.diagnosis.uuid, new Object[] {r.diagnosis, r.source});
      }
      List<Map<String, Object>> teams = new ArrayList<>();
      for (Object[] episode : episodes.values()) {
        Entry dx = (Entry) episode[0];
        Encounter first = (Encounter) episode[1];
        {
          if (dx.codes.isEmpty()) {
            continue;
          }
          var code = dx.codes.get(0);
          Network.Condition known = network.routing.conditions.get(code.code);
          if (!care.settings.byCode.containsKey(code.code) && !(known != null && known.chronic)) {
            continue;
          }
          long closed = dx.stop;
          if (death != 0 && (closed == 0 || death < closed)) {
            closed = death;
          }
          Map<String, Member> members = new LinkedHashMap<>();
          for (Encounter e : history) {
            if (e.start < first.start) {
              continue;
            }
            boolean about = e == first || e.conditions.contains(dx)
                || ((dx.stop == 0 || e.start <= dx.stop)
                    && ((e.reason != null && code.code.equals(e.reason.code))
                        || (managing(assigned.get(e.uuid))
                            && (treats(e.medications, code.code) || treats(e.procedures, code.code)))));
            if (!about || e.clinician == null) {
              continue;
            }
            Clinician c = e.clinician;
            String role = roles.getOrDefault(e.uuid.toString(), network.title(c));
            Member m = members.computeIfAbsent(c.getResourceID() + "|" + role, k -> {
              Member made = new Member();
              made.row.put("provider", c.getResourceID());
              made.row.put("role", role);
              made.row.put("speciality", c.attributes.get(Clinician.SPECIALTY));
              made.row.put("organization", c.getOrganization().getResourceID());
              made.row.put("start", e.start);
              made.row.put("encounter", e.uuid.toString());
              made.row.put("diagnosing", false);
              return made;
            });
            m.encounters++;
            m.row.put("last", e.start);
            if (e == first) {
              m.row.put("diagnosing", true);
            }
          }
          // Current members are those seen for the condition in the last years of the episode.
          long horizon = java.time.Instant.ofEpochMilli(closed != 0 ? closed : stopTime)
              .atZone(java.time.ZoneOffset.UTC).minusYears(network.rules.team_active_years)
              .toInstant().toEpochMilli();
          List<Map<String, Object>> list = new ArrayList<>();
          for (Member m : members.values()) {
            m.row.put("encounters", m.encounters);
            m.row.put("active", (Long) m.row.get("last") >= horizon);
            list.add(m.row);
          }
          Map<String, Object> team = new LinkedHashMap<>();
          team.put("team", CareModule.id("oman-team-" + dx.uuid));
          team.put("origin", first.uuid.toString());
          team.put("pathway", Objects.toString(code.display, code.code));
          team.put("code", code.code);
          team.put("system", Objects.toString(code.system, ""));
          team.put("ordered", dx.start);
          team.put("closed", closed);
          team.put("members", list);
          teams.add(team);
        }
      }
      Map<String, Object> out = new LinkedHashMap<>();
      out.put("patient", p.attributes.get(Person.ID));
      out.put("referrals", rows);
      out.put("teams", teams);
      out.put("services", clinics);
      Path file = Path.of(Config.get("exporter.baseDirectory"), "care_events.ndjson");
      try {
        Files.writeString(file, JSON.toJson(out) + "\n", StandardOpenOption.CREATE,
            StandardOpenOption.APPEND);
      } catch (IOException e) {
        throw new UncheckedIOException(e);
      }
    }
  }
}
