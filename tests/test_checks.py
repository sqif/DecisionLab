"""PLAN.md section 7: rejected inputs and warnings."""

from dataclasses import replace

import pytest

from decisionlab.checks import check_inputs
from decisionlab.engine import CUT, MATCH, Answers, Outside, Range, Strategy
from tests.demo_cafe import ANSWERS, CAFE, NOTHING, OUTSIDE, RAISE_10, STRATEGIES


def check(business=CAFE, outside=OUTSIDE, answers=ANSWERS, strategies=STRATEGIES):
    return check_inputs(business, outside, answers, strategies)


def assert_rejected(text, **inputs):
    errors, warnings = check(**inputs)
    assert len(errors) == 1, errors
    assert text in errors[0]
    assert warnings == []


def assert_warned(text, **inputs):
    errors, warnings = check(**inputs)
    assert errors == []
    assert len(warnings) == 1, warnings
    assert text in warnings[0]


def test_demo_cafe_has_no_errors_or_warnings():
    assert check() == ([], [])


# ------------------------------------------------- rejected: the business


NUMBERS = [
    "price",
    "units_sold",
    "quiet_units",
    "busy_units",
    "cost_per_unit",
    "fixed_costs",
    "staff",
    "cost_per_staff",
    "marketing",
    "capacity",
]


@pytest.mark.parametrize("field", NUMBERS)
@pytest.mark.parametrize(
    "value, text",
    [
        (None, "is missing"),
        ("lots", "must be a number"),
        (float("nan"), "must be a number"),
        (float("inf"), "must be a number"),
        (True, "must be a number"),
    ],
)
def test_missing_and_non_number_values(field, value, text):
    errors, _ = check(business=replace(CAFE, **{field: value}))
    assert len(errors) == 1, errors
    assert text in errors[0]


@pytest.mark.parametrize("field", NUMBERS)
def test_negative_values(field):
    errors, _ = check(business=replace(CAFE, **{field: -1}))
    assert errors


@pytest.mark.parametrize("price", [0, -5])
def test_price_must_be_above_zero(price):
    # The message must not suggest 0, because 0 is rejected too.
    assert_rejected(
        "Price per unit must be above 0", business=replace(CAFE, price=price)
    )


def test_vat_question_must_be_answered():
    assert_rejected("VAT", business=replace(CAFE, price_includes_vat=None))


def test_sales_above_capacity():
    assert_rejected(
        "You sell more than your maximum. Please check one of them.",
        business=replace(CAFE, units_sold=4600),
    )


def test_quiet_month_busier_than_normal():
    assert_rejected("quiet month", business=replace(CAFE, quiet_units=4100))


def test_busy_month_quieter_than_normal():
    assert_rejected("busy month", business=replace(CAFE, busy_units=3900))


def test_fewer_than_one_staff_member():
    assert_rejected("1 or more", business=replace(CAFE, staff=0))
    assert_rejected("1 or more", strategies=[NOTHING, Strategy("s", staff=0)])


def test_busy_month_must_cover_people_turned_away():
    # 4,500 sold + 500 turned away = 5,000 wanted, more than a 4,700 busy month.
    full = replace(CAFE, units_sold=4500, turned_away=500)
    assert_rejected("turn away", business=full)
    assert check(business=replace(full, busy_units=5000))[0] == []


# ------------------------------------------------- rejected: ranges


@pytest.mark.parametrize("bad", [Range(9, 8, 20), Range(4, 21, 20), Range(20, 8, 4)])
def test_low_likely_high_out_of_order(bad):
    assert_rejected("out of order", answers=replace(ANSWERS, lost_if_price_up_10=bad))
    assert_rejected("out of order", outside=replace(OUTSIDE, supplier_cost_change=bad))


