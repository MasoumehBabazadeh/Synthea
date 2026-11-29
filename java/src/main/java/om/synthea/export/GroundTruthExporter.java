package om.synthea.export;

import java.io.BufferedWriter;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.Collection;
import java.util.List;
import java.util.Map;

import org.mitre.synthea.engine.Generator;
import org.mitre.synthea.export.Exporter.ExporterRuntimeOptions;
import org.mitre.synthea.export.PatientExporter;
import org.mitre.synthea.export.PostCompletionExporter;
import org.mitre.synthea.helpers.Config;
import org.mitre.synthea.world.agents.Person;
import org.mitre.synthea.world.concepts.HealthRecord;

/**
 * Oman ground-truth exporter.
 *
 * <p>Writes {@code csv/ground_truth_attributes.csv}: one row per exported patient with the
 * value of every simulation attribute listed in the configuration key
 * {@code oman.ground_truth.attributes}. These attributes hold the TRUE disease / genotype
 * status produced by the Oman modules (including undiagnosed disease), whereas the standard
 * Synthea CSV tables only contain what was recorded in the health record.</p>
 *
 * <p>Registered through {@code META-INF/services}; enabled when
 * {@code exporter.enable_custom_exporters=true} and {@code oman.ground_truth.enabled=true}.</p>
 */
public class GroundTruthExporter implements PatientExporter, PostCompletionExporter {
  private static final Object LOCK = new Object();
  private static BufferedWriter writer;
  private static List<String> attributes;

  private static boolean enabled() {
    return Config.getAsBoolean("oman.ground_truth.enabled", false);
  }

  private static void open() throws IOException {
    if (writer != null) {
      return;
    }
    attributes = new ArrayList<>();
    for (String a : Config.get("oman.ground_truth.attributes", "").split(",")) {
      if (!a.trim().isEmpty()) {
        attributes.add(a.trim());
      }
    }
    Path dir = Paths.get(Config.get("exporter.baseDirectory", "./output/"), "csv");
    Files.createDirectories(dir);
    writer = Files.newBufferedWriter(dir.resolve("ground_truth_attributes.csv"),
        StandardCharsets.UTF_8);
    StringBuilder header = new StringBuilder("PATIENT");
    for (String a : attributes) {
      header.append(',').append(a.toUpperCase());
    }
    writer.write(header.toString());
    writer.newLine();
  }

  private static String render(Object v) {
    if (v == null) {
      return "";
    }
    if (v instanceof Boolean) {
      return ((Boolean) v) ? "true" : "false";
    }
    if (v instanceof HealthRecord.Entry) {
      return "true";  // a recorded condition / medication object => present
    }
    if (v instanceof Collection || v instanceof Map) {
      return "true";
    }
    String s = v.toString();
    if (s.contains(",") || s.contains("\"")) {
      s = '"' + s.replace("\"", "\"\"") + '"';
    }
    return s;
  }

  @Override
  public void export(Person person, long stopTime, ExporterRuntimeOptions options) {
    if (!enabled()) {
      return;
    }
    StringBuilder row = new StringBuilder();
    synchronized (LOCK) {
      try {
        open();
        row.append(person.attributes.get(Person.ID));
        for (String a : attributes) {
          row.append(',').append(render(person.attributes.get(a)));
        }
        writer.write(row.toString());
        writer.newLine();
      } catch (IOException e) {
        throw new RuntimeException("ground-truth export failed", e);
      }
    }
  }

  @Override
  public void export(Generator generator, ExporterRuntimeOptions options) {
    synchronized (LOCK) {
      if (writer != null) {
        try {
          writer.close();
        } catch (IOException e) {
          throw new RuntimeException(e);
        }
        writer = null;
      }
    }
  }
}
