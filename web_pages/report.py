# report.py
# The page "Report": the test results, and the proof behind the project:
# syllabus coverage, data exploration, the data fix, the expert system rules, and a fuzzy logic playground.

import html

import streamlit as st

from expert_system import RULES
from features import BRANDS
from fuzzy_logic import fuzzy_risk
from site_data import FEATURE_INFO, get_model, load_report
from text_effects import big_title, dot_timeline, small_title

# ---------------------------------------------------------------- Syllabus coverage
# (unit, topic, where in the project, used?)
SYLLABUS = [
    ("1", "Applications of AI", "Cyber security: phishing detection", "yes"),
    ("1", "Intelligent agents, structure (PEAS)", "agent.py", "yes"),
    ("1", "Natural Language Processing", "nlp.py (words), text_model.py (letters, TF-IDF)", "yes"),
    ("1", "AI techniques, advantages, limitations", "ML + rules + fuzzy; data bias", "yes"),
    ("2", "State space search, heuristic search", "tune_model.py", "yes"),
    ("2", "Hill climbing, generate and test", "tune_model.py", "yes"),
    ("2", "A*, best-first, minimax, alpha-beta, CSP", "not a game or route problem", "no"),
    ("3", "Propositional and predicate logic", "expert_system.py (rules + logic form)", "yes"),
    ("3", "Forward and backward reasoning", "expert_system.py", "yes"),
    ("3", "Resolution", "not used", "no"),
    ("4", "Declarative knowledge, matching, conflict resolution", "expert_system.py", "yes"),
    ("4", "Default / non-monotonic reasoning", "expert_system.py (SAFE by default)", "yes"),
    ("4", "Statistical reasoning", "probability of both models (team.py)", "yes"),
    ("4", "Fuzzy logic", "fuzzy_logic.py", "yes"),
    ("4", "Weak and strong filler structures", "not used", "no"),
    ("5", "Planning", "not used (nothing to plan)", "no"),
    ("5", "Types of data, structure of data", "explore_data.py", "yes"),
    ("5", "Data quality, remediation, preprocessing", "explore_data.py, dataset fix, scaling", "yes"),
    ("5", "Supervised learning", "train.py (Random Forest), text_model.py, team.py", "yes"),
    ("5", "Unsupervised learning and its application", "clustering.py (K-Means)", "yes"),
    ("6", "Expert system architecture and shell", "expert_system.py", "yes"),
    ("6", "Neural networks, activation functions", "neural_network.py", "yes"),
    ("6", "Perceptron, MLP with backpropagation", "neural_network.py", "yes"),
]

saved = get_model()
team = load_report("team")      # test results of the Random Forest + text reader (team.py)

st.html(dot_timeline(["Model report", "Syllabus", "Data", "Data fix", "Rules", "Fuzzy logic"], first=1))

# ------------------------------------------------------------ 1. Model report
m = team["team"]["confusion_matrix"]
st.html(f"""
{big_title(1, 6, "MODEL REPORT", "Tested on websites it never saw.",
  f"Tested on {team['test_size']:,} URLs from websites the models never saw during training. Together they caught "
  f"{team['team']['caught'] * 100:.1f}% of the phishing links and wrongly flagged {team['team']['false_alarms'] * 100:.1f}% of the safe ones.")}
<div class="matrix reveal">
  <div></div><div class="m-head">model said <b>Safe</b></div><div class="m-head">model said <b>Phishing</b></div>
  <div class="m-head">really <b>Safe</b></div>
  <div class="m-cell right" title="Safe URLs correctly called safe"><div class="m-num">{m[0][0]:,}</div><div class="m-text">✓ correct</div></div>
  <div class="m-cell wrong" title="Safe URLs wrongly called phishing (false alarm)"><div class="m-num">{m[0][1]:,}</div><div class="m-text">✗ false alarm</div></div>
  <div class="m-head">really <b>Phishing</b></div>
  <div class="m-cell wrong" title="Phishing URLs the model missed (dangerous)"><div class="m-num">{m[1][0]:,}</div><div class="m-text">✗ missed</div></div>
  <div class="m-cell right" title="Phishing URLs correctly caught"><div class="m-num">{m[1][1]:,}</div><div class="m-text">✓ caught</div></div>
</div>
""")

