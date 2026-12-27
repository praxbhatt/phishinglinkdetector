# home.py
# The first page: only what a visitor needs. Paste a link, click Check, see Safe or Phishing.
# Everything else is on the other pages.

import html
import time

import streamlit as st

from check_link import link_problem
from features import FEATURE_NAMES
from site_data import FEATURE_INFO, get_agent, get_model, load_report, shown_value
from test_links import exam, hide_link, load_test_links
from text_effects import big_title, dot_timeline, letters, moving_strip, scramble, typing

saved = get_model()
model = saved["model"]
team = load_report("team")["team"]                             # both models together, as the app uses them
accuracy = team["accuracy"] * 100

EXAMPLES = {
    "Safe links": ["https://www.linkedin.com/feed/", "https://github.com/scikit-learn/scikit-learn"],
    "Phishing links (never open them)": [
        "https://paypa1.com/login",              # the number 1 in place of the letter l
        "http://192.168.1.1/login@bank",         # numbers in place of a name
        "https://usps.com-trackvfa.top/us",      # looks like usps.com, but belongs to com-trackvfa.top
        "https://yahooimail.weebly.com/",        # copies Yahoo on a free website builder
    ],
}

# Streamlit forgets the text box when another page is open, so we put the last link back.
if "url" not in st.session_state:
    st.session_state.url = st.session_state.checked_url


def check_url():
    """Runs when the user clicks Check: remember the link for this page and for the Full scan page."""
    st.session_state.checked_url = st.session_state.url.strip()
    st.session_state.checked = True
    st.session_state.go_to_answer = True


def use_example(example):
    """Put an example URL in the box and check it right away."""
    st.session_state.url = example
    check_url()


def run_test(label):
    """Take 10 links of one kind (0 = safe, 1 = phishing) by chance, and ask the AI about each one."""
    links = load_test_links()
    ten = links[links["label"] == label].sample(10)
    st.session_state.test = exam(model, get_agent().text_model, ten)


@st.cache_data(max_entries=100)
def quick_scan(link):
    """The votes of the trees and the answer for one link (for the small pictures in part 4)."""
    _, thoughts, action = get_agent().run(link)
    return [int(vote) for vote in thoughts["tree_votes"]], "Phishing" if action["is_phishing"] else "Safe"


# Three arrows that point down, one after another (style.css moves them).
ARROWS = '<span class="arrows"><i></i><i></i><i></i></span>'

# ---------------------------------------------------------------- 1. Hero
st.html(dot_timeline(["Start", "Check", "Test", "More"]))
st.html(f"""
<div class="hero" id="part-0">
  <div class="hero-bar">
    <div class="brand"><div class="brand-big">PHISH<span>GUARD</span></div>
      <div class="brand-small">&gt; scan before you click<span class="cursor">_</span></div></div>
    <div class="hero-actions"><span class="badge-round">&gt;_</span>
      <a class="pill" href="#part-1" aria-label="Scan a link now"><span class="dot"></span>{letters("Scan a link now")}</a></div>
  </div>
  <div class="hero-title" role="heading" aria-level="1" aria-label="Is this link safe, or is it phishing?">Is this link<br>
    {typing(["safe", "real", "trusted"])}<br>or is it <span class="hl bad glitch" data-text="phishing">phishing</span>?</div>
  <div class="hero-sub">Paste any link. One AI model checks {len(FEATURE_NAMES)} clues, another one reads
  the letters, and together they tell you the answer with a confidence score.</div>
  <div class="stats">
    <div class="stat"><div class="stat-value"><span class="count" style="--target:{int(accuracy)}"></span>.{int(round(accuracy % 1 * 100)):02d}%</div>
      <div class="stat-label">accuracy on websites it never saw</div></div>
    <div class="stat"><div class="stat-value"><span class="count" style="--target:{saved['total_urls']}"></span></div>
      <div class="stat-label">real URLs learned from</div></div>
    <div class="stat"><div class="stat-value"><span class="count" style="--target:{len(FEATURE_NAMES)}"></span></div>
      <div class="stat-label">clues checked per URL</div></div>
  </div>
  <a class="scroll-hint" href="#part-1">Check your link below {ARROWS}</a>
</div>
""")

