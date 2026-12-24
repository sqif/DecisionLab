"""PLAN.md sections 5.9 and 5.11, checked against sums done by hand.

The simulation uses random numbers, so most of its answers cannot be written
down exactly in advance. It is checked in three ways:
1. The picking formula and the summary are checked exactly, on small examples.
2. When every range is a single value, each run must give the engine's answer.
3. When only one thing varies, the right answer can be worked out by hand. The
   5,000 runs must land close to it.
"""

from dataclasses import replace

import pytest

from decisionlab.engine import CUT, MATCH, Outside, Range, Strategy
from decisionlab.simulate import (
    RUNS,
    compare,
    pick,
    play_out_runs,
    share_better,
    share_losing,
    spread,
    what_matters_most,
)
from tests.demo_cafe import (
    ANSWERS,
    CAFE,
    MORE_MARKETING,
    NOTHING,
    OUTSIDE,
    RAISE_10,
    STRATEGIES,
)


def near(value, within):
    return pytest.approx(value, abs=within)


def only(value):
    """A range with no uncertainty in it."""
    return Range(value, value, value)


# No uncertainty anywhere: quiet = normal = busy, and one value per answer.
CERTAIN_CAFE = replace(CAFE, quiet_units=4000, busy_units=4000)
CERTAIN_OUTSIDE = Outside(supplier_cost_change=only(10))
CERTAIN_ANSWERS = replace(
    ANSWERS, lost_if_price_up_10=only(8), gained_from_marketing=only(4)
)


# ------------------------------------------------- 5.9: picking a value


@pytest.mark.parametrize(
    "u, value",
    [
        # Low 4, likely 8, high 20. Split = (8 - 4) / (20 - 4) = 0.25
        (0, 4),
        (0.10, 6.529822),  # 4 + sqrt(0.10 x 16 x 4) = 4 + sqrt(6.4)
        (0.25, 8),  # exactly at the split: 20 - sqrt(0.75 x 16 x 12) = 20 - 12
        (0.50, 10.202041),  # 20 - sqrt(0.5 x 16 x 12) = 20 - sqrt(96)
        (1, 20),
    ],
)
def test_picking_a_value(u, value):
    assert pick(Range(4, 8, 20), u) == near(value, 1e-6)


def test_picking_when_likely_is_at_one_end():
    # Likely = low, split 0:   10 - sqrt(0.75 x 10 x 10) = 1.339746
    assert pick(Range(0, 0, 10), 0.25) == near(1.339746, 1e-6)
    # Likely = high, split 1:  0 + sqrt(0.25 x 10 x 10) = 5
    assert pick(Range(0, 10, 10), 0.25) == near(5, 1e-9)


@pytest.mark.parametrize("u", [0, 0.5, 0.999])
def test_picking_when_low_likely_and_high_are_equal(u):
    # The plan's formula would divide by high - low = 0.
    assert pick(only(8), u) == 8


# ------------------------------------------------- 5.9: the summary


def test_bad_typical_and_good():
    # 11 results in order. A tenth of the way from first to last is the 2nd,
    # half way is the 6th, nine tenths is the 10th.
    result = spread([50, 30, 100, 0, 20, 10, 40, 60, 80, 70, 90])
    assert (result.bad, result.typical, result.good) == (10, 50, 90)


def test_chance_of_losing_money():
    # -5 and -1 are losses. Exactly 0 is not. 2 of 4.
    assert share_losing([-5, 0, 3, -1]) == 0.5


def test_chance_of_beating_change_nothing_compares_run_by_run():
    # Better in runs 1 and 3, equal in run 2, worse in run 4.
    assert share_better([5, 2, 9, 1], [4, 2, 8, 3]) == 0.5


def test_tiny_computer_rounding_is_not_a_loss_or_a_win():
    assert share_losing([-1e-9]) == 0
    assert share_better([100 + 1e-9], [100]) == 0


# ------------------------------------------------- 5.9: the runs


def test_with_no_uncertainty_every_case_is_the_engines_answer():
    nothing, raise_10 = compare(
        CERTAIN_CAFE, CERTAIN_OUTSIDE, CERTAIN_ANSWERS, [NOTHING, RAISE_10]
    )
    # Section 5.8's table
    for case in ("bad", "typical", "good"):
        assert getattr(nothing.profit, case) == near(5200, 1e-6)
        assert getattr(raise_10.profit, case) == near(8624, 1e-6)
        assert getattr(raise_10.units_sold, case) == near(3680, 1e-6)
        assert getattr(raise_10.revenue, case) == near(80960, 1e-6)
        assert getattr(raise_10.margin, case) == near(0.10652, 1e-5)
    assert nothing.chance_of_loss == 0
    assert nothing.chance_of_beating_nothing is None
    assert raise_10.chance_of_beating_nothing == 1