@pytest.mark.parametrize(
    "field, outside, strategy",
    [
        ("lost_if_price_up_10", OUTSIDE, RAISE_10),
        ("lost_if_competitors_cut_10", replace(OUTSIDE, competitors=MATCH), NOTHING),
        ("lost_if_marketing_stopped", OUTSIDE, Strategy("s", marketing_change=-500)),
    ],
)
def test_lose_answers_must_be_below_100(field, outside, strategy):
    def with_high(high):
        return replace(ANSWERS, **{field: Range(4, 8, high)})

    inputs = dict(outside=outside, strategies=[strategy])
    assert_rejected("below 100", answers=with_high(100), **inputs)
    assert check(answers=with_high(99), **inputs)[0] == []


def test_a_question_in_use_must_be_answered():
    answers = replace(ANSWERS, lost_if_price_up_10=None)
    assert_rejected("low, a likely and a high", answers=answers)


def test_questions_not_in_use_can_be_left_blank():
    assert check(answers=Answers(), strategies=[NOTHING]) == ([], [])


# ------------------------------------------------- rejected: strategies


@pytest.mark.parametrize("change, allowed", [(-51, 0), (-50, 1), (100, 1), (101, 0)])
def test_price_change_limits(change, allowed):
    errors, _ = check(strategies=[NOTHING, Strategy("s", price_change=change)])
    assert (errors == []) == bool(allowed)


def test_cutting_more_marketing_than_is_spent():
    assert_rejected(
        "cannot cut more marketing",
        strategies=[NOTHING, Strategy("s", marketing_change=-2001)],
    )
    assert check(strategies=[Strategy("s", marketing_change=-2000)]) == ([], [])


def test_premises_limit_is_needed_only_when_a_strategy_adds_staff():
    unknown = replace(CAFE, premises_capacity=None)
    assert check(business=unknown) == ([], [])
    more_staff = [NOTHING, Strategy("s", staff=6)]
    assert_rejected("premises", business=unknown, strategies=more_staff)


def test_premises_limit_below_todays_capacity():
    assert_rejected(
        "premises",
        business=replace(CAFE, premises_capacity=4400),
        strategies=[NOTHING, Strategy("s", staff=6)],
    )


def test_competitor_cut_is_needed_only_if_they_cut():
    assert_rejected("competitors cut", outside=replace(OUTSIDE, competitors=CUT))


# ------------------------------------------------- allowed, with a warning


@pytest.mark.parametrize("change", [21, -21])
def test_warns_about_a_price_change_beyond_20(change):
    # Demand: 21% cheaper brings 0.79 ^ -0.8748 = 1.23 times the customers, so
    # room is made for them to keep this test about one warning.
    roomy = replace(CAFE, capacity=9000)
    big = Strategy("s", price_change=change)
    assert_warned("much bigger than the 10%", business=roomy, strategies=[big])


def test_no_warning_at_exactly_20():
    assert check(strategies=[Strategy("s", price_change=20)]) == ([], [])


def test_warns_about_marketing_above_3_times_the_question():
    # 3 x 1,000 = 3,000 is still fine.
    assert check(strategies=[Strategy("s", marketing_change=3000)]) == ([], [])
    more = Strategy("s", marketing_change=3001)
    assert_warned("3 times", strategies=[more])


def test_warns_when_every_sale_loses_money():
    # Net price 20. Cost today 19, and 19 x 1.10 = 20.90 with likely supplier costs.
    errors, warnings = check(
        business=replace(CAFE, cost_per_unit=19), strategies=[NOTHING]
    )
    assert errors == []
    assert warnings == ["Change nothing: you lose money on every sale."]


def test_net_price_equal_to_cost_earns_nothing_but_is_not_a_loss():
    # Price 20 without VAT, cost 20. Supplier costs +10% then make it 22: a loss.
    business = replace(CAFE, price=20, price_includes_vat=False, cost_per_unit=20)
    _, warnings = check(business=business, strategies=[NOTHING])
    assert warnings == [
        "Today: you earn nothing on each sale.",
        "Change nothing: you lose money on every sale.",
    ]


def test_equal_is_recognised_even_when_the_computer_is_a_hair_out():
    # 7 x 1.10 = 7.70, but the computer gets 7.700000000000001.
    business = replace(CAFE, price=7.7, price_includes_vat=False, cost_per_unit=7)
    _, warnings = check(business=business, strategies=[NOTHING])
    assert warnings == ["Change nothing: you earn nothing on each sale."]


