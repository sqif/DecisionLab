"""PLAN.md sections 5.1 to 5.8, 5.10 and 5.11, checked against sums done by hand.

The arithmetic is in the comments, so each number can be checked on a
calculator. None was copied from the program's output.

Logarithms used below (the "ln" button):
    ln 1.10 =  0.0953102    ln 0.92 = -0.0833816
    ln 1.05 =  0.0487902    ln 0.95 = -0.0512933
    ln 0.90 = -0.1053605    ln 0.80 = -0.2231436

    elasticity  = ln 0.92 / ln 1.10 = -0.0833816 / 0.0953102  = -0.874845
    sensitivity = ln 0.95 / ln 0.90 = -0.0512933 / -0.1053605 =  0.486836

The cafe's other costs today: 22,000 + 5 x 4,000 + 2,000 = 44,000.
"""

from dataclasses import replace

import pytest

from decisionlab.engine import (
    CUT,
    HOLD,
    MATCH,
    Answers,
    Outside,
    Strategy,
    at,
    break_even_loss,
    competitor_sensitivity,
    net_price,
    play_out,
    price_elasticity,
    today,
)
from tests.demo_cafe import (
    ANSWERS,
    CAFE,
    MORE_MARKETING,
    NOTHING,
    OUTSIDE,
    RAISE_10,
    SMALL_RISE,
)

LIKELY = at(ANSWERS, "likely")
LIKELY_OUTSIDE = at(OUTSIDE, "likely")
CALM = Outside()  # no cost changes, competitors hold


def near(value, within):
    return pytest.approx(value, abs=within)


# ------------------------------------------------- 5.1 and 5.2: today


def test_vat_is_removed_from_the_price():
    assert net_price(21, True) == near(20, 1e-9)  # 21 / 1.05


def test_price_without_vat_is_left_alone():
    assert net_price(21, False) == 21


def test_today():
    month = today(CAFE)
    assert month.revenue == near(80000, 1e-6)  # 20 x 4,000
    assert month.cost_of_sales == near(28000, 1e-6)  # 7 x 4,000
    assert month.fixed_costs == 22000
    assert month.staff_cost == 20000  # 5 x 4,000
    assert month.marketing == 2000
    assert month.profit == near(8000, 1e-6)  # 80,000 - 28,000 - 44,000
    assert month.margin == near(0.10, 1e-9)  # 8,000 / 80,000


def test_margin_is_not_available_when_there_is_no_revenue():
    month = play_out(CAFE, NOTHING, CALM, LIKELY, starting_demand=0)
    assert month.revenue == 0
    assert month.margin is None
    assert month.profit == -44000  # the other costs still have to be paid


# ------------------------------------------------- 5.3: price


def test_elasticity_from_the_plain_answer():
    assert price_elasticity(8) == near(-0.874845, 1e-5)


def test_losing_nobody_means_no_reaction_to_price():
    assert price_elasticity(0) == 0  # ln 1 = 0


@pytest.mark.parametrize(
    "change, customers",
    [
        # 4,000 x 0.92, exactly the 8 in 100 the owner said
        (10, 3680),
        # 1.05 ^ -0.874845 = e^(-0.0426839) = 0.958214;  x 4,000
        (5, 3832.86),
        # 0.90 ^ -0.874845 = e^(0.0921741) = 1.096556;  x 4,000
        (-10, 4386.22),
    ],
)
def test_customers_after_a_price_change(change, customers):
    month = play_out(CAFE, Strategy("s", price_change=change), CALM, LIKELY)
    assert month.demand == near(customers, 0.02)


def test_raise_prices_10_with_nothing_else_changing():
    month = play_out(CAFE, RAISE_10, CALM, LIKELY)
    assert month.net_price == near(22, 1e-9)  # 20 x 1.10
    assert month.revenue == near(80960, 1e-6)  # 22 x 3,680
    assert month.cost_of_sales == near(25760, 1e-6)  # 7 x 3,680
    assert month.profit == near(11200, 1e-6)  # 80,960 - 25,760 - 44,000


# ------------------------------------------------- 5.4: competitors


def test_competitor_sensitivity_from_the_plain_answer():
    assert competitor_sensitivity(5) == near(0.486836, 1e-5)


@pytest.mark.parametrize(
    "competitors, customers, profit",
    [
        # 4,000 x 0.92 = 3,680;  3,680 x (22 - 7) - 44,000
        (HOLD, 3680, 11200),
        # -0.874845 + 0.486836 = -0.388009
        # 1.10 ^ -0.388009 = e^(-0.0369812) = 0.963694;  x 4,000 = 3,854.78
        # 3,854.78 x 15 - 44,000 = 13,821.7
        (MATCH, 3854.78, 13821.7),
        # 4,000 x 0.92 x 0.95 = 3,496;  3,496 x 15 - 44,000
        (CUT, 3496, 8440),
    ],
)
def test_price_rise_under_each_competitor_reaction(competitors, customers, profit):
    outside = Outside(competitors=competitors, competitor_cut=10)
    month = play_out(CAFE, RAISE_10, outside, LIKELY)
    assert month.demand == near(customers, 0.02)
    assert month.profit == near(profit, 0.3)


