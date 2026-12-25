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
        return "none of the runs, with the ranges you gave"
    if share == 1:
        return "all of the runs, with the ranges you gave"
    if share < 0.01:
        return "fewer than 1 in 100"
    if share > 0.99:
        return "more than 99 in 100"
    return f"about {share * 100:.0f} in 100"


def _in_runs(share):
    """0.017 -> "about 2 in 100 runs"."""
    words = in_100(share)
    return words if share in (0, 1) else f"{words} runs"


def _out_of_100(share):
    """0.3 -> "30". A few runs never round down to "0"."""
    if 0 < share < 0.01:
        return "fewer than 1"
    return f"{share * 100:.0f}"


def break_even_sentence(business, strategy, outside, answers):
    """Section 5.10 in words, or None if the simple formula does not apply.

    outside and answers hold single values, normally the likely ones.
    """
    loss = break_even_loss(business, strategy, outside, answers)
    if loss is None:
        return None
    if 0 < loss < 0.005:
        return (
            f"{strategy.name}: this beats changing nothing only if you lose almost "
            f"no customers (fewer than about {loss * 100:.2g} of every 100)."
        )
    if loss > 0:
        return (
            f"{strategy.name}: this beats changing nothing as long as you lose "
            f"fewer than about {loss * 100:.0f} of every 100 customers."
        )

    # Rounded up, because "at least 19" would be too few if 19.4 are needed.
    # The inner round stops an exact 10 becoming 11 through tiny computer errors.
    gain = math.ceil(round(-loss * 100, 6))
    text = (
        f"{strategy.name}: you need at least {gain} more customers per 100 to do "
        "as well as changing nothing."
    )
    now = play_out(business, Strategy("Change nothing"), outside, answers)
    if now.demand * (1 - loss) > now.capacity:
        text += " That is more than you can serve."
    return text


# The unknowns an owner can find out more about, for example by asking
# customers or suppliers. "How busy the month is" is not one of them.
RESEARCHABLE = {
    "supplier_cost_change": "how much your supplier costs will change",
    "lost_if_price_up_10": "how many customers would leave after a price rise",
    "lost_if_competitors_cut_10": "how many customers would leave if competitors cut prices",
    "gained_from_marketing": "how many customers extra marketing would bring",
    "lost_if_marketing_stopped": "how many customers would leave with less marketing",
}

SAME = "Same as changing nothing"


def both_lose(outcome, nothing):
    """Whether a typical month loses money both with and without the change."""
    return outcome.profit.typical < 0 and nothing.profit.typical < 0


def comparison_sentence(outcome, nothing):
    """PLAN.md section 8: how a strategy did against "Change nothing".

    nothing is the Outcome of "Change nothing". When both lose money, "earned
    more" would sound like a profit, so the words change to "did better".
    None for "Change nothing" itself.
    """
    share = outcome.chance_of_beating_nothing
    if share is None:
        return None
    if outcome.same_as_nothing:
        return f"{outcome.strategy}: {SAME}."
    more, less = "earned more", "earned less"
    if both_lose(outcome, nothing):
        more, less = "did better", "did worse"
    if not outcome.ever_earns_less and share < 0.8:
        # Never worse, but often exactly equal: not "usually earned less".
        return (
            f"{outcome.strategy}: Never {less} than changing nothing; "
            f"{more} in {_out_of_100(share)} of 100 runs."
        )

    name, how_often = outcome.strategy, in_100(share)
    if share >= 0.8:
        return f"{name} {more} than changing nothing in most runs ({how_often})."
    if share >= 0.6:
        return (
            f"{name} {more} than changing nothing more often than not "
            f"({how_often})."
        )
    how_often = _in_runs(share)
    if share >= 0.4:
        return (
            f"{name} against changing nothing: too close to call. It {more} "
            f"in {how_often}."
        )
    return f"{name} usually {less} than changing nothing. It {more} in {how_often}."


def risk_sentence(outcome):
    """A chance of losing money above 20 in 100 is always shown (section 8)."""
    if outcome.chance_of_loss <= 0.2:
        return None
    return f"Risk: {outcome.strategy} lost money in {_in_runs(outcome.chance_of_loss)}."


def matters_most_sentence(name, rows):
    """Section 5.11 in words. rows are ranked, largest movement first."""
    moving = [ASSUMPTION_NAMES[r.assumption] for r in rows if r.movement > SAME_MONEY]
    if not moving:
        return None
    text = f"{name}: \u201c{moving[0]}\u201d matters most."
    if len(moving) > 1:
        text += f" After that, \u201c{moving[1]}\u201d."
    return text


def researchable_sentence(name, rows):
    """The unknown that moves profit most among those the owner can research.

    rows are ranked, largest movement first.
    """
    for row in rows:
        if row.assumption in RESEARCHABLE and row.movement > SAME_MONEY:
            return (
                f"{name}: the biggest unknown you can research is "
                f"{RESEARCHABLE[row.assumption]}."
            )
    return None
