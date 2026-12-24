"""The 5,000 runs and "what matters most": PLAN.md sections 5.9 and 5.11.

engine.py works out one month from single values. This file calls it many
times, each time with different values picked from the owner's ranges.

Give it only inputs that check_inputs has accepted.
"""

import math
import random
import statistics
from dataclasses import dataclass, replace

from decisionlab.engine import CUT, MATCH, Range, at, normal_demand, play_out

RUNS = 5000
SEED = 2026  # any fixed number works; keeping it makes the results repeatable

# Everything that can be uncertain. Each run draws one random number for each of
# these, used or not, so adding a strategy never changes another one's results.
# Changing the order, the seed or the number of runs changes every result a bit.
DEMAND = "demand"
SUPPLIER = "supplier_cost_change"
ANSWERS = (
    "lost_if_price_up_10",
    "lost_if_competitors_cut_10",
    "gained_from_marketing",
    "lost_if_marketing_stopped",
)
ASSUMPTIONS = (DEMAND, SUPPLIER) + ANSWERS

# Computers store decimals with tiny errors. Amounts closer than half a fils
# (AED 0.005) are treated as equal, so an exact AED 0 is never called a loss.
SAME_MONEY = 0.005


# ---------------------------------------------------------------- picking


def pick(answer, u):
    """5.9: turn a random number u (0 to 1) into a value from low/likely/high."""
    low, likely, high = answer.low, answer.likely, answer.high
    if low == high:
        return likely  # no uncertainty, and the formula would divide by zero
    split = (likely - low) / (high - low)
    if u < split:
        return low + math.sqrt(u * (high - low) * (likely - low))
    return high - math.sqrt((1 - u) * (high - low) * (high - likely))


def demand_range(business):
    """Customers in a quiet, normal and busy month."""
    return Range(business.quiet_units, normal_demand(business), business.busy_units)


def answers_used(strategy, outside):
    """The section 3.4 questions that affect this strategy."""
    used = set()
    if strategy.price_change != 0:
        used.add("lost_if_price_up_10")
    if outside.competitors == CUT or (
        outside.competitors == MATCH and strategy.price_change != 0
    ):
        used.add("lost_if_competitors_cut_10")
    if strategy.marketing_change > 0:
        used.add("gained_from_marketing")
    if strategy.marketing_change < 0:
        used.add("lost_if_marketing_stopped")
    return [answer for answer in ANSWERS if answer in used]


# ---------------------------------------------------------------- the runs


def play_out_runs(business, outside, answers, strategies):
    """Every month of every strategy: one list of RUNS Months per strategy.

    Run 1 uses the same picked values for all strategies, and so on.
    """
    demand = demand_range(business)
    used = {name for s in strategies for name in answers_used(s, outside)}
    luck = random.Random(SEED)
    results = [[] for _ in strategies]
    for _ in range(RUNS):
        u = {name: luck.random() for name in ASSUMPTIONS}
        picked_outside = replace(
            outside, supplier_cost_change=pick(outside.supplier_cost_change, u[SUPPLIER])
        )
        picked_answers = replace(
            answers, **{name: pick(getattr(answers, name), u[name]) for name in used}
        )
        starting_demand = pick(demand, u[DEMAND])
        for strategy, months in zip(strategies, results):
            months.append(
                play_out(
                    business, strategy, picked_outside, picked_answers, starting_demand
                )
            )
    return results


# ---------------------------------------------------------------- the summary


@dataclass(frozen=True)
class Spread:
    """1 month in 10 is worse than bad, half are worse than typical, and 1 in 10
    is better than good."""

    bad: float
    typical: float
    good: float


@dataclass(frozen=True)
class Outcome:
    """What 5,000 runs of one strategy came to. Chances are shares: 0.02 = 2%."""

    strategy: str
    profit: Spread
    units_sold: Spread
    revenue: Spread
    margin: Spread | None  # None if no run had any revenue
    chance_of_loss: float
    chance_of_beating_nothing: float | None  # None for "Change nothing" itself
    same_as_nothing: bool = False  # every month is exactly "Change nothing"
    ever_earns_less: bool = True  # did any run earn less than "Change nothing"?


def spread(values):
    tenths = statistics.quantiles(values, n=10, method="inclusive")
    return Spread(bad=tenths[0], typical=tenths[4], good=tenths[8])


def share_losing(profits):
    return sum(profit < -SAME_MONEY for profit in profits) / len(profits)


def share_better(profits, nothing_profits):
    """How often a strategy earns more than "Change nothing" in the same run."""
    pairs = zip(profits, nothing_profits)
    return sum(new - old > SAME_MONEY for new, old in pairs) / len(profits)


def compare(business, outside, answers, strategies):
    """One Outcome per strategy, in order. The first must be "Change nothing"."""
    runs = play_out_runs(business, outside, answers, strategies)
    nothing_profits = [month.profit for month in runs[0]]

    outcomes = []
    for index, (strategy, months) in enumerate(zip(strategies, runs)):
        profits = [month.profit for month in months]
        margins = [month.margin for month in months if month.margin is not None]
        outcomes.append(
            Outcome(
                strategy=strategy.name,
                profit=spread(profits),
                units_sold=spread([month.units_sold for month in months]),
                revenue=spread([month.revenue for month in months]),
                margin=spread(margins) if len(margins) > 1 else None,
                chance_of_loss=share_losing(profits),
                chance_of_beating_nothing=(
                    None if index == 0 else share_better(profits, nothing_profits)
                ),
                same_as_nothing=index > 0 and months == runs[0],
                ever_earns_less=share_better(nothing_profits, profits) > 0,
            )
        )
    return outcomes


# ---------------------------------------------------------------- 5.11


@dataclass(frozen=True)
class Movement:
    """How far profit moves when one assumption goes from its low to its high."""

    assumption: str  # one of ASSUMPTIONS
    profit_at_low: float
    profit_at_high: float

    @property
    def movement(self):
        return abs(self.profit_at_high - self.profit_at_low)


def what_matters_most(business, outside, answers, strategy):
    """5.11: move one assumption at a time, keep the rest at likely, rank by effect."""
    likely_outside = at(outside, "likely")
    likely_answers = at(answers, "likely")

    def profit(name, point):
        demand, around, replies = None, likely_outside, likely_answers
        if name == DEMAND:
            demand = getattr(demand_range(business), point)
        elif name == SUPPLIER:
            around = replace(around, **{name: getattr(outside.supplier_cost_change, point)})
        else:
            replies = replace(replies, **{name: getattr(getattr(answers, name), point)})
        return play_out(business, strategy, around, replies, demand).profit

    rows = [
        Movement(name, profit(name, "low"), profit(name, "high"))
        for name in [DEMAND, SUPPLIER, *answers_used(strategy, outside)]
    ]
    return sorted(rows, key=lambda row: row.movement, reverse=True)
