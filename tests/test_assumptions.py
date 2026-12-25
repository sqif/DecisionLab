"""The "Assumptions and working" tab (PLAN.md section 8)."""

from dataclasses import replace

from decisionlab.assumptions import LIMITS, assumption_rows, working_rows
from decisionlab.engine import CUT, MATCH, Strategy
from tests.demo_cafe import ANSWERS, CAFE, OUTSIDE, STRATEGIES


def rows(business=CAFE, outside=OUTSIDE, strategies=STRATEGIES, from_data=()):
    listed = assumption_rows(
        business, outside, ANSWERS, strategies, "visit", from_data=from_data
    )
    return {name: (value, source) for name, value, source in listed}


def test_only_the_assumptions_in_use_are_listed():
    listed = rows(strategies=[Strategy("Change nothing")])
    assert not any("raise prices 10%" in name for name in listed)
    assert not any("competitors cut" in name.lower() for name in listed)
    assert "Most the premises could serve with more staff" not in listed
    assert "Customers turned away in a normal month" not in listed


def test_the_questions_in_use_are_listed():
    listed = rows()
    assert listed["Customers lost per 100 if you raise prices 10% (low / likely / high)"] == (
        "4 / 8 / 20",
        "Your estimate",
    )
    assert listed["Extra customers per 100 from AED 1,000 more marketing (low / likely / high)"][0] == "1 / 4 / 7"


def test_competitors_cutting_adds_two_rows():
    listed = rows(outside=replace(OUTSIDE, competitors=CUT, competitor_cut=10))
    assert listed["How much competitors cut their prices"] == ("10%", "Your estimate")
    assert listed["Customers lost per 100 if competitors cut 10% (low / likely / high)"][0] == "2 / 5 / 10"
    assert listed["What competitors do"][0] == "Cut their prices"


def test_each_strategy_says_what_it_changes():
    listed = rows()
    assert listed["Strategy: Change nothing"][0] == "No changes"
    assert listed["Strategy: 5% rise + marketing"][0] == "price +5%, marketing +AED 1,000 a month"


def test_a_value_from_the_sales_file_is_labelled():
    listed = rows(from_data={"units_sold"})
    assert listed["Units sold in a normal month"][1] == "From your data"
    assert listed["Units wanted in a quiet month"][1] == "Your estimate"


def test_a_price_answer_from_the_sales_file_is_labelled():
    listed = rows(from_data={"lost_if_price_up_10"})
    name = "Customers lost per 100 if you raise prices 10% (low / likely / high)"
    assert listed[name][1] == "From your data"


def test_the_working_uses_the_likely_answers():
    # PLAN.md section 5.8: net price 22, 3,680 customers, revenue 80,960.
    columns, lines = working_rows(CAFE, OUTSIDE, ANSWERS, STRATEGIES)
    assert columns[:3] == ["Today", "Change nothing", "Raise prices 10%"]
    table = dict(lines)
    assert table["Price without VAT"][2] == "22.00"
    assert table["Units sold"][2] == "3,680"
    assert table["Revenue"][2] == "80,960"
    assert table["Cost per unit"][2] == "7.70"
    assert table["Profit"][:3] == ["8,000", "5,200", "8,624"]
    assert table["Margin"][:3] == ["10.0%", "6.5%", "10.7%"]


def test_match_is_named():
    listed = rows(outside=replace(OUTSIDE, competitors=MATCH))
    assert listed["What competitors do"][0] == "Match your price change"


def test_a_strategy_called_today_does_not_clash_with_today():
    strategies = [Strategy("Change nothing"), Strategy("Today", price_change=5)]
    columns, _ = working_rows(CAFE, OUTSIDE, ANSWERS, strategies)
    assert columns == ["Today", "Change nothing", "Today (strategy)"]


def test_the_limits_mention_counting_past_price_changes_twice():
    assert "partly counted twice" in " ".join(LIMITS.split())
