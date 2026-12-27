# train.py
# This file trains the Phishing Link Detector.
# Steps: read the data -> make features -> split 80/20 by website -> train -> test -> save.

import json
import os

import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix

from features import FEATURE_NAMES
from load_data import CLASS_WEIGHT, load_split

MODEL_FILE = "model.pkl"

# 1-3. Read the data, make the features, split 80/20 by website (see load_data.py).
X_train, X_test, y_train, y_test, _ = load_split()
total = len(X_train) + len(X_test)
print(f"Loaded {total} URLs, {len(FEATURE_NAMES)} features each")
print(f"Training on {len(X_train)} URLs, testing on {len(X_test)} URLs from websites the model never saw")

# 4. Train a Random Forest (many decision trees that vote together).
#    If tune_model.py has run, use the best settings its hill climbing search found.
trees, depth = 100, None
if os.path.exists("reports/tuning.json"):
    with open("reports/tuning.json") as f:
        best = json.load(f)["best"]
    trees, depth = best["trees"], best["depth"]
    print(f"Using settings from hill climbing: {trees} trees, max depth {depth}")
#    min_samples_leaf=3: every answer needs at least 3 examples, so one odd URL cannot make a rule.
model = RandomForestClassifier(n_estimators=trees, max_depth=depth, min_samples_leaf=3, class_weight=CLASS_WEIGHT,
                               random_state=42, n_jobs=-1)
model.fit(X_train, y_train)

model.n_jobs = 1    # one URL at a time is faster without extra workers

# 5. Test the model on websites it has never seen.
predictions = model.predict(X_test)
accuracy = accuracy_score(y_test, predictions)
print(f"\nAccuracy: {accuracy * 100:.2f}%")

# Confusion matrix: rows = real answer, columns = model's answer.
matrix = confusion_matrix(y_test, predictions)
print("\nConfusion matrix:")
print("                    predicted safe   predicted phishing")
print(f"   real safe        {matrix[0][0]:>14}   {matrix[0][1]:>18}")
print(f"   real phishing    {matrix[1][0]:>14}   {matrix[1][1]:>18}")

# Two more honest numbers. Accuracy alone can hide a problem.
caught = matrix[1][1] / matrix[1].sum()
false_alarms = matrix[0][1] / matrix[0].sum()
print(f"\nPhishing links caught:   {caught * 100:.1f}%")
print(f"Safe links called phishing (false alarms): {false_alarms * 100:.1f}%")

# Which features did the model use the most?
print("\nFeature importance (higher = used more):")
for name, score in sorted(zip(FEATURE_NAMES, model.feature_importances_), key=lambda p: -p[1]):
    print(f"   {name:22} {score:.3f}")

# 6. Save the trained model so app.py can use it.
#    We also save the test results, so the app can show a "model report".
saved = {
    "model": model,
    "accuracy": accuracy,
    "caught": caught,
    "false_alarms": false_alarms,
    "confusion_matrix": matrix.tolist(),
    "feature_importance": dict(zip(FEATURE_NAMES, model.feature_importances_.tolist())),
    "train_size": len(X_train),
    "test_size": len(X_test),
    "total_urls": total,
    "trees": trees,
    "max_depth": depth,
}
joblib.dump(saved, MODEL_FILE, compress=3)
print(f"\nModel saved to {MODEL_FILE}")
