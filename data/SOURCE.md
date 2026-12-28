# Where the data comes from

`urls.csv` has 31,206 real URLs from 20,633 websites (columns `url`, `label`).
Half are safe (0), half are phishing (1). No URL in it was made up.
`build_dataset.py` builds it from the public lists below, `balance_free_hosting.py` swaps in 1,200 links
(see "The portfolio fix"), and `add_login_pages.py` swaps in 300 (see "The login pages").

| label | original source | licence / note |
|-------|-----------------|----------------|
| 0 safe | GDELT news index, 77 files from January 2025 to December 2026: news pages, and the links written inside them (most of the safe URLs) | open data, https://www.gdeltproject.org |
| 0 safe | Links picked by hand for public lists: `public-apis/public-apis`, `awesomedata/awesome-public-datasets`, `outcoldman/hackernews-personal-blogs`, `jnv/lists` (many small websites) | MIT, CC0 |
| 0 safe | 600 portfolio websites from the list `emmabostian/developer-portfolios`: https://github.com/emmabostian/developer-portfolios | public list, but it has **no licence**. We use only the addresses, for a college project. If an owner asks, we remove the link |
| 0 safe | 300 login and account pages of smaller websites, from https://github.com/apple/password-manager-resources and https://github.com/jdm-contrib/jdm (JustDeleteMe) | MIT, MIT |
| 0 safe | ISCX-URL2016 benign list, University of New Brunswick: https://www.unb.ca/cic/datasets/url-2016.html | from the first version |
| 1 phishing | Phishing.Database, active links, saved on 27 December 2026: https://github.com/Phishing-Database/Phishing.Database | MIT |
| 1 phishing | PhishTank verified phishing URLs (May 2020): https://www.phishtank.com | from the first version |

We got the ISCX-URL2016 and PhishTank files from a public GitHub project that keeps them:
https://github.com/shreyagopal/Phishing-Website-Detection-by-Machine-Learning-Techniques. We took only these two data files, no code.

