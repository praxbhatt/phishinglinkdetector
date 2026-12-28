# full_scan.py
# The page "Full scan": everything the AI saw and thought about the link that was checked on the first page.

import html

import pandas as pd
import streamlit as st

from check_link import link_problem
from features import FEATURE_NAMES
from site_data import FEATURE_INFO, get_agent, get_model, shown_value
from text_effects import big_title, dot_timeline

# Without a checked link the page would be empty. So it shows the scan of an example link.
url = st.session_state.checked_url
is_example = not st.session_state.checked or bool(link_problem(url))
if is_example:
    url = "https://paypa1.com/login"
history = st.session_state.history
parts = 4 if history else 3             # the last part is the list of checked links

# The same agent cycle as on the first page: perceive -> think -> act (see agent.py)
model = get_model()["model"]
percept, thoughts, action = get_agent().run(url)
values = percept["values"]
phishing_chance = thoughts["chance"]
is_phishing = action["is_phishing"]
confidence = action["confidence"]
flags = thoughts["signs"]
fuzzy = thoughts["fuzzy"]
kind = "phishing" if is_phishing else "safe"

st.html(dot_timeline(["Scan", "Clues", "The AI", "Your checks"][:parts], first=1))
st.html(big_title(1, parts, "FULL SCAN", "An example, line by line." if is_example else "Your link, line by line.",
                  ("You did not check a link yet, so this is an example. Never open it.<br>" if is_example else "") +
                  f'<b class="verdict-small {kind}">{"Phishing" if is_phishing else "Safe"} {confidence:.1f}%</b> '
                  f'<span class="result-url">{html.escape(url)}</span>'))

if is_example:
    with st.container(key="go-home"):
        st.page_link("web_pages/home.py", label="Check your own link")

# ------------------------------------------------------------ 1. Scan terminal
# A small "hacker terminal" that types out the real scan, line by line.
lines = [f"$ phishguard scan {url}", f"> turning the URL into {len(FEATURE_NAMES)} numbers..."]
for name in FEATURE_NAMES:
    mark = "[!]" if name in flags else "[ok]"
    lines.append(f"  {mark:5} {name:22} = {values[name]}")
lines.append(f"> asking {model.n_estimators} decision trees to vote... "
             f"{sum(thoughts['tree_votes'])} of {model.n_estimators} say phishing")
lines.append("> well-known website: the text reader is not asked" if thoughts["text_chance"] is None
             else f"> asking the text reader... {thoughts['text_chance'] * 100:.1f}% phishing")
lines.append(f"> VERDICT: {'PHISHING' if is_phishing else 'SAFE'} ({confidence:.1f}% confidence)")
term_rows = "".join(
    f'<div class="term-line{" warn" if "[!]" in line else ""}{" final " + kind if "VERDICT" in line else ""}" '
    f'style="--i:{i}; --w:{len(line) + 1}ch">{html.escape(line)}</div>'
    for i, line in enumerate(lines)
)
st.html(f'<div class="terminal"><div class="term-bar"><span></span><span></span><span></span>'
        f'<b>scan.log</b></div>{term_rows}</div>')

# ------------------------------------------------------------ 2. Feature cards
st.html(big_title(2, parts, "WHAT THE MODEL LOOKED AT", f"One link. {len(FEATURE_NAMES)} clues.",
                  f"The {len(FEATURE_NAMES)} numbers made from this URL. "
                  "Yellow = a common warning sign, green = looks normal."))
cards = []
for i, name in enumerate(sorted(FEATURE_NAMES, key=lambda n: n not in flags)):      # warning signs first
    icon, nice_name, text = FEATURE_INFO[name]
    flag = name in flags
    shown = shown_value(name, values[name])
    side = "from-left" if i % 2 == 0 else "from-right"
    cards.append(f"""
    <div class="card reveal {side} {'flag' if flag else 'ok'}">
      <div class="card-top"><span class="card-icon">{icon}</span>
      <span class="tag {'flag' if flag else 'ok'}">{'warning sign' if flag else 'looks normal'}</span></div>
      <div class="card-value">{shown}</div>
      <div class="card-name">{nice_name}</div>
      <div class="card-text">{text}</div>
    </div>""")
st.html('<div class="cards">' + "".join(cards) + "</div>")

