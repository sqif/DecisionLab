"""The page itself: what it opens with, what it asks and what it rejects."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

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
