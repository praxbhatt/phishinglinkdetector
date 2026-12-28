# AI Concepts Report: Phishing Link Detector (PhishGuard)

**Subject:** Artificial Intelligence (CO2310)
**Project:** A web app where the user types a URL and the AI says **Safe** or **Phishing**, with a confidence in percent.
**Stack:** Python, pandas, scikit-learn, joblib, Streamlit (no other libraries).

This report shows **which AI concepts from the syllabus are used**, **where they are in the code**,
and **the real results** they produced. Every number here comes from running the code.
The full printed output of every step is saved in the `reports/` folder (`*_output.txt`).

Most of this report is also on the website, on the pages "AI concepts"
and "Report". The viva answers and limitations are only in this file.

To repeat everything yourself:

```bash
pip install -r requirements.txt
python run_all.py
streamlit run app.py
```

---

## 1. Summary: syllabus coverage

| Unit | Syllabus topic | Where in this project | Used? |
|------|----------------|-----------------------|-------|
| 1 | Applications of AI | Cyber security: phishing detection | ✅ |
| 1 | Intelligent agents, structure of agents (PEAS) | `agent.py` | ✅ |
| 1 | Natural Language Processing | `nlp.py` (tokenization, keyword spotting), `text_model.py` (TF-IDF, learns from the letters) | ✅ |
| 1 | AI techniques, advantages and limitations | ML + rules + fuzzy; data bias (section 5) | ✅ |
| 2 | State space search, heuristic search | `tune_model.py` | ✅ |
| 2 | Hill climbing, generate and test | `tune_model.py` | ✅ |
| 2 | A*, best-first, minimax, alpha-beta, CSP, means-end | not used (no game or path problem here) | ❌ |
| 3 | Propositional and predicate logic (representing facts) | `expert_system.py` (rules + logic form) | ✅ |
| 3 | Forward reasoning, backward reasoning | `expert_system.py` | ✅ |
| 3 | Resolution | not used | ❌ |
| 4 | Declarative knowledge, matching, conflict resolution | `expert_system.py` | ✅ |
| 4 | Default / non-monotonic reasoning | `expert_system.py` ("SAFE by default") | ✅ |
| 4 | Statistical reasoning | probability of both models, `team.py` | ✅ |
| 4 | Fuzzy logic | `fuzzy_logic.py` | ✅ |
| 4 | Weak and strong filler structures | not used | ❌ |
| 5 | Planning | not used | ❌ |
| 5 | Basic types of data, exploring the structure of data | `explore_data.py` | ✅ |
| 5 | Data quality and remediation, data preprocessing | `explore_data.py`, dataset fix, `StandardScaler` | ✅ |
| 5 | Supervised learning | `train.py` (Random Forest), `text_model.py` (Logistic Regression), `team.py` (ensemble) | ✅ |
| 5 | Unsupervised learning and its application | `clustering.py` (K-Means) | ✅ |
| 6 | Expert system: architecture, knowledge base, inference engine | `expert_system.py` | ✅ |
| 6 | Neural networks, activation functions, architectures | `neural_network.py` | ✅ |
| 6 | Perceptron, multilayer perceptron with backpropagation | `neural_network.py` | ✅ |

**Most of the syllabus is covered, through the Python files listed in section 7.** The topics marked ❌ are about games,
route-finding or planning, which do not fit a URL checker. Adding them only to tick a box would not be honest.

---

## 2. How the project works (the AI pipeline)

```text
data/urls.csv (31,206 real URLs, labelled, half safe and half phishing)
   │  explore_data.py   → check data types, quality, structure          (Unit 5)
   │  features.py       → each URL becomes 18 numbers (feature engineering)
   │  tune_model.py     → hill climbing finds the best settings          (Unit 2)
   │  train.py          → Random Forest learns from 80% of websites, tested on 20% (Unit 5)
   │  text_model.py     → the text reader learns from the letters        (Units 1, 5)
   │  team.py           → both models together, final test               (Unit 5)
   │  neural_network.py → perceptron + MLP for comparison                (Unit 6)
   │  clustering.py     → K-Means groups URLs without labels             (Unit 5)
   ▼
agent.py: an intelligent agent (Unit 1)
   PERCEIVE  features.py + nlp.py read the URL                           (Unit 1 NLP)
   THINK     Random Forest + Text Reader decide (team.py)               (Units 1, 5)
             Neural Network + Expert System + Fuzzy Logic: second opinion (Units 3, 4, 6)
   ACT       app.py shows Safe / Phishing, confidence, risk and advice
```

