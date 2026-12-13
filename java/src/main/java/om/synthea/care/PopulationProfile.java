package om.synthea.care;

import java.time.Instant;
import java.time.ZoneOffset;
import java.util.Map;
import org.mitre.synthea.helpers.RandomNumberGenerator;
import org.mitre.synthea.world.agents.Person;
import org.mitre.synthea.world.geography.Demographics;

/** Conditional draws before birth. No resampling or patient edits after generation. */
final class PopulationProfile {
  static final class Region {
    double[] age, male;
  }
  static final class Survey {
    int min_age, max_age;
    Map<String, Double> education_pct, household_income_omr_pct;
  }

  Map<String, Region> citizen;
  double[] foreign_age, foreign_male, age85plus;
  int max_age;
  Survey survey;
  Map<String, Double> income;

  private static int draw(double[] weights, double x) {
    for (int i = 0; i < weights.length; i++) {
      x -= weights[i];
      if (x < 0) {
        return i;
      }
    }
    return weights.length - 1;
  }

  private static String category(Map<String, Double> weights, double rank, boolean knownOnly) {
    double x = rank * (weights.values().stream().mapToDouble(Double::doubleValue).sum()
        - (knownOnly ? weights.get("unknown") : 0));
    for (var e : weights.entrySet()) {
      if (knownOnly && e.getKey().equals("unknown")) {
        continue;
      }
      x -= e.getValue();
      if (x < 0) {
        return e.getKey();
      }
    }
    throw new IllegalArgumentException("Invalid category weights");
  }

  // Link survey bands by rank. The native income is in model USD units and
  // remains available to Synthea's financial logic. No exchange rate is implied.
  private double incomeRank(int value) {
    double cumulative = 0;
    for (var e : income.entrySet()) {
      String[] range = e.getKey().split("[.][.]");
      int low = 1000 * Integer.parseInt(range[0]);
      int high = 1000 * Integer.parseInt(range[1]);
      if (value <= high) {
        return Math.min(0.99999999, cumulative + e.getValue() * (value - low) / (high - low));
      }
      cumulative += e.getValue();
    }
    return 0.99999999;
  }

  void apply(Map<String, Object> a, RandomNumberGenerator rng, long reference) {
    boolean omani = "white".equalsIgnoreCase((String) a.get(Person.RACE));
    Region region = citizen.get((String) a.get(Person.COUNTY));
    if (region == null) {
      throw new IllegalArgumentException("Unknown governorate " + a.get(Person.COUNTY));
    }
    int band = draw(omani ? region.age : foreign_age, rng.rand());
    int age = band == 17 ? 85 + draw(age85plus, rng.rand()) : 5 * band + rng.randInt(5);
    a.put("target_age", age);
    var date = Instant.ofEpochMilli(reference).atZone(ZoneOffset.UTC).toLocalDate();
    long upper = date.minusYears(age).plusDays(1).atStartOfDay(ZoneOffset.UTC).toInstant().toEpochMilli();
    long lower = date.minusYears(age + 1).plusDays(1).atStartOfDay(ZoneOffset.UTC).toInstant().toEpochMilli();
    a.put(Person.BIRTHDATE, upper - 1 - (long) (rng.rand() * (upper - lower)));
    a.put(Person.GENDER, rng.rand() < (omani ? region.male : foreign_male)[band] ? "M" : "F");
    a.put("oman_nationality", omani ? "omani" : "non_omani");
    if (omani && age >= survey.min_age && age <= survey.max_age) {
      String group = category(survey.education_pct, rng.rand(), false);
      String level = switch (group) {
        case "primary", "elementary" -> "less_than_hs";
        case "secondary" -> "hs_degree";
        case "diploma" -> "some_college";
        case "bachelors_plus" -> "bs_degree";
        default -> throw new IllegalArgumentException(group);
      };
      a.put("oman_education", group);
      a.put(Person.EDUCATION, level);
      Demographics demo = new Demographics();
      double education = demo.educationLevel(level, rng);
      a.put(Person.EDUCATION_LEVEL, education);
      double score = demo.socioeconomicScore((double) a.get(Person.INCOME_LEVEL),
          education, (double) a.get(Person.OCCUPATION_LEVEL));
      a.put(Person.SOCIOECONOMIC_SCORE, score);
      a.put(Person.SOCIOECONOMIC_CATEGORY, demo.socioeconomicCategory(score));
      var bands = survey.household_income_omr_pct;
      boolean missing = rng.rand() < bands.get("unknown") / 100;
      a.put("oman_income_band", missing ? "unknown"
          : category(bands, incomeRank((int) a.get(Person.INCOME)), true));
    }
  }
}
