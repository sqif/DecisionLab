"""Plain-word sentences (PLAN.md section 8)."""

from dataclasses import replace

import pytest

from decisionlab.engine import Outside, Strategy, at
from decisionlab.explain import (
    ASSUMPTION_NAMES,
    break_even_sentence,
    comparison_sentence,
    in_100,
    matters_most_sentence,
    researchable_sentence,
    risk_sentence,
)
from decisionlab.simulate import ASSUMPTIONS, Movement, Outcome, Spread
from tests.demo_cafe import ANSWERS, CAFE, MORE_MARKETING, OUTSIDE, RAISE_10

CUT_10 = Strategy("Cut prices 10%", price_change=-10)


def sentence(strategy, business=CAFE):
    return break_even_sentence(
        business, strategy, at(OUTSIDE, "likely"), at(ANSWERS, "likely")
    )


def test_break_even_for_a_price_rise():
    # 1 - 12.30 / 14.30 = 13.99 of every 100
    assert sentence(RAISE_10) == (
        "Raise prices 10%: this beats changing nothing as long as you lose fewer "
        "than about 14 of every 100 customers."
    )


def test_break_even_for_a_price_cut():
    # 12.30 / 10.30 - 1 = 19.4 of every 100. "At least" is rounded up: 19 more
    # would not be enough.
    roomy = replace(CAFE, capacity=5000)
    assert sentence(CUT_10, roomy) == (
        "Cut prices 10%: you need at least 20 more customers per 100 to do as "
        "well as changing nothing."
    )


def test_break_even_says_when_you_could_not_serve_that_many():
    # 4,000 x 1.194175 = 4,777 customers, but the cafe can serve 4,500.
    assert sentence(CUT_10).endswith("That is more than you can serve.")


def test_no_break_even_sentence_when_the_formula_does_not_apply():
    assert sentence(MORE_MARKETING) is None


@pytest.mark.parametrize(
    "share, words",
    [
        (0.017, "about 2 in 100"),  # the plan's example: 85 of 5,000
        (0.8234, "about 82 in 100"),
        (0, "none of the runs, with the ranges you gave"),
        (1, "all of the runs, with the ranges you gave"),
        # Rounding must not turn "rarely" into "never", or "nearly" into "always".
        (0.0002, "fewer than 1 in 100"),
        (0.9998, "more than 99 in 100"),
    ],
)
def test_shares_in_plain_words(share, words):
    assert in_100(share) == words


def test_every_assumption_has_a_name_in_words():
    assert set(ASSUMPTION_NAMES) == set(ASSUMPTIONS)


# ------------------------------------------------- step 6: comparing strategies


def outcome(beats=0.5, loss=0.0, same=False, ever_less=True, profit=2):
    flat = Spread(profit - 1, profit, profit + 1)
    return Outcome(
        strategy="Plan B",
        profit=flat,
        units_sold=flat,
        revenue=flat,
        margin=flat,
        chance_of_loss=loss,
        chance_of_beating_nothing=beats,
        same_as_nothing=same,
        ever_earns_less=ever_less,
    )


def compared(change, typical_now=2):
    return comparison_sentence(change, outcome(beats=None, profit=typical_now))


@pytest.mark.parametrize(
    "beats, words",
    [
        (0.82, "Plan B earned more than changing nothing in most runs (about 82 in 100)."),
        (0.80, "Plan B earned more than changing nothing in most runs (about 80 in 100)."),
        (0.70, "Plan B earned more than changing nothing more often than not (about 70 in 100)."),
        (0.60, "Plan B earned more than changing nothing more often than not (about 60 in 100)."),
        (0.50, "Plan B against changing nothing: too close to call. It earned more in about 50 in 100 runs."),
        (0.40, "Plan B against changing nothing: too close to call. It earned more in about 40 in 100 runs."),
        (0.20, "Plan B usually earned less than changing nothing. It earned more in about 20 in 100 runs."),
        (0.0, "Plan B usually earned less than changing nothing. It earned more in none of the runs, with the ranges you gave."),
    ],
)
def test_the_comparison_follows_the_plan_rules(beats, words):
    assert compared(outcome(beats)) == words


def test_a_strategy_that_changes_nothing_says_so():
    assert compared(outcome(0.0, same=True, ever_less=False)) == (
        "Plan B: Same as changing nothing."
    )


@pytest.mark.parametrize(
    "beats, how_often",
    [(0.30, "30"), (0.62, "62"), (0.799, "80"), (0.004, "fewer than 1"), (0.0, "0")],
)
def test_never_worse_but_often_equal(beats, how_often):
    # The owner's wording (decided after step 6).
    assert compared(outcome(beats, ever_less=False)) == (
        "Plan B: Never earned less than changing nothing; "
        f"earned more in {how_often} of 100 runs."
    )


