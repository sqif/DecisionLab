"""The "Assumptions and working" tab (PLAN.md section 8).

Every assumption with its label, the sums for a month with the likely answers,
the formulas and the limits.
"""

from decisionlab.engine import CUT, HOLD, MATCH, at, normal_demand, play_out, today
from decisionlab.simulate import answers_used

FROM_DATA = "From your data"
ESTIMATE = "Your estimate"

COMPETITORS = {
    HOLD: "Hold their prices",
    MATCH: "Match your price change",
    CUT: "Cut their prices",
}


def _number(value):
    """4000 -> "4,000", 2.5 -> "2.5"."""
    return f"{value:,.2f}".rstrip("0").rstrip(".")


def _aed(value):
    return f"AED {_number(value)}"


def _signed(value):
    return f"+{_number(value)}" if value > 0 else _number(value)


def _three(answer, show=_number):
    return " / ".join(show(v) for v in (answer.low, answer.likely, answer.high))


def _strategy_changes(business, strategy):
    changes = []
    if strategy.price_change:
        changes.append(f"price {_signed(strategy.price_change)}%")
    if strategy.own_cost_change:
        changes.append(f"your own cost per unit {_signed(strategy.own_cost_change)}%")
    if strategy.marketing_change:
        sign = "+" if strategy.marketing_change > 0 else "-"
        changes.append(
            f"marketing {sign}{_aed(abs(strategy.marketing_change))} a month"
        )
    if strategy.staff is not None and strategy.staff != business.staff:
        changes.append(f"{_number(strategy.staff)} staff")
    return ", ".join(changes) or "No changes"


def assumption_rows(business, outside, answers, strategies, unit, from_data=()):
    """(assumption, value, where it came from) for everything in use.

    from_data holds the names of the Business fields and questions that came from
    a sales file.
    Give it only inputs that check_inputs has accepted.
    """
    rows = []

    def add(name, value, field=None):
        rows.append((name, value, FROM_DATA if field in from_data else ESTIMATE))

    add(f"Price per {unit}", _aed(business.price))
    add("Does the price include 5% VAT?", "Yes" if business.price_includes_vat else "No")
    add("Units sold in a normal month", _number(business.units_sold), "units_sold")
    add("Units wanted in a quiet month", _number(business.quiet_units), "quiet_units")
    add("Units wanted in a busy month", _number(business.busy_units), "busy_units")
    add("Most you can serve with today's staff", _number(business.capacity))
    if business.units_sold == business.capacity:
        add("Customers turned away in a normal month", _number(business.turned_away))
    add(f"Cost per {unit}", _aed(business.cost_per_unit))
    add("Fixed costs a month", _aed(business.fixed_costs))
    add("Number of staff", _number(business.staff))
    add("Average monthly cost per staff member", _aed(business.cost_per_staff))
    add("Marketing spend a month", _aed(business.marketing))
    if any(s.staff is not None and s.staff > business.staff for s in strategies):
        add(
            "Most the premises could serve with more staff",
            _number(business.premises_capacity),
        )

    add(
        "Change in supplier cost per unit (low / likely / high)",
        _three(outside.supplier_cost_change, lambda v: f"{_signed(v)}%"),
    )
    add("Change in fixed costs", f"{_signed(outside.fixed_cost_change)}%")
    add("What competitors do", COMPETITORS[outside.competitors])
    if outside.competitors == CUT:
        add("How much competitors cut their prices", f"{_number(outside.competitor_cut)}%")

    used = {name for s in strategies for name in answers_used(s, outside)}
    amount = answers.marketing_question_amount
    questions = {
        "lost_if_price_up_10": "Customers lost per 100 if you raise prices 10%",
        "lost_if_competitors_cut_10": "Customers lost per 100 if competitors cut 10%",
        "gained_from_marketing": (
            f"Extra customers per 100 from {_aed(amount or 0)} more marketing"
        ),
        "lost_if_marketing_stopped": "Customers lost per 100 if you stop all marketing",
    }
    for key, question in questions.items():
        if key in used:
            add(f"{question} (low / likely / high)", _three(getattr(answers, key)), key)

    for strategy in strategies:
        add(f"Strategy: {strategy.name}", _strategy_changes(business, strategy))
    return rows