outside = load_report("outside_test")
if outside:
    st.html(f"""
    {small_title("The outside exam", "Real links that are not in our dataset (outside_test.py).")}
    <div class="ai-grid">
      <div class="ai-box reveal from-left"><div class="ai-big good">{outside['everyday_correct']} of {outside['everyday_links']}</div>
        <div class="ai-text">everyday links (LinkedIn, GitHub, YouTube ...) are correct</div></div>
      <div class="ai-box reveal"><div class="ai-big good">{outside['openphish_caught'] * 100:.0f}% caught</div>
        <div class="ai-text">of {outside['openphish_links']:,} phishing links from OpenPhish</div></div>
      <div class="ai-box reveal from-right"><div class="ai-big bad">{outside['book_false_alarms'] * 100:.0f}% false alarms</div>
        <div class="ai-text">on {outside['book_links']:,} links to mostly small, unknown websites. This is the weak point:
          a small safe site and a new fake site can look the same from the text alone.</div></div>
      <div class="ai-box reveal from-left"><div class="ai-big">{outside['portfolio_false_alarms'] * 100:.0f}% false alarms</div>
        <div class="ai-text">on {outside['portfolio_links']:,} real portfolio websites we did not train on (it was 55% before we fixed the data)</div></div>
      <div class="ai-box reveal"><div class="ai-big good">{outside['famous_account_false_alarms'] * 100:.0f}% false alarms</div>
        <div class="ai-text">on {outside['famous_account_links']:,} real login and account pages of well-known websites (it was 35%)</div></div>
      <div class="ai-box reveal from-right"><div class="ai-big">{outside['other_account_false_alarms'] * 100:.0f}% false alarms</div>
        <div class="ai-text">on {outside['other_account_links']:,} real login and account pages of smaller websites (it was 58%). They look just like fake ones.</div></div>
    </div>""")

looks = load_report("lookalike_test")
if looks:
    bars = "".join(
        f'<div class="bar-row"><div class="bar-name">{html.escape(row["trick"])}</div>'
        f'<div class="bar-track"><div class="bar" style="width:{row["caught"] * 100:.1f}%"></div></div>'
        f'<div class="bar-val">{row["caught"] * 100:.0f}%</div></div>' for row in looks["tricks"])
    homograph = looks["tricks"][-1]
    st.html(f"""
    {small_title("The look-alike exam", "How many fake names of famous brands are caught? We made them only for this test (lookalike_test.py), "
                 "never for training. The test also helped us to improve the clues, so high scores are expected.")}
    <div class="bars wide reveal">{bars}</div>
    <div class="ai-grid" style="margin-top:1rem">
      <div class="ai-box reveal from-left"><div class="ai-big good">{homograph['other_caught'] * 100:.0f}% caught</div>
        <div class="ai-text">of names with one Cyrillic letter (homographs), also for brands we do not know</div></div>
      <div class="ai-box reveal"><div class="ai-big bad">{looks['other_typos_caught'] * 100:.1f}% caught</div>
        <div class="ai-text">of typing mistakes in brands that are not in our list of {len(BRANDS)}. This is the weak point:
          without the list, such a name looks like any small website.</div></div>
      <div class="ai-box reveal from-right"><div class="ai-big">{looks['false_alarms'] * 100:.0f}% false alarms</div>
        <div class="ai-text">on the home pages of {looks['safe_names']:,} real, safe websites that are not famous</div></div>
    </div>""")

importance = sorted(saved["feature_importance"].items(), key=lambda pair: -pair[1])
top_score = importance[0][1]
bars = "".join(
    f'<div class="bar-row" title="{FEATURE_INFO[name][1]}: {score * 100:.1f}% of the decisions">'
    f'<div class="bar-name">{FEATURE_INFO[name][1]}</div>'
    f'<div class="bar-track"><div class="bar" style="width:{score / top_score * 100:.1f}%"></div></div>'
    f'<div class="bar-val">{score * 100:.1f}%</div></div>'
    for name, score in importance
)
st.html(small_title("Which clues matter most?", "How much the Random Forest used each clue (feature importance).")
        + f'<div class="bars reveal">{bars}</div>')

# ------------------------------------------------------------ 2. Syllabus coverage
used = sum(1 for row in SYLLABUS if row[3] != "no")
rows = "".join(
    f'<tr><td>Unit {u}</td><td>{html.escape(topic)}</td><td><code>{html.escape(where)}</code></td>'
    f'<td><span class="status {status}">{"✓ used" if status == "yes" else "~ basic" if status == "basic" else "✗ not used"}'
    f'</span></td></tr>'
    for u, topic, where, status in SYLLABUS)
st.html(big_title(2, 6, "SYLLABUS COVERAGE", f"{used} of {len(SYLLABUS)} topics. Real code.", f"{used} of {len(SYLLABUS)} syllabus topics are used in real code. "
        "The ✗ topics are about games, routes or planning, which do not fit a URL checker."))
st.html(f'<div class="table-wrap reveal"><table class="syllabus"><tr><th>Unit</th><th>Topic</th>'
        f'<th>Where</th><th>Status</th></tr>{rows}</table></div>')

