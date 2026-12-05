# ria-compliance-map

Reads the SEC's public Form ADV roster, maps the compliance workload of New York City investment advisers, and cross-checks a sample of their websites against what they told the SEC about marketing.

It is an independent side project built as a small proxy for the problem [Greenboard](https://www.greenboard.com) works on. It is not affiliated with Greenboard. It uses public data only: no paid APIs, no logins, no scraping behind logins.

## What Greenboard does

Greenboard (New York City, YC W24) sells compliance software for registered investment advisers, fintechs, private funds and hedge funds. Its YC page describes one platform that replaces separate tools for communications archiving, compliance program management and trade conflict screening. Press coverage describes a $4.5M seed in 2024 and a $15.5M Series A in May 2026, both led by Base10 Partners, and lists marketing review among the product areas. The founders are Dave Feldman (CEO) and Edward Schembor (CTO).

Sources: [greenboard.com](https://www.greenboard.com), [ycombinator.com/companies/greenboard](https://www.ycombinator.com/companies/greenboard), [CityBiz seed article](https://www.citybiz.co/article/552595/general-catalyst-joins-4-5m-series-seed-funding-round-for-greenboard/).

## The problem

An adviser's compliance load depends on what the firm does, not only on its size. A firm that advertises performance, endorsements or ratings needs marketing review. A firm whose people trade for themselves in names it also recommends needs personal trading and conflict screening. The SEC's own 2024 risk alert on the Marketing Rule noted that some advisers answered Form ADV Item 5.L inaccurately, for example by saying they use no third-party ratings when their website did.

So two questions are checkable from public data. How big and how varied is the New York adviser base, in terms of those workloads? And how often does a firm's website say something its Form ADV does not?

## What I built

A Python pipeline in `src/`.

1. **Load** (`adv.py`). The SEC's Form ADV FOIA roster of 1 December 2026, which has 17,277 SEC-registered advisers and 6,900 exempt reporting advisers. I keep per-firm flags from Item 5.A (employees), 5.F (assets), 5.L (marketing), 7.B (private funds), 8.A (conflicts) and 11 (disclosures). Item meanings are my reading of the form.
2. **Population analysis** (`analysis.py`). NYC against the rest of the US, NYC by employee band, internal consistency checks.
3. **Website detectors** (`signals.py`). Regex rules for four topics: testimonials, third-party ratings, performance results and hypothetical performance. Every pattern is in the file.
4. **Website check** (`site_check.py`). Fetches the homepage and up to five same-site pages (about, news, press, insights and similar) for a random sample of NYC advisers. It honors robots.txt, uses a generic User-Agent and a 10 second timeout.
5. **Tests** (`tests/`). Seven pytest tests for the detectors, URL cleaning, NYC filter and bands.

## How to run

```bash
pip install -r requirements.txt
# download the two SEC zips (Dec 1 2026 roster) into data/raw/ and unzip:
#   https://www.sec.gov/files/investment/data/other/information-about-registered-investment-advisers-exempt-reporting-advisers/ia120126.zip
#   https://www.sec.gov/files/investment/data/other/information-about-registered-investment-advisers-exempt-reporting-advisers/ia120126-exempt.zip
python3 -m pytest -q
python3 src/site_check.py 0 50      # website batches: START COUNT (fixed random sample of 150, seed 7)
python3 src/analysis.py             # writes results/
```

`results/batches/` holds raw website snippets and is not committed.

## Results

### The New York base

2,035 of the 17,277 SEC-registered advisers (11.8%) have a New York City main office. A further 557 of the 6,900 exempt reporting advisers do too. 1,199 of the 2,035 list a usable website.

NYC firms by employee count (Item 5.A):

| Employees | Firms | Share with 3 or more marketing topics answered Yes | Median assets |
|---|---|---|---|
| 1 or fewer | 67 | 7.5% | $86M |
| 2 to 10 | 751 | 12.5% | $313M |
| 11 to 50 | 763 | 33.7% | $1.9B |
| 51 to 200 | 279 | 61.6% | $11.9B |
| 201 or more | 174 | 64.9% | $35.1B |

The five marketing topics are performance results, testimonials, endorsements, third-party ratings and hypothetical performance. Marketing workload rises sharply with size. 641 NYC advisers (31.5%) answer Yes to three or more of them.

### NYC compared with the rest of the US (Item 5.L and 8.A, share answering Yes)

| Topic | NYC | Rest of US |
|---|---|---|
| Performance results in ads | 72.8% | 35.6% |
| Hypothetical performance | 49.7% | 21.1% |
| Predecessor performance | 20.5% | 8.6% |
| Endorsements | 28.9% | 15.9% |
| Third-party ratings | 22.2% | 18.2% |
| Testimonials | 9.1% | 11.0% |
| Principal transactions (8.A.1) | 19.2% | 5.7% |
| Proprietary interest in recommendations (8.A.3) | 35.2% | 16.8% |
| Trades for itself in names it recommends (8.A.2) | 65.2% | 79.1% |

New York is a performance-advertising market, mostly because of private fund managers. Hypothetical and predecessor performance are more than twice as common as elsewhere. Those are the topics the Marketing Rule treats most strictly. Chart: `results/adv_flags_nyc_vs_rest.png`.

369 NYC advisers have at least 11 employees, answer Yes on 8.A.2 and answer Yes to three or more marketing topics. That is a rough count of firms with both workloads at once.

### Checks inside the Form ADV itself

| Check | NYC firms |
|---|---|
| Says no to performance results (5.L.1.a) but yes to hypothetical performance (5.L.3) | 27 |
| Says no to performance results but yes to predecessor performance (5.L.4) | 2 |
| Has private funds but answers No to all five marketing topics | 188 |

The third row is not a problem by itself. Many private fund managers do not advertise. The first two rows are worth a second look because hypothetical or predecessor performance is usually a kind of performance result.

### Website against Form ADV (150 randomly sampled NYC advisers)

I attempted 150 sites and read 123. The rest returned errors, non-HTML or blocked robots. Pages are the homepage plus up to five same-site pages. The detectors found text on 8 sites.

| Topic | Sites with a hit | Form ADV said Yes | Form ADV said No |
|---|---|---|---|
| Third-party ratings or rankings | 6 | 3 | 3 |
| Testimonials | 2 | 1 | 1 |
| Performance results | 0 | 0 | 0 |
| Hypothetical performance | 0 | 0 | 0 |

I read all 8 hits by hand and all 8 were real text of that type (per-firm labels are kept local and not published, so no individual adviser is singled out). So on this small sample the detectors had no false positives, but they only look at public marketing pages, and most private fund managers put no performance on public pages.

The single best finding: of 6 firms whose own website shows a third-party recognition or ranking, 3 answered No to the third-party ratings question on their Form ADV. That is 50%, which matches the kind of gap the SEC risk alert describes. The three cases were a news item about a ranking in a trade list, a firm timeline entry about a "Top 3 Firms of the Year" recognition, and a page saying an adviser's principal was recognized as a top financial advisor by magazines. I do not name the firms here. Each is a case for a human to review, not a conclusion.

The one testimonial mismatch is a testimonial with a no-compensation disclosure. Item 5.L.1.c excludes certain testimonials, so that one is probably consistent.

## Limits

- Sample size is small. 8 hits across 123 sites cannot give a rate with a tight interval. 3 of 6 has a wide range.
- Item meanings (5.L and 8.A) come from my reading of Form ADV. I could not fetch the form text tonight to quote it.
- Whether a web page is an "advertisement" under the rule depends on context. A news page might not be.
- The detectors are keyword rules and miss content in PDFs, images and JavaScript-only pages.
- Many sites were unreachable from my network (about 18% of the sample).
- The roster is a snapshot of each firm's latest filing and some firms filed their annual update in March 2026.
- Employee counts include all employees, not only compliance staff.

## How it could plug into Greenboard

Greenboard already works on marketing review and conflict screening. Three small ways the same data could help.

1. **Prospect scoring.** Rank the 2,035 NYC advisers by the workload flags above, so outreach goes first to firms with both marketing and personal trading load.
2. **A Form ADV consistency check.** Compare a customer's website and ads with its own Item 5.L answers and warn before the annual update. The rule set here is a starting point.
3. **Benchmarks.** Tell a customer how its marketing profile compares with advisers of its size, using the table above.

## Data and licenses

SEC Form ADV data is a US government public record. The SEC publishes it for public use. Website text was read only for pattern flags and is not redistributed.
