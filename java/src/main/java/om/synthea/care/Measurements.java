package om.synthea.care;

import java.util.Map;
import java.util.Random;
import org.mitre.synthea.engine.Module;
import org.mitre.synthea.world.agents.Person;
import org.mitre.synthea.world.concepts.HealthRecord.Encounter;
import org.mitre.synthea.world.concepts.HealthRecord.Observation;
import org.mitre.synthea.world.concepts.VitalSign;

/** Simulation assumptions, not clinical reference intervals. See docs/METHODS.md. */
final class Measurements extends Module {
  // Magnitudes in the pinned LifecycleModule.createDrugImpactsMap().
  private static final Map<String, Double> REDUCTIONS = Map.of(
      "860975", 1.5, "897122", 0.5, "1373463", 0.5, "106892", 3.0, "865098", 6.0);

  private double setPoint = Double.NaN;
  private double previous = Double.NaN;
  private long last;

  Measurements() {
    name = "Oman measurement consistency";
  }

  @Override
  public boolean process(Person p, long time) {
    if (!p.alive(time)) {
      return true;
    }
    // Lifecycle freshly computes these values every step. Reconstruct its
    // untreated draw without resampling BMI, prediabetes or disease status.
    double target = p.getVitalSign(VitalSign.BLOOD_GLUCOSE, time);
    if (Boolean.TRUE.equals(p.attributes.get("diabetes"))
        || Boolean.TRUE.equals(p.attributes.get("prediabetes"))) {
      double effect = 0;
      for (var drug : REDUCTIONS.entrySet()) {
        if (p.record.medicationActive(drug.getKey())) {
          effect += drug.getValue();
        }
      }
      if (effect > 0) {
        double baseline = target + effect;
        double floor = Double.isNaN(setPoint) ? 5.0 : setPoint;
        double headroom = baseline - floor;
        if (headroom <= 0) {
          throw new IllegalStateException("Unexpected untreated HbA1c in LifecycleModule");
        }
        target = floor + headroom / (1 + effect / headroom);
      }
      // Gradual change over successive simulation steps (30-day half-life).
      if (!Double.isNaN(previous)) {
        target += (previous - target) * Math.pow(0.5, (time - last) / 2592000000.0);
      }
      p.setVitalSign(VitalSign.BLOOD_GLUCOSE, target);
    } else if (Double.isNaN(setPoint)) {
      setPoint = target;
    }
    previous = target;
    last = time;
    // The engine draws HDL of its most severe diabetes stratum uniformly from 0 to 10 mg/dL,
    // and a draw near zero is exported as 0.0. Map that stratum to 1-10 mg/dL (the lower
    // limit of the measurement check) and keep LDL = total - HDL - triglycerides / 5.
    double hdl = p.getVitalSign(VitalSign.HDL, time);
    if (hdl < 10) {
      double mapped = 1 + 0.9 * hdl;
      p.setVitalSign(VitalSign.LDL, p.getVitalSign(VitalSign.LDL, time) - (mapped - hdl));
      p.setVitalSign(VitalSign.HDL, mapped);
    }
    // Reject incompatible independent lipid draws. Keep HDL and triglycerides,
    // resample total from the engine's Gaussian stratum on a separate stream.
    if (p.getVitalSign(VitalSign.LDL, time) < 0.1) {
      double other = p.getVitalSign(VitalSign.HDL, time)
          + p.getVitalSign(VitalSign.TRIGLYCERIDES, time) / 5;
      boolean high = Boolean.TRUE.equals(p.attributes.get("high_total_chol"));
      Random rng = new Random(p.getSeed() ^ time);
      double total;
      int attempts = 0;
      do {
        if (++attempts > 1000) {
          throw new IllegalStateException("Incompatible lipid simulation parameters");
        }
        total = high ? 280 + 20 * rng.nextGaussian() : 170 + 30 * rng.nextGaussian();
      } while (total - other < 0.1);
      p.setVitalSign(VitalSign.TOTAL_CHOLESTEROL, total);
      p.setVitalSign(VitalSign.LDL, total - other);
    }
    return false;
  }

  /** Keep simultaneous components together, including nested diagnostic reports. */
  static final class Panel {
    private Encounter visit;
    private long time;
    private Observation sbp, dbp, height, weight, bmi, creatinine, serum, egfr;

    void add(Person p, Encounter e, Observation obs) {
      if (!(obs.value instanceof Number)) {
        return;
      }
      if (visit != e || time != obs.start) {
        visit = e;
        time = obs.start;
        sbp = dbp = height = weight = bmi = creatinine = serum = egfr = null;
      }
      switch (obs.type) {
        case "8480-6" -> sbp = obs;
        case "8462-4" -> dbp = obs;
        case "8302-2" -> height = obs;
        case "29463-7" -> weight = obs;
        case "39156-5" -> bmi = obs;
        case "38483-4" -> creatinine = obs;
        case "2160-0" -> serum = obs;
        case "33914-3" -> {
          if (egfr == null) {
            egfr = obs;
          } else {
            obs.value = egfr.value;
          }
        }
        default -> { return; }
      }
      if (height != null && weight != null && bmi != null && number(height) > 0) {
        bmi.value = number(weight) / Math.pow(number(height) / 100, 2);
      }
      if (sbp != null && dbp != null && number(sbp) - number(dbp) < 10) {
        // Independent draws can cross or round to equality. For gaps
        // below 10 mmHg, retain approximate mean
        // arterial pressure and sample a positive pulse pressure separately.
        double mean = (number(sbp) + 2 * number(dbp)) / 3;
        Random rng = new Random(p.getSeed() ^ time);
        double pulse;
        do {
          pulse = 40 + Math.hypot(8, 5) * rng.nextGaussian();
        } while (pulse < 10 || pulse > 80);
        sbp.value = (double) Math.round(mean + 2 * pulse / 3);
        dbp.value = (double) Math.round(mean - pulse / 3);
      }
      if (egfr != null && (creatinine != null || serum != null) && p.ageInYears(time) >= 18
          && number(egfr) > 0) {
        // Invert the adult IDMS MDRD equation named by LOINC 33914-3.
        // The engine's race field encodes nationality, never a renal multiplier.
        double factor = "F".equals(p.attributes.get(Person.GENDER)) ? 0.742 : 1;
        double cr = Math.pow(175 * factor * Math.pow(p.ageInYears(time), -0.203)
            / number(egfr), 1 / 1.154);
        if (creatinine != null) {
          creatinine.value = cr;
        }
        if (serum != null) {
          serum.value = cr;
        }
      }
    }

    private double number(Observation obs) {
      return ((Number) obs.value).doubleValue();
    }
  }
}