def working_rows(business, outside, answers, strategies):
    """The sums for one normal month with the likely answers.

    Returns (column names, [(line, [one figure per column])]).
    """
    likely = at(outside, "likely"), at(answers, "likely")
    months = [today(business)]
    months += [
        play_out(business, strategy, *likely, normal_demand(business))
        for strategy in strategies
    ]
    # A strategy may itself be called "Today", and no two columns may match.
    names = [strategy.name for strategy in strategies]
    other = "Today (strategy)"
    while other in names:
        other += " 2"
    columns = ["Today"] + [other if name == "Today" else name for name in names]

    def whole(value):
        return f"{round(value):,}"

    def fils(value):
        return f"{value:,.2f}"

    lines = [
        ("Price without VAT", "net_price", fils),
        ("Customers who want to buy", "demand", whole),
        ("Most you can serve", "capacity", whole),
        ("Units sold", "units_sold", whole),
        ("Revenue", "revenue", whole),
        ("Cost per unit", "cost_per_unit", fils),
        ("Cost of sales", "cost_of_sales", whole),
        ("Fixed costs", "fixed_costs", whole),
        ("Staff cost", "staff_cost", whole),
        ("Marketing", "marketing", whole),
        ("Profit", "profit", whole),
        ("Margin", "margin", lambda m: "not available" if m is None else f"{m * 100:.1f}%"),
    ]
    return columns, [
        (label, [show(getattr(month, name)) for month in months])
        for label, name, show in lines
    ]


FORMULAS = """
**1. VAT.** If the price includes VAT: net price = price ÷ 1.05. VAT is never revenue.

**2. Price.** elasticity = ln(1 − customers lost per 100 from a 10% rise ÷ 100) ÷ ln(1.10).
Price effect = (new price ÷ old price) ^ elasticity.

**3. Competitors.** sensitivity = ln(1 − customers lost per 100 if they cut 10% ÷ 100) ÷ ln(0.90).
If they match you: effect = (new ÷ old price) ^ (elasticity + sensitivity), and that sum is
never allowed above 0. If they cut: effect = price effect × (1 − their cut) ^ sensitivity.

**4. Marketing.** More spend: extra customers (%) = your answer × log2(1 + extra spend ÷
amount in the question). Less spend: customers lost (%) = your answer for stopping all
marketing × (amount cut ÷ spend today).

**5. Demand.** demand = customers today × price effect × competitor effect × marketing effect.

**6. Staff.** capacity = the smaller of (staff × capacity per person) and the premises limit.
Units sold = the smaller of demand and capacity. Staff do not create demand.

**7. Money.** revenue = net price × units sold. profit = revenue − cost per unit × units sold
− fixed costs − staff cost − marketing. margin = profit ÷ revenue.

**8. The 5,000 runs.** Each low / likely / high answer becomes a triangular distribution:
values near likely come up most. The quiet, normal and busy months are used the same way.
Every strategy gets the same luck in the same run. Bad case: 1 run in 10 is worse.
Typical: half are better. Good: 1 in 10 is better.

**9. What matters most.** One assumption at a time goes from low to high while the others
stay at likely. The bigger the move in profit, the higher it ranks.

**10. Break-even** (price changes only): share of customers you can lose = 1 − old profit
per unit ÷ new profit per unit.

**11. Price response from a sales file.** The app adds up sales by week and finds the line
that best fits ln(units) = start + elasticity × ln(price) + trend × week number +
two smooth yearly waves, which stand for the seasons. Customers lost per 100 from a 10% rise = 100 × (1 − 1.10 ^ elasticity). Low and high come from the 95%
confidence interval. It is used only with at least 52 full weeks, at least 3 prices that each
lasted 4 weeks in a row, a highest price at least 5% above the lowest, and a whole interval
that says "higher price, fewer customers".
"""

LIMITS = """
- Nothing here proves cause and effect or promises a result.
- One average price and one average cost stand for everything you sell.
- Each result is a month after customers have got used to the change, not the first week.
- Your answer about a price rise is also used for price cuts. That is an assumption.
- A pattern in past sales does not prove that price caused it. The app
  allows for smooth yearly seasons only. In tests with made-up sales, the low and high held
  the true reaction about 95 times in 100 with smooth seasons, but only 71 to 95 times in 100
  with uneven ones. Real seasons may be messier still.
- Quiet and busy months from a sales file already include the effect of your past price
  changes. Used together with a price reaction, that effect may be partly counted twice.
- Each value is picked separately, so quiet months and competitor cuts are not linked.
- More runs cannot fix a poor estimate.
- No month-by-month seasons, one-off costs, corporate tax or loans.
- Charges taken as a share of price, such as delivery-app commission, do not rise with
  your price. Include them in cost per unit.
- Profit means profit before corporate tax, loan payments and any owner's pay you did not
  enter.
"""
