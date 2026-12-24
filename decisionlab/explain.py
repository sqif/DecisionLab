"""Plain-word sentences made by fixed rules (PLAN.md section 8). No AI."""

import math

from decisionlab.engine import Strategy, break_even_loss, play_out
from decisionlab.simulate import SAME_MONEY

# The names simulate.py uses for the assumptions, in words.
ASSUMPTION_NAMES = {
    "demand": "How busy the month is",
    "supplier_cost_change": "Supplier costs",
    "lost_if_price_up_10": "How strongly customers react to your price",
    "lost_if_competitors_cut_10": "How many customers leave when competitors cut prices",
    "gained_from_marketing": "How many customers extra marketing brings",
    "lost_if_marketing_stopped": "How many customers leave without marketing",
}


def in_100(share):
    """0.017 -> "about 2 in 100"."""
    if share == 0:
        return "none of the runs"
    if share == 1:
        return "all of the runs"
    if share < 0.01:
        return "fewer than 1 in 100"
    if share > 0.99:
        return "more than 99 in 100"
    return f"about {share * 100:.0f} in 100"


def break_even_sentence(business, strategy, outside, answers):
    """Section 5.10 in words, or None if the simple formula does not apply.

    outside and answers hold single values, normally the likely ones.
    """
    loss = break_even_loss(business, strategy, outside, answers)
    if loss is None:
        return None
    if loss > 0:
        return (
            f"{strategy.name}: this beats changing nothing as long as you lose "
            f"fewer than about {loss * 100:.0f} of every 100 customers."
        )

    # Rounded up, because "at least 19" would be too few if 19.4 are needed.
    gain = math.ceil(-loss * 100)
    text = (
        f"{strategy.name}: you need at least {gain} more customers per 100 to do "
        "as well as changing nothing."
    )
    now = play_out(business, Strategy("Change nothing"), outside, answers)
    if now.demand * (1 - loss) > now.capacity:
        text += " That is more than you can serve."
    return text


SAME = "Same as changing nothing"


def comparison_sentence(outcome):
    """PLAN.md section 8: how a strategy did against "Change nothing".

    None for "Change nothing" itself, and for a change that never earned less
    but is not identical either: the plan has no wording for ties.
    """
    share = outcome.chance_of_beating_nothing
    if share is None:
        return None
    if outcome.same_as_nothing:
        return f"{outcome.strategy}: {SAME}."
    if not outcome.ever_earns_less and share < 0.8:
        return None

    name, how_often = outcome.strategy, in_100(share)
    if share >= 0.8:
        return f"{name} earned more than changing nothing in most runs ({how_often})."
    if share >= 0.6:
        return (
            f"{name} earned more than changing nothing more often than not "
            f"({how_often})."
        )
    if share == 0:
        how_often = "none of the runs"
    else:
        how_often += " runs"
    if share >= 0.4:
        return (
            f"{name} against changing nothing: too close to call. It earned more "
            f"in {how_often}."
        )
    return f"{name} usually earned less than changing nothing. It earned more in {how_often}."


def risk_sentence(outcome):
    """A chance of losing money above 20 in 100 is always shown (section 8)."""
    if outcome.chance_of_loss <= 0.2:
        return None
    return f"Risk: {outcome.strategy} lost money in {in_100(outcome.chance_of_loss)} runs."


def matters_most_sentence(name, rows):
    """Section 5.11 in words. rows are ranked, largest movement first."""
    moving = [ASSUMPTION_NAMES[r.assumption] for r in rows if r.movement > SAME_MONEY]
    if not moving:
        return None
    text = f"{name}: \u201c{moving[0]}\u201d matters most."
    if len(moving) > 1:
        text += f" After that, \u201c{moving[1]}\u201d."
    return text
