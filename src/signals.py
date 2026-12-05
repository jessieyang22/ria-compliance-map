"""Rule-based detectors for Marketing Rule topics in website text.

These are first-pass flags for a human reviewer, not legal conclusions.
"""
import re
from html.parser import HTMLParser

PATTERNS = {
    "testimonial": [
        r"\btestimonials?\b",
        r"\bwhat (?:our )?(?:clients|investors|customers) (?:are )?say(?:ing)?\b",
        r"\bclient (?:reviews?|stories|success stories)\b",
        r"\b(?:5|five)[- ]star (?:review|rating)s?\b",
    ],
    "rating": [
        r"\bfive star (?:wealth manager|professional)\b",
        r"\bforbes[^.]{0,40}(?:best|top|ranked|list)\b",
        r"\bbarron'?s[^.]{0,40}(?:top|ranked|ranking|list)\b",
        r"\b(?:top|best)[- ](?:\d+ )?(?:wealth |financial |investment )?(?:advisors?|advisers?|managers?|firms?|hedge funds?)\b",
        r"\baward[- ]winning\b",
        r"\b(?:ranked|rated|named) (?:#?\d+|as (?:a )?top|among|one of the)\b",
        r"\bmorningstar (?:rating|\d[- ]star|gold|silver|bronze)\b",
        r"\b(?:hedge fund|institutional investor) (?:award|rankings?)\b",
    ],
    "performance": [
        r"\b(?:net|gross) irr\b",
        r"\bannuali[sz]ed (?:net |gross )?returns?\b",
        r"\bsince inception\b[^.]{0,80}\d+(?:\.\d+)?\s?%",
        r"\breturn(?:ed|s)? (?:of )?\d+(?:\.\d+)?\s?%",
        r"\b\d+(?:\.\d+)?\s?%\s(?:net|gross|annual(?:ized)?) (?:return|irr)\b",
        r"\btrack record\b[^.]{0,80}\d+(?:\.\d+)?\s?%",
    ],
    "hypothetical": [
        r"\bhypothetical\b",
        r"\bback-?test(?:ed|ing)?\b",
        r"\bpro forma (?:performance|returns?)\b",
        r"\bprojected returns?\b",
        r"\btarget(?:ed)? (?:net )?(?:irr|returns?)\b",
    ],
}
COMPILED = {k: [re.compile(p, re.I) for p in v] for k, v in PATTERNS.items()}

ADV_FIELD = {
    "testimonial": "adv_testimonial",
    "rating": "adv_rating",
    "performance": "adv_perf",
    "hypothetical": "adv_hypothetical",
}


class _Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts, self.links, self._skip = [], [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript", "svg"):
            self._skip += 1
        if tag == "a":
            for k, v in attrs:
                if k == "href" and v:
                    self.links.append(v)

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "svg") and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if not self._skip and data.strip():
            self.parts.append(data.strip())


def html_to_text(html):
    p = _Text()
    try:
        p.feed(html)
    except Exception:
        pass
    return " ".join(p.parts), p.links


def detect(text):
    """Return {topic: first matching snippet} for topics found in the text."""
    found = {}
    for topic, regs in COMPILED.items():
        for r in regs:
            m = r.search(text)
            if m:
                a, b = max(0, m.start() - 60), min(len(text), m.end() + 60)
                found[topic] = text[a:b].replace("\n", " ")
                break
    return found
