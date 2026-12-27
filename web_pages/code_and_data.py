# code_and_data.py
# The page "Code": the proof that the models were trained in this project.
# It shows where the links come from, every link, how the models learned (with the real code),
# a button that trains the model again right now, and the code of every file.

import glob
import hashlib
import html
import os
import time

import numpy as np
import pandas as pd
import streamlit as st

from features import FEATURE_NAMES, extract_features, website_of
from link_sources import SOURCES_FILE
from load_data import load_split, load_urls
from site_data import get_agent, get_model, load_report
from test_links import hide_link
from text_effects import big_title, dot_timeline, small_title
from train import train_forest

GITHUB = "https://github.com/praxbhatt/phishinglinkdetector"

# (name in data/link_sources.csv, what it is, what we may do with it, link)
SOURCES = [
    ("GDELT news index", "The GDELT Project, a worldwide news database: news pages from 77 different days in 2025 and 2026, "
     "and the links written inside them.", "Open data", "https://www.gdeltproject.org"),
    ("PhishTank", "Run by Cisco Talos: phishing links that people reported and checked (May 2020).",
     "Its terms allow free use, also for companies", "https://www.phishtank.com"),
    ("ISCX-URL2016", "University of New Brunswick, Canada: safe links for research (Mamun and others, 2016: "
     "Detecting Malicious URLs Using Lexical Analysis).", "Free to use and share if you name the paper",
     "https://www.unb.ca/cic/datasets/url-2016.html"),
    ("Login and account pages", "Apple and JustDeleteMe: addresses of real login pages.",
     "Free licence: MIT", "https://github.com/apple/password-manager-resources"),
    ("Phishing.Database", "A security community: phishing links that were active in December 2026.",
     "Free licence: MIT", "https://github.com/Phishing-Database/Phishing.Database"),
    ("Hand-picked GitHub lists", "Public lists of good websites: public-apis, awesome-public-datasets, "
     "hackernews-personal-blogs and lists.", "Free licences: MIT and CC0", "https://github.com/public-apis/public-apis"),
    ("Developer portfolios", "A public list of portfolio websites. We use only their addresses, nothing from the websites.",
     "No licence given. We remove an address if its owner asks", "https://github.com/emmabostian/developer-portfolios"),
]


@st.cache_data
def get_split():
    """The same training and test parts that train.py uses."""
    return load_split()


@st.cache_data
def get_database():
    """All links, with their source, and if they were used for training or for the test."""
    data = load_urls()
    data["source"] = pd.read_csv(SOURCES_FILE)["source"]
    X_train = get_split()[0]
    data["used"] = np.where(data.index.isin(X_train.index), "Training", "Test")
    data["website"] = data["url"].map(website_of)
    # The page is public: hide email addresses inside links, and write phishing links as hxxp.
    data["url"] = data["url"].str.replace(r"[\w.+-]+(?=(?:@|%40)[\w-]+\.[a-z]{2,})", "***", case=False, regex=True)
    is_phishing = data["label"] == 1
    data.loc[is_phishing, "url"] = data.loc[is_phishing, "url"].map(hide_link)
    data["label"] = np.where(is_phishing, "Phishing", "Safe")
    # These columns repeat a few words again and again. As a "category" each word is sent only once (less data for phones).
    return data.astype({"label": "category", "used": "category", "source": "category"})


