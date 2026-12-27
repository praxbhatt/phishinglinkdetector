# features.py
# This file turns a URL (text) into numbers.
# A machine learning model cannot read text, so we give it numbers instead.
#
# A URL has parts:   https://www.paypal.com/login?id=5
#                            ^^^^^^^^^^^^^^ website name (host)
#                                          ^^^^^^^^^^^ path
# The website name matters most, because an attacker can write anything in the
# path, but cannot use the real name "paypal.com".

import os
import re

from nlp import suspicious_words

# The names of our features, in a fixed order.
# Every other file uses this list, so the order is always the same.
FEATURE_NAMES = [
    # clues from the whole URL
    "length",
    "dot_count",
    "has_at",
    "has_https",
    "digit_count",
    "hyphen_count",
    "path_depth",
    "suspicious_word_count",
    "php_page",
    # clues from the website name only
    "has_ip",
    "name_length",
    "name_digits",
    "name_hyphens",
    "subdomain_count",
    "common_ending",
    "free_hosting",
    "brand_lookalike",
    "well_known",
]

# A pattern for a website "name" that is really an IP address, like 192.168.1.1
IP_PATTERN = re.compile(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$")

# Endings with two parts. In "bbc.co.uk" the main name is "bbc", not "co".
SECOND_LEVEL = {"co", "com", "org", "net", "gov", "ac", "edu", "or", "ne", "go", "gob", "nic", "res"}

# The oldest and most used website endings. Two-letter country endings (.in, .uk) also count.
COMMON_ENDINGS = {"com", "org", "net", "edu", "gov", "mil", "int"}

# Endings that an attacker cannot get. The owner is checked before the website name is given.
#   .bank.in : only for banks in India, ordered by the Reserve Bank of India (RBI)
#   .sbi     : owned by State Bank of India, nobody else can use it
# (Where this comes from: data/SOURCE.md)
OFFICIAL_ENDINGS = {"bank.in", "sbi"}

# Services where anyone can make a free website in minutes, so attackers like them.
FREE_HOSTING = {
    "000webhostapp.com", "azurewebsites.net", "blogspot.com", "duckdns.org", "firebaseapp.com",
    "framer.app", "github.io", "gitbook.io", "glitch.me", "godaddysites.com", "herokuapp.com",
    "myshopify.com", "netlify.app", "ngrok.io", "pages.dev", "r2.dev", "repl.co", "square.site",
    "surge.sh", "vercel.app", "web.app", "webflow.io", "weebly.com", "weeblysite.com", "wixsite.com",
    "wixstudio.com", "wordpress.com", "workers.dev", "yolasite.com",
    # These are also in the list of the most visited websites, but anyone can make a site under
    # them (like sbi-login.my.id). So a site there is not "well known". (See data/SOURCE.md)
    "amazonaws.com", "awsapprunner.com", "azurefd.net", "azurestaticapps.net", "backblazeb2.com",
    "cloudfront.net", "cloudwaysapps.com", "contaboserver.net", "ct.ws", "digitaloceanspaces.com",
    "eu.cc", "eu.org", "fastly.net", "jimdofree.com", "kesug.com", "my.id", "mydomain.zone",
    "myftpupload.com", "myqcloud.com", "mytemp.website", "netsons.org", "onrender.com",
    "quickconnect.to", "qzz.io", "site.pro", "squarespace.com", "sslip.io", "temporary.site",
    "tw1.ru", "web.id", "work.gd", "wpenginepowered.com", "wuaze.com", "za.com", "zelcore.io",
}

# Anyone can publish a page here too, but the name is Google's. So we do not call it "well known".
PUBLIC_PAGES = {"sites.google.com"}

# Brands that phishing sites often copy.
BRANDS = {
    "adobe", "airbnb", "allegro", "amazon", "americanexpress", "apple", "axisbank", "bankofamerica",
    "barclays", "binance", "booking", "capitalone", "chase", "cibc", "citibank", "coinbase", "dhl",
    "discord", "docusign", "dropbox", "ebay", "evri", "facebook", "fedex", "flipkart", "github",
    "gmail", "google", "hdfcbank", "hsbc", "icicibank", "icloud", "instagram", "kucoin", "ledger",
    "linkedin", "lloyds", "metamask", "microsoft", "myhermes", "natwest", "netflix", "office365",
    "opensea", "outlook", "paypal", "paytm", "phonepe", "roblox", "samsung", "santander", "sbi",
    "spotify", "steam", "telegram", "tiktok", "trezor", "trustwallet", "twitter", "uniswap", "usps",
    "walmart", "wellsfargo", "whatsapp", "yahoo", "youtube",
}

# The 30,000 most visited websites (from the Cisco Umbrella list, see data/SOURCE.md).
TOP_SITES_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "top_sites.txt")
with open(TOP_SITES_FILE, encoding="utf-8") as top_file:
    TOP_SITES = set(top_file.read().split())