---

## 3. Each concept, with proof

### 3.1 Intelligent agent: Unit 1 (`agent.py`)

The whole detector is a class `PhishingAgent` (`agent.py:58`) with the three agent steps:
`perceive()` (`agent.py:64`), `think()` (`agent.py:85`) and `act()` (`agent.py:107`).

**PEAS description** (`agent.py:27`):

| | |
|---|---|
| **P**erformance | catch phishing links with few false alarms (accuracy, confusion matrix) |
| **E**nvironment | URLs typed by the user (the web) |
| **A**ctuators | the Safe / Phishing answer, confidence, risk level and advice on screen |
| **S**ensors | `features.py` (18 numbers), `nlp.py` (words) and `text_model.py` (the letters of the URL) |

**Type of agent:** a *learning agent*. Its "brain" was learned from data, not written by hand.

**Proof** (`reports/agent_output.txt`):
```text
http://192.168.1.1/login@bank
   perceive: {'length': 29, 'dot_count': 3, 'has_https': 0, 'suspicious_word_count': 2, 'has_ip': 1, ...}  words: ['login', 'bank']
   think:    both together 100.0% phishing, text reader 100.0%, forest 100.0% (50/50 trees), neural net 100.0%, expert: PHISHING, fuzzy risk 90.0 HIGH
   act:      PHISHING (100.0%) - Do not open this link or type a password on it.
```

### 3.2 Natural Language Processing: Unit 1 (`nlp.py`, `text_model.py`)

- **Tokenization** (`nlp.py:20`) cuts a URL into words.
- **Keyword spotting** (`nlp.py:26`) finds words that phishing links often use (`nlp.py:12`).

```text
http://paypal-secure-login-verify.com/account
   tokens:           ['http', 'paypal', 'secure', 'login', 'verify', 'com', 'account']
   suspicious words: ['secure', 'login', 'verify', 'account']
```
The expert system uses these words as a fact (`has_scary_words`), and the model uses their count as a feature.
On well-known websites and official banks we do not count them (`worrying_words` in `features.py`), because there a login page is normal.

**The text reader** (`text_model.py`) learns from the letters, not from a list of words we wrote:
1. It cuts the link into overlapping pieces of 2 to 4 letters (`login` → `lo`, `og`, `log`, `ogi`, `logi` ...).
2. **TF-IDF** gives every piece a number: high if it is in this link but rare in other links.
3. **Logistic Regression** learns a weight for each of 30,000 pieces (+ = phishing, - = safe).

It can explain itself. The strongest pieces in `https://secure-login-update.xyz/verify` are `ogin`, `logi` and `ogi`, all towards phishing.

### 3.3 Hill climbing search: Unit 2 (`tune_model.py`)

The search problem: find good settings for the Random Forest.

- **State** = (number of trees, max depth). There are 6 × 7 = 42 possible states.
- **Neighbours** (`tune_model.py:43`) are states one step away. This is the *generate* part of generate-and-test.
- **Heuristic** (`tune_model.py:32`) is accuracy on a validation part of the training data. This is the *test* part.
- **Control strategy** (`tune_model.py:59`): always move to the best neighbour, and stop when no neighbour is better.

**Proof** (`reports/tune_model_output.txt`):
```text
Start: trees= 10, depth= 2  accuracy=0.6711
Move:  trees= 10, depth= 4  accuracy=0.7983
Move:  trees= 10, depth= 6  accuracy=0.8201
Move:  trees= 25, depth= 6  accuracy=0.8255
Move:  trees= 25, depth= 8  accuracy=0.8322
Move:  trees= 25, depth=12  accuracy=0.8580
Move:  trees= 25, depth=16  accuracy=0.8614
Move:  trees= 25, depth=24  accuracy=0.8706
Move:  trees= 50, depth=24  accuracy=0.8747
No better neighbour. Stop (peak reached).
Best: trees= 50, depth=24  (tested 20 of 42 states)
```
It tested only **20 of 42** states, which is why heuristic search beats trying everything.
It may have stopped at a **local maximum**, the known weakness of hill climbing. `train.py` then uses these best settings.