def read_file(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def code_part(path, first_line):
    """One part of a file: from first_line to the next two empty lines."""
    text = read_file(path)
    return text[text.index(first_line):].split("\n\n\n")[0]


saved = get_model()
team = load_report("team")
data = get_database()
X_train, X_test, y_train, y_test, _ = get_split()

st.html(dot_timeline(["The model", "Sources", "All links", "Training", "Train it now", "All code"], first=1))

# ---------------------------------------------------------------- 1. The model
st.html(big_title(1, 6, "THE MODEL", "Trained here. Not downloaded.",
                  "Both models started empty and learned only from the links on this page. There is no ready-made AI model and no "
                  "AI service like ChatGPT inside. The learning methods come from scikit-learn, a free library."))
MODELS = [
    ("model.pkl", "🌲 Random Forest", f"{saved['trees']} decision trees that look at {len(FEATURE_NAMES)} numbers of a link.", "train.py"),
    ("text_model.pkl", "🔤 Text reader", "Logistic Regression that looks at the letters of a link.", "text_model.py"),
]
boxes = ""
for file_name, title, text, script in MODELS:
    with open(file_name, "rb") as f:
        content = f.read()
    boxes += (f'<div class="concept reveal"><span class="unit">{file_name}</span><div class="ai-title">{title}</div>'
              f'<div class="ai-text">{text}<br>Learned from {len(X_train):,} links. File size: {len(content) / 1e6:.1f} MB.<br>'
              f'Fingerprint (SHA-256): <b>{hashlib.sha256(content).hexdigest()[:16]}</b></div><code>made by {script}</code></div>')
st.html(f'<div class="concepts">{boxes}</div>')

# ---------------------------------------------------------------- 2. Sources
st.html(big_title(2, 6, "SOURCES", "Public data. Our own model.",
                  f"Every AI model needs data to learn from. We use {len(data):,} real links to train and test ours. We did not invent any of them: "
                  "each one comes from a public list, and link_sources.py checked that."))
st.html(f'<div class="ai-box"><div class="ai-title">What was made in this project, and what was not</div><div class="ai-text">'
        f'<b>Made here:</b> the {len(FEATURE_NAMES)} clues, the training, both models, the tests and this website.<br>'
        '<b>From outside:</b> the links from the lists below, free Python libraries (scikit-learn and others) and free fonts.</div></div>')
count = data["source"].value_counts()
st.html('<div class="concepts">' + "".join(
    f'<div class="concept reveal"><span class="unit">{data["label"][data["source"] == name].iloc[0]}</span>'
    f'<div class="ai-title">{name}</div><div class="ai-big">{count[name]:,}</div>'
    f'<div class="ai-text">{what}<br><b>{rule}.</b></div><code><a href="{link}" target="_blank">{link.split("//")[1]}</a></code></div>'
    for name, what, rule, link in SOURCES) + "</div>")
st.html('<div class="ai-box"><div class="ai-text">The clue "well known" uses one more public list: the 30,000 most visited websites, by Cisco Umbrella. '
        f'More about the data: <a href="{GITHUB}/blob/main/data/SOURCE.md" target="_blank">data/SOURCE.md</a></div></div>')

# ---------------------------------------------------------------- 3. All links
st.html(big_title(3, 6, "ALL LINKS", f"{len(data):,} links. See each one.",
                  "This is the complete database (data/urls.csv). Never open a phishing link: that is why we write hxxp here. "
                  "Email addresses inside links are hidden."))
with st.container(key="link-table", border=True):
    left, middle, right = st.columns(3)
    kind = left.selectbox("Kind", ["All", "Safe", "Phishing"])
    used = middle.selectbox("Used for", ["All", "Training", "Test"])
    source = right.selectbox("Source", ["All"] + [s[0] for s in SOURCES])
    word = st.text_input("Search in the links", placeholder="for example: paypal")
    shown = data
    for column, choice in [("label", kind), ("used", used), ("source", source)]:
        if choice != "All":
            shown = shown[shown[column] == choice]
    shown = shown[shown["url"].str.contains(word.strip(), case=False, regex=False)]
    st.markdown(f"**{len(shown):,} links** from {shown['website'].nunique():,} websites")
    st.dataframe(shown[["label", "url", "used", "source"]], hide_index=True, height=380, column_config={
        "label": st.column_config.TextColumn("Answer", width=90), "url": st.column_config.TextColumn("Link", width=540),
        "used": st.column_config.TextColumn("Used for", width=90), "source": "Source"})

# ---------------------------------------------------------------- 4. How the training works
example = "https://paypa1.com/login"
pieces, weights = get_agent().text_model[0].get_feature_names_out(), get_agent().text_model[-1].coef_[0]
order = weights.argsort()


def show_pieces(places):
    return ", ".join(f"<code>{html.escape(pieces[i].strip() or '(space)')}</code>" for i in places)


STEPS = [
    ("Collect and clean", "build_dataset.py", "# 2. Clean.",
     "Broken links and copies go out, and at most 10 links per website stay. Then we take the same number of safe and phishing links."),
    ("Split by website", "load_data.py", "def split_by_website",
     f"{len(X_train):,} links are for learning. {len(X_test):,} links from other websites are kept away for the test."),
    ("Turn links into numbers", "features.py", "def extract_features",
     f"A computer cannot learn from words. So <code>{example}</code> becomes: <code>{extract_features(example)}</code>"),
    ("Train the Random Forest", "train.py", "def train_forest",
     f"{saved['trees']} trees look for questions that split safe and phishing links. Nobody tells them the questions."),
    ("Train the text reader", "text_model.py", "def train_text_reader",
     f"It learned a weight for {len(pieces):,} pieces of text. Strongest for phishing: {show_pieces(order[:-9:-1])}. "
     f"Strongest for safe: {show_pieces(order[:8])}. Nobody wrote this list."),
    ("Test both together", "team.py", "def team_answer",
     f"On the {len(X_test):,} links that no model has seen, {team['team']['accuracy'] * 100:.2f}% of the answers are correct."),
]
st.html(big_title(4, 6, "HOW IT LEARNED", "Six steps. Real code.", "The code below is read live from the files of this project."))
for number, (title, path, first_line, text) in enumerate(STEPS, start=1):
    with st.container(key=f"train-step-{number}", gap="small"):
        st.html(f'<div class="step reveal" data-n="{number}"><div class="step-title">{title}</div><div class="step-text">{text}</div></div>')
        with st.expander(f"Show the code ({path})"):
            st.code(code_part(path, first_line), language="python")

# ---------------------------------------------------------------- 5. Train it now
st.html(big_title(5, 6, "TRAIN IT NOW", "Do not believe it? Train it.",
                  "This button trains a new Random Forest on this server, with the same code (train_forest in train.py). "
                  "Then it takes the test with links it has never seen."))
if "runs" not in st.session_state:
    st.session_state.runs = []
with st.container(key="reveal-live", border=True):
    how_many = st.select_slider("How many links may it learn from?", [200, 1000, 5000, len(X_train)], value=len(X_train),
                                format_func=lambda n: f"{n:,}")
    mixed = st.toggle("Mix up the right answers (then there is nothing to learn)")
    if st.button("Train a new model", type="primary", use_container_width=True):
        X, y = X_train, y_train
        if how_many < len(X_train):
            X = X_train.sample(how_many)
            y = y_train.loc[X.index]
        if mixed:
            y = pd.Series(np.random.permutation(y), index=y.index)
        start = time.perf_counter()
        new_model = train_forest(X, y)
        seconds = time.perf_counter() - start
        accuracy = new_model.score(X_test, y_test)
        same = None
        if how_many == len(X_train) and not mixed:
            # The real training again: does it give the same answers as the saved model?
            same = int(np.isclose(new_model.predict_proba(X_test), saved["model"].predict_proba(X_test)).all(axis=1).sum())
        st.session_state.runs.insert(0, {"links": how_many, "mixed": mixed, "accuracy": accuracy, "seconds": seconds, "same": same})
        st.session_state.runs = st.session_state.runs[:8]

    if st.session_state.runs:
        last = st.session_state.runs[0]
        st.html(f'<div class="test-score">{last["accuracy"] * 100:.1f}% correct</div><div class="ai-text">Learned from {last["links"]:,} links '
                f'in {last["seconds"]:.1f} seconds, then tested on {len(X_test):,} links it never saw.</div>')
        if last["same"] is not None:
            st.html(f'<div class="ai-text">✓ The new model gives the same answer as our saved model.pkl for <b>{last["same"]:,} of {len(X_test):,}</b> '
                    'test links. So model.pkl really comes from this data and this code.</div>')
        if last["mixed"]:
            st.html('<div class="ai-text">With mixed-up answers it can only guess, like a coin (about 50%). '
                    'So the model really learns from the data.</div>')
        rows = "".join(
            f'<div class="bar-row"><div class="bar-name">{run["links"]:,} links{" (mixed)" if run["mixed"] else ""}</div><div class="bar-track">'
            f'<div class="bar" style="width:{run["accuracy"] * 100:.1f}%"></div></div><div class="bar-val">{run["accuracy"] * 100:.1f}%</div></div>'
            for run in st.session_state.runs)
        st.html(f'<div class="bars wide">{rows}</div>')
    st.caption(f"This is the Random Forest alone ({saved['accuracy'] * 100:.1f}%). Together with the text reader, the app reaches "
               f"{team['team']['accuracy'] * 100:.1f}%.")

# ---------------------------------------------------------------- 6. All code
st.html(big_title(6, 6, "ALL CODE", "Nothing is hidden.", f'Pick a file and read it. Everything is also on <a href="{GITHUB}" target="_blank">GitHub</a>.'))
files = sorted(glob.glob("*.py")) + sorted(glob.glob("web_pages/*.py"))
with st.container(key="reveal-files", border=True):
    path = st.selectbox("File", files, index=files.index("train.py"))
    st.html(f'<div class="ai-text">{len(read_file(path).splitlines())} lines · '
            f'<a href="{GITHUB}/blob/main/{path}" target="_blank">open {os.path.basename(path)} on GitHub</a></div>')
    st.code(read_file(path), language="python", height=480)

st.html(small_title("Check it on your own computer", "These commands train both models again. With the library versions of requirements.txt "
                    "we got exactly the same files: the fingerprints are the same as at the top of this page. "
                    "On another type of computer the fingerprint can be different."))
st.code(f"git clone {GITHUB}.git\ncd phishinglinkdetector\npip install -r requirements.txt\npython train.py\npython text_model.py\n"
        'python -c "import hashlib; print(hashlib.sha256(open(\'model.pkl\', \'rb\').read()).hexdigest()[:16])"', language="bash")