# Digits that look like letters: paypa1 -> paypal, g00gle -> google
LOOKALIKE_DIGITS = str.maketrans("01345", "oleas")


def split_url(url):
    """Cut a URL into (scheme, website name, path)."""
    url = str(url).strip()
    # People often type "google.com". Browsers then try https first, so we do the same.
    if "://" not in url:
        url = "https://" + url
    scheme, rest = url.split("://", 1)
    # Browsers read "\" like "/". So "evil.com\@google.com" opens evil.com, not google.com.
    host = re.split(r"[/\\?#]", rest, maxsplit=1)[0]
    path = rest[len(host):]
    return scheme.lower(), host.lower(), path


def split_name(host):
    """Cut a website name into (sub-domains, main name, ending).
    'www.shop.bbc.co.uk' -> (['shop'], 'bbc', 'co.uk')"""
    host = host.split("@")[-1].split(":")[0].strip(".")     # remove user@ and :port
    host = host.removeprefix("www.")
    parts = host.split(".")
    if IP_PATTERN.match(host) or len(parts) == 1:
        return [], host, ""
    ending_size = 1
    if len(parts) > 2:
        two_part = ".".join(parts[-2:])
        if two_part in FREE_HOSTING | OFFICIAL_ENDINGS or (len(parts[-1]) == 2 and parts[-2] in SECOND_LEVEL):
            ending_size = 2
    return parts[:-ending_size - 1], parts[-ending_size - 1], ".".join(parts[-ending_size:])


def website_of(url):
    """The website a URL belongs to: 'https://m.bbc.co.uk/news' -> 'bbc.co.uk'"""
    _, name, ending = split_name(split_url(url)[1])
    return f"{name}.{ending}" if ending else name


def is_official_bank(host):
    """True if the website has an ending that only a real bank can get.
    sbi.bank.in -> True      sbi-bank.in, sbi.bank.in.evil.com -> False"""
    return split_name(host)[2] in OFFICIAL_ENDINGS


def is_well_known(host):
    """True if the website is in the list of the most visited websites, or is an official bank."""
    subdomains, name, ending = split_name(host)
    if ".".join(subdomains + [name, ending]) in PUBLIC_PAGES:
        return False
    return f"{name}.{ending}" in TOP_SITES or is_official_bank(host)


def worrying_words(url):
    """The suspicious words in a link (see nlp.py). On a well-known website or an official bank,
    words like "login" and "account" are normal, so there we do not count them."""
    return [] if is_well_known(split_url(url)[1]) else suspicious_words(url)


def one_letter_away(a, b):
    """True if one typing mistake turns word a into word b (amazn / amazon)."""
    if abs(len(a) - len(b)) > 1 or a == b:
        return False
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]:         # skip the same start
        i += 1
    return a[i + 1:] == b[i + 1:] or a[i + 1:] == b[i:] or a[i:] == b[i + 1:]


