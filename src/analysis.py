"""Population analysis of Form ADV flags for NYC advisers, plus the website cross-check.

Usage: python3 src/analysis.py   (writes results/*.csv and results/*.png, prints a summary)
"""
import glob
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import adv

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"
FLAGS = ["adv_perf", "adv_testimonial", "adv_endorsement", "adv_rating", "adv_hypothetical",
         "adv_predecessor", "personal_trading", "principal_txn", "prop_interest", "disclosures"]
BANDS = [(0, 1, "1 or fewer"), (2, 10, "2-10"), (11, 50, "11-50"), (51, 200, "51-200"), (201, 10**9, "201+")]


def band(n):
    if pd.isna(n):
        return "unknown"
    for lo, hi, lab in BANDS:
        if lo <= n <= hi:
            return lab
    return "unknown"


def marketing_count(t):
    return t[["adv_perf", "adv_testimonial", "adv_endorsement", "adv_rating", "adv_hypothetical"]].sum(axis=1)


def main():
    reg, exm = adv.load("registered"), adv.load("exempt")
    t = adv.firm_table(reg)
    nyc_mask = adv.is_nyc(reg)
    n, rest = t[nyc_mask].copy(), t[~nyc_mask].copy()
    out = {}
    out["registered_total"] = len(t)
    out["registered_nyc"] = len(n)
    out["exempt_total"] = len(exm)
    out["exempt_nyc"] = int(adv.is_nyc(exm).sum())

    cmp = pd.DataFrame({"nyc_pct": n[FLAGS].mean() * 100, "rest_of_us_pct": rest[FLAGS].mean() * 100}).round(1)
    cmp.to_csv(RES / "flags_nyc_vs_rest.csv")

    n["emp_band"] = n["employees"].map(band)
    n["marketing_flags"] = marketing_count(n)
    bands = n.groupby("emp_band").agg(
        firms=("crd", "count"),
        with_private_funds=("private_funds", lambda s: int((s > 0).sum())),
        personal_trading_pct=("personal_trading", lambda s: round(s.mean() * 100, 1)),
        marketing_3plus_pct=("marketing_flags", lambda s: round((s >= 3).mean() * 100, 1)),
        median_raum_usd_m=("raum", lambda s: round(s.median() / 1e6, 0)),
    ).reindex([b[2] for b in BANDS] + ["unknown"]).dropna(how="all")
    bands.to_csv(RES / "nyc_by_employee_band.csv")

    # Internal consistency inside the ADV itself
    inc = {
        "perf_N_but_hypothetical_Y": int(((~n.adv_perf) & n.adv_hypothetical).sum()),
        "perf_N_but_predecessor_Y": int(((~n.adv_perf) & n.adv_predecessor).sum()),
        "no_marketing_flags_but_private_funds_gt0": int(((marketing_count(n) == 0) & (n.private_funds > 0)).sum()),
    }
    pd.Series(inc).to_csv(RES / "adv_internal_checks.csv", header=["firms"])

    # NYC firms that fit a conflict-screening plus marketing-review workload
    heavy = n[(n.personal_trading) & (marketing_count(n) >= 3) & (n.employees >= 11)]
    out["nyc_heavy_workload"] = len(heavy)
    out["nyc_personal_trading"] = int(n.personal_trading.sum())
    out["nyc_marketing_3plus"] = int((n.marketing_flags >= 3).sum())
    out["nyc_with_website"] = int(n.website.notna().sum())
    out["nyc_with_disclosures"] = int(n.disclosures.sum())

    # Website cross-check
    files = sorted(glob.glob(str(RES / "batches" / "*.csv")))
    if files:
        s = pd.concat([pd.read_csv(f) for f in files])
        out["sites_attempted"] = len(s)
        ok = s[(s.status == "ok") & (s.pages > 0)].merge(t, on="crd")
        out["sites_read"] = len(ok)
        rows = []
        for topic, col in [("testimonial", "adv_testimonial"), ("rating", "adv_rating"),
                           ("performance", "adv_perf"), ("hypothetical", "adv_hypothetical")]:
            sc = f"{topic}_snippet"
            hit = ok[sc].notna() if sc in ok else pd.Series(False, index=ok.index)
            rows.append({"topic": topic, "sites_with_text_hit": int(hit.sum()),
                         "adv_says_yes_among_hits": int(ok[hit][col].sum()),
                         "adv_says_no_among_hits": int((~ok[hit][col]).sum()),
                         "adv_yes_overall_in_read_sample": int(ok[col].sum())})
        pd.DataFrame(rows).to_csv(RES / "site_vs_adv.csv", index=False)
        keep = ["crd", "status", "pages"] + [c for c in s.columns if c.endswith("_snippet")]
        flags = s[["crd", "status", "pages"]].copy()
        for tp in ["testimonial", "rating", "performance", "hypothetical"]:
            flags[f"site_{tp}"] = s[f"{tp}_snippet"].notna() if f"{tp}_snippet" in s else False
        flags.to_csv(RES / "site_flags_by_crd.csv", index=False)

    # Chart
    fig, ax = plt.subplots(figsize=(7, 3.8))
    labs = ["adv_perf", "adv_hypothetical", "adv_endorsement", "adv_rating", "adv_testimonial", "personal_trading"]
    names = ["Performance", "Hypothetical perf.", "Endorsements", "3rd-party ratings", "Testimonials", "Personal trading (8.A.2)"]
    x = range(len(labs))
    ax.barh([i + 0.2 for i in x], cmp.loc[labs, "nyc_pct"], 0.4, label="NYC", color="#1f4e79")
    ax.barh([i - 0.2 for i in x], cmp.loc[labs, "rest_of_us_pct"], 0.4, label="Rest of US", color="#9aa5b1")
    ax.set_yticks(list(x)); ax.set_yticklabels(names); ax.invert_yaxis()
    ax.set_xlabel("% of SEC-registered advisers answering Yes (Form ADV, Dec 2026 roster)")
    ax.legend(frameon=False); ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(RES / "adv_flags_nyc_vs_rest.png", dpi=150)

    pd.Series(out).to_csv(RES / "summary.csv", header=["value"])
    print(pd.Series(out).to_string()); print(cmp); print(bands); print(pd.Series(inc))
    if files:
        print(pd.read_csv(RES / "site_vs_adv.csv"))


if __name__ == "__main__":
    main()
