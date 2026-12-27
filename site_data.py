# site_data.py
# Everything that more than one page of the website needs:
# the trained models, the saved results, and a simple text for each of the 18 clues.

import json
import os

import joblib
import sklearn.ensemble     # loaded here, before any page opens: two visitors who load it at the same moment block each other
import streamlit as st

from agent import load_agent

MODEL_FILE = "model.pkl"


def missing_file():
    """The first file that has not been made yet, and the script that makes it (or None)."""
    for needed, script in [(MODEL_FILE, "train.py"), ("text_model.pkl", "text_model.py"), ("reports/team.json", "team.py"),
                           ("data/test_links.csv", "test_links.py"), ("data/link_sources.csv", "link_sources.py")]:
        if not os.path.exists(needed):
            return needed, script
    return None


# Load the models only once, then keep them in memory (faster).
@st.cache_resource
def get_model():
    return joblib.load(MODEL_FILE)


@st.cache_resource
def get_agent():
    return load_agent()


def load_report(name):
    """Read a result file made by one of the AI scripts (None if it has not run yet)."""
    path = f"reports/{name}.json"
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return None


# Simple text for each feature: icon, nice name, and why it matters.
# The "warning sign" rules are in agent.py (WARNING_RULES). They only help explain the
# result: the real decision is made by the AI model.
FEATURE_INFO = {
    "length":                ("📏", "URL length", "Very long URLs can hide the real website."),
    "dot_count":             ("⚫", "Dots", "Many dots can mean fake sub-domains."),
    "has_at":                ("📧", "@ before the name", "The browser ignores everything before @."),
    "has_https":             ("🔒", "Has https", "No https means the connection is not encrypted."),
    "digit_count":           ("#️⃣", "Digits", "Many digits are common in random fake links."),
    "hyphen_count":          ("➖", "Hyphens", "Normal in article links, so only very many count."),
    "path_depth":            ("📂", "Folders", "How deep the page is: /a/b/c = 3."),
    "suspicious_word_count": ("🗣️", "Suspicious words", "Words like login, verify or account (NLP). Normal on well-known sites, so not counted there."),
    "php_page":              ("🐘", "Is a .php page", "Attackers often upload one .php page to a hacked site."),
    "has_ip":                ("🔢", "Has IP address", "Real websites use names, not raw numbers."),
    "name_length":           ("📐", "Name length", "Fake websites often have long names."),
    "name_digits":           ("🔟", "Digits in name", "Real website names rarely have digits. Not counted in well-known names."),
    "name_hyphens":          ("🪢", "Hyphens in name", "Fake sites like paypal-secure-login use many."),
    "subdomain_count":       ("🪜", "Sub-domains", "paypal.login.evil.com really belongs to evil.com."),
    "common_ending":         ("🏁", "Common ending", "Like .com, .org or .in. Cheap endings are abused more."),
    "free_hosting":          ("🆓", "Free hosting", "Anyone can make a site there in minutes."),
    "brand_lookalike":       ("🎭", "Copies a brand", "paypa1.com and paypal-login.com are not paypal.com."),
    "well_known":            ("⭐", "Well-known site", "One of the 30,000 most visited websites, or an official bank ending like .bank.in."),
}
YES_NO = {"has_at", "has_https", "php_page", "has_ip", "common_ending", "free_hosting", "brand_lookalike", "well_known"}


def shown_value(name, value):
    """The value of a clue as people read it: yes / no, or the number."""
    return ("yes" if value else "no") if name in YES_NO else value
