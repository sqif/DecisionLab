"""The demo cafe, and turning what is on screen into calculation inputs."""

from dataclasses import replace

from decisionlab import demo
from decisionlab.form import (
    demo_values,
    fill_from_sales,
    from_data,
    read_form,
    read_strategies,
    undo_sales,
)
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


# ------------------------------------------------- filling boxes from a sales file


def test_a_sales_file_fills_the_boxes_and_they_are_marked():
    values = demo_values()
    fill_from_sales(values, {"units_sold": 3000})
    assert values["units_sold"] == 3000.0
    assert from_data(values) == {"units_sold"}


def test_typing_over_a_filled_box_makes_it_an_estimate():
    values = demo_values()
    fill_from_sales(values, {"units_sold": 3000, "busy_units": 3300})
    values["units_sold"] = 3100.0
    assert from_data(values) == {"busy_units"}


def test_removing_the_file_puts_back_what_was_there():
    values = demo_values()
    fill_from_sales(values, {"units_sold": 3000, "busy_units": 3300})
    values["busy_units"] = 9000.0  # typed by the owner: it stays
    undo_sales(values)
    assert values["units_sold"] == 4000
    assert values["busy_units"] == 9000
    assert from_data(values) == set()


def test_a_second_file_replaces_the_first():
    values = demo_values()
    fill_from_sales(values, {"units_sold": 3000, "quiet_units": 2000})
    fill_from_sales(values, {"units_sold": 3200})
    assert values["quiet_units"] == 3500  # the demo value, not the first file's
    undo_sales(values)
    assert values["units_sold"] == 4000
