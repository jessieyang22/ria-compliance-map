"""Fetch each adviser's public homepage (plus a few same-site pages) and flag Marketing Rule topics.

Polite: honors robots.txt, 10 s timeout, one host per worker, generic User-Agent.
Usage: python3 src/site_check.py START COUNT   (or: domains START COUNT)
"""
import concurrent.futures as cf
import json
import re
import sys
import urllib.robotparser
from pathlib import Path
from urllib.parse import urljoin, urlparse

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import adv
import signals

UA = "research-bot admin@example.com"
ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "data" / "cache"
OUT = ROOT / "results" / "site_signals.csv"
LINK_HINT = re.compile(r"about|news|press|insight|perform|track|team|award|recogni|result|strateg|why|media|philosoph|invest", re.I)
MAX_PAGES = 6


def allowed(url):
    try:
        rp = urllib.robotparser.RobotFileParser()
        base = f"{urlparse(url).scheme}://{urlparse(url).netloc}"
        r = requests.get(base + "/robots.txt", headers={"User-Agent": UA}, timeout=6)
        if r.status_code != 200:
            return True
        rp.parse(r.text.splitlines())
        return rp.can_fetch(UA, url)
    except Exception:
        return True


def get(url):
    r = requests.get(url, headers={"User-Agent": UA}, timeout=10)
    ct = r.headers.get("content-type", "")
    if r.status_code != 200 or "html" not in ct:
        return None
    return r.text[:600_000]


def pick_links(base, links):
    host = urlparse(base).netloc.replace("www.", "")
    seen, out = set(), []
    for l in links:
        u = urljoin(base, l.split("#")[0])
        p = urlparse(u)
        if p.scheme not in ("http", "https") or p.netloc.replace("www.", "") != host:
            continue
        if re.search(r"\.(pdf|jpg|png|zip|docx?|xlsx?)$", p.path, re.I) or u in seen or u.rstrip("/") == base.rstrip("/"):
            continue
        if LINK_HINT.search(p.path):
            seen.add(u)
            out.append(u)
    return out[: MAX_PAGES - 1]


def check_firm(row):
    crd, url = row["crd"], row["website"]
    rec = {"crd": crd, "url": url, "status": "ok", "pages": 0}
    try:
        if not allowed(url):
            rec["status"] = "robots"
            return rec
        html = get(url)
        if html is None:
            rec["status"] = "no_html"
            return rec
        text, links = signals.html_to_text(html)
        pages = [(url, text)]
        for u in pick_links(url, links):
            try:
                h = get(u)
            except Exception:
                continue
            if h:
                pages.append((u, signals.html_to_text(h)[0]))
        rec["pages"] = len(pages)
        for page_url, t in pages:
            for topic, snip in signals.detect(t).items():
                if f"{topic}_snippet" not in rec:
                    rec[f"{topic}_snippet"] = snip
                    rec[f"{topic}_url"] = page_url
    except Exception as e:
        rec["status"] = "error:" + type(e).__name__
    return rec


def sample_firms(n=150):
    d = adv.load()
    t = adv.firm_table(d[adv.is_nyc(d)])
    t = t[t["website"].notna()].drop_duplicates("website")
    return t.sample(min(n, len(t)), random_state=7)


def domain(url):
    return urlparse(url).netloc.lower().replace("www.", "")


def main(start=0, count=50, total=150):
    """Check firms [start, start+count) of the fixed random sample. Writes results/batches/."""
    t = sample_firms(total).iloc[start:start + count]
    rows = t.to_dict("records")
    recs = []
    with cf.ThreadPoolExecutor(16) as ex:
        for i, r in enumerate(ex.map(check_firm, rows), 1):
            recs.append(r)
            if i % 100 == 0:
                print(i, len(rows), flush=True)
    (ROOT / "results" / "batches").mkdir(exist_ok=True)
    out = ROOT / "results" / "batches" / f"site_signals_{start}.csv"
    pd.DataFrame(recs).to_csv(out, index=False)
    print("wrote", out, len(recs))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "domains":
        a, b = int(sys.argv[2]), int(sys.argv[3])
        for u in sample_firms().iloc[a:a + b]["website"]:
            print(domain(u))
    else:
        main(int(sys.argv[1]), int(sys.argv[2]))
