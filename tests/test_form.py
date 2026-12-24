"""The demo cafe, and turning what is on screen into calculation inputs."""

from dataclasses import replace

from decisionlab import demo
from decisionlab.form import demo_values, read_form, read_strategies
from tests.demo_cafe import ANSWERS, CAFE, OUTSIDE, STRATEGIES


def test_demo_cafe_matches_the_plan():
    """tests/demo_cafe.py holds the numbers of PLAN.md section 3."""
    assert demo.BUSINESS == CAFE
    # The plan also gives 10% as the competitor cut, used only if they cut.
    assert demo.OUTSIDE == replace(OUTSIDE, competitor_cut=10)
    assert demo.ANSWERS == ANSWERS
    assert demo.STRATEGIES == STRATEGIES


def test_the_opening_screen_reads_back_as_the_demo_cafe():
    assert read_form(demo_values()) == (
        demo.BUSINESS,
        demo.OUTSIDE,
        demo.ANSWERS,
        demo.STRATEGIES,
    )


def test_an_unnamed_strategy_gets_a_number():
    values = demo_values()
    values["s2_name"] = "  "
    assert read_form(values)[3][1].name == "Strategy 2"


def test_two_strategies_with_the_same_name_are_told_apart():
    values = demo_values()
    values["s2_name"] = values["s3_name"] = "Change nothing"
    names = [strategy.name for strategy in read_strategies(values)]
    assert names[:3] == ["Change nothing", "Change nothing (2)", "Change nothing (3)"]