def test_competitors_cutting_also_hurts_change_nothing():
    outside = Outside(competitors=CUT, competitor_cut=10)
    month = play_out(CAFE, NOTHING, outside, LIKELY)
    assert month.demand == near(3800, 1e-6)  # 4,000 x 0.95
    assert month.profit == near(5400, 1e-6)  # 3,800 x 13 - 44,000


def test_a_deeper_competitor_cut_follows_the_curve():
    # 0.80 ^ 0.486836 = e^(-0.108634) = 0.897058;  x 4,000 = 3,588.23
    outside = Outside(competitors=CUT, competitor_cut=20)
    month = play_out(CAFE, NOTHING, outside, LIKELY)
    assert month.demand == near(3588.23, 0.02)


def test_matching_competitors_do_not_move_if_you_do_not():
    month = play_out(CAFE, NOTHING, Outside(competitors=MATCH), LIKELY)
    assert month.demand == 4000


def test_matching_a_price_cut():
    # 0.90 ^ -0.388009 = e^(0.0408809) = 1.041728;  x 4,000 = 4,166.91
    strategy = Strategy("s", price_change=-10)
    month = play_out(CAFE, strategy, Outside(competitors=MATCH), LIKELY)
    assert month.demand == near(4166.91, 0.02)


def test_safety_rule_everyone_raising_prices_never_brings_more_customers():
    # Lose 2 to a rise:             ln 0.98 / ln 1.10 = -0.212
    # Lose 10 to a competitor cut:  ln 0.90 / ln 0.90 =  1
    # The sum is +0.788, so it is set to 0 and customers stay at 4,000.
    answers = Answers(lost_if_price_up_10=2, lost_if_competitors_cut_10=10)
    month = play_out(CAFE, RAISE_10, Outside(competitors=MATCH), answers)
    assert month.demand == 4000
    assert month.profit == near(16000, 1e-6)  # 4,000 x 15 - 44,000


def test_safety_rule_also_applies_when_everyone_cuts_prices():
    # The same answers: the sum is set to 0, so a shared 10% cut neither wins
    # nor loses customers. Without the rule, 0.90 ^ 0.788 would lose 8%.
    answers = Answers(lost_if_price_up_10=2, lost_if_competitors_cut_10=10)
    cut = Strategy("s", price_change=-10)
    month = play_out(CAFE, cut, Outside(competitors=MATCH), answers)
    assert month.demand == 4000


# ------------------------------------------------- 5.5: marketing


@pytest.mark.parametrize(
    "extra, customers, extra_profit",
    [
        # log2(1 + 1) = 1:       4% = 160;             160 x 13 - 1,000
        (1000, 4160, 1080),
        # log2(1 + 2) = 1.584963: 6.33985% = 253.594;  253.594 x 13 - 2,000
        (2000, 4253.594, 1296.72),
        # log2(1 + 3) = 2:       8% = 320;             320 x 13 - 3,000
        (3000, 4320, 1160),
    ],
)
def test_extra_marketing_has_less_and_less_effect(extra, customers, extra_profit):
    month = play_out(CAFE, Strategy("s", marketing_change=extra), CALM, LIKELY)
    assert month.demand == near(customers, 0.001)
    assert month.profit - 8000 == near(extra_profit, 0.02)


def test_the_owner_can_change_the_amount_in_the_marketing_question():
    # The answer (4 in 100) is now about AED 500, so AED 500 brings 4%.
    answers = replace(LIKELY, marketing_question_amount=500)
    month = play_out(CAFE, Strategy("s", marketing_change=500), CALM, answers)
    assert month.demand == near(4160, 1e-6)


@pytest.mark.parametrize(
    "change, customers, profit",
    [
        # 8% x 1,000/2,000 = 4% lost;  3,840 x 13 - 43,000
        (-1000, 3840, 6920),
        # All of it: 8% lost;          3,680 x 13 - 42,000
        (-2000, 3680, 5840),
    ],
)
def test_cutting_marketing_follows_a_straight_line(change, customers, profit):
    month = play_out(CAFE, Strategy("s", marketing_change=change), CALM, LIKELY)
    assert month.demand == near(customers, 1e-6)
    assert month.profit == near(profit, 1e-6)


# ------------------------------------------------- 5.6: demand


