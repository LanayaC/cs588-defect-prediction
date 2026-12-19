import pandas as pd
df = pd.read_parquet("parquet/snapshots_commons-math.parquet")
lab = df[df.group_name != "newest"]  # the 3 newest dates are the final test and have no labels
print(f"{len(lab)} rows on {lab.date.nunique()} labelled dates")
print(f"buggy (label): {int(lab.label.sum())}, buggy (label_clean): {int(lab.label_clean.sum())}")