# ------------------------------------------------------------ 3. AI behind this answer
st.html(big_title(3, parts, "THE AI BEHIND THIS ANSWER", "Many opinions. One answer.",
                  "Every AI technique in this project looked at your link. "
                  "The small tag on each box shows the syllabus unit."))

# Agent cycle (Unit 1)
words = "".join(f'<span class="tok{" bad" if t in percept["suspicious_words"] else ""}">{html.escape(t)}</span>'
                for t in percept["tokens"])
st.html(f"""
<div class="ai-box reveal"><span class="unit">Unit 1 · Intelligent Agent</span>
  <div class="ai-title">🤖 Perceive → Think → Act</div>
  <div class="agent-flow">
    <div class="agent-step"><b>1. Perceive</b><br>Sensors (features.py, nlp.py) read the URL:
      {len(FEATURE_NAMES)} numbers + {len(percept['tokens'])} words</div>
    <div class="agent-arrow">➜</div>
    <div class="agent-step"><b>2. Think</b><br>Random Forest and Text Reader decide.
      Neural Network, Expert System and Fuzzy Logic give a second opinion</div>
    <div class="agent-arrow">➜</div>
    <div class="agent-step"><b>3. Act</b><br>Shows <b>{'PHISHING' if is_phishing else 'SAFE'}</b>
      ({confidence:.1f}%) and advice</div>
  </div>
  <div class="ai-sub">🗣️ NLP (Unit 1) – tokens found in the URL, suspicious words in red:</div>
  <div class="tokens">{words or '<i>no words</i>'}</div>
</div>""")

# Random Forest votes (ensemble learning)
votes = thoughts["tree_votes"]
vote_boxes = "".join(f'<span class="vote {"p" if v else "s"}" style="--d:{i * 0.06:.2f}" title="Tree {i + 1}: {"phishing" if v else "safe"}"></span>'
                     for i, v in enumerate(votes))
st.html(f"""
<div class="ai-box reveal"><span class="unit">Unit 5 · Supervised ML · Ensemble</span>
  <div class="ai-title">🌲 Random Forest: {sum(votes)} of {len(votes)} trees say phishing</div>
  <div class="votes">{vote_boxes}</div>
  <div class="ai-text">Each square is one decision tree (red = phishing, green = safe).
    The forest says <b>{thoughts["forest_chance"] * 100:.1f}%</b> phishing. That is the <b>average</b> of the trees' answers
    ("soft voting"), so it can differ a little from the plain vote count.</div>
</div>""")

# Text reader (the second learned model) and how both models make the final answer
if thoughts["text_chance"] is None:
    reader_body = ("""<div class="ai-big good">not asked</div>
      <div class="ai-text">This website is well known, or an official bank. The text reader learned that fakes copy
        famous names, so it would also suspect the real one. Here the Random Forest decides alone.</div>""")
else:
    pieces = "".join(f'<span class="tok{" bad" if push > 0 else ""}">{html.escape(piece)}</span>'
                     for piece, push in thoughts["text_pieces"])
    both = f'{thoughts["forest_chance"] * 100:.1f}% and {thoughts["text_chance"] * 100:.1f}%'
    how = (f"the name copies a brand, so the <b>higher</b> chance of the two counts: {both}"
           if values["brand_lookalike"] else f"average of both models: {both}")
    reader_body = f"""<div class="ai-big">{thoughts["text_chance"] * 100:.1f}% phishing</div>
      <div class="ai-text">It cuts the link into small pieces of 2 to 4 letters and learned a weight for each one.
        The strongest pieces in your link (red = towards phishing, others = towards safe):</div>
      <div class="tokens">{pieces or '<i>no known pieces</i>'}</div>
      <div class="ai-text"><b>Final answer</b> = {how}
        → <b>{phishing_chance * 100:.1f}%</b> phishing.</div>"""
st.html(f"""
<div class="ai-box reveal"><span class="unit">Unit 1 + 5 · NLP · Supervised ML</span>
  <div class="ai-title">🔤 Text reader: the letters of your link</div>
  {reader_body}
</div>""")

# One tree's questions (a learned IF-THEN rule) - explanation
path_steps, path_answer = thoughts["tree_path"]
path_rows = path_steps + [f"=> tree 1 answers: {path_answer}"]
path_body = "".join(f'<div class="term-line" style="--i:{i}; --w:{len(r) + 1}ch">{html.escape(r)}</div>'
                    for i, r in enumerate(path_rows))
