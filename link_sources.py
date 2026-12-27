# link_sources.py
# Finds out from which public list each link in data/urls.csv came, and saves it in
# data/link_sources.csv (same order as urls.csv). The "Code" page of the website shows it.
# If even one link is in none of the lists, this script stops with an error.
#
# You do NOT need to run this: data/link_sources.csv is already saved.
#
# Run: python link_sources.py   (needs the raw files in the raw/ folder, see data/SOURCE.md)

import glob
import re
import zipfile

import pandas as pd

from balance_free_hosting import check_files, read_lines
from load_data import load_urls

SOURCES_FILE = "data/link_sources.csv"


def gdelt_links():
    """All links in the GDELT files: the news pages, and the links written inside them."""
    links = set()
    for file_name in glob.glob("raw/gdelt/*.zip"):
        with zipfile.ZipFile(file_name) as z:
            text = z.read(z.namelist()[0]).decode("utf-8", "replace")
        for row in text.splitlines():
            columns = row.split("\t")
            if len(columns) >= 27:
                links.add(columns[4].strip())
                for page_links in re.findall(r"<PAGE_LINKS>(.*?)</PAGE_LINKS>", columns[-1]):
                    links.update(link.strip().replace("&amp;", "&") for link in page_links.split(";"))
    return links


if __name__ == "__main__":
    check_files(["raw/old_urls.csv", "raw/curated_links.txt", "raw/portfolios.txt", "raw/account_pages.txt",
                 "raw/phishing_links.txt", "raw/gdelt"])
    old = pd.read_csv("raw/old_urls.csv")
    # (label, name of the list, all links in that list)
    lists = [
        (0, "GDELT news index", gdelt_links()),
        (0, "Hand-picked GitHub lists", read_lines("raw/curated_links.txt")),
        (0, "ISCX-URL2016", old["url"][old["label"] == 0]),
        (0, "Developer portfolios", read_lines("raw/portfolios.txt")),
        (0, "Login and account pages", read_lines("raw/account_pages.txt")),
        (1, "Phishing.Database", read_lines("raw/phishing_links.txt")),
        (1, "PhishTank", old["url"][old["label"] == 1]),
    ]

    data = load_urls()
    data["source"] = ""
    for label, name, links in lists:
        # A few links are in two lists. We write down the first one.
        found = (data["label"] == label) & (data["source"] == "") & data["url"].isin(set(links))
        data.loc[found, "source"] = name

    print(data.groupby(["label", "source"]).size().to_string())
    assert (data["source"] != "").all(), "some links are in none of the lists"
    data[["source"]].to_csv(SOURCES_FILE, index=False)
    print(f"\nAll {len(data)} links found in a public list. Saved {SOURCES_FILE}")
