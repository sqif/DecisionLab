"""DECISIONLAB: the screens. The maths lives in the decisionlab/ folder."""

import pandas as pd
import streamlit as st

from decisionlab.charts import movement_chart, range_chart
from decisionlab.checks import check_inputs
from decisionlab.engine import CUT, HOLD, MATCH, at, today
from decisionlab.explain import (
    ASSUMPTION_NAMES,
    SAME,
    break_even_sentence,
    comparison_sentence,
    in_100,
    matters_most_sentence,
    risk_sentence,
)
from decisionlab.form import (
    MAX_STRATEGIES,
    POINTS,
    demo_values,
    questions_in_use,
    read_form,
)
from decisionlab.simulate import RUNS, compare, what_matters_most

# Sales files arrive in a later step, so every value is the owner's own for now.
SOURCE = " · Your estimate"

st.set_page_config(page_title="DECISIONLAB")

# Start from the demo cafe. Writing each value back on every run also stops
# Streamlit forgetting what was typed into a box that is hidden for a while.
DEFAULTS = demo_values()
for key, default in DEFAULTS.items():
    st.session_state[key] = st.session_state.get(key, default)


def number(label, key, **options):
    """A number box. value=None lets the owner empty it, and checks.py says so."""
    return st.number_input(
        label + SOURCE, key=key, value=None, format="%.12g", **options
    )


def low_likely_high(question, key):
    st.markdown(question)
    for point, column in zip(POINTS, st.columns(len(POINTS))):
        with column:
            number(point.capitalize(), f"{key}_{point}")


def business_tab(asked):
    st.subheader("Your business today")
    st.caption("All amounts are in AED per month.")

    st.text_input("Business name" + SOURCE, key="business_name")
    st.text_input('What is one sale called? (a "unit")' + SOURCE, key="unit")
    unit = st.session_state["unit"].strip() or "unit"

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
            index=[outcome.strategy for outcome in outcomes],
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

    st.subheader("In plain words")
    for outcome in outcomes:
        risk = risk_sentence(outcome)
        if risk:
            st.warning(risk)
    for outcome in outcomes:
        sentence = comparison_sentence(outcome)
        if sentence:
            st.write(sentence)
    for strategy, rows in zip(strategies, moves):
        sentence = matters_most_sentence(strategy.name, rows)
        if sentence:
            st.write(sentence)
    st.caption(
        "Based on your estimates, not sales data. Change them in “Your "
        "business” and “What could change”."
    )
    if any(strategy.price_change < 0 for strategy in strategies):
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
    st.table(
        pd.DataFrame(
            [
                [in_100(outcome.chance_of_loss), beating(outcome)]
                for outcome in outcomes
            ],
            index=[outcome.strategy for outcome in outcomes],
            columns=["Losing money", "Earning more than changing nothing"],
        )
    )

    likely = at(outside, "likely"), at(answers, "likely")
    sentences = [
        break_even_sentence(business, strategy, *likely) for strategy in strategies
    ]
    if any(sentences):
        st.subheader("Break-even")
        for sentence in filter(None, sentences):
            st.write(sentence)

    st.subheader("What matters most")
    st.caption(
        "Each bar shows how far monthly profit (AED) moves when one answer goes "
        "from low to high and the rest stay at likely. It does not show two "
        "things going wrong together. The 5,000 runs do."
    )
    for strategy, rows in zip(strategies, moves):
        st.markdown(f"**{strategy.name}**")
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
business_screen, change_screen, results_screen = st.tabs(
    ["Your business", "What could change", "Results"]
)
with business_screen:
    business_tab(asked)
with change_screen:
    outside_section(asked)
    strategies_section()
    questions_section(asked)

inputs = read_form(st.session_state)
errors, warnings = check_inputs(*inputs)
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
