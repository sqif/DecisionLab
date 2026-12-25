"""Rejected inputs and warnings: PLAN.md section 7.

check_inputs returns two lists of plain messages:
- errors: the numbers cannot be used until these are fixed
- warnings: the numbers can be used, but the owner should know something

price_seen is the (lowest, highest) price without VAT in the sales file, if
one was uploaded. response_from_data says whether the answer about a price rise
came from that file.
"""

import math
from numbers import Real

from decisionlab.engine import (
    CUT,
    HOLD,
    MATCH,
    Range,
    at,
    earned_per_unit,
    net_price,
    normal_demand,
    play_out,
    today,
)

LOWEST_PRICE_CHANGE = -50
HIGHEST_PRICE_CHANGE = 100
BIG_PRICE_CHANGE = 20
BIG_MARKETING_MULTIPLE = 3
# Bigger numbers are typing mistakes, and near the computer's own limit the sums
# turn into "infinity".
LARGEST = 1e12


def _is_number(value):
    return (
        isinstance(value, Real) and not isinstance(value, bool) and math.isfinite(value)
    )


class _Errors:
    """Collects messages. Each check returns True if the value is usable."""

    def __init__(self):
        self.messages = []

    def add(self, message):
        self.messages.append(message)
        return False

    def number(self, label, value):
        if value is None:
            return self.add(f"{label} is missing. Please enter a number.")
        if not _is_number(value):
            return self.add(f"{label} must be a number.")
        if abs(value) > LARGEST:
            return self.add(f"{label} is too large. Please check it.")
        return True

    def zero_or_more(self, label, value):
        if not self.number(label, value):
            return False
        if value < 0:
            return self.add(f"{label} cannot be negative. Please enter 0 or more.")
        return True

    def above_zero(self, label, value):
        if not self.number(label, value):
            return False
        if value <= 0:
            return self.add(f"{label} must be above 0.")
        return True

    def one_or_more(self, label, value):
        if not self.number(label, value):
            return False
        if value < 1:
            return self.add(
                f"{label} must be 1 or more. An owner working alone counts as 1."
            )
        return True

    def cost_change(self, label, value):
        """A change in a cost, in %. Below -100% the cost would be negative."""
        if not self.number(label, value):
            return False
        if value < -100:
            return self.add(
                f"{label} cannot be below -100%, because a cost cannot be negative."
            )
        return True

    def range(self, label, value, check_one):
        """Low, likely and high: each one usable, and in order."""
        if value is None:
            return self.add(
                f"{label}: please give a low, a likely and a high answer."
            )
        if not isinstance(value, Range):
            return self.add(f"{label} needs a low, a likely and a high answer.")
        usable = [
            check_one(f"{label} ({point})", getattr(value, point))
            for point in ("low", "likely", "high")
        ]
        if not all(usable):
            return False
        if not value.low <= value.likely <= value.high:
            return self.add(
                f"{label}: the answers are out of order. "
                "Low must be the smallest and high the largest."
            )
        return True

    def customers_lost(self, label, value):
        if not self.zero_or_more(label, value):
            return False
        if value >= 100:
            return self.add(
                f"{label} must be below 100. You cannot lose every customer or more."
            )
        return True