### 3.4 Logic, forward and backward reasoning: Unit 3 (`expert_system.py`)

**Knowledge representation.** There are 12 IF–THEN rules (`expert_system.py:22`), each also written in predicate logic, for example:
```text
R6:  RawIPServer(x) ∧ NotEncrypted(x) → SuspiciousServer(x)
R11: DeceptiveURL(x) → Phishing(x)
```

**Forward chaining** (`expert_system.py:70`) goes from facts to the goal:
```text
facts: no_https, has_scary_words
R3: no_https → not_encrypted
R4: has_scary_words → social_engineering
R8: social_engineering AND not_encrypted → deceptive_url
R11: deceptive_url → PHISHING
```

**Backward chaining** (`expert_system.py:90`) goes from the goal to the facts: to prove PHISHING it tries R10, fails,
then tries R11, needs `deceptive_url`, tries R8, proves `social_engineering` and `not_encrypted` from facts, and succeeds.
The full trace is shown live in the app.

### 3.5 Knowledge representation and reasoning: Unit 4 (`expert_system.py`)

- **Declarative knowledge:** the rules say *what* is true, not *how* to compute it.
- **Matching** (`expert_system.py:79`): find the rules whose IF part is true.
- **Conflict resolution** (`expert_system.py:83`): if many rules match, fire the most specific one (the most conditions) first.
- **Default / non-monotonic reasoning** (`expert_system.py:115`): if nothing proves PHISHING, the answer is
  "SAFE (by default)". This can change when a new fact arrives, which is exactly what non-monotonic means.
- **Statistical reasoning:** the Random Forest gives a probability, not just yes or no.

### 3.6 Fuzzy logic: Unit 4 (`fuzzy_logic.py`)

The inputs are the phishing chance (0–1) and the number of warning signs (7 or more counts as "many").
1. **Fuzzification:** triangle membership functions (`fuzzy_logic.py:14`) turn each input into low / medium / high values.
2. **Fuzzy rules** (`fuzzy_logic.py:40`): AND = min, OR = max.
3. **Defuzzification** (`fuzzy_logic.py:50`): a weighted average gives one risk score from 0 to 100.

```text
chance=0.35, signs=1 -> risk  35.0 MEDIUM  memberships {'LOW': 0.3, 'MEDIUM': 0.5, 'HIGH': 0.0}
chance=0.97, signs=4 -> risk  90.0 HIGH    memberships {'LOW': 0.0, 'MEDIUM': 0.0, 'HIGH': 0.94}
```
In the first example the link is **partly** low risk (0.3) and **partly** medium risk (0.5) at the same time.
That is the idea of fuzzy logic.

### 3.7 Types of data, data quality and preprocessing: Unit 5 (`explore_data.py`)

**Types of data:** counts such as `length`, `digit_count` and `name_hyphens` are **numeric**; yes/no clues such as
`has_https`, `brand_lookalike` and `well_known` are **binary**; `label` is **categorical** (the target).

**Quality checks:** 31,206 rows from 20,633 websites, **0 missing values, 0 duplicate URLs** (`explore_data.py:30`).

**Structure of the data** (average of some features):
```text
                        safe  phishing
hyphen_count            3.36      0.84
name_hyphens            0.05      0.43
name_digits             0.12      1.77
suspicious_word_count   0.02      0.30
well_known              0.20      0.04
```

**Data remediation, a real problem we found and fixed:**
- The first model had **96.11%** accuracy, but called normal LinkedIn, GitHub and YouTube links phishing (5 of 20 everyday links correct).
- **Cause 1, biased data:** 5,873 of 7,823 https links with a path were phishing, so it learned "https + long link = phishing".
- **Cause 2, data leakage:** the same websites were in the training and the test part, so the test score was too good.
- **Fix:** new safe links from thousands of websites, the same number of safe and phishing links in each group
  (http / https, home page / inner page), new clues about the website name, and a split by website (`load_data.py`).
