# app.py
# The start of the web app. Run it with:  streamlit run app.py
# This file makes the parts that every page has: the look, the background, the menu and the last banner.
# The pages themselves are in the folder web_pages/ (one file per page).
# The look and the animations are in style.css.

import glob
import os
import random
import sys

import streamlit as st

# After an update of the website the server can still have the old code and the old models in memory.
# If a file is newer than what we loaded, we forget everything, so the lines below read the new files.
newest = str(max(os.path.getmtime(file) for file in glob.glob("*.py") + glob.glob("*.pkl")))
if os.environ.get("LOADED_FILES") != newest:
    os.environ["LOADED_FILES"] = newest         # the server remembers this for all visitors
    for file in glob.glob("*.py"):
        sys.modules.pop(file[:-3], None)        # "team.py" -> forget the module "team"
    st.cache_resource.clear()
    st.cache_data.clear()

from site_data import missing_file
from text_effects import typing

st.set_page_config(page_title="Phishing Link Detector", page_icon="🔒", layout="centered")

# Load our CSS file (colours, cards, scroll animations).
with open("style.css", encoding="utf-8") as css_file:
    st.markdown(f"<style>{css_file.read()}</style>", unsafe_allow_html=True)

# Stop early if a model has not been trained yet.
missing = missing_file()
if missing:
    st.error(f"{missing[0]} not found. Please run `python {missing[1]}` first.")
    st.stop()

# Remember things between clicks and between pages (Streamlit runs the files again on every click).
if "checked_url" not in st.session_state:
    st.session_state.checked_url = ""       # the last link the user checked
    st.session_state.checked = False        # did the user click Check already?
    st.session_state.history = []

# ---------------------------------------------------------------- 1. Background
# Green "code rain" for the background: 24 columns of 0s and 1s that fall down.
# A fixed seed makes the columns look the same every time (it is only decoration).
rain_maker = random.Random(7)
code_rain = "".join(
    f'<span class="rain" style="left:{i * 4.2:.1f}%; animation-duration:{7 + i % 6}s; '
    f'animation-delay:-{i % 5}s">{"".join(rain_maker.choice("01") for _ in range(45))}</span>'
    for i in range(24)
)
# Phones cannot draw the moving hacker fast enough, so they get the same hacker as ready pictures in 3 colours.
# On a computer these parts are hidden (see "Phones and tablets" in style.css).
colours = '<i class="green"></i><i class="yellow"></i><i class="red"></i>'
phone_hacker = (f'<div class="body">{colours}</div><div class="face"><div class="code-lines">{colours}</div>'
                f'<div class="code-lines back">{colours}</div></div>')
st.html(f'<div class="bg">{code_rain}<div class="hacker">{phone_hacker}</div><div class="scanlines"></div></div>')

# ---------------------------------------------------------------- 2. Menu
home = st.Page("web_pages/home.py", title="Home", default=True)
pages = [
    home,
    st.Page("web_pages/full_scan.py", title="Full scan", url_path="full-scan"),
    st.Page("web_pages/ai_concepts.py", title="AI concepts", url_path="ai-concepts"),
    st.Page("web_pages/code_and_data.py", title="Code", url_path="code"),
    st.Page("web_pages/report.py", title="Report", url_path="report"),
]
current = st.navigation(pages, position="hidden")      # hidden: we draw our own menu
with st.container(key="menu", horizontal=True, gap=None):
    for page in pages:
        is_open = page.title == current.title
        # The open page gets a box with another key, so style.css can colour it.
        with st.container(key=f"menu-{'open' if is_open else page.url_path or 'home'}", width="content"):
            st.page_link(page)

# Streamlit keeps the scroll position when another page opens. This one line of JavaScript goes back to the top.
# The browser only runs it when the text changes, so when the page name is a new one (not after every click).
st.html(f"<script>/* {current.title} */ document.querySelector('.stMain').scrollTop = 0;</script>", unsafe_allow_javascript=True)

# ---------------------------------------------------------------- 3. The page
current.run()

# ---------------------------------------------------------------- 4. Last banner (not on Home: the check is already there)
# The small squares in the background light up under the mouse.
if current.title != "Home":
    with st.container(key="last-banner", gap=None):
        st.html(f"""
        <div class="last-banner">
          <div class="cells">{"<i></i>" * 72}</div>
          <div class="final-box">
            <div class="final-small">It only reads the text of the link</div>
            <div class="final-title" role="heading" aria-level="2" aria-label="Got a strange link? Scan it before you click.">Got a strange link?<br>
              {typing(["Scan it", "Check it", "Test it"])}<br>before you click.</div>
          </div>
        </div>""")
        st.page_link(home, label="Scan a link now")

st.html('<div class="footer">🎓 Student project · The model only reads the URL text, '
        'not the real website. Always be careful with links, even if they show Safe.</div>')