def test_warns_when_low_likely_and_high_are_the_same():
    answers = replace(ANSWERS, lost_if_price_up_10=Range(8, 8, 8))
    assert_warned("hides your uncertainty", answers=answers)


def test_warns_when_quiet_normal_and_busy_months_are_the_same():
    same = replace(CAFE, quiet_units=4000, busy_units=4000)
    assert_warned("This hides your uncertainty", business=same)
    # Only one side the same still leaves a range, so no warning.
    assert check(business=replace(CAFE, quiet_units=4000)) == ([], [])


def test_part_time_staff_are_allowed():
    part_time = replace(CAFE, staff=2.5)
    assert check(business=part_time, strategies=[NOTHING, Strategy("s", staff=3.5)]) == (
        [],
        [],
    )


def test_warns_about_customers_turned_away():
    full = replace(CAFE, units_sold=4500, busy_units=5500, turned_away=500)
    assert_warned(
        "about 500 customers would be turned away",
        business=full,
        strategies=[NOTHING],
    )


# ------------------------------------------------- prices outside the sales file


def price_warnings(price_change, price_seen):
    strategies = [Strategy("Change nothing"), Strategy("New price", price_change=price_change)]
    errors, warnings = check_inputs(CAFE, OUTSIDE, ANSWERS, strategies, price_seen=price_seen)
    assert not errors
    return [w for w in warnings if "sales file" in w]


def test_a_price_above_the_sales_file_is_warned():
    # Demo price without VAT is 20. Up 10% is 22, above the highest price seen.
    assert price_warnings(10, (19, 21)) == [
        "New price: AED 22.00 without VAT is outside the prices in your sales file "
        "(AED 19.00 to 21.00), so the result is less certain."
    ]


def test_a_price_below_the_sales_file_is_warned():
    assert price_warnings(-10, (19, 21))


def test_a_price_inside_the_sales_file_is_not_warned():
    assert price_warnings(5, (19, 21)) == []  # 21 exactly is inside


def data_warnings(price_change, price_seen):
    strategies = [Strategy("Change nothing"), Strategy("New price", price_change=price_change)]
    return check_inputs(
        replace(CAFE, capacity=9000),
        OUTSIDE,
        ANSWERS,
        strategies,
        price_seen=price_seen,
        response_from_data=True,
    )[1]


def test_a_price_beyond_the_data_is_called_a_guess():
    # Demo price without VAT is 20. Up 50% is 30, and the data stops at 24.
    assert data_warnings(50, (20, 24)) == [
        "New price: AED 30.00 without VAT is beyond the prices your sales file could "
        "learn from (AED 20.00 to 24.00). How customers react there is a guess, not "
        "something your data shows."
    ]


def test_a_big_change_inside_the_data_needs_no_warning():
    # 30% up is 26: far more than the 10% question, but the file has seen it.
    assert data_warnings(30, (18, 27)) == []


def test_the_10_percent_warning_stays_until_the_prices_can_be_compared():
    assert any("much bigger than the 10%" in w for w in data_warnings(30, None))


def test_no_price_warning_without_a_file_or_a_price_change():
    assert price_warnings(10, None) == []
    assert price_warnings(0, (30, 40)) == []


# ------------------------------------------------- step 9: trying to break it


@pytest.mark.parametrize("field", NUMBERS)
def test_absurdly_large_numbers_are_rejected(field):
    # Numbers near the computer's limit became "infinity" and crashed the page.
    errors, _ = check_inputs(replace(CAFE, **{field: 1e13}), OUTSIDE, ANSWERS, STRATEGIES)
    assert any("too large" in message for message in errors)


def test_a_marketing_question_about_less_than_a_dirham_is_rejected():
    answers = replace(ANSWERS, marketing_question_amount=1e-308)
    errors, _ = check_inputs(CAFE, OUTSIDE, answers, STRATEGIES)
    assert any("must be 1 or more" in message for message in errors)
