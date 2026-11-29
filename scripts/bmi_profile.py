"""Print simulated adult BMI distribution by age band and sex (diagnostic)."""
import sys
import pandas as pd
sys.path.insert(0, ".")
from omansynth.analysis.prevalence import Cohort
c = Cohort(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "20251231")
d = c.patients.join(c.bmi.rename("BMI")).dropna(subset=["BMI"])
d["band"] = pd.cut(d["AGE"], [0, 11, 17, 29, 44, 59, 200])
g = d.groupby(["band", "GENDER"], observed=True)["BMI"]
out = g.describe()[["count", "mean", "std", "25%", "50%", "75%"]]
out["obese%"] = g.apply(lambda s: (s >= 30).mean() * 100)
out["ow%"] = g.apply(lambda s: (s >= 25).mean() * 100)
print(out.round(1).to_string())