def _check_business(errors, business):
    errors.above_zero("Price per unit", business.price)
    if not isinstance(business.price_includes_vat, bool):
        errors.add("Please say whether the price includes 5% VAT: yes or no.")

    units_ok = errors.above_zero("Units sold in a normal month", business.units_sold)
    quiet_ok = errors.zero_or_more("Units in a quiet month", business.quiet_units)
    busy_ok = errors.zero_or_more("Units in a busy month", business.busy_units)
    capacity_ok = errors.above_zero("The most you can serve", business.capacity)

    errors.zero_or_more("Cost per unit", business.cost_per_unit)
    errors.zero_or_more("Fixed costs", business.fixed_costs)
    errors.one_or_more("Number of staff", business.staff)
    errors.zero_or_more("Monthly cost per staff member", business.cost_per_staff)
    errors.zero_or_more("Marketing spend", business.marketing)

    if units_ok and quiet_ok and business.quiet_units > business.units_sold:
        errors.add(
            "A quiet month cannot be busier than a normal month. "
            "Please check one of them."
        )
    if units_ok and busy_ok and business.busy_units < business.units_sold:
        errors.add(
            "A busy month cannot be quieter than a normal month. "
            "Please check one of them."
        )
    if units_ok and capacity_ok:
        if business.units_sold > business.capacity:
            errors.add("You sell more than your maximum. Please check one of them.")
        elif business.units_sold == business.capacity:
            turned_away_ok = errors.zero_or_more(
                "Customers turned away in a normal month", business.turned_away
            )
            # Section 5.9: the busy month must be at least normal + turned away.
            if (
                turned_away_ok
                and busy_ok
                and business.units_sold
                <= business.busy_units
                < normal_demand(business)
            ):
                errors.add(
                    "A busy month must be at least your normal sales plus the "
                    "customers you turn away. Please check one of them."
                )


def _check_strategy(errors, business, strategy):
    name = strategy.name
    if errors.number(f"{name}: price change", strategy.price_change):
        if not LOWEST_PRICE_CHANGE <= strategy.price_change <= HIGHEST_PRICE_CHANGE:
            errors.add(
                f"{name}: the price change must be between "
                f"{LOWEST_PRICE_CHANGE}% and +{HIGHEST_PRICE_CHANGE}%."
            )
    errors.cost_change(f"{name}: your own cost change", strategy.own_cost_change)
    if (
        errors.number(f"{name}: marketing change", strategy.marketing_change)
        and _is_number(business.marketing)
        and business.marketing + strategy.marketing_change < 0
    ):
        errors.add(
            f"{name}: you cannot cut more marketing than you spend now "
            f"(AED {business.marketing:,.0f})."
        )
    if strategy.staff is not None:
        errors.one_or_more(f"{name}: number of staff", strategy.staff)


def _check_outside(errors, outside):
    errors.range(
        "Change in supplier cost", outside.supplier_cost_change, errors.cost_change
    )
    errors.cost_change("Change in fixed costs", outside.fixed_cost_change)
    if outside.competitors not in (HOLD, MATCH, CUT):
        errors.add("Please choose what competitors do: hold, match or cut.")
    if outside.competitors == CUT:
        label = "How much competitors cut their prices"
        if errors.zero_or_more(label, outside.competitor_cut):
            if outside.competitor_cut >= 100:
                errors.add(f"{label} must be below 100%.")


def _asked_answers(business, outside, answers, strategies):
    """The section 3.4 questions in use: (label, answer, is it a 'lose' answer)."""

    def any_strategy(test):
        return any(test(strategy) for strategy in strategies)

    asked = []
    if any_strategy(lambda s: _is_number(s.price_change) and s.price_change != 0):
        asked.append(
            ("Customers lost if you raise prices 10%", answers.lost_if_price_up_10, True)
        )
    if outside.competitors in (MATCH, CUT):
        asked.append(
            (
                "Customers lost if competitors cut prices 10%",
                answers.lost_if_competitors_cut_10,
                True,
            )
        )
    if any_strategy(lambda s: _is_number(s.marketing_change) and s.marketing_change > 0):
        asked.append(
            ("Extra customers from marketing", answers.gained_from_marketing, False)
        )
    if any_strategy(lambda s: _is_number(s.marketing_change) and s.marketing_change < 0):
        asked.append(
            (
                "Customers lost if you stop all marketing",
                answers.lost_if_marketing_stopped,
                True,
            )
        )
    return asked


def _find_errors(business, outside, answers, strategies):
    errors = _Errors()
    _check_business(errors, business)
    _check_outside(errors, outside)
    for strategy in strategies:
        _check_strategy(errors, business, strategy)

    for label, answer, is_loss in _asked_answers(
        business, outside, answers, strategies
    ):
        errors.range(
            label, answer, errors.customers_lost if is_loss else errors.zero_or_more
        )
        if not is_loss:
            label, amount = (
                "The amount in the marketing question",
                answers.marketing_question_amount,
            )
            if errors.above_zero(label, amount) and amount < 1:
                errors.add(f"{label} must be 1 or more.")

    adds_staff = any(
        _is_number(s.staff) and _is_number(business.staff) and s.staff > business.staff
        for s in strategies
    )
    if adds_staff:
        label = "The most the premises could serve with more staff"
        if (
            errors.above_zero(label, business.premises_capacity)
            and _is_number(business.capacity)
            and business.premises_capacity < business.capacity
        ):
            errors.add(f"{label} cannot be below what you can serve today.")
    return errors.messages


