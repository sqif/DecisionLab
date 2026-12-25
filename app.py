"""DECISIONLAB: the screens. The maths lives in the decisionlab/ folder."""

import re
from dataclasses import replace

import pandas as pd
import streamlit as st

from decisionlab.assumptions import (
    ESTIMATE,
    FORMULAS,
    FROM_DATA,
    LIMITS,
    assumption_rows,
    working_rows,
)
from decisionlab.charts import movement_chart, range_chart
from decisionlab.checks import check_inputs
from decisionlab.engine import CUT, HOLD, MATCH, at, today
from decisionlab.explain import (
    ASSUMPTION_NAMES,
    SAME,
    both_lose,
    break_even_sentence,
    comparison_sentence,
    in_100,
    matters_most_sentence,
    researchable_sentence,
    risk_sentence,
)
from decisionlab import price_response
from decisionlab.form import (
    MAX_STRATEGIES,
    POINTS,
    demo_values,
    fill_from_sales,
    from_data,
    questions_in_use,
    read_form,
    response_from_data,
    undo_sales,
)
from decisionlab.salesfile import (
    GAP_DAYS,
    MONTHS_FOR_QUIET_AND_BUSY,
    price_range,
    read_sales,
    suggestions,
)
from decisionlab.simulate import RUNS, compare, what_matters_most

SOURCE = f" · {ESTIMATE}"  # for boxes that a sales file never fills

st.set_page_config(page_title="DECISIONLAB")

# Start from the demo cafe. Writing each value back on every run also stops
# Streamlit forgetting what was typed into a box that is hidden for a while.
DEFAULTS = demo_values()
for key, default in DEFAULTS.items():
    st.session_state[key] = st.session_state.get(key, default)


def plain(text):
    """Show a typed name exactly as typed.

    Streamlit reads symbols as formatting: "$5 or $6" would become a formula.
    """
    text = re.sub(r"([\\`*_$\[\]<~:#|])", r"\\\1", text)
    return re.sub(r"^(\d+|(?=[-+>]))([.)\-+>])", r"\1\\\2", text)


def number(label, key, **options):
    """A number box. value=None lets the owner empty it, and checks.py says so."""
    source = FROM_DATA if key in from_data(st.session_state) else ESTIMATE
    return st.number_input(
        f"{label} · {source}", key=key, value=None, format="%.12g", **options
    )


def low_likely_high(question, key):
    st.markdown(question)
    for point, column in zip(POINTS, st.columns(len(POINTS))):
        with column:
            number(point.capitalize(), f"{key}_{point}")


def read_upload():
    """Runs when a file is chosen or removed, before the page is drawn.

    Only what was found is kept, for this visit. The file itself is not saved.
    """
    uploaded = st.session_state["sales_upload"]
    st.session_state["file_includes_vat"] = None  # a new file, a new answer
    if uploaded is None:
        undo_sales(st.session_state)
        st.session_state["sales"] = None
        st.session_state["price_response"] = None
        return
    report = read_sales(uploaded.name, uploaded.getvalue())
    response = None if report.problem else price_response.estimate(report.weeks)
    st.session_state["sales"] = report
    st.session_state["price_response"] = response
    fill_from_sales(
        st.session_state, {**suggestions(report), **price_response.answers(response)}
    )


def month_use(month):
    if not month.full:
        return "No, part month"
    return "Yes, but rows were left out" if month.lost_rows else "Yes"


def day_words(day):
    return f"{day.day} {day:%b %Y}"


def gap_warning(gaps):
    shown = "; ".join(
        f"{day_words(first)} to {day_words(last)} ({(last - first).days + 1:,} days)"
        for first, last in gaps[:3]
    )
    if len(gaps) > 3:
        shown += f"; and {len(gaps) - 3:,} more"
    return (
        f"Your file has no rows for {GAP_DAYS} days or more in a row: {shown}. If you "
        "sold something then, add it and upload the file again. If you were closed, "
        "those months look quieter than usual. The price estimate skips the weeks "
        "that touch a gap. A mistyped date can also cause this."
    )


