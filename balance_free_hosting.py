# balance_free_hosting.py
# Makes the dataset fair for small websites on free hosting (vercel.app, github.io ...).
#
# The problem: among https home pages we had only 54 safe links on free hosting, but 291
# phishing links. So the models learned "free hosting = phishing" and flagged most portfolios.
#
# The fix: we put in 600 real portfolio websites (safe) and 600 real phishing links on free hosting.
# We SWAP: each new link takes the place of an old link with the same label and the same group
# (http / https, home page / inner page). So the dataset keeps its size and its balance.
#
# You do NOT need to run this to use the project: data/urls.csv already has the new links.
# Run it one time after build_dataset.py:  python balance_free_hosting.py  (needs the raw/ folder)

import os
import sys
import zlib

import pandas as pd

from features import split_url, website_of
from load_data import DATA_FILE, load_urls, make_features

HOW_MANY = 600


def check_files(paths):
    """Stop with a message if a raw file is missing."""
    for path in paths:
        if not os.path.exists(path):
            print(f"Error: {path} is missing. See data/SOURCE.md for where to download it.")
            sys.exit(1)


def read_lines(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return sorted({line.strip() for line in f if line.strip()})


def make_table(urls, label):
    """A table with the URL, its label, its website and its group."""
    table = pd.DataFrame({"url": urls, "label": label})
    numbers = make_features(table["url"])
    table["website"] = table["url"].map(website_of)
    table["group"] = numbers["has_https"].astype(str) + (numbers["path_depth"] == 0).astype(str)
    table["free_hosting"] = numbers["free_hosting"]
    return table


def swap(data, new):
    """Remove one old link for every new link (same label, same group), then add the new links."""
    for (label, group), links in new.groupby(["label", "group"]):
        old = data[(data["label"] == label) & (data["group"] == group)]
        data = data.drop(old.sample(len(links), random_state=42).index)
    return pd.concat([data, new], ignore_index=True)


def on_phishing_list(table):
    """True for every link whose website is on the Phishing.Database domain list."""
    known_bad = set(read_lines("raw/phishing_domains.txt"))
    host = table["url"].map(lambda u: split_url(u)[1].split(":")[0].removeprefix("www."))
    return host.isin(known_bad)


if __name__ == "__main__":
    check_files(["raw/portfolios.txt", "raw/phishing_links.txt", "raw/phishing_domains.txt"])
    old_data = load_urls()
    data = make_table(old_data["url"], old_data["label"])

    # 1. Safe: real portfolio websites. One link per website, and never a website from a phishing list.
    portfolios = make_table([u for u in read_lines("raw/portfolios.txt") if u.startswith("http")], 0)
    # (add_login_pages.py can take out a few of them again, so we do not ask for all 600)
    if portfolios["url"].isin(data["url"]).sum() > HOW_MANY / 2:
        print("The portfolio links are already in data/urls.csv. Nothing to do.")
        sys.exit()
    portfolios = portfolios[~on_phishing_list(portfolios) & ~portfolios["website"].isin(data["website"])]
    portfolios = portfolios.drop_duplicates("website")
    # Use only one half of the websites here. outside_test.py tests with the other half.
    portfolios = portfolios[portfolios["website"].map(lambda w: zlib.crc32(w.encode()) % 2 == 0)]

    # 2. Phishing: real phishing links on free hosting, at most 2 per website.
    phishing = make_table([u for u in read_lines("raw/phishing_links.txt") if u.startswith("http")], 1)
    phishing = phishing[(phishing["free_hosting"] == 1) & ~phishing["website"].isin(data["website"])]
    phishing = phishing.sample(frac=1, random_state=42)
    phishing = phishing[phishing.groupby("website").cumcount() < 2]

    # 3. Swap them in and save.
    new = pd.concat([portfolios.sample(HOW_MANY, random_state=42), phishing.head(HOW_MANY)], ignore_index=True)
    data = swap(data, new)
    data[["url", "label"]].to_csv(DATA_FILE, index=False)

    print(f"Swapped in {HOW_MANY} portfolio links and {HOW_MANY} phishing links on free hosting")
    print(f"Saved {DATA_FILE}: {len(data)} URLs from {data['website'].nunique()} websites\n")
    print("Links in every group (0 = safe, 1 = phishing):")
    names = {"0False": "http inner page", "0True": "http home page", "1False": "https inner page", "1True": "https home page"}
    print(pd.crosstab(data["group"].map(names), data["label"]))
    print("\nLinks on free hosting:", data[data["free_hosting"] == 1]["label"].value_counts().sort_index().to_dict())
