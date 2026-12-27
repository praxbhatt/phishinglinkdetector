# test_links.py
# A small exam for the AI, used on the Home page ("Does it really work?").
#
# It has 200 phishing links and 200 safe links. All of them are real, and all come from the
# TEST part of our data: websites that the models never saw while they learned.
# We know the right answer of each link, so everybody can check if the AI is right.
#
# The links are picked by chance. We do NOT look at the AI's answer when we pick them,
# so the hard links, which the AI gets wrong, are in the exam too. (Our first exam had only 50
# of each. By luck it had no phishing link that the AI misses, which looked too good.)
#
# Run: python test_links.py   (saves data/test_links.csv)

import joblib
import pandas as pd

from features import website_of
from load_data import load_split, load_urls
from team import team_answer
from text_model import TEXT_MODEL_FILE

TEST_LINKS_FILE = "data/test_links.csv"
LINKS_PER_LABEL = 200
LONGEST = 60                                # longer links do not fit on a phone screen


def pick_links():
    """200 safe and 200 phishing links from the test part, one link per website."""
    _, _, _, y_test, _ = load_split()
    links = load_urls().loc[y_test.index]
    # The Home page is public, so we leave out links that can name a person: an email address inside
    # the link, or a github.io page (a student's "Netflix clone" can be on a phishing list by mistake).
    private = links["url"].str.contains(r"@|%40|mail=|user=|\.github\.io", case=False)
    links = links[(links["url"].str.len() <= LONGEST) & ~private]
    links = links[~links["url"].map(website_of).duplicated()]
    return links.groupby("label").sample(LINKS_PER_LABEL, random_state=42)


def load_test_links():
    return pd.read_csv(TEST_LINKS_FILE)


def exam(forest, text_model, links):
    """Ask the AI about each link, and compare its answer with the right answer."""
    chance = team_answer(forest, text_model, links["url"])["team"].to_numpy()
    result = links.copy()
    result["chance"] = chance                                       # how sure it is that this is phishing
    result["correct"] = (chance >= 0.5) == (links["label"] == 1)
    return result


def hide_link(url):
    """http -> hxxp. Security people write bad links like this, so nobody opens one by mistake."""
    return url.replace("http", "hxxp", 1)


if __name__ == "__main__":
    links = pick_links()
    links.to_csv(TEST_LINKS_FILE, index=False)
    result = exam(joblib.load("model.pkl")["model"], joblib.load(TEXT_MODEL_FILE), links)
    for label, name in [(1, "phishing"), (0, "safe")]:
        part = result[result["label"] == label]
        print(f"\n{name} links: {part['correct'].sum()} of {len(part)} correct. Wrong answers:")
        for link, chance in zip(part["url"][~part["correct"]], part["chance"][~part["correct"]]):
            print(f"   {hide_link(link):62} phishing chance {chance * 100:.1f}%")
    print(f"\nSaved {len(links)} links in {TEST_LINKS_FILE}")