def test_no_uncertainty_at_exactly_break_even_is_not_a_loss():
    # Fixed costs 27,200 use up the 5,200 profit.
    business = replace(CERTAIN_CAFE, fixed_costs=27200)
    [nothing] = compare(business, CERTAIN_OUTSIDE, CERTAIN_ANSWERS, [NOTHING])
    assert nothing.profit.typical == near(0, 1e-6)
    assert nothing.chance_of_loss == 0


def test_only_the_month_varies():
    # Customers 3,500 / 4,000 / 4,700, split = 500 / 1,200 = 0.4167
    #   1 in 10: 3,500 + sqrt(0.1 x 1,200 x 500) = 3,744.95
    #   half:    4,700 - sqrt(0.5 x 1,200 x 700) = 4,051.93
    #   9 in 10: 4,700 - sqrt(0.1 x 1,200 x 700) = 4,410.17
    # Each brings 20 - 8 = 12, less 44,000 of other costs:
    #   939.4, 4,623.1 and 8,922.1
    # It loses money below 44,000 / 12 = 3,666.67 customers. The share below is
    #   166.67^2 / (1,200 x 500) = 0.0463
    # The margins allow for luck in 5,000 draws (about 4 times the usual miss).
    business = replace(CAFE, cost_per_unit=8)
    [nothing] = compare(business, Outside(only(0)), ANSWERS, [NOTHING])
    assert nothing.profit.bad == near(939.4, 170)
    assert nothing.profit.typical == near(4623.1, 220)
    assert nothing.profit.good == near(8922.1, 220)
    assert nothing.chance_of_loss == near(0.0463, 0.012)


def test_people_turned_away_are_added_to_the_normal_month():
    # Sells 4,500 = capacity and turns away 500, so a normal month is 5,000.
    # Quiet = 4,500, so everyone wants at least 4,500: always full.
    full = replace(
        CAFE, units_sold=4500, turned_away=500, quiet_units=4500, busy_units=5500
    )
    [months] = play_out_runs(full, OUTSIDE, ANSWERS, [NOTHING])
    assert all(month.units_sold == 4500 for month in months)
    # The average of a low / likely / high pick is their sum / 3 = 5,000.
    assert sum(month.demand for month in months) / RUNS == near(5000, 12)


def test_there_are_5000_runs_inside_the_ranges():
    [months] = play_out_runs(CAFE, OUTSIDE, ANSWERS, [NOTHING])
    assert len(months) == RUNS == 5000
    demand = [month.demand for month in months]
    cost = [month.cost_per_unit for month in months]
    assert 3500 <= min(demand) and max(demand) <= 4700
    assert 7.35 <= min(cost) and max(cost) <= 8.26  # 7 x 1.05 and 7 x 1.18
    # Averages: 12,200 / 3 = 4,066.67 and 7 x (1 + 11 / 100) = 7.77
    assert sum(demand) / RUNS == near(4066.67, 15)
    assert sum(cost) / RUNS == near(7.77, 0.011)


def test_customers_lost_really_vary():
    # Average of 4, 8 and 20 lost = 10.667, so 89.333 of 100 stay.
    [months] = play_out_runs(CERTAIN_CAFE, CERTAIN_OUTSIDE, ANSWERS, [RAISE_10])
    average = sum(month.demand for month in months) / RUNS
    assert average == near(4000 * 0.89333, 8)


def test_the_same_inputs_give_the_same_results():
    first = compare(CAFE, OUTSIDE, ANSWERS, STRATEGIES)
    assert compare(CAFE, OUTSIDE, ANSWERS, STRATEGIES) == first


def test_every_strategy_gets_the_same_luck():
    copy = Strategy("Also nothing")
    more_staff = Strategy("s", staff=6)
    nothing, same, staffed = play_out_runs(
        CAFE, OUTSIDE, ANSWERS, [NOTHING, copy, more_staff]
    )
    assert nothing == same
    for before, after in zip(nothing, staffed):
        assert after.demand == before.demand
        assert after.cost_per_unit == before.cost_per_unit


def test_adding_a_strategy_does_not_change_the_others():
    alone = compare(CAFE, OUTSIDE, ANSWERS, [NOTHING, RAISE_10])
    assert compare(CAFE, OUTSIDE, ANSWERS, [NOTHING, RAISE_10, MORE_MARKETING])[
        :2
    ] == alone


def test_different_questions_do_not_share_their_luck():
    # If demand and supplier cost used the same random number, a busy month
    # would always be an expensive one. Unrelated picks average out near 0.
    [months] = play_out_runs(CAFE, OUTSIDE, ANSWERS, [NOTHING])
    demand = [month.demand - 4066.67 for month in months]
    cost = [month.cost_per_unit - 7.77 for month in months]
    together = sum(d * c for d, c in zip(demand, cost))
    size = (sum(d * d for d in demand) * sum(c * c for c in cost)) ** 0.5
    assert together / size == near(0, 0.06)


