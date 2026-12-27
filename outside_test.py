# outside_test.py
# The hardest test: real links from websites that are NOT in data/urls.csv.
# A model can do well on its own dataset and still fail in real life, so we check it here.
#
#   Phishing: OpenPhish community feed (its rules do not let us copy the links into this
#             repo, so we only save the result)
#   Safe:     links from the "free-programming-books" list on GitHub
#   Safe:     portfolio websites (one half trains the model, the other half is tested here)
#   Safe:     real login and account pages, from two public lists (Apple and JustDeleteMe)
#   Everyday: well-known links that a visitor of the app would probably try
#
# Run: python outside_test.py   (needs the raw files, see data/SOURCE.md;
#                                the result is already saved in reports/outside_test.json)

import json
import os
import sys
import zlib

import joblib
import pandas as pd

from features import website_of
from load_data import load_urls, make_features
from team import team_answer
from text_model import TEXT_MODEL_FILE

EVERYDAY_LINKS = [
    "https://www.linkedin.com/feed/",
    "https://www.linkedin.com/company/google/",
    "https://github.com/scikit-learn/scikit-learn",
    "https://www.kaggle.com/datasets",
    "https://www.youtube.com/results?search_query=python",
    "https://www.flipkart.com/mobiles",
    "https://www.netflix.com/browse",
    "https://mail.google.com/mail/u/0/",
    "https://drive.google.com/drive/my-drive",
    "https://chatgpt.com/",
    "https://www.geeksforgeeks.org/machine-learning/",
    "https://www.w3schools.com/python/default.asp",
    "https://www.amazon.in/",
    "https://www.gtu.ac.in/",
    "https://www.hackerrank.com/dashboard",
    "https://leetcode.com/problems/two-sum/",
    "https://www.cricbuzz.com/cricket-match/live-scores",
    "https://www.onlinesbi.sbi/",
    "https://www.coursera.org/learn/machine-learning",
    "https://streamlit.io/gallery",
]


def read_unseen(path, seen_websites):
    """Read links, keep at most 3 per website, and skip every website from our dataset.
    We looked at one half of the phishing, book and account links while improving the model. The final
    score uses only the OTHER half (crc32 cuts the websites into halves). For portfolios, the
    first half is used for training. More about this in data/SOURCE.md."""
    with open(path, encoding="utf-8", errors="replace") as f:
        links = pd.Series([line.strip() for line in f if line.startswith("http")])
    websites = links.map(website_of)
    other_half = websites.map(lambda w: zlib.crc32(w.encode()) % 2 == 1)
    keep = ~websites.isin(seen_websites) & other_half
    links, websites = links[keep], websites[keep]
    links = links[websites.groupby(websites).cumcount() < 3]
    return links.sample(min(5000, len(links)), random_state=42)


if __name__ == "__main__":
    for path in ["raw/test_openphish.txt", "raw/test_book_links.txt", "raw/portfolios.txt",
                 "raw/test_account_pages.txt"]:
        if not os.path.exists(path):
            print(f"Error: {path} is missing. See data/SOURCE.md for where to download it.")
            sys.exit(1)

    forest, text_model = joblib.load("model.pkl")["model"], joblib.load(TEXT_MODEL_FILE)

    def phishing_chance(links):
        return team_answer(forest, text_model, links)["team"].to_numpy()

    seen = set(load_urls()["url"].map(website_of))
    phishing = read_unseen("raw/test_openphish.txt", seen)
    books = read_unseen("raw/test_book_links.txt", seen)
    portfolios = read_unseen("raw/portfolios.txt", seen)
    vercel = portfolios[portfolios.map(website_of).str.endswith(".vercel.app")]
    # Account pages: well-known websites and other websites, one score for each.
    # No link of these lists is in our data, but some famous websites are (like google.com).
    # That is fine here: the forest sees only numbers, never the name of the website.
    famous = read_unseen("raw/test_account_pages.txt", set())
    famous = famous[make_features(famous)["well_known"].to_numpy() == 1]
    others = read_unseen("raw/test_account_pages.txt", seen)
    others = others[make_features(others)["well_known"].to_numpy() == 0]
    caught = float((phishing_chance(phishing) >= 0.5).mean())
    false_alarms = float((phishing_chance(books) >= 0.5).mean())
    portfolio_alarms = float((phishing_chance(portfolios) >= 0.5).mean())
    vercel_alarms = float((phishing_chance(vercel) >= 0.5).mean())
    famous_alarms = float((phishing_chance(famous) >= 0.5).mean())
    other_alarms = float((phishing_chance(others) >= 0.5).mean())
    print(f"OpenPhish:  {caught * 100:.1f}% of {len(phishing)} new phishing links caught")
    print(f"Book links: {false_alarms * 100:.1f}% of {len(books)} safe links wrongly called phishing")
    print(f"Portfolios: {portfolio_alarms * 100:.1f}% of {len(portfolios)} safe websites wrongly called phishing"
          f" (on vercel.app: {vercel_alarms * 100:.1f}% of {len(vercel)})")
    print(f"Account pages of well-known websites: {famous_alarms * 100:.1f}% of {len(famous)} wrongly called phishing")
    print(f"Account pages of other websites:      {other_alarms * 100:.1f}% of {len(others)} wrongly called phishing")

    print("\nEveryday links (phishing chance):")
    chances = phishing_chance(EVERYDAY_LINKS)
    for link, chance in zip(EVERYDAY_LINKS, chances):
        print(f"   {'WRONG' if chance >= 0.5 else 'ok':5} {chance * 100:5.1f}%  {link}")
    correct = int((chances < 0.5).sum())
    print(f"{correct} of {len(EVERYDAY_LINKS)} everyday links are correct")

    with open("reports/outside_test.json", "w") as f:
        json.dump({"openphish_links": len(phishing), "openphish_caught": caught,
                   "book_links": len(books), "book_false_alarms": false_alarms,
                   "portfolio_links": len(portfolios), "portfolio_false_alarms": portfolio_alarms,
                   "famous_account_links": len(famous), "famous_account_false_alarms": famous_alarms,
                   "other_account_links": len(others), "other_account_false_alarms": other_alarms,
                   "everyday_links": len(EVERYDAY_LINKS), "everyday_correct": correct}, f, indent=2)
    print("Saved reports/outside_test.json")