def sales_file_section():
    st.subheader("Sales file (optional)")
    st.file_uploader(
        "A CSV or Excel file with the columns date, units sold, and price or revenue",
        type=["csv", "xlsx"],
        key="sales_upload",
        on_change=read_upload,
    )
    st.caption(
        "Please remove customer names first. The file is sent to the computer "
        "that runs this app and read in its memory. It is not saved. Write dates "
        "like 31/01/2026 (day first), 2026-01-31 or 31 Jan 2026. If one row "
        "is one sale, add a receipt number column so that copies can be told from "
        "real sales. Only the first sheet of an Excel file is read."
    )
    report = st.session_state.get("sales")
    if report is None:
        return

    if report.left_out:
        reasons = ", ".join(f"{reason}: {n:,}" for reason, n in report.left_out.items())
        st.warning(
            f"{sum(report.left_out.values()):,} of {report.rows_read:,} rows were "
            f"left out ({reasons}). Nothing was changed or guessed."
        )
    if report.problem:
        st.error(report.problem)
        return
    if report.months_missing_rows:
        st.warning(
            "Rows were left out of these months, so their totals may be too low: "
            f"{', '.join(report.months_missing_rows)}. Any that are full months "
            "still count below."
        )
    if report.unknown_day:
        st.warning(
            f"Rows left out with no usable date: {report.unknown_day:,}. The app "
            "cannot tell which month they belong to, so a month's total may be too "
            "low."
        )
    if report.gaps:
        st.warning(gap_warning(report.gaps))
    if report.repeats_kept:
        st.warning(
            f"Rows identical to an earlier row: {report.repeats_kept:,}. There is "
            "no receipt number, so the app cannot tell a copy from a second real "
            "sale. All were kept. If they are copies, remove them from "
            "the file and upload it again."
        )

    full = sum(month.full for month in report.months)
    found = suggestions(report)
    if not found:
        st.info(
            "The file has no full month with sales, so no monthly sales were "
            "filled in. A full month means the file starts on or before its first "
            "day and ends on or after its last day."
        )
    else:
        text = (
            f"Read {report.rows_used:,} rows with {full} full months. The normal "
            "month below is the middle one."
        )
        if full >= MONTHS_FOR_QUIET_AND_BUSY:
            text += " Quiet and busy are the lowest and highest."
        else:
            text += (
                f" Quiet and busy need {MONTHS_FOR_QUIET_AND_BUSY} full months, "
                "so please check yours."
            )
        st.success(text + " Every other number is still yours to check.")

    with st.expander("See the months in your file"):
        st.table(
            pd.DataFrame(
                [
                    [f"{m.units:,.0f}", f"{m.rows:,}", month_use(m)]
                    for m in report.months
                ],
                index=[m.name for m in report.months],
                columns=["Units sold", "Rows", "Used"],
            )
        )

    st.markdown("**How customers reacted to price**")
    response = st.session_state["price_response"]
    st.write(price_response.summary(response))
    if response.usable:
        st.caption(price_response.NOT_PROOF)

    st.radio(
        "Do the prices or revenue in this file include 5% VAT?",
        [True, False],
        index=None,
        format_func=lambda included: "Yes" if included else "No",
        key="file_includes_vat",
        horizontal=True,
    )
    st.caption(
        "Needed to compare your new prices with the prices in the file, and to "
        "warn you when a new price is beyond them."
    )


def business_tab(asked):
    sales_file_section()
    st.subheader("Your business today")
    st.caption("All amounts are in AED per month.")

    st.text_input("Business name" + SOURCE, key="business_name")
    st.text_input('What is one sale called? (a "unit")' + SOURCE, key="unit")
    unit = plain(st.session_state["unit"].strip() or "unit")

    number(f"Price per {unit} (AED)", "price")
    st.radio(
        "Does this price include 5% VAT?" + SOURCE,
        [True, False],
        format_func=lambda included: "Yes" if included else "No",
        key="price_includes_vat",
        horizontal=True,
    )
    st.caption(
        "Choose No if you are not VAT registered. If your prices include VAT, "
        "enter costs without the VAT your business claims back."
    )

    st.markdown(f"**How many you sell** (one unit = one {unit})")
    number("Units sold in a normal month", "units_sold")
    left, right = st.columns(2)
    with left:
        number("Units wanted in a quiet month", "quiet_units")
    with right:
        number("Units wanted in a busy month", "busy_units")
    number("The most you can serve with today's staff, in a month", "capacity")
    if asked["turned_away"]:
        number("Customers turned away in a normal month", "turned_away")

    st.markdown("**What it costs**")
    number(f"Cost per {unit} (AED)", "cost_per_unit")
    number("Fixed costs: rent, power, licences (AED)", "fixed_costs")
    st.caption("Leave staff and marketing out of fixed costs. They are asked below.")
    number("Number of staff (an owner working alone counts as 1)", "staff")
    number("Average monthly cost per staff member (AED)", "cost_per_staff")
    number("Marketing spend (AED)", "marketing")