def test_never_worse_and_usually_better_keeps_the_usual_wording():
    assert compared(outcome(0.9, ever_less=False)) == (
        "Plan B earned more than changing nothing in most runs (about 90 in 100)."
    )


def test_change_nothing_has_no_comparison():
    assert compared(outcome(beats=None)) is None


def test_a_risk_is_shown_only_above_20_in_100():
    assert risk_sentence(outcome(loss=0.20)) is None
    assert risk_sentence(outcome(loss=0.31)) == (
        "Risk: Plan B lost money in about 31 in 100 runs."
    )


def test_what_matters_most_in_words():
    rows = [Movement("demand", 0, 500), Movement("lost_if_price_up_10", 0, 300),
            Movement("supplier_cost_change", 0, 100)]
    assert matters_most_sentence("Plan B", rows) == (
        "Plan B: \u201cHow busy the month is\u201d matters most. After that, "
        "\u201cHow strongly customers react to your price\u201d."
    )


def test_an_assumption_that_moves_nothing_is_not_named():
    one = [Movement("demand", 0, 500), Movement("supplier_cost_change", 7, 7)]
    assert matters_most_sentence("Plan B", one) == (
        "Plan B: \u201cHow busy the month is\u201d matters most."
    )
    assert matters_most_sentence("Plan B", [Movement("demand", 7, 7)]) is None


# ------------------------------------------------- the biggest researchable unknown


def test_the_biggest_unknown_you_can_research_skips_how_busy_the_month_is():
    rows = [Movement("demand", 0, 500), Movement("lost_if_price_up_10", 0, 300),
            Movement("supplier_cost_change", 0, 100)]
    assert researchable_sentence("Plan B", rows) == (
        "Plan B: the biggest unknown you can research is how many customers "
        "would leave after a price rise."
    )


def test_supplier_costs_count_as_something_you_can_research():
    rows = [Movement("demand", 0, 500), Movement("supplier_cost_change", 0, 100)]
    assert researchable_sentence("Plan B", rows) == (
        "Plan B: the biggest unknown you can research is how much your supplier "
        "costs will change."
    )


def test_nothing_to_research_says_nothing():
    rows = [Movement("demand", 0, 500), Movement("supplier_cost_change", 7, 7)]
    assert researchable_sentence("Plan B", rows) is None


def test_every_researchable_assumption_has_wording():
    for name in ASSUMPTIONS:
        if name != "demand":
            assert researchable_sentence("Plan B", [Movement(name, 0, 9)])


# ------------------------------------------------- step 9


def test_losing_money_in_every_run_reads_properly():
    assert risk_sentence(outcome(loss=1.0)) == "Risk: Plan B lost money in all of the runs, with the ranges you gave."


def test_break_even_is_not_rounded_up_when_it_is_exact():
    # Each sale earns 55 now and 50 after a 5% cut: 55 / 50 - 1 is exactly 10.
    shop = replace(CAFE, price=100, price_includes_vat=False, cost_per_unit=45, capacity=9000)
    cut = Strategy("Cut", price_change=-5)
    text = break_even_sentence(shop, cut, Outside(0), at(ANSWERS, "likely"))
    assert "at least 10 more customers" in text


def test_a_tiny_break_even_does_not_read_as_zero():
    # Net price 20.02 less 7.70 is 12.32: 1 - 12.30 / 12.32 = 0.16 of every 100.
    tiny = Strategy("Tiny rise", price_change=0.1)
    assert "almost no customers (fewer than about 0.16 of every 100)" in sentence(tiny)


@pytest.mark.parametrize(
    "beats, ever_less, words",
    [
        (1, False, "Plan B did better than changing nothing in most runs (all of the runs, with the ranges you gave)."),
        (0.7, True, "Plan B did better than changing nothing more often than not (about 70 in 100)."),
        (0.5, True, "Plan B against changing nothing: too close to call. It did better in about 50 in 100 runs."),
        (0.2, True, "Plan B usually did worse than changing nothing. It did better in about 20 in 100 runs."),
        (0.3, False, "Plan B: Never did worse than changing nothing; did better in 30 of 100 runs."),
    ],
)
def test_when_both_lose_money_nothing_is_said_to_earn_more(beats, ever_less, words):
    change = outcome(beats, ever_less=ever_less, profit=-50)
    assert compared(change, typical_now=-80) == words


@pytest.mark.parametrize("change, now", [(50, -80), (-50, 80)])
def test_earned_more_stays_when_only_one_loses_money(change, now):
    assert "earned" in compared(outcome(0.5, profit=change), typical_now=now)