- **Result:** 19 of 20 everyday links are correct. The accuracy is lower (88.29%), but it is honest.
- **Later fix:** the last wrong one was SBI's real site `onlinesbi.sbi`. Indian bank sites on `.bank.in` were also called phishing,
  because no link in our data uses these endings. Only real banks can get them, so we added this expert knowledge
  to `features.py` (`OFFICIAL_ENDINGS`). Now 20 of 20 are correct. The model did not need new training.
- **Portfolio fix:** 55% of real portfolio websites were called phishing (75% on `vercel.app`). Among https home pages we had only
  54 safe links on free hosting but 291 phishing links, so the models learned "free hosting = phishing". `balance_free_hosting.py`
  swapped in 600 real portfolio links and 600 real phishing links on free hosting. Right after that, 14% were flagged (2% on `vercel.app`).
- **Login page fix:** real login pages of Google and LinkedIn were called phishing, because words like `login` counted as warning
  signs everywhere. Now they do not count on well-known websites. To keep this safe, names under which anyone can make a site
  (`my.id`, `onrender.com` ...) count as free hosting, not as well known. On the same links, wrongly flagged account pages of
  well-known websites went from 35% to 4%.
- **Login pages of smaller websites:** 58% of the real ones were flagged, because almost all links with login words in our data were
  phishing. `add_login_pages.py` swapped in 300 real ones, and now 29% are flagged. We also stopped counting digits in
  well-known names, because `w3schools.com` looked as suspicious as `paypa1.com`.

**Preprocessing:** feature extraction (`features.py`), removing duplicates and broken rows, and **scaling** with
`StandardScaler` before the neural network and K-Means (`neural_network.py:39`, `clustering.py:21`).

**Insight:** hyphens mean different things in different places. Safe links have more hyphens in total (3.36 vs 0.84),
because of article links like `/my-long-article-title`. But phishing has more in the website **name** (0.43 vs 0.05),
like `paypal-secure-login.com`. So we count both.

### 3.8 Supervised learning: Unit 5 (`train.py`)

- **Labelled data:** every URL has its answer (0 = safe, 1 = phishing).
- **Train/test split:** 80% of the websites to learn (24,950 URLs) and 20% to test (6,256 URLs). No website is in both parts.
- **Algorithm:** Random Forest, an *ensemble* of decision trees. Settings: 50 trees, depth 24, from hill climbing.
- **Cost of a mistake:** a missed phishing link counts 1.25 times while the models learn (`CLASS_WEIGHT` in `load_data.py`), because it is the more dangerous mistake.
- **Confidence:** the **average** of the trees' answers (soft voting), using `predict_proba`.

**Proof** (`reports/train_output.txt`):
```text
Accuracy: 87.80%
                    predicted safe   predicted phishing
   real safe                  2708                  415
   real phishing               348                 2785
Phishing links caught: 88.9%     False alarms: 13.3%
Feature importance: hyphen_count 0.176, length 0.107, name_hyphens 0.097, name_length 0.084, ...
```
Feature importance is **explainable AI**: it shows which clues the model trusts.

**Two models together** (`team.py`): the Random Forest looks at numbers and the text reader looks at letters, so they make
different mistakes. The app uses the average of both. **Proof** (`reports/team_output.txt`, same test links):
```text
                      accuracy   phishing caught   false alarms
Random Forest alone     87.80%             88.9%          13.3%
Text reader alone       91.21%             92.7%          10.3%
Both together           93.21%             92.9%           6.5%
```
**How sure is this number?** It depends on which websites land in the test part. With 4 other splits the accuracy went from
92.9% to 93.9%, and the average is 93.5%. So the honest answer is "between 93% and 94%".

**Two exceptions.** 1. If the name copies a brand (`paypa1.com`), the higher chance of the two models counts, not the average.
In our data almost every link with this clue is phishing. 2. For well-known websites and official banks only the Random
Forest is asked. The text reader learned that fakes copy names like "sbi", so it gives the real `sbi.bank.in` 84% phishing. It cannot know who owns a website.

