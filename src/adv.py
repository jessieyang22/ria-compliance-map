"""Load SEC Form ADV roster data and build per-firm flags.

Column codes are the Form ADV Part 1A item numbers used in the SEC FOIA CSV.
Item 5.L (marketing): (a) performance results, (b) specific advice, (c) testimonials,
(d) endorsements, (e) third-party ratings, (2) compensation for c/d/e, (3) hypothetical
performance, (4) predecessor performance.
Item 8.A(2): firm or related person trades for itself securities it also recommends to clients.
"""
from pathlib import Path
import pandas as pd

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"
REGISTERED = "IA_SEC_-_FIRM_ROSTER_FOIA_DOWNLOAD_-_34704197.CSV"
EXEMPT = "IA_SEC_-_FIRM_ROSTER_FOIA_DOWNLOAD_-_34704196.CSV"

NYC_CITIES = {"NEW YORK", "NEW YORK CITY", "NYC", "BROOKLYN", "QUEENS", "BRONX", "STATEN ISLAND"}
SOCIAL = ("linkedin.", "spotify.", "podbean.", "facebook.", "twitter.", "x.com", "youtube.",
          "instagram.", "apple.com", "medium.com", "substack.")


def is_yes(v):
    return str(v).strip().upper() == "Y"


def to_num(v):
    try:
        return float(str(v).replace(",", "").strip())
    except ValueError:
        return float("nan")


def load(kind="registered"):
    f = RAW / (REGISTERED if kind == "registered" else EXEMPT)
    return pd.read_csv(f, encoding="latin-1", low_memory=False)


def is_nyc(df):
    city = df["Main Office City"].fillna("").str.upper().str.strip()
    return (df["Main Office State"] == "NY") & city.isin(NYC_CITIES)


def clean_url(u):
    """Return a fetchable https URL or None (skips social and podcast links)."""
    if not isinstance(u, str) or not u.strip():
        return None
    u = u.strip()
    if " " in u:
        u = u.split()[0]
    low = u.lower()
    if any(s in low for s in SOCIAL):
        return None
    if not low.startswith("http"):
        u = "https://" + u
    return u


def firm_table(df):
    out = pd.DataFrame({
        "crd": df["Organization CRD#"],
        "name": df["Primary Business Name"],
        "city": df["Main Office City"],
        "state": df["Main Office State"],
        "website": df["Website Address"].map(clean_url),
        "employees": df["5A"].map(to_num),
        "clients_total": df["5C(1)"].map(to_num),
        "raum": df["5F(2)(c)"].map(to_num),
        "private_funds": df["Count of Private Funds - 7B(1)"].map(to_num),
        "hedge_funds": df["Total number of Hedge funds"].map(to_num),
        "pf_gross_assets": df["Total Gross Assets of Private Funds"].map(to_num),
        "adv_perf": df["5L(1)(a)"].map(is_yes),
        "adv_advice": df["5L(1)(b)"].map(is_yes),
        "adv_testimonial": df["5L(1)(c)"].map(is_yes),
        "adv_endorsement": df["5L(1)(d)"].map(is_yes),
        "adv_rating": df["5L(1)(e)"].map(is_yes),
        "adv_hypothetical": df["5L(3)"].map(is_yes),
        "adv_predecessor": df["5L(4)"].map(is_yes),
        "personal_trading": df["8A(2)"].map(is_yes),
        "principal_txn": df["8A(1)"].map(is_yes),
        "prop_interest": df["8A(3)"].map(is_yes),
        "disclosures": df["11"].map(is_yes),
        "pc_ia_affil": df["Count of IA Affiliates"].map(to_num),
    })
    return out