def _earns_too_little(name, month):
    """A warning if a sale does not even cover its own cost, else nothing."""
    earned = earned_per_unit(month)
    if earned < 0:
        return [f"{name}: you lose money on every sale."]
    if earned == 0:
        return [f"{name}: you earn nothing on each sale."]
    return []


def _outside_the_file(business, strategy, price_seen, response_from_data):
    """A warning if a new price is beyond what the sales file can tell."""
    if price_seen is None or strategy.price_change == 0:
        return []
    low, high = price_seen
    price = net_price(business.price, business.price_includes_vat) * (
        1 + strategy.price_change / 100
    )
    # Half a fils of room, because computers store decimals with tiny errors.
    if low - 0.005 <= price <= high + 0.005:
        return []
    seen = f"AED {low:,.2f} to {high:,.2f}"
    if response_from_data:
        return [
            f"{strategy.name}: AED {price:,.2f} without VAT is beyond the prices "
            f"your sales file could learn from ({seen}). How customers react "
            "there is a guess, not something your data shows."
        ]
    return [
        f"{strategy.name}: AED {price:,.2f} without VAT is outside the prices in "
        f"your sales file ({seen}), so the result is less certain."
    ]


def _find_warnings(
    business, outside, answers, strategies, price_seen, response_from_data
):
    warnings = []

    # Normal always lies between the two, so these being equal means all three are.
    if business.quiet_units == business.busy_units:
        warnings.append(
            "Quiet, normal and busy months are all the same. "
            "This hides your uncertainty."
        )

    ranges = [("Change in supplier cost", outside.supplier_cost_change)]
    ranges += [
        (label, answer)
        for label, answer, _ in _asked_answers(business, outside, answers, strategies)
    ]
    for label, answer in ranges:
        if answer.low == answer.high:
            warnings.append(
                f"{label}: low, likely and high are all the same. "
                "This hides your uncertainty."
            )

    warnings += _earns_too_little("Today", today(business))

    likely_outside = at(outside, "likely")
    likely_answers = at(answers, "likely")
    for strategy in strategies:
        name = strategy.name
        # With an answer from data, the prices in the file are the better test.
        data_decides = response_from_data and price_seen is not None
        if abs(strategy.price_change) > BIG_PRICE_CHANGE and not data_decides:
            warnings.append(
                f"{name}: this price change is much bigger than the 10% you were "
                "asked about, so the result is less certain."
            )
        if (
            strategy.marketing_change > 0
            and strategy.marketing_change
            > BIG_MARKETING_MULTIPLE * answers.marketing_question_amount
        ):
            warnings.append(
                f"{name}: this is more than {BIG_MARKETING_MULTIPLE} times the "
                "marketing amount you were asked about, so the result is less certain."
            )
        warnings += _outside_the_file(
            business, strategy, price_seen, response_from_data
        )
        month = play_out(business, strategy, likely_outside, likely_answers)
        warnings += _earns_too_little(name, month)
        if round(month.turned_away) >= 1:
            warnings.append(
                f"{name}: about {month.turned_away:,.0f} customers would be turned away."
            )
    return warnings


def check_inputs(
    business, outside, answers, strategies, price_seen=None, response_from_data=False
):
    """Return (errors, warnings).

    outside.supplier_cost_change and the answers in use must be Ranges.
    Warnings use the likely answers, and are worked out only if nothing is wrong.
    """
    errors = _find_errors(business, outside, answers, strategies)
    if errors:
        return errors, []
    return [], _find_warnings(
        business, outside, answers, strategies, price_seen, response_from_data
    )
