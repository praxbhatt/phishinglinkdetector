# Phishing Link Detector

## Goal
A simple AI project for college.
The user types a URL, and the app says **Safe** or **Phishing**,
with a confidence score in percent.

## Stack
- Python
- pandas (read the data)
- scikit-learn (train the model)
- joblib (save and load the model)
- Streamlit (the web app)

No other libraries.

## Dataset
- File: `data/urls.csv`
- Columns: `url`, `label`
- Label: `0` = safe, `1` = phishing
- `data/top_sites.txt`: the 30,000 most visited websites (for the `well_known` feature)
- Same number of safe and phishing URLs in each group (http/https, home/inner page)
- Always split train and test by website, never by URL
- If the file is missing, say so. Never invent or generate fake data.

## Files (one file per task)
- `check_link.py` - checks if the typed text is a link at all, before the AI runs
- `features.py` - turns a URL into numbers (features)
- `load_data.py` - reads the data, makes the features, splits by website
- `train.py` - trains the model and saves `model.pkl`
- `text_model.py` - the text reader: learns from the letters of the link, saves `text_model.pkl`
- `team.py` - Random Forest + text reader answer together (the final answer), and the final test
- `test_links.py` - picks 400 real links that the models never saw (`data/test_links.csv`) for "Test the AI" on the Home page
- `nlp.py` - URL tokenization and suspicious words (NLP)
- `explore_data.py` - data types, data quality, structure of data
- `tune_model.py` - hill climbing search for the best model settings
- `neural_network.py` - perceptron and MLP (backpropagation) comparison
- `clustering.py` - K-Means unsupervised learning
- `expert_system.py` - rule-based expert system, forward and backward chaining
- `fuzzy_logic.py` - fuzzy risk level
- `agent.py` - the intelligent agent (perceive, think, act) used by the app
- `build_dataset.py` - builds `data/urls.csv` from the raw public lists (only needed to rebuild)
- `balance_free_hosting.py` - swaps real portfolio links and real phishing links on free hosting into `data/urls.csv` (only needed to rebuild)
- `add_login_pages.py` - swaps real login and account pages of smaller websites into `data/urls.csv` (only needed to rebuild)
- `link_sources.py` - finds the public list each link came from, saves `data/link_sources.csv` (only needed to rebuild)
- `outside_test.py` - tests the model on links from websites we did not train on
- `lookalike_test.py` - tests fake names of brands (typosquatting, homographs). It makes them only for this test: they are never saved in `data/` and never used for training
- `run_all.py` - runs every AI step in order and saves the proof in `reports/`
- `AI_CONCEPTS_REPORT.md` - which syllabus AI concepts are used, where, and their results
- `app.py` - starts the Streamlit app: the look, the background, the menu and the last banner
- `web_pages/home.py` - the first page: check a link, see the answer (only what a visitor needs)
- `web_pages/full_scan.py` - the page with everything about the checked link
- `web_pages/ai_concepts.py` - the page with how it works, the pretend link and the AI concepts (Unit 1 to 6)
- `web_pages/code_and_data.py` - the page "Code": the models, where the data comes from, all links, the training steps, "train it now", all code
- `web_pages/report.py` - the page with the test results, syllabus coverage, data and proof
- `site_data.py` - loads the models and saved results for all pages, and the simple text for each clue
- `text_effects.py` - the letters of the animated texts (titles that decode, typing words, moving strip)
- `style.css` - the look and animations of the app (plain CSS)
- `static/hacker.svg` - the hooded hacker (face made of green code) in the app background
- `static/phone/` - the same hacker as ready pictures for phones: body, lines of code and face mask, in green, yellow and red (if `hacker.svg` changes, make them again)
- `.streamlit/config.toml` - the app's dark theme
- `requirements.txt` - the libraries to install
- `README.md` - what the project does and how to run it

## Rules
- Keep the code simple. A beginner should understand it.
- Write comments in easy English.
- One file per task. Do not mix jobs in one file.
- Work step by step. Finish one step, run it, show the result,
  then wait for the user to say "next".
