# build_dataset.py
# Builds data/urls.csv and data/top_sites.txt from the raw public lists (see data/SOURCE.md for the links).
# You do NOT need to run this to use the project: data/urls.csv is already saved.
# No URL is made up here. We only read real lists, clean them and pick from them.
#
# Why we do this carefully: each public list has its own habits. For example one
# phishing list stores most links as http, and news links are almost all https.
# If we just joined them, the model would learn "https = safe", which is false.
#
# Run: python build_dataset.py   (needs the raw files in the raw/ folder)
# Then: python balance_free_hosting.py
# Then: python add_login_pages.py

import glob
import os
import re
import sys
import zipfile

import pandas as pd

from features import (FEATURE_NAMES, FREE_HOSTING, IP_PATTERN, TOP_SITES,
                      extract_features, split_url, website_of)

MAX_PER_WEBSITE = 10     # so one big website cannot fill the whole dataset
MAX_PER_GROUP = 12000    # biggest number of URLs we take from one group and label
# How the safe URLs are mixed. News links look like /a-very-long-headline-with-hyphens and
# most of the web does not, so we do not let news websites fill the safe class.
SAFE_MIX = {"small site": 0.35, "other": 0.45, "news": 0.20}
NUMBER_OF_TOP_SITES = 30000
MAX_LENGTH = 500         # skip a few extremely long links

# Short links hide the real website, so nobody can judge them from the text.
SHORTENERS = {"t.co", "bit.ly", "goo.gl", "tinyurl.com", "ow.ly", "is.gd", "buff.ly", "dlvr.it",
              "trib.al", "ift.tt", "fb.me", "lnkd.in", "cutt.ly", "rb.gy", "shorturl.at", "s.id", "wp.me"}

NEEDED = ["raw/old_urls.csv", "raw/phishing_links.txt", "raw/phishing_domains.txt",
          "raw/umbrella_top_1m.zip", "raw/curated_links.txt", "raw/gdelt"]
for path in NEEDED:
    if not os.path.exists(path):
        print(f"Error: {path} is missing. See data/SOURCE.md for where to download it.")
        sys.exit(1)


