"""The page itself: what it opens with, what it asks and what it rejects."""

import tomllib
from pathlib import Path

from streamlit.testing.v1 import AppTest

from decisionlab import demo
from decisionlab.fakedata import fake_sales, to_csv
from decisionlab.price_response import answers, estimate
from decisionlab.salesfile import read_sales, suggestions
from decisionlab.simulate import compare

APP = Path(__file__).resolve().parents[1] / "app.py"
SAMPLES = APP.parent / "sample_data"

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


def test_results_name_the_biggest_unknown_you_can_research():
    words = words_on(results_tab(open_app()))
    assert (
        "Raise prices 10%: the biggest unknown you can research is how many "
        "customers would leave after a price rise." in words
    )


# ------------------------------------------------- assumptions and working


def assumptions_tab(app):
    tab = app.tabs[3]
    assert tab.label == "Assumptions and working"
    return tab


def assumption_table(app):
    table = assumptions_tab(app).table[0].value
    return {name: (row["Value"], row["Where it came from"]) for name, row in table.iterrows()}


def test_every_assumption_is_listed_with_its_label():
    rows = assumption_table(open_app())
    assert rows["Price per visit"] == ("AED 21", "Your estimate")
    assert rows["Units sold in a normal month"] == ("4,000", "Your estimate")
    assert rows["Change in supplier cost per unit (low / likely / high)"] == (
        "+5% / +10% / +18%",
        "Your estimate",
    )


def test_assumptions_follow_what_is_typed():
    app = open_app()
    set_number(app, "price", 30.0)
    assert assumption_table(app)["Price per visit"] == ("AED 30", "Your estimate")


def test_the_working_shows_the_plan_example():
    # PLAN.md section 5.8: today 8,000, change nothing 5,200, raise 10% 8,624.
    working = assumptions_tab(open_app()).table[1].value
    assert list(working.loc["Profit"])[:3] == ["8,000", "5,200", "8,624"]


def test_formulas_and_limits_are_shown():
    words = words_on(assumptions_tab(open_app()))
    assert "net price = price ÷ 1.05" in words
    assert "Profit means profit before" in words


def test_the_formulas_stay_when_there_are_errors():
    app = open_app()
    set_number(app, "price", None)
    assert not assumptions_tab(app).table
    assert "net price = price ÷ 1.05" in words_on(assumptions_tab(app))


# ------------------------------------------------- the sales file


def upload(app, name="fictional_sales.csv", data=None):
    if data is None:
        data = (SAMPLES / name).read_bytes()
    app.file_uploader[0].upload(name, data, "text/csv").run()
    assert not app.exception
    return app


def label(app, key):
    return app.number_input(key=key).label


def test_uploading_fills_the_sales_numbers_and_labels_them():
    app = upload(open_app())
    report = read_sales("x.csv", (SAMPLES / "fictional_sales.csv").read_bytes())
    expected = {**suggestions(report), **answers(estimate(report.weeks))}
    assert len(expected) == 6
    for key, value in expected.items():
        assert app.number_input(key=key).value == value
        assert label(app, key).endswith("From your data")
    assert label(app, "price").endswith("Your estimate")
    rows = assumption_table(app)
    assert rows["Units sold in a normal month"][1] == "From your data"
    assert "come from your sales file" in words_on(results_tab(app))
    assert "not sales data" not in words_on(results_tab(app))


def test_typing_over_a_number_from_the_file_changes_its_label():
    app = upload(open_app())
    set_number(app, "units_sold", 4100.0)
    assert app.number_input(key="units_sold").value == 4100
    assert label(app, "units_sold").endswith("Your estimate")
    assert label(app, "busy_units").endswith("From your data")


def test_removing_the_file_brings_the_old_numbers_back():
    app = upload(open_app())
    app.file_uploader[0].set_value(None).run()
    assert app.number_input(key="units_sold").value == 4000
    assert label(app, "units_sold").endswith("Your estimate")
    assert "not sales data" in words_on(results_tab(app))


def test_rows_left_out_are_reported():
    app = upload(open_app(), "fictional_sales_with_mistakes.csv")
    words = words_on(app.tabs[0])
    assert "left out" in words
    assert "may be too low: March 2024, April 2024, May 2024" in words
    months = app.tabs[0].table[0].value
    assert months.loc["March 2024", "Used"] == "Yes, but rows were left out"
    assert months.loc["June 2024", "Used"] == "Yes"
    assert "no usable date" in words
    assert "cannot tell a copy from a second real sale" in words


def test_a_bad_file_says_why_and_changes_nothing():
    app = upload(open_app(), "a.csv", b"")
    assert "empty" in " ".join(e.value for e in app.tabs[0].error)
    assert app.number_input(key="units_sold").value == 4000


def test_the_price_warning_appears_once_vat_is_answered():
    app = upload(open_app())
    assert any("say whether the prices in your sales file include VAT" in w.value for w in app.warning)
    set_number(app, "s2_price_change", 20.0)
    app.radio(key="file_includes_vat").set_value(True).run()
    assert any("beyond the prices your sales file" in w.value for w in app.warning)