`top_sites.txt` has the 30,000 most visited websites, from the Cisco Umbrella Top 1 Million list
(https://s3-us-west-1.amazonaws.com/umbrella-static/index.html). It is used for the `well_known` clue, not as training URLs.

## Official bank endings

Two website endings can only be used by real banks. `features.py` knows them (`OFFICIAL_ENDINGS`).
They are facts we looked up, not something the model learned: no link in `urls.csv` uses them.

| ending | who can use it | source |
|--------|----------------|--------|
| `.bank.in` | only banks. The Reserve Bank of India told all banks in India to move to it by 31 October 2025 | RBI circular, 22 April 2025: https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12837 |
| `.sbi` | only State Bank of India, which owns the ending | IANA: https://www.iana.org/domains/root/db/sbi.html |

## Names under which anyone can make a website

Some names in `top_sites.txt` are not one website. Anyone can make a site under them, like `sbi-login.my.id`.
`features.py` counts them as free hosting (the second part of `FREE_HOSTING`), not as well known. How we chose the 35 names:
they are in `top_sites.txt`, and phishing links in the first half of the OpenPhish list used 15 or more different
sub-domains of them. `sites.google.com` has its own rule (`PUBLIC_PAGES`), because there anyone can publish a page.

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

## The portfolio fix

The models called most portfolio websites phishing. Among https home pages we had 54 safe links on free hosting
(`vercel.app`, `github.io` ...) but 291 phishing links. `balance_free_hosting.py` fixes this:

1. It takes 600 real portfolio websites (safe) and 600 real phishing links on free hosting from Phishing.Database, at most 2 per website.
2. A portfolio is skipped if its website is on the Phishing.Database domain list.
3. Every new link takes the place of an old link with the same label and the same group. So the size and the balance stay the same.
4. Only one half of the portfolio websites can be used for this. `outside_test.py` tests with the other half.

While choosing the numbers (600 links, weight 1.25) we looked at some websites of the other half too. We also checked
287 portfolio websites we had never looked at: 14.3% were flagged, the same as in the full test (14.2%).

## The login pages

Almost all links with words like "login" or "account" in our data were phishing, so real login pages of smaller websites were
flagged. `add_login_pages.py` swaps in 300 real ones. It works like the portfolio fix: same label, same group, never a website
from the phishing list, and only one half of the websites. `outside_test.py` tests with the other half.
We chose 300 with the first half only: more links did not help much more, and more phishing links with login words got through.
A few portfolio links (13 of 600) were taken out again by this swap, because old safe links are picked by chance.

## Build it again

`urls.csv` is already saved, so you do not need this. To rebuild, put these files in a folder called `raw/`,
then run `build_dataset.py`, `balance_free_hosting.py` and `add_login_pages.py`, in this order:

| file | what it is |
|------|------------|
| `old_urls.csv` | first version: `git show b000e5a:data/urls.csv > raw/old_urls.csv` |
| `gdelt/*.zip` | GDELT files named `YYYYMMDDHHMMSS.gkg.csv.zip`, one every 9 days and 5 hours, starting 2025-01-03 01:00 (two were missing) |
| `curated_links.txt` | all links from the four public lists, one per line |
| `phishing_links.txt`, `phishing_domains.txt` | Phishing.Database active links and active domains |
| `portfolios.txt` | all links in the README of `emmabostian/developer-portfolios`, one per line |
| `umbrella_top_1m.zip` | the Cisco Umbrella list |
| `account_pages.txt` | real login and account pages, all links in `quirks/change-password-URLs.json` of https://github.com/apple/password-manager-resources and all `url` values in `_data/sites.json` of https://github.com/jdm-contrib/jdm (both MIT) |
| `test_openphish.txt`, `test_book_links.txt` | only for `outside_test.py`: links from https://github.com/openphish/public_feed (August 2025 to December 2026) and https://github.com/EbookFoundation/free-programming-books (all links in the `.md` files of `books`, `courses`, `casts` and `more`) |

On 28 December 2026 we downloaded the lists for `outside_test.py` again, because some links on them change over time.
So the outside exam now has a few links more or less than before (1,850 book links, before 1,875).

`urls.csv` was made before we added the official bank endings and the 35 names above. Both change which links belong to the
same website, so a rebuild today gives a slightly different file.

OpenPhish is for non-commercial use, so its links are **not** saved in this repo. Only the test result is.

## Known limits (good to say in a viva)

- "Safe" means "linked by a news site or a public list and not on the phishing domain list". Nobody checked every link by hand.
- Phishing.Database is active in December 2026, but some links in it are older. PhishTank is from 2020.
- Real life has far more safe links than phishing links. Our data is 50/50, so the confidence is not a real-life probability.
- The Umbrella list ranks websites by visits, not by safety.
- OpenPhish can be wrong too: it lists `web.axis.bank.in`, which is a real Axis Bank address. (It is not among the 5,000 links we tested.)

## Which link came from which list

`link_sources.csv` names the list for every link in `urls.csv` (same order). `link_sources.py` makes it: it reads the raw lists
again and looks for each link in them. All 31,206 links were found. 31 links are in two lists; we write down the first one.

| list | links |
|------|-------|
| GDELT news index | 9,309 |
| The four hand-picked GitHub lists | 3,286 |
| ISCX-URL2016 | 2,121 |
| Developer portfolios | 587 |
| Login and account pages | 300 |
| Phishing.Database | 9,612 |
| PhishTank | 5,991 |

## The exam on the Home page

`test_links.csv` has 200 safe and 200 phishing links for the "Test the AI" part of the Home page. `test_links.py` picks them
by chance from the test part of `urls.csv`, so no website in it was used for training. We left out links longer than
60 characters, links with an email address inside, and `github.io` pages (students often make them under their own name).
