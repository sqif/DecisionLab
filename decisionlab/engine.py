"""The calculation engine: PLAN.md sections 5.1 to 5.8 and 5.10.

The whole file is one chain:
customers who want to buy -> customers you can serve -> revenue -> costs -> profit

How numbers are written:
- Percentages are written as people say them: 10 means 10%, -5 means 5% less.
- "Customers lost" and "customers gained" are out of every 100.
- Money is in AED per month.
- Nothing is rounded here. Rounding is only for the screen.

This file expects sensible inputs. checks.py finds the impossible ones first.
"""

import math
from dataclasses import dataclass, fields, replace

VAT_RATE = 0.05

# Computers store decimals with tiny errors. Amounts closer than half a fils
# (AED 0.005) are treated as equal, so an exact AED 0 is never called a loss.
SAME_MONEY = 0.005

HOLD = "hold"
MATCH = "match"
CUT = "cut"


# ---------------------------------------------------------------- inputs


@dataclass(frozen=True)
class Range:
    """A low, likely and high answer."""

    low: float
    likely: float
    high: float


@dataclass(frozen=True)
class Business:
    """The business today, per month (PLAN.md section 3.1)."""

    price: float
    price_includes_vat: bool
    units_sold: float
    quiet_units: float
    busy_units: float
    cost_per_unit: float
    fixed_costs: float
    staff: float
    cost_per_staff: float
    marketing: float
    capacity: float
    premises_capacity: float | None = None  # needed only if a strategy adds staff
    turned_away: float = 0  # used only if units_sold equals capacity


@dataclass(frozen=True)
class Outside:
    """What the owner does not control (section 3.2). Hits every strategy."""

    supplier_cost_change: float | Range = 0
    fixed_cost_change: float = 0
    competitors: str = HOLD
    competitor_cut: float | None = None  # needed only if competitors cut


@dataclass(frozen=True)
class Answers:
    """The plain-word questions (section 3.4), out of every 100 customers.

    An answer can stay None if no strategy needs it.
    """

    lost_if_price_up_10: float | Range | None = None
    lost_if_competitors_cut_10: float | Range | None = None
    gained_from_marketing: float | Range | None = None
    marketing_question_amount: float = 1000
    lost_if_marketing_stopped: float | Range | None = None


@dataclass(frozen=True)
class Strategy:
    """One decision to test (section 3.3). The defaults mean 'change nothing'."""

    name: str
    price_change: float = 0  # %
    own_cost_change: float = 0  # %
    marketing_change: float = 0  # AED more (+) or less (-) per month
    staff: float | None = None  # the new number of staff; None = no change


def at(inputs, point):
    """Copy Outside or Answers with each Range replaced by one of its values.

    point is "low", "likely" or "high".
    """
    chosen = {
        field.name: getattr(getattr(inputs, field.name), point)
        for field in fields(inputs)
        if isinstance(getattr(inputs, field.name), Range)
    }
    return replace(inputs, **chosen)


# ---------------------------------------------------------------- result


@dataclass(frozen=True)
class Month:
    """Everything worked out for one month."""

    net_price: float
    demand: float
    capacity: float
    units_sold: float
    turned_away: float
    revenue: float
    cost_per_unit: float
    cost_of_sales: float
    fixed_costs: float
    staff_cost: float
    marketing: float
    profit: float
    margin: float | None  # share of revenue (0.10 = 10%); None if revenue is about 0


# ---------------------------------------------------------------- formulas


def net_price(price, includes_vat):
    """5.1: the price without VAT."""
    return price / (1 + VAT_RATE) if includes_vat else price


def price_elasticity(lost_if_price_up_10):
    """5.3: turn 'customers lost per 100 from a 10% rise' into an elasticity."""
    return math.log(1 - lost_if_price_up_10 / 100) / math.log(1.10)


def competitor_sensitivity(lost_if_competitors_cut_10):
    """5.4: turn 'customers lost per 100 if competitors cut 10%' into a sensitivity."""
    return math.log(1 - lost_if_competitors_cut_10 / 100) / math.log(0.90)


def price_and_competitor_effect(price_change, outside, answers):
    """5.3 and 5.4 together: 0.92 means 92 of every 100 customers remain."""
    price_ratio = 1 + price_change / 100

    if outside.competitors == MATCH:
        if price_change == 0:
            return 1.0  # you did not move, so they do not either
        combined = price_elasticity(
            answers.lost_if_price_up_10
        ) + competitor_sensitivity(answers.lost_if_competitors_cut_10)
        # Safety rule: everyone raising prices never brings you more customers.
        return price_ratio ** min(combined, 0)

    effect = 1.0
    if price_change != 0:
        effect = price_ratio ** price_elasticity(answers.lost_if_price_up_10)
    if outside.competitors == CUT:
        sensitivity = competitor_sensitivity(answers.lost_if_competitors_cut_10)
        effect *= (1 - outside.competitor_cut / 100) ** sensitivity
    return effect