def read_lines(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return [line.strip() for line in f if line.strip()]


def read_top_sites():
    """The 30,000 most visited websites. The raw list has names like 'api.shop.com',
    so we cut each one down to its website ('shop.com') and keep the first 30,000."""
    names = pd.read_csv("raw/umbrella_top_1m.zip", header=None, names=["rank", "host"])["host"].astype(str)
    websites = names.map(website_of).drop_duplicates()
    ending = websites.str.partition(".")[2]
    is_name = websites.str.contains(".", regex=False)
    is_free = websites.isin(FREE_HOSTING) | ending.isin(FREE_HOSTING)
    return websites[is_name & ~is_free].head(NUMBER_OF_TOP_SITES).tolist()


def read_gdelt():
    """GDELT files list news pages, and the links written inside those news pages.
    The links are very useful: they go to all kinds of normal websites."""
    urls, news_websites = set(), set()
    for file_name in sorted(glob.glob("raw/gdelt/*.zip")):
        with zipfile.ZipFile(file_name) as z:
            text = z.read(z.namelist()[0]).decode("utf-8", "replace")
        for row in text.splitlines():
            columns = row.split("\t")
            if len(columns) < 27:
                continue
            urls.add(columns[4].strip())                                 # the news page itself
            news_websites.add(website_of(columns[4]))
            for links in re.findall(r"<PAGE_LINKS>(.*?)</PAGE_LINKS>", columns[-1]):
                urls.update(link.strip().replace("&amp;", "&") for link in links.split(";"))
    return sorted(urls), news_websites


# 0. Save the list of well-known websites. features.py uses it for the "well_known" clue.
top_sites = read_top_sites()
with open("data/top_sites.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(top_sites) + "\n")
TOP_SITES.clear()
TOP_SITES.update(top_sites)              # use the new list right now, in this run too
print(f"Saved data/top_sites.txt: {len(top_sites)} websites")

# 1. Read all lists and give every URL its label (0 = safe, 1 = phishing).
old = pd.read_csv("raw/old_urls.csv")
# The first version had 5,000 home pages of top websites. They come from the same list as
# the "well_known" clue, so keeping them would be cheating: the clue would know the answer.
is_top_home = (old["label"] == 0) & old["url"].str.match(r"https://[^/]+$")
old = old[~is_top_home]
links, news_websites = read_gdelt()
new_safe = pd.DataFrame({"url": links, "label": 0})
# Links that people picked by hand for public lists: many small, personal and school websites.
curated = pd.DataFrame({"url": read_lines("raw/curated_links.txt"), "label": 0})
new_phishing = pd.DataFrame({"url": read_lines("raw/phishing_links.txt"), "label": 1})
data = pd.concat([curated, old, new_safe, new_phishing], ignore_index=True)
print(f"Read {len(data)} URLs")

# 2. Clean.
data = data[data["url"].str.match(r"https?://[^/?#]+\.[^/?#]+", case=False) & (data["url"].str.len() <= MAX_LENGTH)]
data = data[~data["url"].str.contains("[\\s\ufffd]")]                   # broken links
data = data.drop_duplicates(["url", "label"])
data = data.drop_duplicates("url", keep=False)                           # the same URL with two labels is useless
data["website"] = data["url"].map(website_of)
data = data[~data["website"].isin(SHORTENERS)]

# A "safe" link must not be on a known phishing website.
known_bad = set(read_lines("raw/phishing_domains.txt"))
host = data["url"].map(lambda u: split_url(u)[1].split(":")[0])
bad = host.isin(known_bad) | host.str.removeprefix("www.").isin(known_bad)
is_ip = data["website"].str.match(IP_PATTERN)
data = data[(data["label"] == 1) | ~(bad | is_ip)]
print(f"After cleaning: {len(data)}")

# 3. Take at most 10 URLs from each website (random_state = same choice every time).
data = data.sample(frac=1, random_state=42)
data = data[data.groupby(["label", "website"]).cumcount() < MAX_PER_WEBSITE]
print(f"After the limit per website: {len(data)}")

# 4. Balance. We make 4 groups: https or http, home page or inner page.
#    From each group we take the SAME number of safe and phishing URLs, so
#    "https" alone or "has a long path" alone cannot give the answer away.
features = pd.DataFrame([extract_features(u) for u in data["url"]], columns=FEATURE_NAMES, index=data.index)
data["group"] = (features["has_https"].map({1: "https", 0: "http"}) + " "
                 + (features["path_depth"] == 0).map({True: "home page", False: "inner page"}))
print("\nAvailable:\n", pd.crosstab(data["group"], data["label"]))
data["kind"] = "other"
data.loc[data["website"].isin(news_websites), "kind"] = "news"
is_curated = data["website"].isin(set(curated["url"].map(website_of)))
data.loc[is_curated & (features["well_known"] == 0), "kind"] = "small site"
parts = []
for _, group in data.groupby("group"):
    safe, phishing = group[group["label"] == 0], group[group["label"] == 1]
    size = min(len(safe), len(phishing), MAX_PER_GROUP)
    picked = pd.concat([safe[safe["kind"] == kind].head(int(size * share)) for kind, share in SAFE_MIX.items()])
    rest = safe.drop(picked.index).head(size - len(picked))      # fill up if one kind had too few
    parts += [picked, rest, phishing.head(size)]
data = pd.concat(parts).sample(frac=1, random_state=42)
print("\nChosen:\n", pd.crosstab(data["group"], data["label"]))
print("\nKinds of safe URLs:\n", data[data["label"] == 0]["kind"].value_counts())

data[["url", "label"]].to_csv("data/urls.csv", index=False)
print(f"\nSaved data/urls.csv: {len(data)} URLs from {data['website'].nunique()} websites")