# ------------------------------------------------------------ 3. Data exploration
explore = load_report("data_exploration")
if explore:
    st.html(big_title(3, 6, "DATA EXPLORATION (UNIT 5)", f"{explore['rows']:,} links. All of them real.", "From explore_data.py: the kind of data, its quality, and how "
            "safe and phishing URLs differ."))
    chips = (f'<span class="chip">🗄️ {explore["rows"]:,} URLs</span>'
             f'<span class="chip">✅ {explore["safe"]:,} safe</span>'
             f'<span class="chip">⚠️ {explore["phishing"]:,} phishing</span>'
             f'<span class="chip">🌐 {explore["websites"]:,} websites</span>'
             f'<span class="chip">❓ {explore["missing_values"]} missing values</span>'
             f'<span class="chip">♊ {explore["duplicate_urls"]} duplicates</span>')
    types = "".join(f'<tr><td><code>{name}</code></td><td>{kind}</td></tr>'
                    for name, kind in explore["data_types"].items())
    safe, phish = explore["feature_means"]["safe"], explore["feature_means"]["phishing"]
    compare = ""
    for name in safe:
        top = max(safe[name], phish[name]) or 1
        compare += (f'<div class="cmp-row"><div class="bar-name">{name}</div><div>'
                    f'<div class="cmp-bar s" style="width:{safe[name] / top * 100:.0f}%"></div>'
                    f'<div class="cmp-bar p" style="width:{phish[name] / top * 100:.0f}%"></div></div>'
                    f'<div class="bar-val">{safe[name]} / {phish[name]}</div></div>')
    st.html(f"""
    <div class="ai-box reveal">{chips}
      <div class="ai-grid" style="margin-top:1rem">
        <div><div class="ai-sub"><b>Types of data</b></div>
          <table class="syllabus small">{types}</table></div>
        <div><div class="ai-sub"><b>Average value:</b> <span class="key s"></span> safe
          <span class="key p"></span> phishing</div>{compare}</div>
      </div>
      <div class="ai-text">💡 Insight: hyphens mean different things in different places. In the whole link, safe URLs
        have MORE hyphens ({safe["hyphen_count"]} vs {phish["hyphen_count"]}), because of article links like <code>/my-long-article-title</code>.
        But in the website <b>name</b>, phishing has more ({phish["name_hyphens"]} vs {safe["name_hyphens"]}), like
        <code>paypal-secure-login.com</code>. So we count both.</div>
    </div>""")

# ------------------------------------------------------------ 4. Data fix story
score = f"{outside['everyday_correct']} of {outside['everyday_links']}" if outside else "run outside_test.py"
st.html(big_title(4, 6, "THE DATA FIX (UNIT 5)", "The 96% that was not real.", "Unit 5 · Data quality and remediation: "
        "the first model had 96.11% accuracy, but it called LinkedIn, GitHub and YouTube links phishing."))
st.html(f"""
<div class="ai-grid">
  <div class="ai-box reveal from-left"><span class="unit">Before</span>
    <div class="ai-big bad">5 of 20 everyday links correct</div>
    <div class="ai-text">In the old data, <b>5,873 of 7,823</b> https links with a path were phishing.
      The model learned the wrong rule "https + long link = phishing". The test score did not show it,
      because the test links came from the same lists and the same websites.</div></div>
  <div class="ai-box reveal from-right"><span class="unit">After</span>
    <div class="ai-big good">{score} everyday links correct</div>
    <div class="ai-text">1. New safe links from thousands of normal websites.<br>
      2. Same number of safe and phishing links in every group (http / https, home page / inner page).<br>
      3. New clues about the website <b>name</b>.<br>
      4. Tested only on websites the model never saw.<br>
      5. More real portfolio websites, because the model thought "free hosting = phishing".<br>
      6. Words like "login" do not count on well-known websites, because there they are normal.<br>
      7. More real login pages of smaller websites, because the model had seen almost only fake ones.<br>
      The accuracy number is lower now, but it is honest. Sources: <code>data/SOURCE.md</code>.</div></div>
</div>""")

# ------------------------------------------------------------ 5. Knowledge base
st.html(big_title(5, 6, "EXPERT SYSTEM (UNITS 3, 4, 6)", f"{len(RULES)} rules. Written by hand.", f"All {len(RULES)} rules in expert_system.py, in plain words "
        "and in predicate logic."))
rule_rows = "".join(
    f'<tr><td><b>{r["id"]}</b></td><td>IF {" AND ".join(r["if"])} THEN {r["then"]}</td>'
    f'<td><code>{html.escape(r["logic"])}</code></td></tr>' for r in RULES)
st.html(f'<div class="table-wrap reveal"><table class="syllabus"><tr><th>Rule</th><th>IF … THEN …</th>'
        f'<th>Predicate logic</th></tr>{rule_rows}</table></div>')

# ------------------------------------------------------------ 6. Fuzzy logic playground
st.html(big_title(6, 6, "FUZZY LOGIC (UNIT 4)", "Move the sliders. Watch the risk.", "Move the sliders. See how much the link belongs to each "
        "risk level, and the final defuzzified score."))
with st.container(key="reveal-fuzzy", border=True):
    left, right = st.columns(2)
    chance = left.slider("Model's phishing chance", 0.0, 1.0, 0.35, 0.01)
    signs = left.slider("Warning signs (7 = 7 or more)", 0, 7, 1)
    result = fuzzy_risk(chance, signs)
    right.metric("Fuzzy risk score", f"{result['score']:.1f} / 100", result["label"])
    for level, value in result["risk_membership"].items():
        right.progress(float(min(value, 1.0)), text=f"{level}: {value:.2f}")
    left.caption(f"Chance memberships: {result['chance_membership']}  ·  "
                 f"Signs memberships: {result['signs_membership']}")
