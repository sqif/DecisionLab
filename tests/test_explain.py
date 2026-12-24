"""Plain-word sentences (PLAN.md section 8)."""

from dataclasses import replace

import pytest

from decisionlab.engine import Strategy, at
from decisionlab.explain import ASSUMPTION_NAMES, break_even_sentence, in_100
from decisionlab.simulate import ASSUMPTIONS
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
        (0, "none of the runs"),
        (1, "all of the runs"),
        # Rounding must not turn "rarely" into "never", or "nearly" into "always".
        (0.0002, "fewer than 1 in 100"),
        (0.9998, "more than 99 in 100"),
    ],
)
def test_shares_in_plain_words(share, words):
    assert in_100(share) == words


def test_every_assumption_has_a_name_in_words():
    assert set(ASSUMPTION_NAMES) == set(ASSUMPTIONS)
