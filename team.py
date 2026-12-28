# team.py
# The two learned models answer TOGETHER, like two experts who look at different things:
#   Random Forest : looks at 18 numbers (features.py)
#   Text reader   : reads the letters of the link (text_model.py)
# AI syllabus: Unit 5 - Supervised learning, ensemble (many models are better than one).
#
# The final answer is the average of both. There are two exceptions:
#   1. A well-known website or an official bank: we only ask the Random Forest. The text reader cannot
#      know who OWNS a website. It learned that fakes copy names like "sbi", so it also suspects the real SBI.
#   2. A name that copies a brand (paypa1.com, paypla.com): we take the higher chance of the two.
#      In our data almost every link with this clue is phishing, so the worry of one model is enough.
#
# Run: python team.py   (tests the team and saves reports/team.json)

import json

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix

from load_data import load_split, load_urls, make_features
from text_model import TEXT_MODEL_FILE, read_links


def team_answer(forest, text_model, urls):
    """The phishing chance (0 to 1) of every URL: from the forest, the text reader, and the team."""
    features = make_features(urls)
    known = features["well_known"].to_numpy() == 1
    copies = features["brand_lookalike"].to_numpy() == 1
    forest_chance = forest.predict_proba(features)[:, 1]
    text_chance = read_links(text_model, urls)
    team_chance = (forest_chance + text_chance) / 2
    team_chance = np.where(copies, np.maximum(forest_chance, text_chance), team_chance)
    team_chance = np.where(known, forest_chance, team_chance)
    return pd.DataFrame({"forest": forest_chance, "text": text_chance, "team": team_chance})


def score(chances, answers):
    """Accuracy, phishing caught, false alarms and the confusion matrix, using 50% as the limit."""
    matrix = confusion_matrix(answers, chances >= 0.5)
    return {
        "accuracy": float((matrix[0][0] + matrix[1][1]) / matrix.sum()),
        "caught": float(matrix[1][1] / matrix[1].sum()),
        "false_alarms": float(matrix[0][1] / matrix[0].sum()),
        "confusion_matrix": matrix.tolist(),
    }


if __name__ == "__main__":
    _, _, _, y_test, _ = load_split()                       # websites that no model has seen
    test_urls = load_urls()["url"].loc[y_test.index]
    forest = joblib.load("model.pkl")["model"]
    answers = team_answer(forest, joblib.load(TEXT_MODEL_FILE), test_urls)

    results = {name: score(answers[name], y_test) for name in ["forest", "text", "team"]}
    print(f"Tested on {len(test_urls)} links from websites the models never saw\n")
    print("                      accuracy   phishing caught   false alarms")
    for name, title in [("forest", "Random Forest alone"), ("text", "Text reader alone"), ("team", "Both together")]:
        r = results[name]
        print(f"{title:20}  {r['accuracy'] * 100:7.2f}%  {r['caught'] * 100:15.1f}%  {r['false_alarms'] * 100:12.1f}%")

    matrix = results["team"]["confusion_matrix"]
    print("\nConfusion matrix of both together:")
    print("                    predicted safe   predicted phishing")
    print(f"   real safe        {matrix[0][0]:>14}   {matrix[0][1]:>18}")
    print(f"   real phishing    {matrix[1][0]:>14}   {matrix[1][1]:>18}")

    with open("reports/team.json", "w") as f:
        json.dump({**results, "test_size": len(test_urls)}, f, indent=2)
    print("\nSaved reports/team.json")
