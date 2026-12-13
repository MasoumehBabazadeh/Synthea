package om.synthea.export;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.time.Instant;
import java.time.ZoneOffset;
import java.util.Objects;
import org.mitre.synthea.export.Exporter.ExporterRuntimeOptions;
import org.mitre.synthea.export.PatientExporter;
import org.mitre.synthea.helpers.Config;
import org.mitre.synthea.world.agents.Person;

/** Snapshot of actual person attributes. Unobserved survey bands are left blank. */
public final class SocialExporter implements PatientExporter {
  private static final String[] KEYS = {
      Person.ID, "oman_nationality", Person.COUNTY, Person.CITY, Person.GENDER,
      Person.INCOME, Person.EDUCATION, "oman_education", "oman_income_band",
      Person.SOCIOECONOMIC_CATEGORY, "food_insecurity", "severe_housing_cost_burden",
      "no_vehicle_access", "unemployed", "uninsured"};
  private static final String HEADER = "PATIENT,NATIONALITY,GOVERNORATE,WILAYAT,SEX,"
      + "MODEL_INCOME,MODEL_EDUCATION,EDUCATION_GROUP,HOUSEHOLD_INCOME_BAND_OMR,"
      + "MODEL_SES,FOOD_INSECURITY,SEVERE_HOUSING_COST_BURDEN,NO_VEHICLE_ACCESS,"
      + "UNEMPLOYED,UNINSURED,AS_OF,AGE\n";

  @Override
  public synchronized void export(Person p, long stop, ExporterRuntimeOptions options) {
    if (!Config.getAsBoolean("exporter.csv.export", false)) {
      return;
    }
    Path csv = Path.of(Config.get("exporter.baseDirectory"), "csv", "sdoh.csv");
    long date = Math.min(stop, Long.parseLong(Config.get("oman.snapshot", Long.toString(stop))));
    if (p.attributes.get(Person.DEATHDATE) instanceof Long death) {
      date = Math.min(date, death);
    }
    int age = p.ageInYears(date);
    StringBuilder row = new StringBuilder();
    for (String key : KEYS) {
      String value = Objects.toString(p.attributes.get(key), "");
      if ((age < 18 && (key.equals("unemployed") || key.equals(Person.EDUCATION)))
          || (age < 19 && (key.equals("oman_education") || key.equals("oman_income_band")))) {
        value = "";
      }
      row.append('"').append(value.replace("\"", "\"\"")).append("\",");
    }
    row.append(Instant.ofEpochMilli(date).atZone(ZoneOffset.UTC).toLocalDate())
        .append(',').append(age).append('\n');
    try {
      Files.createDirectories(csv.getParent());
      if (!Files.exists(csv)) {
        Files.writeString(csv, HEADER);
      }
      Files.writeString(csv, row.toString(), StandardOpenOption.APPEND);
    } catch (IOException e) {
      throw new UncheckedIOException(e);
    }
  }
}
