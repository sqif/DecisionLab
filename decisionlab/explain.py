"""Plain-word sentences made by fixed rules (PLAN.md section 8). No AI."""

import math

from decisionlab.engine import Strategy, break_even_loss, play_out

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