def outside_section(asked):
    st.subheader("What might happen around you")
    st.caption("This applies to every strategy, including changing nothing.")

    low_likely_high(
        "**Change in supplier cost per unit (%)**. Use a minus sign for cheaper.",
        "supplier_cost_change",
    )
    number("Change in fixed costs (%)", "fixed_cost_change")
    names = {
        HOLD: "Hold their prices",
        MATCH: "Match your price change",
        CUT: "Cut their prices",
    }
    st.radio(
        "What will competitors do?" + SOURCE,
        list(names),
        format_func=names.get,
        key="competitors",
    )
    if asked["competitor_cut"]:
        number("How much competitors cut their prices (%)", "competitor_cut")


def strategies_section():
    st.subheader("Strategies to compare")
    st.selectbox(
        "How many strategies, counting “Change nothing”?",
        list(range(1, MAX_STRATEGIES + 1)),
        key="strategy_count",
    )
    with st.container(border=True):
        st.markdown("**1. Change nothing**")
        st.caption("Always included, so there is something to compare with.")

    for index in range(2, st.session_state["strategy_count"] + 1):
        with st.container(border=True):
            st.markdown(f"**Strategy {index}**")
            st.text_input("Name" + SOURCE, key=f"s{index}_name")
            left, right = st.columns(2)
            with left:
                number("Price change (%)", f"s{index}_price_change")
                number("Marketing: AED more (or less) a month", f"s{index}_marketing_change")
            with right:
                number("Your own cost per unit (%)", f"s{index}_own_cost_change")
                number(
                    "New number of staff",
                    f"s{index}_staff",
                    placeholder="No change",
                )


def questions_section(asked):
    if asked["premises_capacity"]:
        number(
            "The most your premises could serve with more staff, in a month",
            "premises_capacity",
        )

    st.subheader("Your best guesses")
    st.caption(
        "Give a low, a likely and a high answer. A question appears only when "
        "a choice above needs it."
    )
    nothing_asked = True

    if asked["lost_if_price_up_10"]:
        nothing_asked = False
        low_likely_high(
            "If you raised prices 10% and competitors did **not** change theirs, "
            "how many of every 100 customers would you lose?",
            "lost_if_price_up_10",
        )
        response = st.session_state.get("price_response")
        if response_from_data(st.session_state):
            st.caption(f"From your sales file. {price_response.NOT_PROOF}")
        elif response is not None and not response.usable:
            st.caption(price_response.summary(response))
    if asked["lost_if_competitors_cut_10"]:
        nothing_asked = False
        low_likely_high(
            "If you kept your prices and competitors cut theirs 10%, "
            "how many of every 100 would you lose?",
            "lost_if_competitors_cut_10",
        )
    if asked["gained_from_marketing"]:
        nothing_asked = False
        number("Extra marketing amount for the next question (AED)", "marketing_question_amount")
        amount = st.session_state["marketing_question_amount"]
        shown = "this much" if amount is None else f"AED {amount:,.0f}"
        low_likely_high(
            f"If you spent {shown} more a month on marketing, how many **extra** "
            "customers for every 100 you have now?",
            "gained_from_marketing",
        )
    if asked["lost_if_marketing_stopped"]:
        nothing_asked = False
        low_likely_high(
            "If you stopped all marketing, how many of every 100 would you lose?",
            "lost_if_marketing_stopped",
        )
    if nothing_asked:
        st.write("No questions are needed for these choices.")


# Remember results until an input changes, instead of redoing 5,000 runs per click.
remembered_compare = st.cache_data(show_spinner=False, max_entries=50)(compare)


def money(amount):
    return f"{round(amount):,}"


def percent(share):
    return f"{share * 100:.1f}%"


