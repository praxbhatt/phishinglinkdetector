# text_effects.py
# Makes the HTML for the animated texts of the website (titles, typing words, moving strip).
# This file only prepares the letters. The movement itself is plain CSS, in style.css.

import html

SECTIONS = 6    # the website has 6 numbered sections: [N.01/06] ... [N.06/06]


def letters(text):
    """Put every letter in its own <span>. --i is its place in the text, so style.css can
    animate the letters one after another. Words with emojis stay whole."""
    parts, i = [], 0
    for word in text.split(" "):
        if word.isascii():
            parts.append("".join(f'<span class="l" style="--i:{i + n}">{html.escape(letter)}</span>'
                                 for n, letter in enumerate(word)))
        else:
            parts.append(html.escape(word))
        i += len(word) + 1
    return " ".join(parts)


def scramble(text, start="on-scroll"):
    """A text that "decodes" itself: random signs turn into the real letters.
    start="on-scroll": when you scroll to it. start="now": right away."""
    return f'<span class="scramble {start}" aria-hidden="true">{letters(text)}</span>'


def big_title(number, label, text, sub, anchor=""):
    """The title of a section: a small line like [N.01/06] - > CHECK A LINK, and the big text under it.
    aria-label gives screen readers the normal text instead of single letters."""
    anchor = f' id="{anchor}"' if anchor else ""
    return (f'<div class="heading"{anchor}>'
            f'<div class="eyebrow"><span>[N.<b>{number:02d}</b>/{SECTIONS:02d}]</span><i></i>'
            f'<span>&gt; {html.escape(label)}</span><i></i></div>'
            f'<div class="section-title" role="heading" aria-level="2" aria-label="{html.escape(text)}">{scramble(text)}</div>'
            f'<div class="section-sub reveal">{sub}</div></div>')


def small_title(text, sub):
    """The title of a part inside a section."""
    return (f'<div class="ai-title small-title" role="heading" aria-level="3" aria-label="{html.escape(text)}">{scramble(text)}</div>'
            f'<div class="section-sub reveal">{sub}</div>')


def typing(words):
    """Words that are typed, deleted and typed again inside [ brackets ]. style.css has time for exactly 3 words."""
    longest = max(len(word) for word in words)
    spans = "".join(f'<span class="word" style="--n:{len(word)}; --i:{i}">{html.escape(word)}</span>'
                    for i, word in enumerate(words))
    return f'<span class="typing" aria-hidden="true">[<span class="words" style="--longest:{longest}">{spans}</span>]</span>'


def moving_strip(facts):
    """A strip of short facts that moves to the left forever. The facts are in it twice,
    so the second copy follows the first one without a gap."""
    row = "".join(f"<span>[ {html.escape(fact)} ]</span><i>//</i>" for fact in facts)
    return f'<div class="strip"><div class="strip-move"><div>{row}</div><div aria-hidden="true">{row}</div></div></div>'


if __name__ == "__main__":
    # A small test: the letters must still spell the text, and emojis must stay whole.
    assert letters("Hi").count('class="l"') == 2
    assert "🌫️" in letters("🌫️ Fuzzy logic")
    assert "&lt;" in letters("a < b")
    print("All tests passed")
    print(big_title(1, "CHECK A LINK", "Hi you", "Type a URL."))
