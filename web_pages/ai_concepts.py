# ai_concepts.py
# The page "AI concepts": how the AI works, a pretend link to play with,
# and every AI topic of the syllabus (Unit 1 to 6) with its real result.

import pandas as pd
import streamlit as st

from agent import PEAS
from features import FEATURE_NAMES
from site_data import get_agent, get_model, load_report
from team import team_answer
from text_effects import big_title, dot_timeline, small_title

saved = get_model()
model = saved["model"]
agent = get_agent()
team = load_report("team")      # test results of the Random Forest + text reader (team.py)
accuracy = team["team"]["accuracy"] * 100

st.html(dot_timeline(["How it works", "Play", "AI concepts"], first=1))

# ---------------------------------------------------------------- 1. How it works
st.html(f"""
{big_title(1, 3, "HOW IT WORKS", "From link to answer. Four steps.", "What happens after you click Check.")}
<div class="steps">
  <div class="step reveal from-right" data-n="1"><div class="step-title">You paste a URL</div>
    <div class="step-text">For example http://192.168.1.1/login@bank</div></div>
  <div class="step reveal from-right" data-n="2"><div class="step-title">features.py turns it into {len(FEATURE_NAMES)} numbers</div>
    <div class="step-text">Some about the whole link (length, digits, https), most about the website name (brand copies, ending, hyphens).</div></div>
  <div class="step reveal from-right" data-n="3"><div class="step-title">Two models decide together</div>
    <div class="step-text">A Random Forest ({model.n_estimators} decision trees) looks at the numbers. A text reader looks at the letters.
      The average of both is the answer. If the name copies a brand, the higher chance counts.
      For well-known websites only the forest decides.</div></div>
  <div class="step reveal from-right" data-n="4"><div class="step-title">You see the answer</div>
    <div class="step-text">Safe or Phishing, with the confidence in percent.</div></div>
</div>
""")

# ---------------------------------------------------------------- 2. Play with the model
st.html(big_title(2, 3, "PLAY WITH THE MODEL", "Change one piece. Watch it react.",
                  'Build a "pretend" link piece by piece and watch the model change its mind. '
                  "Nothing is opened: it only reads the text."))
with st.container(key="reveal-play", border=True):
    left, right = st.columns(2)
    name = left.selectbox("Website name", ["paypal", "paypa1", "paypal-secure", "github", "my-small-shop", "x7k2q9"])
    ending = left.selectbox("Ending", [".com", ".in", ".org", ".xyz", ".top", ".pages.dev"])
    before = left.selectbox("Sub-domain", ["(none)", "www", "login", "secure.account"])
    page = left.selectbox("Page", ["(home page)", "about", "news/how-to-stay-safe-online", "login", "verify/account.php"])
    secure = right.toggle("🔒 Has https", value=True)
    play_url = ("https://" if secure else "http://") + ("" if before == "(none)" else before + ".") + name + ending
    play_url += "" if page == "(home page)" else "/" + page
    right.code(play_url, language=None, wrap_lines=True)
    play_chance = team_answer(model, agent.text_model, [play_url])["team"][0]
    right.metric("Phishing chance", f"{play_chance * 100:.1f}%")
    right.progress(float(play_chance))
    right.markdown("**⚠️ Model says: Phishing**" if play_chance >= 0.5 else "**✅ Model says: Safe**")

# ---------------------------------------------------------------- 3. AI concepts used (proof)
st.html(big_title(3, 3, "AI CONCEPTS USED", "Real AI. Real code.",
                  "Each concept is real code in its own file. The numbers below come "
                  "from running those files (saved in the reports folder)."))

nn = load_report("neural_network")
es = load_report("expert_system")
tuning = load_report("tuning")
clusters = load_report("clustering")
explore = load_report("data_exploration")

