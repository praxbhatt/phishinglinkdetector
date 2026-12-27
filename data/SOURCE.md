# Where the data comes from

`urls.csv` has 31,206 real URLs from 20,234 websites (columns `url`, `label`).
Half are safe (0), half are phishing (1). No URL in it was made up.
`build_dataset.py` builds it from the public lists below.

| label | original source | licence / note |
|-------|-----------------|----------------|
| 0 safe | GDELT news index, 77 files from January 2025 to December 2026: news pages, and the links written inside them (most of the safe URLs) | open data, https://www.gdeltproject.org |
| 0 safe | Links picked by hand for public lists: `public-apis/public-apis`, `awesomedata/awesome-public-datasets`, `outcoldman/hackernews-personal-blogs`, `jnv/lists` (many small websites) | MIT, CC0 |
| 0 safe | ISCX-URL2016 benign list, University of New Brunswick: https://www.unb.ca/cic/datasets/url-2016.html | from the first version |
| 1 phishing | Phishing.Database, active links, copied 27 December 2026: https://github.com/Phishing-Database/Phishing.Database | MIT |
| 1 phishing | PhishTank verified phishing URLs (May 2020): https://www.phishtank.com | from the first version |

`top_sites.txt` has the 30,000 most visited websites, from the Cisco Umbrella Top 1 Million list
(https://s3-us-west-1.amazonaws.com/umbrella-static/index.html). It is used for the `well_known` clue, not as training URLs.

## Official bank endings

Two website endings can only be used by real banks. `features.py` knows them (`OFFICIAL_ENDINGS`).
They are facts we looked up, not something the model learned: no link in `urls.csv` uses them.

| ending | who can use it | source |
|--------|----------------|--------|
| `.bank.in` | only banks. The Reserve Bank of India told all banks in India to move to it by 31 October 2025 | RBI circular, 22 April 2025: https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12837 |
| `.sbi` | only State Bank of India, which owns the ending | IANA: https://www.iana.org/domains/root/db/sbi.html |

## What was wrong with the first dataset

The first model scored 96.11%, but it called normal LinkedIn, GitHub and YouTube links phishing:

- Of the https links with a path, 5,873 of 7,823 were phishing, so it learned "https + long link = phishing".
- Train and test links came from the same websites, so the test did not show the problem.

## How the dataset is built now

1. Read all lists. Remove broken URLs, duplicates and link shorteners (bit.ly and similar hide the real website).
2. Remove a "safe" URL if its website is on the Phishing.Database domain list, or if it is a raw IP address.
3. Remove the 5,000 top-site home pages of the first version. They come from the same list as the `well_known`
   clue, so the clue would know the answer.
4. Keep at most 10 URLs per website and label.
5. Make 4 groups (http / https, home page / inner page) and take the **same number** of safe and phishing URLs
   from each. This matters because the lists have habits: Phishing.Database stores most links as http,
   news links are almost all https. Without balancing, the model would learn "https = safe".
6. Mix the safe URLs (small sites, other sites, news), because news links with long headlines are not like the rest of the web.

## Build it again

`urls.csv` is already saved, so you do not need this. To rebuild, put these files in a folder called `raw/`:

| file | what it is |
|------|------------|
| `old_urls.csv` | first version: `git show fd053d9:data/urls.csv > raw/old_urls.csv` |
| `gdelt/*.zip` | GDELT files named `YYYYMMDDHHMMSS.gkg.csv.zip`, one every 9 days and 5 hours, starting 2025-01-03 01:00 (two were missing) |
| `curated_links.txt` | all links from the four public lists, one per line |
| `phishing_links.txt`, `phishing_domains.txt` | Phishing.Database active links and active domains |
| `umbrella_top_1m.zip` | the Cisco Umbrella list |
| `test_openphish.txt`, `test_book_links.txt` | only for `outside_test.py`: links from https://github.com/openphish/public_feed (August 2025 to December 2026) and https://github.com/EbookFoundation/free-programming-books (all links in the `.md` files of `books`, `courses`, `casts` and `more`) |

OpenPhish is for non-commercial use, so its links are **not** saved in this repo. Only the test result is.

## Known limits (good to say in a viva)

- "Safe" means "linked by a news site or a public list and not on the phishing domain list". Nobody checked every link by hand.
- Phishing.Database is active in December 2026, but some links in it are older. PhishTank is from 2020.
- Real life has far more safe links than phishing links. Our data is 50/50, so the confidence is not a real-life probability.
- The Umbrella list ranks websites by visits, not by safety.
- OpenPhish can be wrong too: it lists `web.axis.bank.in`, which is a real Axis Bank address. (It is not among the 5,000 links we tested.)
