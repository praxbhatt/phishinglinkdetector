# check_link.py
# Checks if the text the user typed is a link at all, BEFORE the AI looks at it.
#
# Why we need this: the model turns ANY text into numbers and gives an answer.
# So for "x" it said "Safe", which means nothing. Now the app asks for a real link instead.
#
# A real link has a website name like google.com, or an IP address like 192.168.1.1.
# This file only looks at the shape of the text. It does not say if the link is safe.

from features import IP_PATTERN, split_url

ASK_AGAIN = "This is not a link. Please type a real link, like https://example.com"


def is_website_name(name):
    """True for 'google.com' or '192.168.1.1'. False for 'x', 'hello' or '1.5'."""
    if IP_PATTERN.match(name):
        return all(int(number) <= 255 for number in name.split("."))

    parts = name.removesuffix(".").split(".")
    if len(parts) < 2:                                      # no dot: "hello"
        return False
    for part in parts:
        if part == "" or len(part) > 63:                    # empty part: "a..com"
            return False
        # Letters, digits, - and _ are fine. ord > 127 allows other languages, like Hindi.
        if not all(ch.isalnum() or ch in "-_" or ord(ch) > 127 for ch in part):
            return False
    ending = parts[-1]
    return len(ending) >= 2 and not ending.isdigit()        # "1.5" is a number, not a website


def link_problem(text):
    """Return a message for the user if the text is not a link, or None if it is fine."""
    text = text.strip()
    if text == "":
        return "Please type a link first."
    if any(ch.isspace() for ch in text):
        return "A link has no spaces in it. Please type one real link, like https://example.com"

    scheme, host, path = split_url(text)                    # split_url is in features.py
    if scheme not in ("http", "https"):
        return "Please type a link that starts with http:// or https://"
    if "@" in host and "://" not in text and path == "":
        return "This looks like an email address, not a link. Please type a real link, like https://example.com"

    # Remove "user@" and ":port". The website is what comes after the last @.
    name = host.split("@")[-1].split(":")[0]
    return None if is_website_name(name) else ASK_AGAIN


# Quick test: python check_link.py
if __name__ == "__main__":
    not_links = ["", "x", "hello world", "123", "1.5", "https://", "a..com", "999.1.1.1", "me@gmail.com",
                 "javascript:alert(1)", "ftp://example.com"]
    links = ["google.com", "https://www.linkedin.com/feed/", "http://192.168.1.1/login@bank",
             "http://google.com@evil.com/login", "example.com:8080/a", "https://पेटीएम.भारत"]
    for test_text in not_links + links:
        print(f"{test_text!r:40} -> {link_problem(test_text) or 'ok, this is a link'}")
    assert all(link_problem(t) for t in not_links), "a text that is not a link was accepted"
    assert not any(link_problem(t) for t in links), "a real link was refused"
    print("All tests passed")
