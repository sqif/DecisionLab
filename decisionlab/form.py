"""What is typed on the screen <-> what the calculation code uses.

The screen keeps one flat list of values, each under a short key such as
"price" or "s2_price". An empty number box is None.
"""

from decisionlab import demo
from decisionlab.engine import (
    CUT,
    Answers,
    Business,
    Outside,
    Range,
    Strategy,
)

POINTS = ("low", "likely", "high")
MAX_STRATEGIES = 4  # including "Change nothing"

# Business fields that are stored under their own name.
BUSINESS_KEYS = (
    "price",
    "price_includes_vat",
    "units_sold",
    "quiet_units",
    "busy_units",
    "cost_per_unit",
    "fixed_costs",
    "staff",
    "cost_per_staff",
    "marketing",
    "capacity",
    "premises_capacity",
    "turned_away",
)

# The questions with a low, likely and high answer.
ANSWER_KEYS = (
    "lost_if_price_up_10",
    "lost_if_competitors_cut_10",
    "gained_from_marketing",
    "lost_if_marketing_stopped",
)

STRATEGY_FIELDS = ("name", "price_change", "own_cost_change", "marketing_change", "staff")


def _box(value):
    """Number boxes hold decimals, so whole numbers are stored as 21.0."""
    if value is None or isinstance(value, (bool, str)):
        return value
    return float(value)


def demo_values():
    """The demo cafe as screen values: what the page opens with."""
    values = {"business_name": demo.NAME, "unit": demo.UNIT}
    for key in BUSINESS_KEYS:
        values[key] = _box(getattr(demo.BUSINESS, key))
    for point in POINTS:
        values[f"supplier_cost_change_{point}"] = _box(
            getattr(demo.OUTSIDE.supplier_cost_change, point)
        )
    for key in ("fixed_cost_change", "competitors", "competitor_cut"):
        values[key] = _box(getattr(demo.OUTSIDE, key))
    for key in ANSWER_KEYS:
        for point in POINTS:
            values[f"{key}_{point}"] = _box(getattr(getattr(demo.ANSWERS, key), point))
    values["marketing_question_amount"] = _box(demo.ANSWERS.marketing_question_amount)

    values["strategy_count"] = len(demo.STRATEGIES)
    # Strategy 1 is always "Change nothing", so only 2 to 4 are typed in.
    for number in range(2, MAX_STRATEGIES + 1):
        strategy = demo.STRATEGIES[number - 1]
        for field in STRATEGY_FIELDS:
            values[f"s{number}_{field}"] = _box(getattr(strategy, field))
    return values


def _unused(name, taken):
    """Tables and charts tell strategies apart by name, so no two may match."""
    candidate, count = name, 1
    while candidate in taken:
        count += 1
        candidate = f"{name} ({count})"
    return candidate


def read_strategies(values):
    strategies = [Strategy("Change nothing")]
    for number in range(2, values["strategy_count"] + 1):
        typed = {field: values[f"s{number}_{field}"] for field in STRATEGY_FIELDS}
        typed["name"] = _unused(
            typed["name"].strip() or f"Strategy {number}",
            {strategy.name for strategy in strategies},
        )
        strategies.append(Strategy(**typed))
    return strategies


def _range(values, key):
    return Range(*(values[f"{key}_{point}"] for point in POINTS))


def read_form(values):
    """Return (business, outside, answers, strategies), ready for check_inputs."""
    business = Business(**{key: values[key] for key in BUSINESS_KEYS})
    outside = Outside(
        supplier_cost_change=_range(values, "supplier_cost_change"),
        fixed_cost_change=values["fixed_cost_change"],
        competitors=values["competitors"],
        competitor_cut=values["competitor_cut"],
    )
    answers = Answers(
        marketing_question_amount=values["marketing_question_amount"],
        **{key: _range(values, key) for key in ANSWER_KEYS},
    )
    return business, outside, answers, read_strategies(values)


def questions_in_use(values):
    """Which of the extra questions to show (PLAN.md sections 3.1 and 3.4)."""
    strategies = read_strategies(values)

    def numbers(field):
        found = (getattr(strategy, field) for strategy in strategies)
        return [number for number in found if number is not None]

    staff_today = values["staff"]
    units_sold = values["units_sold"]
    return {
        "turned_away": units_sold is not None and units_sold == values["capacity"],
        "premises_capacity": staff_today is not None
        and any(staff > staff_today for staff in numbers("staff")),
        "competitor_cut": values["competitors"] == CUT,
        "lost_if_price_up_10": any(change != 0 for change in numbers("price_change")),
        "lost_if_competitors_cut_10": values["competitors"] != "hold",
        "gained_from_marketing": any(
            change > 0 for change in numbers("marketing_change")
        ),
        "lost_if_marketing_stopped": any(
            change < 0 for change in numbers("marketing_change")
        ),
    }


# ---------------------------------------------------------------- the sales file
# "sales_fill" is what the file put in the boxes; "sales_before" is what was
# there, so that removing the file can put it back.


def from_data(values):
    """The boxes that still hold the number from the sales file."""
    fill = values.get("sales_fill", {})
    return {key for key, value in fill.items() if values[key] == value}


def response_from_data(values):
    """Whether all three answers about a price rise are still the file's own."""
    return {f"lost_if_price_up_10_{point}" for point in POINTS} <= from_data(values)


def undo_sales(values):
    """Take the file's numbers out again, but keep anything typed over them."""
    before = values.get("sales_before", {})
    for key in from_data(values):
        values[key] = before[key]
    values["sales_fill"] = {}
    values["sales_before"] = {}


def fill_from_sales(values, found):
    """Put the numbers found in a sales file into the boxes."""
    undo_sales(values)
    fill = {key: _box(value) for key, value in found.items()}
    values["sales_before"] = {key: values[key] for key in fill}
    values["sales_fill"] = fill
    for key, value in fill.items():
        values[key] = value