# Short facts for the moving strip. The numbers come from the trained models, not typed by hand.
strip = moving_strip([f"{model.n_estimators} trees vote", f"{len(FEATURE_NAMES)} clues checked", "every letter read",
                      f"{saved['total_urls']:,} real links", "2 models, 1 answer", "your link is never opened"])
st.html(strip)

# ---------------------------------------------------------------- 2. Check a URL
# The most important part of the website. Yellow means "click here", and only this part (and the way to it) is yellow.
with st.container(key="scanner"):
    st.html(big_title(1, 3, "CHECK A LINK", "Paste a link. See what it hides.", "Type a URL, or tap an example below."))
    st.html(f'<div class="paste-here">{ARROWS} Paste your link here {ARROWS}</div>')
    st.text_input("URL", key="url", placeholder="https://example.com", label_visibility="collapsed",
                  on_change=check_url)
    st.button("Check", type="primary", on_click=check_url, use_container_width=True)

with st.container(key="reveal-check"):
    for group, examples in EXAMPLES.items():
        st.html(f'<div class="group-name">{group}</div>')
        example_columns = st.columns(2)
        for i, example in enumerate(examples):
            example_columns[i % 2].button(example, key=f"ex-{example}", on_click=use_example, args=(example,),
                                          use_container_width=True)

url = st.session_state.checked_url

# Is it a link at all? If not, ask again and do not run the AI (see check_link.py).
problem = link_problem(url)

if st.session_state.checked and problem:
    st.warning(problem)

if st.session_state.checked and not problem:
    # One full INTELLIGENT AGENT cycle: perceive -> think -> act (see agent.py)
    percept, thoughts, action = get_agent().run(url)
    is_phishing = action["is_phishing"]
    confidence = action["confidence"]
    flags = thoughts["signs"]

    # Save this check in the history (newest first, no repeats in a row).
    if not st.session_state.history or st.session_state.history[0]["URL"] != url:
        st.session_state.history.insert(0, {
            "URL": url,
            "Result": "Phishing" if is_phishing else "Safe",
            "Phishing chance": round(thoughts["chance"] * 100, 1),
            "Warning signs": len(flags),
        })

    # The answer, and the warning signs as the short reason
    kind = "phishing" if is_phishing else "safe"
    colour = "var(--bad)" if is_phishing else "var(--good)"
    word = "⚠️ Phishing" if is_phishing else "✅ Safe"
    signs = "".join(f'<span class="chip">{FEATURE_INFO[name][0]} {FEATURE_INFO[name][1]}: '
                    f'{shown_value(name, percept["values"][name])}</span>' for name in flags)
    st.html(f"""
    <div class="result {kind}">
      <div class="gauge" style="--target:{confidence:.1f}; --color:{colour}">
        <div class="gauge-inner"><div><div class="gauge-num">{confidence:.1f}%</div>
        <div class="gauge-label">confidence</div></div></div>
      </div>
      <div style="flex:1 1 260px">
        <div class="verdict {kind}" aria-label="{word}">{scramble(word, start="now")}</div>
        <div class="result-url">{html.escape(url)}</div>
        <div>{action["advice"]}</div>
        <div class="why">Warning signs: {len(flags)} of {len(FEATURE_NAMES)}</div>
        {signs}
      </div>
    </div>
    """)
    with st.container(key="go-scan"):
        st.page_link("web_pages/full_scan.py", label="Why this answer? Full scan →")

# On a phone the answer is below the examples, so nobody would see it. After a new check, this line scrolls to it.
# The time makes the text new, because the browser only runs a script again when its text changes.
if st.session_state.pop("go_to_answer", False):
    st.html(f"<script>/* {time.time()} */ setTimeout(() => document.querySelector('.result, .stAlert')"
            "?.scrollIntoView({block: 'center', behavior: 'smooth'}), 150);</script>", unsafe_allow_javascript=True)

# ---------------------------------------------------------------- 3. Test the AI
st.html(big_title(2, 3, "TEST THE AI", "Does it really work?",
                  "Real links from websites the AI never saw while it learned. We know the right answers, so you can "
                  "count its mistakes. Every click picks 10 links by chance."))