def test_a_hidden_question_can_hold_nonsense():
    # The demo asks nothing about competitors, so that answer is never read.
    answers = replace(ANSWERS, lost_if_competitors_cut_10=Range(None, 500, -3))
    assert compare(CAFE, OUTSIDE, answers, STRATEGIES) == compare(
        CAFE, OUTSIDE, ANSWERS, STRATEGIES
    )


@pytest.mark.parametrize(
    "index, bad, typical, good, loss, beats",
    [
        (0, 1600, 5600, 9900, 0.02, None),
        (1, 2800, 7500, 12600, 0.02, 0.82),
        (2, 2400, 6700, 9500, 0.01, 0.72),
        (3, 3200, 7600, 12600, 0.01, 0.95),
    ],
)
def test_close_to_the_trial_run_in_the_plan(index, bad, typical, good, loss, beats):
    # The trial used other random numbers and rounded to 100, so: close, not equal.
    result = compare(CAFE, OUTSIDE, ANSWERS, STRATEGIES)[index]
    assert result.profit.bad == near(bad, 250)
    assert result.profit.typical == near(typical, 250)
    assert result.profit.good == near(good, 250)
    assert result.chance_of_loss == near(loss, 0.01)
    if beats is not None:
        assert result.chance_of_beating_nothing == near(beats, 0.03)


# ------------------------------------------------- 5.11: what matters most


def test_what_matters_most_for_raising_prices():
    # The plan's table. The sums are in test_engine.py.
    rows = what_matters_most(CAFE, OUTSIDE, ANSWERS, RAISE_10)
    assert [
        (row.assumption, round(row.profit_at_low), round(row.profit_at_high))
        for row in rows
    ] == [
        ("demand", 2046, 17833),
        ("lost_if_price_up_10", 10912, 1760),
        ("supplier_cost_change", 9912, 6563),
    ]
    assert [round(row.movement) for row in rows] == [15787, 9152, 3349]


def test_what_matters_most_for_more_marketing():
    # Likely: 4% x log2(3) = 6.33985%. Low 1.58496%, high 11.09474%.
    # Each visit brings 12.30. Other costs: 46,000.
    # Marketing low:  4,000 x 1.0158496 = 4,063.40;  x 12.30 - 46,000 = 3,979.8
    # Marketing high: 4,000 x 1.1109474 = 4,443.79;  x 12.30 - 46,000 = 8,658.6
    rows = {
        row.assumption: row
        for row in what_matters_most(CAFE, OUTSIDE, ANSWERS, MORE_MARKETING)
    }
    assert set(rows) == {"demand", "gained_from_marketing", "supplier_cost_change"}
    marketing = rows["gained_from_marketing"]
    assert marketing.profit_at_low == near(3979.8, 0.1)
    assert marketing.profit_at_high == near(8658.6, 0.1)


def assumptions(strategy, competitors):
    outside = replace(OUTSIDE, competitors=competitors, competitor_cut=10)
    return {
        row.assumption for row in what_matters_most(CAFE, outside, ANSWERS, strategy)
    }


def test_only_the_questions_a_strategy_depends_on_are_listed():
    always = {"demand", "supplier_cost_change"}
    price, rivals = "lost_if_price_up_10", "lost_if_competitors_cut_10"
    assert assumptions(NOTHING, "hold") == always
    # Competitors who match you do nothing if you do nothing.
    assert assumptions(NOTHING, MATCH) == always
    assert assumptions(RAISE_10, MATCH) == always | {price, rivals}
    # Competitors who cut do it whatever you do.
    assert assumptions(NOTHING, CUT) == always | {rivals}
    less = Strategy("s", marketing_change=-1000)
    assert assumptions(less, "hold") == always | {"lost_if_marketing_stopped"}


def test_an_assumption_without_a_range_moves_nothing():
    rows = what_matters_most(CAFE, CERTAIN_OUTSIDE, ANSWERS, RAISE_10)
    assert rows[-1].assumption == "supplier_cost_change"
    assert rows[-1].movement == 0


# ------------------------------------------------- step 6: same as changing nothing


@pytest.mark.parametrize(
    "strategy, same",
    [
        (Strategy("Blank"), True),
        (Strategy("Today's staff typed in", staff=5), True),
        (Strategy("Rise", price_change=10), False),
        (Strategy("Hire", staff=6), False),
        (Strategy("Switch supplier", own_cost_change=-5), False),
        (Strategy("Advertise", marketing_change=500), False),
    ],
)
def test_knows_which_strategies_change_nothing(strategy, same):
    found = compare(CAFE, OUTSIDE, ANSWERS, [NOTHING, strategy])[1]
    assert found.same_as_nothing is same


def test_notices_a_change_that_never_earns_less():
    # Free extra staff only add room to serve, so no month can be worse.
    free = replace(CAFE, cost_per_staff=0)
    hire, rise = compare(
        free, OUTSIDE, ANSWERS, [NOTHING, Strategy("Hire", staff=6), RAISE_10]
    )[1:]
    assert hire.ever_earns_less is False
    assert rise.ever_earns_less is True