**The outside exam** (`outside_test.py`, `reports/outside_test_output.txt`) uses real links we did not train on:
```text
OpenPhish:  86.9% of 5000 new phishing links caught
Book links: 23.5% of 1850 safe links wrongly called phishing
Portfolios: 15.8% of 1074 safe websites wrongly called phishing (on vercel.app: 2.5% of 240)
Account pages of well-known websites: 5.5% of 784 wrongly called phishing
Account pages of other websites:      28.8% of 937 wrongly called phishing
Everyday links: 20 of 20 correct
```

**The look-alike exam** (`lookalike_test.py`, `reports/lookalike_test_output.txt`) uses fake names of famous brands. We made them
only for this test. They are never saved in `data/` and never used for training:
```text
                                               brands we know   brands we do not know
   Brand + word (paypal-login)                 100.0% of 236     100.0% of 112
   Digit for a letter (paypa1)                 100.0% of 168      50.0% of 70
   One letter missing (paypl)                   90.0% of 300       0.0% of 151
   One letter twice (payppal)                   90.3% of 300       0.6% of 179
   Two letters swapped (paypla)                 91.3% of 300       0.7% of 151
   Wrong key next to it (paypak)                90.7% of 300       0.7% of 300
   rn for m, vv for w, cl for d (rnicrosoft)    96.8% of 31       0.0% of 15
   One Cyrillic letter (homograph)             100.0% of 223     100.0% of 96
```
The first column is high because we improved `features.py` for these tricks. The second column shows the limit: the app can only
notice a typing mistake if it knows the brand. A word that mixes two alphabets is always a warning, so homographs work for every brand.

### 3.9 Unsupervised learning: Unit 5 (`clustering.py`)

K-Means grouped all 31,206 URLs into 4 clusters **without seeing the labels**. Only afterwards did we look inside:
```text
group 0:   2087 URLs,  97.7% phishing, avg length 43.1
group 1:  18629 URLs,  52.3% phishing, avg length 39.79
group 2:   8789 URLs,  24.4% phishing, avg length 108.32
group 3:   1701 URLs,  97.8% phishing, avg length 147.66
```
**Application:** with no labels at all, K-Means found two groups that are about **98% phishing**. A security team
could look at those groups first. The **elbow method** (inertia for K = 1..8) is also saved and shown in the app.

### 3.10 Expert system: Unit 6 (`expert_system.py`)

**Architecture:** a **knowledge base** (12 rules), an **inference engine** (forward and backward chaining),
an **explanation facility** (the reasoning trace), and a **working memory** (the facts list).

**Proof** (`reports/expert_system_output.txt`):
```text
Expert system on all 31206 URLs: accuracy 61.81%
   phishing caught: 3829 of 15603,  false alarms: 145
```
**Lesson:** the hand-written rules caught only about 25% of phishing URLs (but with very few false alarms), while the
learned models caught 93% on their test. This is the classic **expert system vs machine learning** comparison: experts cannot write every pattern by hand.

### 3.11 Neural networks: Unit 6 (`neural_network.py`)

- **Perceptron** (one neuron) (`neural_network.py:39`).
- **Multilayer perceptron** (`neural_network.py:52`). Architecture: 18 inputs → 16 neurons → 8 neurons → 1 output.
- **Backpropagation:** the loss went down from **0.559 to 0.289** over 60 epochs (`loss_curve_`, shown as a chart in the app).
- **Activation functions compared:**
```text
MLP with logistic activation: 84.93%
MLP with tanh     activation: 86.08%
MLP with relu     activation: 86.65%
```

---

## 4. All techniques compared (same test URLs)

| Technique | Type | Accuracy |
|-----------|------|----------|
| Random Forest + text reader (used by the app) | ensemble of two models | **93.21%** |
| Text reader (letters) | NLP + supervised ML | 91.21% |
| Random Forest (50 trees) | supervised ML, ensemble | 87.80% |
| MLP neural network (relu) | neural network | 86.65% |
| Decision Tree (1 tree) | supervised ML | 84.81% |
| Perceptron (1 neuron) | neural network | 79.70% |
| Expert System (rules only) | knowledge-based AI | 61.81% (all URLs) |