st.html(f"""
<div class="ai-box reveal"><span class="unit">Unit 3 + 5 · Learned IF–THEN rules</span>
  <div class="ai-title">🌳 The questions tree 1 asked about your link</div>
  <div class="ai-text">A decision tree is a chain of yes/no questions the model learned from data.
    Following them from the top gives a rule like <i>IF digits in name &gt; 0.5 AND NOT well-known … THEN phishing</i>.</div>
  <div class="terminal"><div class="term-bar"><span></span><span></span><span></span>
    <b>tree_1_path.log</b></div>{path_body}</div>
</div>""")

# Second opinions: neural network, expert system, fuzzy logic
nn_text = (f"<b>{thoughts['nn_chance'] * 100:.1f}%</b> phishing" if thoughts["nn_chance"] is not None
           else "run <code>python neural_network.py</code> first")
expert = thoughts["expert"]
bars = "".join(f'<div class="fz-row"><span>{k}</span><div class="fz-track"><div class="fz-bar {k.lower()}" '
               f'style="width:{v * 100:.0f}%"></div></div><span>{v:.2f}</span></div>'
               for k, v in fuzzy["risk_membership"].items())
st.html(f"""
<div class="ai-grid">
  <div class="ai-box reveal from-left"><span class="unit">Unit 6 · Neural Network</span>
    <div class="ai-title">🧠 Second opinion</div>
    <div class="ai-big">{nn_text}</div>
    <div class="ai-text">A Multilayer Perceptron ({len(FEATURE_NAMES)} → 16 → 8 → 1 neurons) trained with backpropagation.</div>
  </div>
  <div class="ai-box reveal"><span class="unit">Unit 6 · Expert System</span>
    <div class="ai-title">📚 Rule-based verdict</div>
    <div class="ai-big {'bad' if expert['verdict'] == 'PHISHING' else 'good'}">{expert['verdict']}</div>
    <div class="ai-text">{len(expert['forward_trace'])} rules fired. No learning: rules written by a human expert.</div>
  </div>
  <div class="ai-box reveal from-right"><span class="unit">Unit 4 · Fuzzy Logic</span>
    <div class="ai-title">🌫️ Risk {fuzzy['score']:.0f}/100 · {fuzzy['label']}</div>
    {bars}
    <div class="ai-text">Not just yes/no: how much the link belongs to LOW, MEDIUM and HIGH risk.</div>
  </div>
</div>""")

# Forward and backward chaining traces (Units 3 and 4)
def trace_html(title, rows):
    body = "".join(f'<div class="term-line" style="--i:{i}; --w:{len(r) + 1}ch">{html.escape(r)}</div>'
                   for i, r in enumerate(rows))
    return (f'<div class="terminal"><div class="term-bar"><span></span><span></span><span></span>'
            f'<b>{title}</b></div>{body}</div>')

facts_line = ", ".join(expert["facts"]) or "(no starting facts)"
forward_rows = [f"facts: {facts_line}"] + (expert["forward_trace"] or ["no rule matches"]) + [
    f"=> {expert['verdict']}"]
st.html(f"""
<div class="ai-box reveal"><span class="unit">Unit 3 + 4 · Logic &amp; Reasoning</span>
  <div class="ai-title">🔗 How the expert system reasoned</div>
  <div class="ai-text"><b>Forward chaining</b> (facts → goal): start from what we see and fire rules.</div>
  {trace_html("forward_chaining.log", forward_rows)}
  <div class="ai-text" style="margin-top:.8rem"><b>Backward chaining</b> (goal → facts):
    start from "is it PHISHING?" and try to prove it.</div>
  {trace_html("backward_chaining.log", expert["backward_trace"])}
  <div class="ai-text">If nothing proves PHISHING, the system says SAFE <b>by default</b>
    (default / non-monotonic reasoning: the answer can change when new facts appear).</div>
</div>""")

# ------------------------------------------------------------ 4. History
if history:
    st.html(big_title(4, 4, "YOUR CHECKS", "Every link you tested.",
                      "Every URL you checked in this visit. Click a column to sort."))
    with st.container(key="reveal-history"):
        st.dataframe(
            pd.DataFrame(history),
            hide_index=True,
            use_container_width=True,
            column_config={
                "Phishing chance": st.column_config.ProgressColumn(
                    "Phishing chance", format="%.1f%%", min_value=0, max_value=100),
            },
        )
        if st.button("Clear history"):
            st.session_state.history = []
            st.rerun()
