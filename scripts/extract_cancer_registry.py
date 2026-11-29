"""Extract site x age x sex incident-case counts from the Oman National Cancer
Registry annual reports (Tables 14 & 15, 'Frequency of Incident Cases among
Omani Males/Females').  Input: pdftotext -layout output.  Output: long CSV.

Usage: python scripts/extract_cancer_registry.py <report.txt> <year> <out.csv>
"""
import csv
import re
import sys

AGE_COLS = ["0-4", "5-9", "10-14", "15-19", "20-24", "25-29", "30-34", "35-39",
            "40-44", "45-49", "50-54", "55-59", "60-64", "65-69", "70-74", "75+"]
NUM = r"-?\d+(?:\.\d+)?"


def parse_table(lines):
    rows, pending = {}, None
    for raw in lines:
        line = raw.rstrip()
        if not line.strip():
            continue
        m = re.match(r"^\s*([A-Za-z][A-Za-z ,\-'&]+?)\s{2,}(.*)$", line)
        nums_only = re.fullmatch(rf"\s*((?:{NUM}\s+)+)(?:\S+)?\s*", line)
        if m:
            name, rest = m.group(1).strip(), m.group(2)
            nums = re.findall(NUM, rest)
            if len(nums) >= 19:
                rows[name] = [float(x) for x in nums[:19]]
                pending = None
            else:
                pending = name  # numbers on the next line (PDF line-wrap)
        elif pending and nums_only:
            nums = re.findall(NUM, line)
            if len(nums) >= 19:
                rows[pending] = [float(x) for x in nums[:19]]
            pending = None
    return rows


def main(path, year, out):
    text = open(path, encoding="utf-8").read().splitlines()
    starts = [i for i, l in enumerate(text) if re.search(r"Table 1[45]: Frequency of Incident Cases", l)]
    result = []
    for idx, sex in zip(starts, ["M", "F"]):
        end = next(i for i in range(idx + 1, len(text)) if "All sites but C44" in text[i])
        table = parse_table(text[idx + 1:end + 1])
        for site, vals in table.items():
            total, unk = vals[0], vals[1]
            for age, n in zip(AGE_COLS, vals[2:18]):
                result.append((year, sex, site, age, int(n)))
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["year", "sex", "site", "age_group", "cases"])
        w.writerows(result)
    print(f"{len(result)} rows -> {out}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
