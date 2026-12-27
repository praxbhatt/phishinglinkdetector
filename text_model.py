# text_model.py
# Trains the TEXT READER, our second learned model.
# AI syllabus: Unit 1 - Natural Language Processing. Unit 5 - Supervised learning.
#
# The Random Forest only sees 18 numbers. It never reads the letters of the link, so it
# misses fake links with normal numbers. The text reader learns from the letters.
#
# How it reads: it cuts the link into small overlapping pieces of 2 to 4 letters.
#     "login" -> lo, og, gi, in, log, ogi, gin, logi, ogin
# TF-IDF gives every piece a number: high if it is in this link but rare in other links.
# Logistic Regression then learns a weight for every piece: + means phishing, - means safe.
#
# Run: python text_model.py   (saves text_model.pkl)

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

from features import split_url
from load_data import CLASS_WEIGHT, load_split, load_urls

TEXT_MODEL_FILE = "text_model.pkl"


def link_text(url):
    """The text we read: website name + path. We leave out http/https and www,
    because they say more about our lists than about the link."""
    _, host, path = split_url(url)
    return host.removeprefix("www.") + path.lower()


def read_links(text_model, urls):
    """The text reader's phishing chance (0 to 1) for every URL."""
    return text_model.predict_proba([link_text(url) for url in urls])[:, 1]


def strongest_pieces(text_model, url, how_many=8):
    """EXPLANATION: the pieces of this link that changed the answer the most.
    Returns (piece, push). push > 0 = towards phishing, push < 0 = towards safe."""
    cutter, judge = text_model[0], text_model[-1]
    row = cutter.transform([link_text(url)])                # the TF-IDF number of every piece
    names = cutter.get_feature_names_out()
    pushes = [(names[i], value * judge.coef_[0][i]) for i, value in zip(row.indices, row.data)]
    return sorted(pushes, key=lambda pair: -abs(pair[1]))[:how_many]


def train_text_reader(urls, answers):
    """Train the text reader on links and their right answers (0 = safe, 1 = phishing)."""
    # min_df=5: skip pieces that are in fewer than 5 links. max_features: keep the 30,000 most common pieces.
    text_model = make_pipeline(
        TfidfVectorizer(analyzer="char", ngram_range=(2, 4), min_df=5, max_features=30000, sublinear_tf=True),
        LogisticRegression(alpha=0.25, max_iter=500, class_weight=CLASS_WEIGHT),
    )
    return text_model.fit(urls.map(link_text), answers)     # the learning happens here


if __name__ == "__main__":
    # The same split as train.py: the test websites are never used for learning.
    _, _, y_train, y_test, _ = load_split()
    urls = load_urls()["url"]
    train_urls, test_urls = urls.loc[y_train.index], urls.loc[y_test.index]

    text_model = train_text_reader(train_urls, y_train)
    print(f"Learned from {len(train_urls)} links, using {len(text_model[0].vocabulary_)} pieces of text")

    accuracy = ((read_links(text_model, test_urls) >= 0.5) == y_test).mean()
    print(f"Accuracy of the text reader alone: {accuracy * 100:.2f}% on {len(test_urls)} new links")

    joblib.dump(text_model, TEXT_MODEL_FILE, compress=3)
    print(f"Saved {TEXT_MODEL_FILE}")

    example = "https://secure-login-update.xyz/verify"
    print(f"\nStrongest pieces in {example}")
    for piece, push in strongest_pieces(text_model, example):
        print(f"   {piece!r:8} {push:+.2f}  ({'phishing' if push > 0 else 'safe'})")