def spread_table(outcomes, name, show):
    """Bad, typical and good for each strategy."""
    rows = []
    for outcome in outcomes:
        spread = getattr(outcome, name)
        cases = (spread.bad, spread.typical, spread.good) if spread else None
        rows.append([show(case) for case in cases] if cases else ["not available"] * 3)
    st.table(
        pd.DataFrame(
            rows,
            index=[plain(outcome.strategy) for outcome in outcomes],
            columns=["Bad", "Typical", "Good"],
        )
    )


def chart(description):
    if description is not None:
        st.altair_chart(description, width="stretch")


def compare_section(outcomes, name, show):
    """One measure for every strategy: the picture, then the figures."""
    chart(range_chart(outcomes, name, percent=name == "margin"))
    spread_table(outcomes, name, show)


def beating(outcome):
    if outcome.chance_of_beating_nothing is None:
        return "–"
    if outcome.same_as_nothing:
        return SAME
    return in_100(outcome.chance_of_beating_nothing)


def results_tab(business, outside, answers, strategies):
    outcomes = remembered_compare(business, outside, answers, strategies)
    moves = [
        what_matters_most(business, outside, answers, strategy)
        for strategy in strategies
    ]

    # The same, with names that are safe inside a sentence.
    worded = [replace(o, strategy=plain(o.strategy)) for o in outcomes]
    names = [plain(strategy.name) for strategy in strategies]

    st.subheader("In plain words")
    for outcome in worded:
        risk = risk_sentence(outcome)
        if risk:
            st.warning(risk)
    for outcome in worded:
        sentence = comparison_sentence(outcome, outcomes[0])
        if sentence:
            st.write(sentence)
    for name, rows in zip(names, moves):
        sentences = (
            matters_most_sentence(name, rows),
            researchable_sentence(name, rows),
        )
        for sentence in filter(None, sentences):
            st.write(sentence)
    where = (
        "See them all in “Assumptions and working”. Change them in “Your "
        "business” and “What could change”."
    )
    price_changes = any(strategy.price_change != 0 for strategy in strategies)
    price_from_data = response_from_data(st.session_state)
    if from_data(st.session_state):
        reaction = (
            "How customers react to price also comes from it. Everything else is "
            "your estimate."
            if price_from_data
            else "Everything else, including how customers react to price, is your "
            "estimate."
        )
        st.caption(
            "The numbers marked “From your data” come from your sales file. "
            f"{reaction} Past sales are not a promise. {where}"
        )
        if price_from_data and price_changes:
            st.caption(f"About the price reaction: {price_response.NOT_PROOF}")
    else:
        st.caption(f"Based on your estimates, not sales data. {where}")
    if not price_from_data and any(s.price_change < 0 for s in strategies):
        st.caption(
            "Using your answer about a price rise for a price cut is an assumption."
        )

    st.subheader("Monthly profit (AED)")
    st.write(
        f"Today, a normal month makes AED {money(today(business).profit)}. "
        f"Each strategy below was played out {RUNS:,} times with your ranges."
    )
    st.caption(
        "In each chart the line runs from the bad case to the good case, and "
        "the dot is the typical case."
    )
    compare_section(outcomes, "profit", money)
    st.caption(
        "Bad: 1 month in 10 is worse than this. Typical: half are better, half "
        "are worse. Good: 1 month in 10 is better than this. Profit is before "
        "corporate tax, loan payments and any owner's pay you did not enter."
    )

    st.subheader("Chances")
    any_both_lose = any(both_lose(outcome, outcomes[0]) for outcome in outcomes[1:])
    better = "Doing better" if any_both_lose else "Earning more"
    st.table(
        pd.DataFrame(
            [
                [in_100(outcome.chance_of_loss), beating(outcome)]
                for outcome in outcomes
            ],
            index=names,
            columns=["Losing money", f"{better} than changing nothing"],
        )
    )

    likely = at(outside, "likely"), at(answers, "likely")
    sentences = [
        break_even_sentence(business, replace(strategy, name=name), *likely)
        for strategy, name in zip(strategies, names)
    ]
    if any(sentences):
        st.subheader("Break-even")
        for sentence in filter(None, sentences):
            st.write(sentence)
        st.caption(
            "Worked out with your likely supplier cost, for a month when you are "
            "not full. Customers lost or gained are compared with changing nothing."
        )

    st.subheader("What matters most")
    st.caption(
        "Each bar shows how far monthly profit (AED) moves when one answer goes "
        "from low to high and the rest stay at likely. It does not show two "
        "things going wrong together. The 5,000 runs do."
    )
    for name, rows in zip(names, moves):
        st.markdown(f"**{name}**")
        chart(movement_chart(rows))
        with st.expander("See the figures"):
            st.table(
                pd.DataFrame(
                    [
                        [money(r.profit_at_low), money(r.profit_at_high), money(r.movement)]
                        for r in rows
                    ],
                    index=[ASSUMPTION_NAMES[r.assumption] for r in rows],
                    columns=["At low", "At high", "Movement"],
                )
            )

    for title, name, show in (
        ("Units sold", "units_sold", money),
        ("Revenue without VAT (AED)", "revenue", money),
        ("Margin (profit as a share of revenue)", "margin", percent),
    ):
        st.subheader(title)
        compare_section(outcomes, name, show)

    st.caption(
        f"{RUNS:,} runs make a chance accurate to about 1.4 points at worst, if "
        "your ranges are right. More runs cannot fix a poor estimate. Each value is "
        "picked separately, so the app does not know that, say, quiet months and "
        "competitor cuts may arrive together."
    )


