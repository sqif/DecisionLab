"""The page itself: what it opens with, what it asks and what it rejects."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

from decisionlab import demo
from decisionlab.simulate import compare

APP = Path(__file__).resolve().parents[1] / "app.py"

# Streamlit can be slow to start, so allow much more than its usual 3 seconds.
SECONDS = 30


def open_app():
    app = AppTest.from_file(str(APP), default_timeout=SECONDS).run()
    assert not app.exception
    return app


def keys(app):
    return {box.key for box in app.number_input}


def set_number(app, key, value):
    app.number_input(key=key).set_value(value).run()
    assert not app.exception


def error_text(app):
    return " ".join(error.value for error in app.error)


def test_app_opens_with_the_demo_cafe_labelled_fictional():
    app = open_app()
    assert app.title[0].value == "DECISIONLAB"
    assert "fictional" in app.info[0].value
    assert app.text_input(key="business_name").value == "Demo Café (fictional)"
    assert app.number_input(key="price").value == 21
    assert app.number_input(key="s2_price_change").value == 10
    assert not app.error
    assert not app.warning


def test_every_number_box_says_where_its_value_came_from():
    app = open_app()
    assert all("Your estimate" in box.label for box in app.number_input)


def test_only_the_questions_in_use_are_asked():
    shown = keys(open_app())
    assert "lost_if_price_up_10_likely" in shown
    assert "gained_from_marketing_likely" in shown
    for hidden in (
        "lost_if_competitors_cut_10_likely",
        "lost_if_marketing_stopped_likely",
        "competitor_cut",
        "premises_capacity",
        "turned_away",
    ):
        assert hidden not in shown


def test_change_nothing_alone_needs_no_strategy_questions():
    app = open_app()
    app.selectbox(key="strategy_count").set_value(1).run()
    assert "lost_if_price_up_10_likely" not in keys(app)
    assert "gained_from_marketing_likely" not in keys(app)
    assert not app.error


def test_competitors_cutting_asks_two_more_things_and_remembers_the_answers():
    app = open_app()
    app.radio(key="competitors").set_value("cut").run()
    assert app.number_input(key="competitor_cut").value == 10
    set_number(app, "lost_if_competitors_cut_10_likely", 7.0)

    app.radio(key="competitors").set_value("hold").run()
    assert "competitor_cut" not in keys(app)
    app.radio(key="competitors").set_value("cut").run()
    assert app.number_input(key="lost_if_competitors_cut_10_likely").value == 7


def test_adding_staff_asks_about_the_premises():
    app = open_app()
    set_number(app, "s2_staff", 6.0)
    assert app.number_input(key="premises_capacity").value == 6000
    assert not app.error


def test_cutting_marketing_asks_what_stopping_would_lose():
    app = open_app()
    set_number(app, "s3_marketing_change", -1000.0)
    assert app.number_input(key="lost_if_marketing_stopped_likely").value == 8


def test_selling_at_capacity_asks_who_is_turned_away():
    app = open_app()
    set_number(app, "capacity", 4000.0)
    assert app.number_input(key="turned_away").value == 0


def test_an_impossible_price_is_rejected_in_plain_words():
    app = open_app()
    set_number(app, "price", -5.0)
    assert "Price per unit must be above 0." in error_text(app)
    assert not app.success


def test_an_emptied_box_is_reported_as_missing():
    app = open_app()
    set_number(app, "cost_per_unit", None)
    assert "Cost per unit is missing." in error_text(app)


def test_a_warning_reaches_the_screen():
    app = open_app()
    set_number(app, "s2_price_change", 30.0)
    assert any("much bigger than the 10%" in warning.value for warning in app.warning)


def test_the_fictional_notice_stays_after_typing_your_own_numbers():
    app = open_app()
    set_number(app, "price", 30.0)
    assert "fictional" in app.info[0].value


def test_there_is_no_button_to_reload_the_demo_cafe():
    assert not open_app().button


def test_part_time_staff_can_be_typed():
    app = open_app()
    set_number(app, "staff", 2.5)
    assert app.number_input(key="staff").value == 2.5
    assert not app.error


def test_the_premises_box_is_with_the_strategies():
    app = open_app()
    set_number(app, "s2_staff", 6.0)
    change_screen = app.tabs[1]
    assert change_screen.label == "What could change"
    assert "premises_capacity" in {box.key for box in change_screen.number_input}


# ------------------------------------------------- results


def results_tab(app):
    tab = app.tabs[2]
    assert tab.label == "Results"
    return tab


def test_results_match_the_calculation_code():
    tables = [table.value for table in results_tab(open_app()).table]
    outcomes = compare(demo.BUSINESS, demo.OUTSIDE, demo.ANSWERS, demo.STRATEGIES)
    profit, chances = tables[0], tables[1]
    assert list(profit.index) == [outcome.strategy for outcome in outcomes]
    for row, outcome in zip(profit.itertuples(index=False), outcomes):
        assert list(row) == [
            f"{outcome.profit.bad:,.0f}",
            f"{outcome.profit.typical:,.0f}",
            f"{outcome.profit.good:,.0f}",
        ]
    # 2.1% of runs lose money; 82.0% of runs beat changing nothing.
    assert list(chances.iloc[0]) == ["about 2 in 100", "–"]
    assert chances.iloc[1, 1] == "about 82 in 100"


def test_results_show_what_matters_most():
    tables = [table.value for table in results_tab(open_app()).table]
    # The plan's table for "Raise prices 10%" (section 5.11).
    raise_10 = next(
        table for table in tables if "15,787" in table.to_string()
    )
    assert list(raise_10.index) == [
        "How busy the month is",
        "How strongly customers react to your price",
        "Supplier costs",
    ]
    assert list(raise_10.iloc[1]) == ["10,912", "1,760", "9,152"]


def test_results_show_the_break_even():
    app = open_app()
    words = " ".join(item.value for item in results_tab(app).markdown)
    assert "fewer than about 14 of every 100" in words
    set_number(app, "s2_price_change", -10.0)
    words = " ".join(item.value for item in results_tab(app).markdown)
    assert "at least 20 more customers per 100" in words


def test_no_results_until_the_errors_are_fixed():
    app = open_app()
    set_number(app, "price", None)
    assert not results_tab(app).table


def test_results_change_when_an_input_changes():
    app = open_app()
    before = results_tab(app).table[0].value.iloc[0, 1]
    set_number(app, "fixed_costs", 23000.0)
    after = results_tab(app).table[0].value.iloc[0, 1]
    # AED 1,000 more in fixed costs takes AED 1,000 off every month's profit.
    change = int(before.replace(",", "")) - int(after.replace(",", ""))
    assert change in (999, 1000, 1001)  # each figure is rounded


def words_on(tab):
    boxes = [*tab.markdown, *tab.caption, *tab.warning]
    return " ".join(box.value for box in boxes)


def test_results_explain_each_strategy_in_plain_words():
    words = words_on(results_tab(open_app()))
    assert "Raise prices 10% earned more than changing nothing in most runs" in words
    assert "matters most" in words
    assert "Based on your estimates, not sales data." in words
    assert "you should" not in words.lower()
    assert "you will earn" not in words.lower()


def test_a_blank_strategy_says_same_as_changing_nothing():
    app = open_app()
    set_number(app, "s2_price_change", 0.0)
    tab = results_tab(app)
    assert "Raise prices 10%: Same as changing nothing." in words_on(tab)
    assert tab.table[1].value.iloc[1, 1] == "Same as changing nothing"


def test_a_big_chance_of_losing_money_is_shown_as_a_risk():
    app = open_app()
    set_number(app, "fixed_costs", 28000.0)
    assert any(
        box.value.startswith("Risk: Change nothing lost money")
        for box in results_tab(app).warning
    )


def test_a_price_cut_is_flagged_as_an_assumption():
    app = open_app()
    note = "Using your answer about a price rise for a price cut is an assumption."
    assert note not in words_on(results_tab(app))
    set_number(app, "s2_price_change", -10.0)
    assert note in words_on(results_tab(app))


def test_results_have_charts():
    charts = results_tab(open_app()).get("vega_lite_chart")
    # Profit, units, revenue, margin, and "what matters most" for 4 strategies.
    assert len(charts) == 8