**Why the perceptron is weak:** one neuron can only draw **one straight line** between safe and phishing.
The real boundary is not straight, so it needs hidden layers (MLP) or trees.

**Why the two together win:** they look at different things, so one can correct the other. False alarms fall from 13.3% (forest) and 10.3% (text reader) to 6.5%.

**Why Random Forest is best on the 18 numbers:** our data is small and tabular. Trees handle that very well,
train in seconds and can explain themselves (feature importance).

---

## 5. Limitations (honest)

1. The model reads **only the URL text**, not the real website (no page content, no domain age).
2. **Small, unknown websites are the weak point:** 23.5% of safe links from the books list, 15.8% of portfolio websites and 28.8% of the login and account pages of smaller websites were wrongly flagged. A small safe site and a new fake site can look the same from the text.
3. **The data is 50/50**, but real life has far more safe links, so the confidence is not a real-life probability. The "safe" links were not checked one by one.
4. NLP is simple (words and small pieces of letters), not a language model. It does not understand the meaning.
5. **Typing mistakes are only caught for the 66 brands in our list.** Of the fake names of other famous brands (`swigy.com`) only 0.5% were caught.
6. Search, planning and game topics (A*, minimax, alpha-beta) are not used, because they do not fit this problem.

---

## 6. Viva questions and short answers

1. **What type of AI is this?** Supervised machine learning (binary classification), plus an expert system, fuzzy logic and a neural network, all inside one intelligent agent.
2. **Why Random Forest?** It is the best model on our 18 numbers (87.80%), fast, and explainable through feature importance. We add a text reader, because the numbers do not show the letters of the link.
3. **What is ensemble learning?** Many models (here decision trees) combine their answers. The forest is better than one tree (87.80% vs 84.81%), and forest + text reader is better than each alone (93.21%).
4. **How is the confidence calculated?** Each model gives a probability with `predict_proba` (for the forest it is the average of all trees). The app shows the average of the two models. If the name copies a brand it is the higher one, and for well-known websites it is only the forest.
5. **Why split 80/20 by website?** To test on websites the model never saw. If the same website is in both parts, the model can just remember it (data leakage). This checks generalization and catches overfitting.
6. **What does the confusion matrix tell you?** 202 false alarms and 223 missed phishing URLs (`team.py`). The missed ones are the dangerous mistake.
7. **Where did you use search?** Hill climbing in `tune_model.py` found the best number of trees and depth, testing 20 of 42 states.
8. **What is the weakness of hill climbing?** It can get stuck on a local maximum.
9. **Forward vs backward chaining?** Forward goes from facts to the goal (data-driven). Backward goes from the goal to the facts (goal-driven). Both are in `expert_system.py`.
10. **Where is non-monotonic reasoning?** "SAFE by default" when no rule proves phishing. The conclusion can be withdrawn when a new fact appears.
11. **What is fuzzy logic here?** The risk is not just yes or no. A link can be 0.3 low and 0.5 medium risk at the same time, and defuzzification gives one score.
12. **Supervised vs unsupervised?** Supervised uses labels (Random Forest). Unsupervised does not (K-Means found two groups with about 98% phishing without labels).
13. **Why did the perceptron get only 80%?** One neuron can only draw a straight line (it is a linear model). The MLP has hidden layers, so it can learn curves (86.65%).
14. **What is backpropagation?** The network guesses, measures the error, sends the error backwards through the layers and adjusts the weights. Here the loss fell from 0.559 to 0.289.
15. **Tell us a data problem you solved.** Our first model had 96% accuracy but called LinkedIn phishing. Most https links with a path in the data were phishing, and the same websites were in training and test. We balanced the data, split by website, and 19 of 20 everyday links became correct (before: 5 of 20). The last one, SBI's bank site, needed a rule: only real banks can get `.bank.in` and `.sbi`.
16. **Why is the expert system worse than ML?** Humans can't write every pattern as rules. ML learns patterns from thousands of examples.
17. **Why is 93.21% better than the old 96%?** The 96% was measured on websites the model already knew. 93.21% is measured on new websites, and the app is right much more often on real links.
18. **Describe your agent with PEAS.** See section 3.1.
19. **Why were portfolio websites called phishing, and how did you fix it?** On free hosting we had 5 times more phishing home pages than safe ones, so the model learned "free hosting = phishing" (sampling bias). We swapped in real portfolio links and real phishing links, and wrongly flagged portfolios fell from 55% to 14%.
20. **Did the fix cost anything?** Yes. On the same outside links, OpenPhish went from 89.0% to 87.7% caught, and wrongly flagged book links from 18.9% to 22.7%. Fewer false alarms in one place can mean more mistakes in another.
21. **Why did the app call the real LinkedIn login page phishing?** It counted the word `login` as a warning sign everywhere. On a famous website that word is normal, so there we do not count it any more. But a site that anyone can make, like `sbi-login.my.id`, is not "well known", so there it still counts.
22. **Your accuracy went from 94.70% to 93.21%. Did the model get worse?** Not really. The websites in the test part changed with every fix. On identical splits, the average moved by only about 0.1 points with each login page fix. The honest answer is "between 93% and 94%".
23. **Does the app know every login page?** No. 29% of the real login pages of smaller websites are still flagged, for example the one of HackerRank. From the text alone they look like fake ones.
24. **How did you test typosquatting and homographs?** `lookalike_test.py` makes fake names of the brands we know, like `paypla.com`, only for testing. Before, the app caught 18% to 71% of the typing mistakes and 50% of the homographs. Now it is 90% to 100%. For brands that are not in our list it catches homographs, but almost no typing mistakes (0.5%).

