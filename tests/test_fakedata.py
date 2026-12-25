"""The made-up sales used to test the app (PLAN.md section 6)."""

import math
import statistics
from collections import defaultdict
from pathlib import Path

from decisionlab.fakedata import fake_sales, to_csv
from decisionlab.salesfile import read_sales, suggestions

SAMPLES = Path(__file__).resolve().parents[1] / "sample_data"


def weeks(rows):
    """(units, price) for each week."""
    totals = defaultdict(int)
    prices = {}
    for day, units, price in rows:
        week = day.isocalendar()[:2]
        totals[week] += units
        prices[week] = price
    return [(totals[week], prices[week]) for week in totals]


def test_two_years_of_weeks_with_prices_from_20_to_24():
    found = weeks(fake_sales())
    assert len(found) == 104
    assert {price for _, price in found} == {20, 21, 22, 23, 24}


def test_the_same_seed_gives_the_same_data():
    assert fake_sales() == fake_sales()
    assert fake_sales(seed=1) != fake_sales(seed=2)


def test_the_hidden_price_response_is_in_the_data():
    # A rough fit of ln(weekly units) against ln(price) finds about -1.2.
    found = weeks(fake_sales())
    slope = statistics.linear_regression(
        [math.log(price) for _, price in found],
        [math.log(units) for units, _ in found],
    ).slope
    assert abs(slope - -1.2) < 0.2


def test_without_noise_sales_follow_the_price_exactly():
    by_price = {price: units for units, price in weeks(fake_sales(noise=0))}
    # (24 / 20) ^ -1.2 = 0.8035. Rounding to whole sales moves it very little.
    assert abs(by_price[24] / by_price[20] - 1.2**-1.2) < 0.005


def test_the_app_can_read_the_fake_file():
    report = read_sales("fake.csv", to_csv(fake_sales()).encode("utf-8"))
    assert report.problem is None
    assert report.left_out == {}
    assert len(suggestions(report)) == 3


def test_the_example_file_is_the_fake_data():
    saved = (SAMPLES / "fictional_sales.csv").read_text(encoding="utf-8")
    assert saved == to_csv(fake_sales())


def test_the_example_with_mistakes_shows_every_message():
    data = (SAMPLES / "fictional_sales_with_mistakes.csv").read_bytes()
    report = read_sales("fictional_sales_with_mistakes.csv", data)
    assert report.problem is None
    assert sorted(report.left_out) == [
        "missing value",
        "negative value",
        "not a number",
        "unreadable date",
    ]
    assert report.repeats_kept == 1  # no receipt numbers, so it stays
    assert report.unknown_day == 1
    assert report.months_missing_rows