with st.container(key="reveal-test"):
    left, right = st.columns(2)
    left.button("Test 10 phishing links", on_click=run_test, args=(1,), use_container_width=True)
    right.button("Test 10 safe links", on_click=run_test, args=(0,), use_container_width=True)

if "test" in st.session_state:
    test = st.session_state.test
    rows = ""
    for link in test.itertuples():
        answer = f"Phishing {link.chance * 100:.0f}%" if link.chance >= 0.5 else f"Safe {(1 - link.chance) * 100:.0f}%"
        mark, kind = ("✓", "ok") if link.correct else ("✗", "wrong")
        rows += (f'<div class="test-row {kind}"><b>{mark}</b><span>{html.escape(hide_link(link.url))}</span>'
                 f'<em>{answer}</em></div>')
    st.html(f"""
    <div class="test-box">
      <div class="test-score">{test["correct"].sum()} of {len(test)} correct</div>
      <div class="ai-text">These 10 links are really <b>{"phishing" if test["label"].iloc[0] == 1 else "safe"}</b>.
        This is what the AI said:</div>
      {rows}
      <div class="ai-text">10 links are a small test. In the big test with {sum(map(sum, team["confusion_matrix"])):,} links it caught
        {team["caught"] * 100:.1f}% of the phishing links and wrongly flagged {team["false_alarms"] * 100:.1f}% of the
        safe ones. We write hxxp in place of http, so nobody opens a bad link by mistake.</div>
    </div>
    """)

# ---------------------------------------------------------------- 4. The way to the other pages
st.html(big_title(3, 3, "MORE", "Want to know more?", "Each part of the project has its own page."))
# A small picture for each box (style.css shows it on phones). Everything in it is real: the votes, the answers, the code, the numbers.
shown_link = url if st.session_state.checked and not problem else "https://paypa1.com/login"
votes, answer = quick_scan(shown_link)
vote_picture = (f'<div class="tile-link">{html.escape(hide_link(shown_link) if answer == "Phishing" else shown_link)}</div><div class="tile-votes">'
                + "".join(f'<i class="{"p" if vote else "s"}"></i>' for vote in votes) + "</div>")
twins = ""
for name, shown in [("paypal.com", "paypal.com"), ("paypa1.com", "paypa<u>1</u>.com")]:       # only one sign is different
    twin_answer = quick_scan("https://" + name)[1]
    twins += f'<div class="twin {twin_answer.lower()}"><span>{shown}</span><b>{twin_answer}</b></div>'
code_picture = "<pre><b>def</b> train_forest(X, y):\n    <em>...</em>\n    model.<b>fit</b>(X, y)\n    <b>return</b> model</pre>"
top_clues = sorted(saved["feature_importance"].values(), reverse=True)[:9]
bar_picture = (f'<div class="tile-number">{accuracy:.2f}%</div><div class="tile-bars">'
               + "".join(f'<i style="height:{score / top_clues[0] * 100:.0f}%"></i>' for score in top_clues) + "</div>")

# page, name, a question that makes people curious (phones), text, picture (phones)
TILES = [
    ("web_pages/full_scan.py", "Full scan", "What gave it away?",
     "Your link in detail: all the clues, the vote of every tree, and the reason for the answer.", vote_picture),
    ("web_pages/ai_concepts.py", "AI concepts", "Can you fool the AI?",
     "How the AI works, unit by unit. With a pretend link to play with.", twins),
    ("web_pages/code_and_data.py", "Code", "Train it yourself.",
     "All links and where they come from, how the models were trained, and a button to train one yourself.", code_picture),
    ("web_pages/report.py", "Report", "Is it really this good?",
     "The test results, the data, and the proof for every number.", bar_picture),
]
for i, (column, (page, name, question, text, picture)) in enumerate(zip(st.columns(2) + st.columns(2), TILES)):
    with column.container(key=f"tile-{i}", height="stretch"):
        st.html(f'<div class="tile-picture" aria-hidden="true">{picture}</div><div class="ai-title">{name}</div>'
                f'<div class="tile-question">{question}</div><div class="ai-text">{text}</div>')
        st.page_link(page, label="Open →")
