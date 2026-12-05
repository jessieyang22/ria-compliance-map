import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import adv
import analysis
import signals


def test_detect_testimonial_and_rating():
    t = "Read what our clients say about us. Named among Forbes Top Women Wealth Advisors. Best Financial Advisory Firms 2025."
    f = signals.detect(t)
    assert "testimonial" in f and "rating" in f


def test_detect_performance_and_hypothetical():
    t = "The fund delivered a net IRR of 18% since inception. Hypothetical results are shown for illustration."
    f = signals.detect(t)
    assert "performance" in f and "hypothetical" in f


def test_no_false_positive_on_plain_text():
    assert signals.detect("We are an independent investment adviser located in New York. Contact us.") == {}


def test_html_to_text_skips_scripts_and_collects_links():
    html = "<html><script>var testimonial=1</script><body><a href='/about'>About</a><p>Hello world</p></body></html>"
    text, links = signals.html_to_text(html)
    assert "testimonial" not in text and "Hello world" in text and links == ["/about"]


def test_clean_url():
    assert adv.clean_url("www.example.com") == "https://www.example.com"
    assert adv.clean_url("https://www.linkedin.com/company/x") is None
    assert adv.clean_url(float("nan")) is None


def test_is_nyc_and_numbers():
    df = pd.DataFrame({"Main Office City": ["New York", "Brooklyn", "Albany", "New York"],
                       "Main Office State": ["NY", "NY", "NY", "NJ"]})
    assert adv.is_nyc(df).tolist() == [True, True, False, False]
    assert adv.to_num("  1,234.50 ") == 1234.5
    assert adv.is_yes(" y ")


def test_band():
    assert analysis.band(5) == "2-10" and analysis.band(60) == "51-200" and analysis.band(float("nan")) == "unknown"