def marketing_effect(marketing_change, current_marketing, answers):
    """5.5: less gain from each extra dirham; a straight line for cuts."""
    if marketing_change > 0:
        steps = math.log2(1 + marketing_change / answers.marketing_question_amount)
        return 1 + answers.gained_from_marketing / 100 * steps
    if marketing_change < 0:
        share_cut = -marketing_change / current_marketing
        return 1 - answers.lost_if_marketing_stopped / 100 * share_cut
    return 1.0


def normal_demand(business):
    """Customers who want to buy in a normal month, including any turned away.

    The 'turned away' question is asked only when sales equal capacity
    (section 3.1), so the answer is ignored otherwise.
    """
    if business.units_sold == business.capacity:
        return business.units_sold + business.turned_away
    return business.units_sold


def capacity_with(business, staff):
    """5.7: the most that can be served with this many staff."""
    if staff == business.staff:
        return business.capacity
    capacity = staff * business.capacity / business.staff
    if staff > business.staff:
        capacity = min(capacity, business.premises_capacity)
    return capacity


def _month(price, demand, capacity, cost_per_unit, fixed_costs, staff_cost, marketing):
    """5.2: revenue, costs, profit and margin."""
    units_sold = min(demand, capacity)
    revenue = price * units_sold
    cost_of_sales = cost_per_unit * units_sold
    profit = revenue - cost_of_sales - fixed_costs - staff_cost - marketing
    return Month(
        net_price=price,
        demand=demand,
        capacity=capacity,
        units_sold=units_sold,
        turned_away=demand - units_sold,
        revenue=revenue,
        cost_per_unit=cost_per_unit,
        cost_of_sales=cost_of_sales,
        fixed_costs=fixed_costs,
        staff_cost=staff_cost,
        marketing=marketing,
        profit=profit,
        margin=profit / revenue if revenue >= SAME_MONEY else None,
    )


def earned_per_unit(month):
    """What one sale leaves after its own cost: net price minus cost per unit.

    Computers store decimals with tiny errors (7 x 1.10 gives
    7.700000000000001), so a price equal to the cost is treated as exactly 0.
    """
    if math.isclose(month.net_price, month.cost_per_unit):
        return 0.0
    return month.net_price - month.cost_per_unit


def today(business):
    """5.2: the business as it is now, before anything changes."""
    return _month(
        price=net_price(business.price, business.price_includes_vat),
        demand=normal_demand(business),
        capacity=business.capacity,
        cost_per_unit=business.cost_per_unit,
        fixed_costs=business.fixed_costs,
        staff_cost=business.staff * business.cost_per_staff,
        marketing=business.marketing,
    )


def play_out(business, strategy, outside, answers, starting_demand=None):
    """5.3 to 5.8: one month under one strategy.

    outside and answers must hold single values, not Ranges (see `at`).
    starting_demand is how many people want to buy before the strategy has any
    effect. Leave it out for a normal month.
    """
    if starting_demand is None:
        starting_demand = normal_demand(business)
    staff = business.staff if strategy.staff is None else strategy.staff

    # 5.6: effects are multiplied, not added.
    demand = (
        starting_demand
        * price_and_competitor_effect(strategy.price_change, outside, answers)
        * marketing_effect(strategy.marketing_change, business.marketing, answers)
    )
    price_today = net_price(business.price, business.price_includes_vat)
    return _month(
        price=price_today * (1 + strategy.price_change / 100),
        demand=demand,
        capacity=capacity_with(business, staff),
        # 5.8: costs
        cost_per_unit=business.cost_per_unit
        * (1 + outside.supplier_cost_change / 100)
        * (1 + strategy.own_cost_change / 100),
        fixed_costs=business.fixed_costs * (1 + outside.fixed_cost_change / 100),
        staff_cost=staff * business.cost_per_staff,
        marketing=business.marketing + strategy.marketing_change,
    )


def break_even_loss(business, strategy, outside, answers):
    """5.10: the share of customers a price change can lose and still match
    'change nothing' (0.14 = 14 of every 100).

    For a price cut the answer is negative: -0.19 means 19 more of every 100
    are needed.
    None means the simple formula does not apply: the strategy changes more
    than the price, capacity is the limit, or a sale earns nothing.
    """
    only_price_changes = (
        strategy.own_cost_change == 0
        and strategy.marketing_change == 0
        and strategy.staff in (None, business.staff)
    )
    if strategy.price_change == 0 or not only_price_changes:
        return None

    old = play_out(business, Strategy("Change nothing"), outside, answers)
    new = play_out(business, strategy, outside, answers)
    if old.turned_away > 0 or new.turned_away > 0:
        return None

    old_per_unit = earned_per_unit(old)
    new_per_unit = earned_per_unit(new)
    if old_per_unit <= 0 or new_per_unit <= 0:
        return None
    return 1 - old_per_unit / new_per_unit