---

## 7. Files and what they do

| File | Job | Syllabus |
|------|-----|----------|
| `build_dataset.py` | builds the balanced dataset from public lists | Unit 5 |
| `add_login_pages.py` | swaps in real login pages of smaller websites | Unit 5 |
| `balance_free_hosting.py` | swaps in portfolio links and phishing links on free hosting | Unit 5 |
| `link_sources.py` | finds the public list each link came from | Unit 5 |
| `check_link.py` | checks that the typed text is a link before the AI runs | - |
| `features.py` | URL → 18 numbers (feature engineering) | Unit 5 |
| `load_data.py` | reads the data, splits by website | Unit 5 |
| `outside_test.py` | tests on links from websites we did not train on | Unit 5 |
| `lookalike_test.py` | tests fake names of brands: typosquatting and homographs | Unit 5 |
| `nlp.py` | URL → words, suspicious keywords | Unit 1 |
| `explore_data.py` | data types, quality, structure | Unit 5 |
| `tune_model.py` | hill climbing search for settings | Unit 2 |
| `train.py` | Random Forest training and testing | Unit 5 |
| `text_model.py` | text reader: learns from the letters of the link | Units 1, 5 |
| `team.py` | both models together, and the final test | Unit 5 |
| `test_links.py` | a small exam with 400 links the models never saw (Home page) | Unit 5 |
| `neural_network.py` | perceptron and MLP with backpropagation | Unit 6 |
| `clustering.py` | K-Means unsupervised learning | Unit 5 |
| `expert_system.py` | rules, forward and backward chaining | Units 3, 4, 6 |
| `fuzzy_logic.py` | fuzzy risk level | Unit 4 |
| `agent.py` | the intelligent agent (perceive, think, act) | Unit 1 |
| `run_all.py` | runs everything in order and saves proof in `reports/` | – |
| `app.py`, `style.css` | starts the website: look, background, menu | – |
| `web_pages/home.py` | page 1: check a link, see the answer | Unit 1 |
| `web_pages/full_scan.py` | page 2: everything the AI saw and thought about that link | Units 1, 3, 4, 5, 6 |
| `web_pages/ai_concepts.py` | page 3: how it works, and every AI concept with its result | Units 1 to 6 |
| `web_pages/code_and_data.py` | page 4: the models, all links and their sources, the training steps, "train it now", all code | Unit 5 |
| `web_pages/report.py` | page 5: test results, syllabus coverage, data, proof | Units 1 to 6 |
| `site_data.py` | loads the models and results for all pages | – |
| `text_effects.py` | the letters of the animated texts (not AI, only the look) | – |
