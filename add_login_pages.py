# add_login_pages.py
# Puts real login and account pages of smaller websites into the dataset.
#
# The problem: almost all links with words like "login" or "account" in our data were phishing.
# So the models learned "login page of an unknown website = phishing" and flagged 58% of the real ones.
#
# The fix: we put in 300 real login and account pages (safe). We SWAP, like in balance_free_hosting.py:
# each new link takes the place of an old safe link of the same group. So the size and the balance stay.
#
# You do NOT need to run this to use the project: data/urls.csv already has the new links.
# Run it one time after balance_free_hosting.py:  python add_login_pages.py  (needs the raw/ folder)

import sys
import zlib

from balance_free_hosting import check_files, make_table, on_phishing_list, read_lines, swap
from features import is_well_known, split_url
from load_data import DATA_FILE, load_urls

HOW_MANY = 300

check_files(["raw/account_pages.txt", "raw/phishing_domains.txt"])
old_data = load_urls()
data = make_table(old_data["url"], old_data["label"])
pages = make_table([u for u in read_lines("raw/account_pages.txt") if u.startswith("http")], 0)
if pages["url"].isin(data["url"]).sum() > HOW_MANY / 2:
    print("The login pages are already in data/urls.csv. Nothing to do.")
    sys.exit()

# Only smaller websites. (On well-known websites login words are not counted, see features.py.)
famous = pages["url"].map(lambda u: is_well_known(split_url(u)[1]))
pages = pages[~famous & ~on_phishing_list(pages) & ~pages["website"].isin(data["website"])]
# Use only one half of the websites here. outside_test.py tests with the other half.
pages = pages[pages["website"].map(lambda w: zlib.crc32(w.encode()) % 2 == 0)]
pages = pages[pages.groupby("website").cumcount() < 3]

data = swap(data, pages.sample(HOW_MANY, random_state=42))
data[["url", "label"]].to_csv(DATA_FILE, index=False)
print(f"Swapped in {HOW_MANY} login and account pages of smaller websites")
print(f"Saved {DATA_FILE}: {len(data)} URLs from {data['website'].nunique()} websites")
print("Safe / phishing:", data["label"].value_counts().sort_index().tolist())