def copies_a_brand(host):
    """True if the website name uses a brand, but is not that brand's own name.
    paypal.com -> False      paypal-secure.com, paypa1.com, paypal.login.xyz -> True"""
    subdomains, name, ending = split_name(host)
    if is_official_bank(host) or (name in BRANDS and ending not in FREE_HOSTING):
        return False                                        # the brand itself
    for word in re.split(r"[.-]", ".".join(subdomains + [name])):
        fixed = word.translate(LOOKALIKE_DIGITS)
        if word in BRANDS or fixed in BRANDS:
            return True
        # Short words are often one letter away by accident, so check long ones only.
        if len(word) >= 6 and any(len(b) >= 6 and one_letter_away(fixed, b) for b in BRANDS):
            return True
    return False


def extract_features(url):
    """Take one URL and return a list of 18 numbers (same order as FEATURE_NAMES)."""
    scheme, host, path = split_url(url)
    subdomains, name, ending = split_name(host)
    text = f"{scheme}://{host}{path}"
    last_part = ending.split(".")[-1]
    is_ip = bool(IP_PATTERN.match(name))
    known = is_well_known(host)
    # Fakes use digits to copy a name (paypa1). In a well-known name, like w3schools.com, digits are normal.
    name_digits = 0 if known else sum(ch.isdigit() for ch in ".".join(subdomains + [name]))

    return [
        len(text),                                          # long links can hide the real website
        text.count("."),                                    # many dots can mean fake sub-domains
        int("@" in host),                                   # browsers ignore everything before @ in the name
        int(scheme == "https"),                             # is the connection encrypted?
        sum(ch.isdigit() for ch in text),                   # how many digits 0-9
        text.count("-"),                                    # how many hyphens
        len([p for p in re.split(r"[?#]", path)[0].split("/") if p]),   # folders: /a/b/c = 3
        len(worrying_words(text)),                          # words like login, verify (nlp.py)
        int(".php" in path.lower()),                        # attackers often upload one .php page to a hacked site
        int(is_ip),                                         # 192.168.1.1 instead of a name
        len(name),                                          # length of the main name
        name_digits,                                        # paypa1 = 1, g00gle = 2
        ".".join(subdomains + [name]).count("-"),
        len(subdomains),                                    # a.b.site.com = 2
        int(last_part in COMMON_ENDINGS or len(last_part) == 2 or is_official_bank(host)),  # .com, .in ... or .xyz, .top
        int(ending in FREE_HOSTING),                        # anyone can make a site there
        int(copies_a_brand(host)),                          # paypa1.com, paypal-login.com
        int(known),                                         # one of the 30,000 most visited websites, or an official bank
    ]


# This part runs only when you type: python features.py
# It is a quick test to see the features for a few example URLs.
if __name__ == "__main__":
    for test_url in ["https://google.com", "http://192.168.1.1/login@bank", "https://paypa1.com/login"]:
        print(test_url)
        for feature, value in zip(FEATURE_NAMES, extract_features(test_url)):
            print(f"   {feature:22} = {value}")
        print()

    # Real bank websites, and fakes that only look like them.
    for name in ["sbi.bank.in", "www.hdfc.bank.in", "www.onlinesbi.sbi", "retail.onlinesbi.sbi"]:
        assert is_official_bank(name), f"{name} is a real bank"
    for name in ["sbi-bank.in", "sbi.bank.in.evil.com", "onlinesbi.sbi.evil.com", "sbi.bank.in@evil.com"]:
        assert not is_official_bank(name), f"{name} is a fake bank"
    print("Bank tests passed")

    # Login words are normal on a famous website, but not on a website that anyone can make.
    for link in ["https://accounts.google.com/signin", "https://www.linkedin.com/login"]:
        assert worrying_words(link) == [], f"{link} is a real login page"
    for link in ["https://google.com.signin.xyz/login", "https://www.google.com@evil.xyz/login",
                 "https://sbi-login.my.id/", "https://sites.google.com/view/paypal-login"]:
        assert worrying_words(link), f"{link} can be made by anyone"
    print("Login page tests passed")

    # Digits in the name: normal in a well-known name, a warning sign in an unknown one.
    digits = FEATURE_NAMES.index("name_digits")
    assert extract_features("https://www.w3schools.com/")[digits] == 0
    assert extract_features("https://paypa1.com/login")[digits] == 1
    print("Digit tests passed")