def assumptions_screen_contents(inputs, errors):
    if errors:
        st.write("Your assumptions appear here once the messages above are fixed.")
    else:
        business, outside, answers, strategies = inputs
        strategies = [replace(s, name=plain(s.name)) for s in strategies]
        unit = plain(st.session_state["unit"].strip() or "unit")

        sources = from_data(st.session_state)
        if response_from_data(st.session_state):
            sources = sources | {"lost_if_price_up_10"}

        st.subheader("Your assumptions")
        st.caption("Change them in “Your business” and “What could change”.")
        listed = assumption_rows(
            business,
            outside,
            answers,
            strategies,
            unit,
            from_data=sources,
        )
        st.table(
            pd.DataFrame(
                [row[1:] for row in listed],
                index=[row[0] for row in listed],
                columns=["Value", "Where it came from"],
            )
        )

        st.subheader("The working")
        st.caption(
            "One normal month with every answer at “likely”, in AED. The typical "
            "case on the Results tab can differ, because your low and high "
            "answers are not always the same distance from likely."
        )
        columns, lines = working_rows(business, outside, answers, strategies)
        st.table(
            pd.DataFrame(
                [figures for _, figures in lines],
                index=[label for label, _ in lines],
                columns=columns,
            )
        )

    st.subheader("The formulas")
    st.markdown(FORMULAS)
    st.subheader("The limits")
    st.markdown(LIMITS)


st.title("DECISIONLAB")
st.write("Test a business decision before you make it.")
st.info(
    "This page opens with a **fictional** demo café: the business and all its "
    "numbers are made up. Type your own numbers over them."
)

# The messages are shown here, above the tabs, but can only be worked out after
# every box has been drawn. So keep a space and fill it at the end.
messages = st.container()

asked = questions_in_use(st.session_state)
business_screen, change_screen, results_screen, assumptions_screen = st.tabs(
    ["Your business", "What could change", "Results", "Assumptions and working"]
)
with business_screen:
    business_tab(asked)
with change_screen:
    outside_section(asked)
    strategies_section()
    questions_section(asked)

inputs = read_form(st.session_state)
price_from_data = response_from_data(st.session_state)
prices_in_file = price_range(
    st.session_state.get("sales"),
    st.session_state.get("file_includes_vat"),
    st.session_state["price_response"].level_prices if price_from_data else (),
)
worded_strategies = [replace(s, name=plain(s.name)) for s in inputs[3]]
errors, warnings = check_inputs(
    *inputs[:3], worded_strategies, price_seen=prices_in_file, response_from_data=price_from_data
)
if price_from_data and prices_in_file is None and asked["lost_if_price_up_10"]:
    warnings.append(
        "Please say whether the prices in your sales file include VAT (in “Your "
        "business”). Until then the app cannot warn you when a new price is beyond "
        "the prices in the file."
    )
with messages:
    if errors:
        st.error(
            "**Please fix these first:**\n\n"
            + "\n".join(f"- {message}" for message in errors)
        )
    for message in warnings:
        st.warning(message)
    if not errors:
        st.success("These inputs can be used. Open the Results tab.")
with results_screen:
    if errors:
        st.write("Results appear here once the messages above are fixed.")
    else:
        results_tab(*inputs)
with assumptions_screen:
    assumptions_screen_contents(inputs, errors)