def test_effects_are_multiplied():
    # 4,000 x 0.958214 x 1.04 = 3,986.17
    month = play_out(CAFE, SMALL_RISE, CALM, LIKELY)
    assert month.demand == near(3986.17, 0.02)


# ------------------------------------------------- 5.7: staff and capacity


@pytest.mark.parametrize(
    "staff, capacity, sold, turned_away, profit",
    [
        # 5 x 900;  4,500 x 13 - 44,000
        (5, 4500, 4500, 500, 14500),
        # 6 x 900;  5,000 x 13 - 48,000
        (6, 5400, 5000, 0, 17000),
        # 7 x 900 = 6,300, but the premises hold 6,000;  5,000 x 13 - 52,000
        (7, 6000, 5000, 0, 13000),
        # 4 x 900;  3,600 x 13 - 40,000
        (4, 3600, 3600, 1400, 6800),
        # Part-time: 2.5 x 900 = 2,250;  2,250 x 13 - 34,000
        (2.5, 2250, 2250, 2750, -4750),
    ],
)
def test_staff_when_5000_people_want_to_buy(
    staff, capacity, sold, turned_away, profit
):
    strategy = Strategy("s", staff=staff)
    month = play_out(CAFE, strategy, CALM, LIKELY, starting_demand=5000)
    assert month.capacity == near(capacity, 1e-6)
    assert month.units_sold == near(sold, 1e-6)
    assert month.turned_away == near(turned_away, 1e-6)
    assert month.profit == near(profit, 1e-6)


def test_extra_staff_do_not_create_demand():
    month = play_out(CAFE, Strategy("s", staff=6), CALM, LIKELY)
    assert month.units_sold == 4000
    assert month.profit == near(4000, 1e-6)  # 8,000 - 4,000


def test_people_turned_away_today_still_want_to_buy():
    # Sales 4,500 = capacity, plus 500 turned away: 5,000 want to buy.
    full = replace(CAFE, units_sold=4500, busy_units=5500, turned_away=500)
    assert today(full).demand == 5000
    assert today(full).units_sold == 4500
    month = play_out(full, Strategy("s", staff=6), CALM, LIKELY)
    assert month.units_sold == 5000
    assert month.profit == near(17000, 1e-6)


def test_turned_away_is_ignored_when_the_business_is_not_full():
    # The question is only asked when normal sales equal capacity (3.1).
    assert today(replace(CAFE, turned_away=500)).demand == 4000


# ------------------------------------------------- 5.8: costs


def test_brief_example_change_nothing():
    month = play_out(CAFE, NOTHING, LIKELY_OUTSIDE, LIKELY)
    assert month.cost_per_unit == near(7.70, 1e-9)  # 7 x 1.10
    assert month.revenue == near(80000, 1e-6)
    assert month.profit == near(5200, 1e-6)  # 80,000 - 30,800 - 44,000
    assert month.margin == near(0.065, 1e-9)  # 5,200 / 80,000


def test_brief_example_raise_prices_10():
    month = play_out(CAFE, RAISE_10, LIKELY_OUTSIDE, LIKELY)
    assert month.units_sold == near(3680, 1e-6)
    assert month.revenue == near(80960, 1e-6)
    assert month.cost_of_sales == near(28336, 1e-6)  # 7.70 x 3,680
    assert month.profit == near(8624, 1e-6)  # 80,960 - 28,336 - 44,000
    assert month.margin == near(0.10652, 1e-5)  # 8,624 / 80,960


def test_supplier_own_and_fixed_cost_changes():
    # Cost per unit: 7 x 1.10 x 0.80 = 6.16.  Fixed: 22,000 x 1.05 = 23,100.
    # 4,000 x (20 - 6.16) = 55,360;  - 23,100 - 20,000 - 2,000 = 10,260
    outside = Outside(supplier_cost_change=10, fixed_cost_change=5)
    month = play_out(CAFE, Strategy("s", own_cost_change=-20), outside, LIKELY)
    assert month.cost_per_unit == near(6.16, 1e-9)
    assert month.fixed_costs == near(23100, 1e-6)
    assert month.profit == near(10260, 1e-6)


def test_everything_at_once():
    # Customers: 4,000 x 0.92 x 0.95 x 1.04 = 3,635.84
    # Each earns: 22 - 7 x 1.10 x 0.80 = 22 - 6.16 = 15.84
    # 3,635.84 x 15.84 = 57,591.7056
    # Other costs: 22,000 + 6 x 4,000 + 3,000 = 49,000
    outside = Outside(supplier_cost_change=10, competitors=CUT, competitor_cut=10)
    strategy = Strategy(
        "s", price_change=10, own_cost_change=-20, marketing_change=1000, staff=6
    )
    month = play_out(CAFE, strategy, outside, LIKELY)
    assert month.units_sold == near(3635.84, 1e-6)
    assert month.profit == near(8591.7056, 1e-5)


