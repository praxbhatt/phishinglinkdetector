# lookalike_test.py
# Can the detector catch names that LOOK like a famous brand? (typosquatting and homographs)
#   typosquatting : a small typing mistake, like paypla.com
#   homograph     : a letter of another alphabet that looks the same, like a Cyrillic "a" in paypal.com
#
# IMPORTANT: the fake names here are made by this file, only for this test. They are never saved
# and never used for training. The dataset has real links only.
#
# We test the bare home page (https://name.com/). With /login at the end almost every unknown website
# is flagged, also the real ones, so that would not show if the detector understands the NAME.
#
# Be careful with the result: features.py was improved for exactly these tricks, so a high score is expected.
# That is why we also test famous names that are NOT in our brand list (OTHER_BRANDS). This test showed 0% for
# their homographs, so we added one general rule (mixes_alphabets). Their typing mistakes are still not caught.
#
# Run: python lookalike_test.py   (saves reports/lookalike_test.json)

import json
import random

import joblib

from features import BRANDS, TOP_SITES, is_well_known, split_url, website_of
from load_data import load_split, load_urls
from team import team_answer
from text_model import TEXT_MODEL_FILE

MOST_PER_TRICK = 300
KEYBOARD = ["qwertyuiop", "asdfghjkl", "zxcvbnm"]
DIGITS = {"o": "0", "l": "1", "e": "3", "a": "4", "s": "5"}
# Cyrillic letters that look like a, e, o, p, c, x, y, i, s
CYRILLIC = dict(zip("aeopcxyis", "\u0430\u0435\u043e\u0440\u0441\u0445\u0443\u0456\u0455"))

# Famous names that features.py does not know.
OTHER_BRANDS = {"airtel", "swiggy", "zomato", "myntra", "reddit", "pinterest", "shopify", "canva", "twitch", "nvidia",
                "oracle", "snapchat", "expedia", "marriott", "starbucks", "wordpress", "salesforce", "slack", "trello",
                "udemy", "coursera", "quora", "tumblr", "vimeo", "adidas", "target", "bestbuy", "costco"}

TYPING_MISTAKES = ["One letter missing (paypl)", "One letter twice (payppal)", "Two letters swapped (paypla)",
                   "Wrong key next to it (paypak)"]


def change_one(brand, table):
    """Change one letter of the brand, in every possible place. table: letter -> its replacements"""
    return {brand[:i] + new + brand[i + 1:] for i, letter in enumerate(brand) for new in table.get(letter, "")}


def fake_names(brand):
    """All fake names of one brand, sorted by trick."""
    places = range(len(brand))
    neighbours = {key: row[max(i - 1, 0):i] + row[i + 1:i + 2] for row in KEYBOARD for i, key in enumerate(row)}
    return {
        "Brand + word (paypal-login)": {brand + "-login", brand + "-secure", "secure-" + brand, brand + "-support"},
        "Digit for a letter (paypa1)": change_one(brand, DIGITS),
        "One letter missing (paypl)": {brand[:i] + brand[i + 1:] for i in places if i > 0},
        "One letter twice (payppal)": {brand[:i] + brand[i] + brand[i:] for i in places},
        "Two letters swapped (paypla)": {brand[:i] + brand[i + 1] + brand[i] + brand[i + 2:] for i in places[:-1]},
        "Wrong key next to it (paypak)": change_one(brand, neighbours),
        "rn for m, vv for w, cl for d (rnicrosoft)": {brand.replace(one, two, 1) for one, two in
                                                      [("m", "rn"), ("w", "vv"), ("d", "cl")]},
        "One Cyrillic letter (homograph)": change_one(brand, CYRILLIC),
    }


def make_fakes(brands):
    """trick -> list of fake names. Leaves out real popular websites and every website in our data."""
    real = TOP_SITES | set(load_urls()["url"].map(website_of))
    tricks = {}
    for brand in sorted(b for b in brands if len(b) >= 5):
        for trick, names in fake_names(brand).items():
            good = [f"{n}.com" for n in names if n not in brands and f"{n}.com" not in real]
            tricks.setdefault(trick, set()).update(good)
    picker = random.Random(42)
    return {trick: picker.sample(sorted(names), min(MOST_PER_TRICK, len(names))) for trick, names in tricks.items()}


def flagged(forest, text_model, names):
    """How many of these home pages are called phishing (0 to 1)."""
    return float((team_answer(forest, text_model, [f"https://{n}/" for n in names])["team"] >= 0.5).mean())


if __name__ == "__main__":
    forest, text_model = joblib.load("model.pkl")["model"], joblib.load(TEXT_MODEL_FILE)

    print("Made-up fake names of famous brands, how many were caught (home page only):")
    results = []
    others = make_fakes(OTHER_BRANDS)
    print(f"   {'':43} brands we know   brands we do not know")
    for trick, names in make_fakes(BRANDS).items():
        caught, other_caught = flagged(forest, text_model, names), flagged(forest, text_model, others[trick])
        results.append({"trick": trick, "names": len(names), "caught": caught,
                        "other_names": len(others[trick]), "other_caught": other_caught})
        print(f"   {trick:43} {caught * 100:5.1f}% of {len(names)}     {other_caught * 100:5.1f}% of {len(others[trick])}")

    typos = [row for row in results if row["trick"] in TYPING_MISTAKES]
    other_typos = sum(row["other_caught"] * row["other_names"] for row in typos) / sum(row["other_names"] for row in typos)
    print(f"\nTyping mistakes of brands we do not know: only {other_typos * 100:.1f}% caught (the weak point)")

    # The other side: real, safe websites of the test part must not be flagged more often.
    _, _, _, y_test, _ = load_split()
    safe_links = load_urls()["url"].loc[y_test.index[y_test == 0]]
    safe_names = sorted({name for name in safe_links.map(lambda u: split_url(u)[1]) if not is_well_known(name)})
    false_alarms = flagged(forest, text_model, safe_names)
    print(f"Real safe websites (not famous) wrongly flagged: {false_alarms * 100:.1f}% of {len(safe_names)}")

    with open("reports/lookalike_test.json", "w", encoding="utf-8") as f:
        json.dump({"tricks": results, "other_typos_caught": other_typos, "safe_names": len(safe_names), "false_alarms": false_alarms}, f, indent=2)
    print("Saved reports/lookalike_test.json")