concepts = [
    ("Unit 1", "🤖 Intelligent Agent (PEAS)", "agent.py", " · ".join(f"<b>{k[0]}</b>: {v}" for k, v in PEAS.items())),
    ("Unit 1", "🗣️ NLP: tokenization", "nlp.py", "URL cut into words; words like login / verify are flagged."),
    ("Unit 2", "⛰️ Hill climbing search", "tune_model.py",
     f"Best state: {tuning['best']['trees']} trees, depth {tuning['best']['depth']} "
     f"(tested {tuning['states_tested']} of {tuning['states_total']} states)" if tuning else "run tune_model.py"),
    ("Unit 3", "🔗 Forward & backward chaining", "expert_system.py", "Propositional / predicate rules, two reasoning directions."),
    ("Unit 4", "🌫️ Fuzzy logic", "fuzzy_logic.py", "Fuzzification → fuzzy rules (min / max) → defuzzification."),
    ("Unit 5", "🧹 Data quality & preprocessing", "explore_data.py",
     f"{explore['rows']:,} rows, {explore['missing_values']} missing, {explore['duplicate_urls']} duplicates" if explore else "run explore_data.py"),
    ("Unit 5", "🌲 Supervised learning", "train.py", f"Random Forest, 80/20 split by website, {saved['accuracy'] * 100:.2f}% test accuracy"),
    ("Unit 1 + 5", "🔤 NLP: text reader", "text_model.py",
     f"TF-IDF on pieces of 2 to 4 letters + Logistic Regression, {team['text']['accuracy'] * 100:.2f}% test accuracy"),
    ("Unit 5", "🤝 Ensemble: both together", "team.py", f"Average of the forest and the text reader, {accuracy:.2f}% test accuracy"),
    ("Unit 5", "🔍 Unsupervised learning", "clustering.py",
     f"K-Means made {clusters['k']} groups without labels" if clusters else "run clustering.py"),
    ("Unit 6", "📚 Expert system", "expert_system.py",
     f"{len(es['rules'])} rules, {es['accuracy'] * 100:.2f}% accuracy" if es else "run expert_system.py"),
    ("Unit 6", "🧠 Neural network (MLP + backprop)", "neural_network.py",
     f"Best activation: {nn['best_activation']}" if nn else "run neural_network.py"),
]
st.html('<div class="concepts">' + "".join(
    f'<div class="concept reveal"><span class="unit">{u}</span><div class="ai-title">{t}</div>'
    f'<div class="ai-text">{d}</div><code>{f}</code></div>' for u, t, f, d in concepts) + "</div>")

# Compare all models (supervised ML vs neural networks vs expert system)
if nn:
    scores = dict(nn["model_accuracy"])
    scores["Text reader (letters)"] = team["text"]["accuracy"]
    scores["Forest + text reader (this app)"] = team["team"]["accuracy"]
    if es:
        scores["Expert System (rules only)"] = es["accuracy"]
    best_score = max(scores.values())
    rows = "".join(
        f'<div class="bar-row"><div class="bar-name">{name}</div><div class="bar-track">'
        f'<div class="bar" style="width:{score / best_score * 100:.1f}%"></div></div>'
        f'<div class="bar-val">{score * 100:.1f}%</div></div>'
        for name, score in sorted(scores.items(), key=lambda pair: -pair[1]))
    st.html(small_title("🏁 Which AI technique is most accurate?", "Same test URLs for every model (expert system: all URLs).")
            + f'<div class="bars wide reveal">{rows}</div>')

with st.container(key="reveal-ai-charts"):
    chart_left, chart_right = st.columns(2)
    if nn:
        chart_left.markdown("**🧠 Backpropagation: error goes down while learning**")
        chart_left.line_chart(pd.DataFrame({"loss": nn["loss_curve"]}).rename_axis("epoch"), height=220)
    if clusters:
        chart_right.markdown("**🔍 K-Means elbow: inertia for each K**")
        chart_right.line_chart(pd.DataFrame({"inertia": clusters["inertia"]}).rename_axis("K"), height=220)

if tuning:
    steps = "".join(f'<div class="climb-step" style="--i:{i}"><b>{p["accuracy"] * 100:.2f}%</b>'
                    f'<span>{p["trees"]} trees<br>depth {p["depth"]}</span></div>'
                    for i, p in enumerate(tuning["path"]))
    st.html(small_title("⛰️ Hill climbing path (tune_model.py)", "Each step moves to the best neighbour state. It stops at a peak "
                        "(maybe only a local peak – the known weakness of hill climbing).")
            + f'<div class="climb reveal">{steps}</div>')

if clusters:
    groups = "".join(
        f'<div class="concept reveal"><div class="ai-title">Group {c["cluster"]}</div>'
        f'<div class="ai-big {"bad" if c["phishing_percent"] >= 50 else "good"}">{c["phishing_percent"]}% phishing</div>'
        f'<div class="ai-text">{c["size"]:,} URLs · avg length {c["feature_means"]["length"]} · '
        f'https {c["feature_means"]["has_https"]}</div></div>' for c in clusters["clusters"])
    st.html(small_title("🔍 Groups K-Means found WITHOUT labels", "The computer never saw safe/phishing labels here. "
                        "We only peeked afterwards to see what is inside each group.")
            + f'<div class="concepts">{groups}</div>')