# ------------------------------------------------- 5.10: break-even


def test_break_even_loss():
    # (20 - 7.70) / (22 - 7.70) = 12.30 / 14.30 = 0.860140;  1 - that
    assert break_even_loss(CAFE, RAISE_10, LIKELY_OUTSIDE, LIKELY) == near(
        0.139860, 1e-6
    )


def test_break_even_loss_really_gives_the_same_profit():
    # Keep 0.860140 of 4,000 = 3,440.56;  x 14.30 = 49,200;  - 44,000 = 5,200,
    # which is what "change nothing" earns. Set the answer to exactly that loss.
    loss = break_even_loss(CAFE, RAISE_10, LIKELY_OUTSIDE, LIKELY)
    answers = replace(LIKELY, lost_if_price_up_10=loss * 100)
    month = play_out(CAFE, RAISE_10, LIKELY_OUTSIDE, answers)
    assert month.profit == near(5200, 1e-6)


def test_break_even_for_a_price_cut_is_a_share_to_gain():
    # New price 20 x 0.90 = 18.  12.30 / (18 - 7.70) = 12.30 / 10.30 = 1.194175
    # A "loss" of 1 - 1.194175 = -0.194175 means 19.4 more of every 100.
    cut = Strategy("s", price_change=-10)
    loss = break_even_loss(CAFE, cut, LIKELY_OUTSIDE, LIKELY)
    assert loss == near(-0.194175, 1e-6)
    # Check: 4,000 x 1.194175 = 4,776.70 customers x 10.30 = 49,200, less
    # 44,000 = 5,200, the same as changing nothing.
    assert 4000 * (1 - loss) * 10.30 - 44000 == near(5200, 1e-6)


def test_no_break_even_when_the_cut_price_only_covers_the_cost():
    # Price 20 without VAT, cost 18: cut 10%, each sale earns 0. No number of
    # customers makes up for that.
    business = replace(CAFE, price=20, price_includes_vat=False, cost_per_unit=18)
    cut = Strategy("s", price_change=-10)
    assert break_even_loss(business, cut, CALM, LIKELY) is None


@pytest.mark.parametrize(
    "strategy",
    [
        NOTHING,
        MORE_MARKETING,
        SMALL_RISE,
        Strategy("s", price_change=10, own_cost_change=-5),
        Strategy("s", price_change=10, staff=6),
    ],
)
def test_break_even_is_only_for_price_changes(strategy):
    assert break_even_loss(CAFE, strategy, LIKELY_OUTSIDE, LIKELY) is None


def test_break_even_is_not_shown_when_capacity_is_the_limit():
    full = replace(CAFE, units_sold=4500, busy_units=5500, turned_away=500)
    assert break_even_loss(full, RAISE_10, LIKELY_OUTSIDE, LIKELY) is None


# ------------------------------------------------- 5.11: one answer at a time


@pytest.mark.parametrize(
    "demand, lost, supplier, profit",
    [
        # Quiet and busy month: customers x 0.92 x 14.30 - 44,000
        (3500, 8, 10, 2046),  # 3,220 x 14.30 = 46,046
        (4700, 8, 10, 17833.2),  # 4,324 x 14.30 = 61,833.2
        # Customers lost: 4 or 20 of every 100
        (4000, 4, 10, 10912),  # 3,840 x 14.30 = 54,912
        (4000, 20, 10, 1760),  # 3,200 x 14.30 = 45,760
        # Supplier costs: 7 x 1.05 = 7.35 and 7 x 1.18 = 8.26
        (4000, 8, 5, 9912),  # 3,680 x 14.65 = 53,912
        (4000, 8, 18, 6563.2),  # 3,680 x 13.74 = 50,563.2
    ],
)
def test_what_matters_most_figures(demand, lost, supplier, profit):
    month = play_out(
        CAFE,
        RAISE_10,
        Outside(supplier_cost_change=supplier),
        Answers(lost_if_price_up_10=lost),
        starting_demand=demand,
    )
    assert month.profit == near(profit, 1e-6)


def test_low_likely_and_high_answers_can_be_picked_out():
    assert at(ANSWERS, "low").lost_if_price_up_10 == 4
    assert at(ANSWERS, "high").lost_if_price_up_10 == 20
    assert at(OUTSIDE, "high").supplier_cost_change == 18
    assert at(ANSWERS, "low").marketing_question_amount == 1000


def test_margin_is_not_available_when_revenue_rounds_to_nothing():
    # A sliver of revenue gave margins such as -30000000000000000%.
    month = play_out(CAFE, NOTHING, at(OUTSIDE, "likely"), at(ANSWERS, "likely"), 1e-9)
    assert month.margin is None
