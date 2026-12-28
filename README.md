# Phishing Link Detector

A simple AI project. You type a URL, and the app says **Safe** or **Phishing**,
with a confidence in percent.

**Try it live: https://praxbhatt-phishguard.streamlit.app/**

If nobody used the app for some time, it sleeps. Then click the button on the page to wake it up, and wait a minute.

## How to run

You need **Python 3.12 or newer** (scikit-learn 1.10 does not install on older versions).

```bash
pip install -r requirements.txt
python run_all.py
streamlit run app.py
```

`run_all.py` runs every AI step in order (less than a minute) and saves the proof of each
step in `reports/`. Then open the link that Streamlit shows (usually http://localhost:8501).

## Put it online (free)

The trained models (`model.pkl`, `text_model.pkl`, `nn_model.pkl`) are saved in this repo, so the app runs without training first.

1. Go to https://share.streamlit.io and sign in with GitHub.
2. Click **Create app** and pick this repository.
3. Set the branch to `main` and the main file to `app.py`.
   Keep Python 3.12 under **Advanced settings** (it is the default).
4. Click **Deploy**. After 2–3 minutes you get a link like `https://<name>.streamlit.app`.

`requirements.txt` pins the library versions, so the online server loads the same models that were trained here.
Use Chrome or Edge to see the scroll animations.

## AI concepts used

See **[AI_CONCEPTS_REPORT.md](AI_CONCEPTS_REPORT.md)** for the full list with code locations,
results and viva answers. In short:

- Unit 1: intelligent agent with PEAS (`agent.py`), NLP: tokenization (`nlp.py`) and a text reader that learns from the letters (`text_model.py`)
- Unit 2: hill climbing search for the best model settings (`tune_model.py`)
- Units 3 + 4: expert system with forward and backward chaining, default reasoning (`expert_system.py`), fuzzy logic (`fuzzy_logic.py`)
- Unit 5: data types and quality (`explore_data.py`), supervised learning (`train.py`), unsupervised K-Means (`clustering.py`)
- Unit 6: perceptron and multilayer perceptron with backpropagation (`neural_network.py`)

## What the app has

Five pages, with a menu at the top:

- **Home** (`web_pages/home.py`): only what a visitor needs. Paste any link or tap one of 6 examples (2 safe, 4 phishing),
  and see Safe or Phishing with an animated confidence ring and the warning signs. **Test the AI** checks 10 real links at once,
  from websites the AI never saw while it learned (`test_links.py`), and shows how many it got right and wrong.
  Yellow means "click here": only the link checker and the way to it are yellow. On a phone, each box at the end shows a small picture of its page.
- **Full scan** (`web_pages/full_scan.py`): everything about the link you just checked (or an example, if you did not check one). A "scan.log" terminal, 18 clue cards
  (warning signs first, in yellow), the questions one decision tree asked, every tree's vote, the neural network,
  expert system and fuzzy logic opinions, live forward and backward chaining, and a history of your checks.
- **AI concepts** (`web_pages/ai_concepts.py`): how it works in 4 steps, a pretend link to play with, and every AI concept
  of the syllabus with its file and real results (model comparison, loss curve, K-Means groups, hill climbing path).
- **Code** (`web_pages/code_and_data.py`): the proof. Facts about both trained models, where every link comes from, a table with
  all 31,206 links, the 6 training steps with their real code, a button that trains a new model right now, and the code of every file.
- **Report** (`web_pages/report.py`): confusion matrix, the outside exam, the look-alike exam, which clues matter most,
  syllabus coverage, data exploration, the data fix story, the expert system rules, and a fuzzy logic playground.

On every page:

- A dark "hacker" theme with falling green code.
- Scroll animations (Chrome and Edge): the hooded hacker face in the background zooms in and turns red, then zooms back out, sections zoom in
  as they appear, and a dot timeline at the bottom fills up. Click a dot to jump to a section.
- The website finds out by itself if the visitor uses a computer or a phone. A computer draws everything live. A phone gets the same look and the
  same animations, but the hacker is made of ready pictures (`static/phone/`), so the page does not hang (last part of `style.css`).
- Text animations (`text_effects.py` + `style.css`, no extra library): titles "decode" from random signs, words are typed in
  `[ brackets ]`, a strip of facts moves by, and buttons and boxes react to the mouse.

Screenshots are in the `screenshots/` folder, and `scroll_demo.webm` is a one-minute tour (made before the Code page):

| Page | Screenshots |
|---|---|
| Home | 1, 2, 3, 4 and 21 (phone), 18 (test the AI), 14 |
| Full scan | 15, 5, 13, 9, 6 |
| AI concepts | 16, 7, 8 |
| Code | 19, 20 |
| Report | 17, 12, 22, 10, 11 |

## How it works (5 steps)

1. `features.py` turns a URL into 18 numbers. Some are about the whole link (length, digits, https), most are about the
   website name (does it copy a brand? is it well known? hyphens, digits, ending).
2. `train.py` does this for 31,206 real URLs in `data/urls.csv` (half safe, half phishing).
3. It trains a Random Forest (settings found by hill climbing) on 80% of the websites and tests it on the other 20%.
4. `text_model.py` trains a second model, the text reader. It does not see the numbers, it learns from the letters of the link.
5. `app.py` asks both models and shows the average of their answers (`team.py`). If the name copies a brand (`paypa1.com`),
   the higher chance of the two counts. For well-known websites and official banks it only asks the Random Forest,
   because the text reader cannot know who owns a website.
   If the text is not a link (like `x`), `check_link.py` stops it first and the app asks for a real link.

## Results

| Test | Result |
|------|--------|
| Accuracy on 6,256 URLs from websites the models never saw | **93.21%** |
| Phishing links caught in that test | 92.9% |
| Safe links wrongly flagged in that test | 6.5% |
| Phishing links caught from OpenPhish, a list we did not train on | 86.9% of 5,000 |
| Safe links wrongly flagged from a programming books list we did not train on | 23.5% of 1,850 |
| Safe portfolio websites wrongly flagged (only websites we did not train on) | 15.8% of 1,074 |
| Real login and account pages of well-known websites wrongly flagged | 5.5% of 784 |
| Real login and account pages of other websites wrongly flagged | 28.8% of 937 |
| Everyday links (LinkedIn, GitHub, YouTube ...) | 20 of 20 correct* |

\* It was 19 of 20. The wrong one was SBI's real banking site, `onlinesbi.sbi`. We saw that mistake in this test and
fixed it with the bank endings `.bank.in` and `.sbi`, which only real banks can get (see `data/SOURCE.md`).
Later `w3schools.com` was wrong once too. We fixed it with a rule for all well-known names (see "The login page fix").

Each model alone on the same test: text reader 91.21%, Random Forest 87.80%, MLP neural network 86.65%, Decision Tree 84.81%, Perceptron 79.70%.

## Why the accuracy went down from 96% (and why that is good)

The first version had 96.11% accuracy, but it called normal LinkedIn, GitHub and YouTube links phishing.
The data taught it a wrong rule ("https + long link = phishing"), and the test could not show it, because the test
links came from the same websites as the training links. On our 20 everyday links it got only 5 right,
and it wrongly flagged 84% of the book links.

We fixed the data, added clues about the website name, and now test only on websites the model never saw. That gave an honest 88.29%.
Later the text reader joined the Random Forest, and the same honest test went up to 93.59%.
After the portfolio fix (next part) it was 94.70%, after the two login page fixes 93.14%, and after the look-alike names fix it is 93.21%.

**Read it as "between 93% and 94%".** Every fix changes which websites are in the test part, and some tests are easier than
others: one split can give anything from 92.9% to 94.4%. So we compared before and after each login page fix on
the same splits. The average moved by only about 0.1 points, so the model did not really get worse.
The number is lower, but it is honest and the app works much better. Details are in `data/SOURCE.md`.

## The portfolio fix

The app called 55% of real portfolio websites phishing (75% on `vercel.app`). The reason was in the data: among https home
pages we had only 54 safe links on free hosting, but 291 phishing links. So the models learned "free hosting = phishing".

`balance_free_hosting.py` swapped in 600 real portfolio links and 600 real phishing links on free hosting. Right after
that, 14% of portfolios were flagged (2% on `vercel.app`). A missed phishing link also counts 1.25 times while the models learn.

The price: the app caught a little less of the OpenPhish list (89.0% before, 87.7% after, on the same links) and flagged
more book links (18.9% before, 22.7% after).

## The login page fix

The app called the real Google and LinkedIn login pages phishing, because it counted words like `login` as warning signs
everywhere. But on a famous website these words are normal. Two changes in `features.py`:

1. On a well-known website, suspicious words are not counted.
2. Under some well-known names anyone can make a site (like `my.id` or `onrender.com`). They now count as free hosting,
   so `sbi-login.my.id` is still phishing.

On the same links, wrongly flagged login and account pages of well-known websites went from 35% to 4%.

Login pages of **smaller** websites were the next problem: 58% were flagged, because almost all links with login words in our
data were phishing. `add_login_pages.py` swapped in 300 real login and account pages. Now 29% are flagged.

In the same step we found that a digit in a well-known name (`w3schools.com`) counted as a warning sign, like in `paypa1.com`.
Now it does not count there. The price: a few more phishing links on well-known names with a digit get through.

## The look-alike names fix

Someone asked how the app handles **typosquatting** (`paypla.com`) and **homographs** (a Cyrillic letter that looks like a normal one).
We had no test for that, so we wrote one: `lookalike_test.py`. It makes fake names of the brands we know and asks for the bare
home page. These names are made up, so they are **only** for this test: never saved in `data/`, never used for training.

| Trick | Caught before | Caught now |
|-------|---------------|------------|
| Digit for a letter (`paypa1`) | 71% | 100% |
| One letter missing (`paypl`) | 46% | 90% |
| One letter twice (`payppal`) | 63% | 90% |
| Two letters swapped (`paypla`) | 18% | 91% |
| Wrong key next to it (`paypak`) | 58% | 91% |
| `rn` for `m`, `vv` for `w`, `cl` for `d` (`rnicrosoft`) | 26% | 97% |
| One Cyrillic letter (homograph) | 50% | 100% |

What we changed: `features.py` now turns look-alike letters back into a-z, knows swapped letters and pairs like `rn`, and warns
when one word mixes two alphabets. In `team.py` the higher chance of the two models counts if the name copies a brand.

**Read these numbers with care.** We improved the app for exactly these tricks, so high scores are expected. We also tested
28 famous names that are not in our brand list (`swiggy`, `reddit` ...): homographs are caught (100%), but typing mistakes are
**not** (0.5%). On all other tests almost nothing changed: on 4 other splits the accuracy went from 93.44% to 93.47% on average,
and the app caught 86.9% of the same OpenPhish links instead of 86.8%.

## Known limits

- The model reads only the text of the link, not the real website.
- Small, unknown websites are the weak point: a small safe site and a new fake site can look the same from the text.
  About 1 in 6 portfolio websites is still marked as phishing, most of them on their own domain name.
- Login pages of smaller websites are still marked as phishing too often (29% in our test, for example HackerRank). They look just like fake ones.
- Typing mistakes are only caught for the 66 brands in `features.py`. `swigy.com` looks like any small website to the app.
- About 1 in 14 phishing links is missed in our test (1 in 8 on the OpenPhish list). Never use this app as your only protection.
