# explore_data.py
# Look at the dataset BEFORE training: what kind of data it is,
# what it looks like, and if it has quality problems.
# AI syllabus: Unit 5 - Basic Types of Data, Exploring Structure of Data,
#              Data Quality and Remediation, Data Preprocessing.
#
# Run: python explore_data.py   (it also saves reports/data_exploration.json)

import json
import os

from features import FEATURE_NAMES, website_of
from load_data import load_urls, make_features

data = load_urls()
report = {}

# 1. Size and class balance
print(f"Rows: {len(data)}")
counts = data["label"].value_counts().to_dict()
print(f"Safe (0): {counts.get(0, 0)}   Phishing (1): {counts.get(1, 0)}")
report["rows"] = len(data)
report["safe"] = int(counts.get(0, 0))
report["phishing"] = int(counts.get(1, 0))
report["websites"] = int(data["url"].map(website_of).nunique())
print(f"Different websites: {report['websites']}")

# 2. Data quality checks: missing values and duplicate URLs
report["missing_values"] = int(data.isna().sum().sum())
report["duplicate_urls"] = int(data["url"].duplicated().sum())
print(f"Missing values: {report['missing_values']}   Duplicate URLs: {report['duplicate_urls']}")

# 3. Preprocessing: turn each URL into numbers
X = make_features(data["url"])

# 4. Types of data: which features are numbers and which are yes/no
report["data_types"] = {
    name: ("binary (0 or 1)" if set(X[name].unique()) <= {0, 1} else "numeric (count)")
    for name in FEATURE_NAMES
}
report["data_types"]["label"] = "categorical target (0 = safe, 1 = phishing)"
print("\nTypes of data:")
for name, kind in report["data_types"].items():
    print(f"   {name:22} {kind}")

# 5. Structure of data: average of each feature for safe vs phishing URLs
X["label"] = data["label"]
means = X.groupby("label")[FEATURE_NAMES].mean().round(2)
report["feature_means"] = {
    "safe": means.loc[0].to_dict(),
    "phishing": means.loc[1].to_dict(),
}
print("\nAverage value of each feature:")
print(means.rename(index={0: "safe", 1: "phishing"}).T)

# 6. A quality problem we found and fixed (remediation):
#    In the old dataset, most https links with a path were phishing (5,873 of 7,823), so the
#    model called normal LinkedIn and GitHub pages phishing. Now both labels have the same
#    number of URLs in each of these 4 groups, so the group cannot give the answer away.
kind = X["has_https"].map({1: "https", 0: "http"}) + (X["path_depth"] == 0).map({True: " home page", False: " inner page"})
groups = X.groupby([kind, "label"]).size().unstack(fill_value=0)
report["groups"] = {name: {"safe": int(row[0]), "phishing": int(row[1])} for name, row in groups.iterrows()}
print("\nBalance check (safe and phishing should be equal in every group):")
print(groups.rename(columns={0: "safe", 1: "phishing"}))

os.makedirs("reports", exist_ok=True)
with open("reports/data_exploration.json", "w") as f:
    json.dump(report, f, indent=2)
print("\nSaved reports/data_exploration.json")
