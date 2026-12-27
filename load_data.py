# load_data.py
# Reads the dataset, makes the features, and splits it into training and test parts.
# All training files use these functions, so every model gets exactly the same data.
#
# IMPORTANT: we split by WEBSITE, not by URL. If github.com/a is used for training,
# then github.com/b may not be in the test. Otherwise the model could just remember
# websites, and the test score would look better than it really is.

import os
import sys

import pandas as pd
from sklearn.model_selection import GroupShuffleSplit

from features import FEATURE_NAMES, extract_features, website_of

DATA_FILE = "data/urls.csv"

# A missed phishing link is more dangerous than a false alarm. So while the models learn,
# a mistake on a phishing link counts 1.25 times, and a mistake on a safe link counts once.
CLASS_WEIGHT = {0: 1, 1: 1.25}


def load_urls():
    """Read data/urls.csv. Stop with a clear message if the file is missing."""
    if not os.path.exists(DATA_FILE):
        print(f"Error: {DATA_FILE} is missing. Please add the dataset first.")
        sys.exit(1)
    return pd.read_csv(DATA_FILE)


def make_features(urls):
    """Turn a list of URLs into a table: one row per URL, one column per feature."""
    return pd.DataFrame([extract_features(url) for url in urls], columns=FEATURE_NAMES)


def split_by_website(X, y, websites, test_size, random_state):
    """Split into two parts so that no website is in both parts."""
    splitter = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=random_state)
    first, second = next(splitter.split(X, y, websites))
    return X.iloc[first], X.iloc[second], y.iloc[first], y.iloc[second], websites.iloc[first]


def load_split():
    """The standard split: 80% of the websites to train, 20% to test."""
    data = load_urls()
    X = make_features(data["url"])
    websites = data["url"].map(website_of)
    return split_by_website(X, data["label"], websites, test_size=0.2, random_state=42)
