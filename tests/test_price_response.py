"""Price response from sales data (PLAN.md section 6). All data is made up."""

import math
import statistics

import numpy as np
import pytest

from decisionlab.engine import price_elasticity
from decisionlab.fakedata import ELASTICITY, fake_sales, to_csv
from decisionlab.price_response import (
    NOT_PROOF,
    SalesWeek,
    answers,
    estimate,
    fit_line,
    lost_per_100,
    price_levels,
    summary,
)
from decisionlab.salesfile import read_sales

MARGIN = 0.2  # stated in PLAN.md


def from_file(**options):
    """Through the whole path: a CSV file, its weeks, then the estimate."""
    report = read_sales("fake.csv", to_csv(fake_sales(**options)).encode())
    assert report.problem is None
    return estimate(report.weeks)


def weeks_at(*prices, each=18, elasticity=-1.0):
    """Weeks with no luck in them: units = 1,000 x price ^ elasticity."""
    listed = [price for price in prices for _ in range(each)]
    return [SalesWeek(n, 1000 * p**elasticity, p) for n, p in enumerate(listed)]


# ------------------------------------------------- finding the hidden answer


def test_the_hidden_price_response_is_found_within_the_margin():
    response = from_file()
    assert response.usable
    assert response.weeks == 104
    assert abs(response.fit.elasticity - ELASTICITY) <= MARGIN
    assert response.fit.lowest <= ELASTICITY <= response.fit.highest


def test_it_is_found_in_nearly_every_made_up_file_not_one_lucky_one():
    found = [from_file(seed=seed).fit for seed in range(100)]
    near = sum(abs(fit.elasticity - ELASTICITY) <= MARGIN for fit in found)
    inside = sum(fit.lowest <= ELASTICITY <= fit.highest for fit in found)
    # Trials of 1,000 files gave 99% near and 96% inside a 95% interval.
    assert near >= 95
    assert inside >= 88


def test_growth_over_time_is_not_mistaken_for_a_price_effect():
    # Prices only go up, 20 to 26, while the business grows 1% a week. Just
    # comparing price and sales would say that higher prices bring customers.
    rows = fake_sales(prices=(20, 21, 22, 23, 24, 25, 26), weeks=56, growth=0.01, noise=0.002)
    weeks = read_sales("fake.csv", to_csv(rows).encode()).weeks
    too_simple = statistics.linear_regression(
        [math.log(week.price) for week in weeks],
        [math.log(week.units) for week in weeks],
    ).slope
    assert too_simple > 0
    assert abs(estimate(weeks).fit.elasticity - ELASTICITY) <= MARGIN


def test_without_luck_the_answer_is_exact():
    fit = fit_line(weeks_at(20, 22, 21, elasticity=-0.875))
    assert fit.elasticity == pytest.approx(-0.875)
    assert (fit.lowest, fit.highest) == pytest.approx((-0.875, -0.875))


def test_the_line_and_its_interval_match_another_method():
    # numpy fits start, price and trend together, instead of in two stages.
    weeks = read_sales("fake.csv", to_csv(fake_sales()).encode()).weeks
    table = np.array([[1, math.log(w.price), w.number] for w in weeks])
    sales = np.log([w.units for w in weeks])
    parts, misses = np.linalg.lstsq(table, sales, rcond=None)[:2]
    error = math.sqrt(misses[0] / 101 * np.linalg.inv(table.T @ table)[1, 1])
    fit = fit_line(weeks)
    assert fit.elasticity == pytest.approx(parts[1])
    # 1.98373 is Student's t for 95% and 104 - 3 = 101, from printed tables.
    assert fit.lowest == pytest.approx(parts[1] - 1.98373 * error, abs=1e-5)
    assert fit.highest == pytest.approx(parts[1] + 1.98373 * error, abs=1e-5)


# ------------------------------------------------- the plain-word answer


def test_the_elasticity_becomes_customers_lost_per_100():
    # 1.10 ^ -1.2 = 0.892, so 10.8 are lost. And -0.875 gives the plan's 8.
    assert lost_per_100(-1.2) == pytest.approx(10.8, abs=0.05)
    assert lost_per_100(-0.875) == pytest.approx(8, abs=0.01)
    assert price_elasticity(lost_per_100(-1.2)) == pytest.approx(-1.2)


def test_the_boxes_are_in_order_and_low_is_the_weakest_reaction():
    response = from_file()
    low, likely, high = answers(response).values()
    assert low < likely < high
    assert low == round(lost_per_100(response.fit.highest), 1)


# ------------------------------------------------- when not to use it


def refused(weeks, words):
    response = estimate(weeks)
    assert not response.usable
    assert answers(response) == {}
    assert words in summary(response)
    assert "Your own estimate is used instead." in summary(response)
    return response


def test_51_weeks_are_too_few_and_52_are_enough():
    # The owner's decision: a whole year, so that every season is in it.
    weeks = weeks_at(20, 22, 21)
    refused(weeks[:51], "too short: 51 full weeks")
    assert estimate(weeks[:52]).usable


def test_two_prices_are_too_few():
    refused(weeks_at(20, 22, each=30), "too few price changes: 2 different prices")


def test_a_price_must_last_4_weeks_in_a_row():
    three = [SalesWeek(n, 100 - p, p) for n, p in enumerate([20] * 26 + [22] * 26 + [21] * 3)]
    refused(three, "too few price changes")
    four = [*three, SalesWeek(55, 79, 21)]
    assert estimate(four).usable
    # Four single weeks at AED 21 are not four in a row.
    prices = ([20] * 7 + [21]) * 4 + [22] * 28
    refused([SalesWeek(n, 100 - p, p) for n, p in enumerate(prices)], "too few price changes")


def test_prices_must_differ_by_5_percent():
    refused(weeks_at(20, 20.9, 20.5), "too close together")
    assert estimate(weeks_at(20, 21, 20.5)).usable  # exactly 5%


def test_tiny_price_differences_are_one_level():
    # Revenue divided by units is rarely a round number.
    weeks = weeks_at(20, 20.05, 20.1, 22)
    assert len(price_levels(weeks)) == 2


def test_sales_that_rise_with_the_price_are_refused():
    refused(weeks_at(20, 22, 21, elasticity=1), "the pattern is not clear")


def test_sales_that_ignore_the_price_are_nearly_always_refused():
    used = sum(from_file(elasticity=0, seed=seed).usable for seed in range(60))
    # About 2 in 100 slip through: that is what a 95% interval means.
    assert used <= 5


def test_a_price_that_only_drifts_with_time_is_refused():
    # Prices so close to a straight line over time cannot be separated from it.
    weeks = [SalesWeek(n, 100, math.exp(3 + n / 1000)) for n in range(200)]
    assert fit_line(weeks) is None


def test_no_weeks_at_all_says_so():
    refused([], "too short: 0 full weeks")


def test_an_extreme_answer_stays_below_100():
    # 100 in 100 would be rejected as an impossible answer.
    response = estimate(weeks_at(20, 21, 20.5, elasticity=-90))
    assert max(answers(response).values()) == 99.9


def test_the_note_is_open_about_seasons():
    # Tests with made-up seasons: the truth was outside about 4 times in 5.
    assert "does not allow for seasons" in NOT_PROOF
    assert "4 times in 5" in NOT_PROOF
    assert "two years" in NOT_PROOF