PRICE_ROW = "Customers lost per 100 if you raise prices 10% (low / likely / high)"
PROOF = "does not prove that price caused"


def test_the_price_answer_comes_from_the_file_with_its_limit():
    app = upload(open_app())
    assert label(app, "lost_if_price_up_10_likely").endswith("From your data")
    assert assumption_table(app)[PRICE_ROW][1] == "From your data"
    for tab in app.tabs[:3]:
        assert PROOF in words_on(tab)
    assert "react to price also comes from it" in words_on(results_tab(app))


def test_a_price_cut_is_not_an_assumption_when_the_data_covers_it():
    app = upload(open_app())
    set_number(app, "s2_price_change", -5.0)
    assert "for a price cut is an assumption" not in words_on(results_tab(app))


def test_typing_over_one_price_answer_makes_it_your_estimate():
    app = upload(open_app())
    set_number(app, "lost_if_price_up_10_high", 30.0)
    assert assumption_table(app)[PRICE_ROW][1] == "Your estimate"
    assert "including how customers react to price, is your" in words_on(results_tab(app))
    assert PROOF not in words_on(results_tab(app))


def test_a_short_history_keeps_your_estimate_and_says_why():
    app = upload(open_app(), data=to_csv(fake_sales(weeks=20)).encode())
    assert app.number_input(key="lost_if_price_up_10_likely").value == 8
    assert label(app, "lost_if_price_up_10_likely").endswith("Your estimate")
    for tab in app.tabs[:2]:
        assert "the history is too short: 20 full weeks" in words_on(tab)
    assert PROOF not in words_on(results_tab(app))


def test_removing_the_file_brings_the_price_answer_back():
    app = upload(open_app())
    app.file_uploader[0].set_value(None).run()
    assert not app.exception
    assert app.number_input(key="lost_if_price_up_10_likely").value == 8
    assert PROOF not in words_on(app.tabs[1])


def test_the_screen_says_the_file_is_not_saved():
    words = words_on(open_app().tabs[0])
    assert "not saved" in words
    assert "customer names" in words


# ------------------------------------------------- step 9: trying to break it


def test_an_absurd_number_gives_a_message_not_a_crash():
    app = open_app()
    set_number(app, "fixed_costs", 1e308)
    assert "Fixed costs is too large." in error_text(app)


def test_symbols_in_a_name_are_shown_as_typed():
    # Two dollar signs used to turn the words between them into a formula.
    app = open_app()
    app.text_input(key="s2_name").set_value("1. Cut $5 or $6 *now*").run()
    set_number(app, "s2_price_change", 30.0)
    shown = r"1\. Cut \$5 or \$6 \*now\*"
    assert f"{shown} earned more" in words_on(results_tab(app))
    assert any(shown in warning.value for warning in app.warning)
    # Tables read symbols as formatting too.
    assert all(table.value.index[1] == shown for table in results_tab(app).table[:2])
    assert shown in assumptions_tab(app).table[1].value.columns
    assert f"Strategy: {shown}" in assumption_table(app)


def test_strategies_called_today_do_not_crash_the_working():
    app = open_app()
    app.text_input(key="s2_name").set_value("Today").run()
    app.text_input(key="s3_name").set_value("Today (strategy)").run()
    assert not app.exception
    columns = list(assumptions_tab(app).table[1].value.columns)
    assert len(set(columns)) == 5


def test_a_new_file_asks_the_vat_question_again():
    app = upload(open_app())
    app.radio(key="file_includes_vat").set_value(True).run()
    upload(app, "fictional_sales_with_mistakes.csv")
    assert app.radio(key="file_includes_vat").value is None


def test_break_even_says_what_it_assumes():
    assert "your likely supplier cost" in words_on(results_tab(open_app()))


# ------------------------------------------------- after step 9: owner's decisions


def test_the_upload_limit_is_10_mb():
    settings = tomllib.loads((APP.parent / ".streamlit/config.toml").read_text("utf-8"))
    assert settings["server"]["maxUploadSize"] == 10


def test_when_everything_loses_money_the_page_says_did_better():
    app = open_app()
    set_number(app, "fixed_costs", 50000.0)
    tab = results_tab(app)
    assert "Raise prices 10% did better than changing nothing" in words_on(tab)
    assert "earned more" not in words_on(tab)
    assert tab.table[1].value.columns[1] == "Doing better than changing nothing"


def test_long_gaps_are_named_and_a_long_list_is_cut_short():
    lines = [f"2026-0{month}-01,10,21" for month in range(1, 7)]
    app = upload(open_app(), data="\n".join(["date,units,price", *lines]).encode())
    words = words_on(app.tabs[0])
    assert "2 Jan 2026 to 31 Jan 2026 (30 days)" in words
    assert "and 2 more" in words
