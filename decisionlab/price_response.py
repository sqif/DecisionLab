"""How strongly customers reacted to price in past sales (PLAN.md section 6).

The line that best fits the weeks in a sales file:

    ln(units) = start + elasticity x ln(price) + trend x week number
                + two smooth yearly waves

It is a pattern in past sales. It does not prove that price caused it.
"""

import math
import statistics
from dataclasses import dataclass

import numpy as np

# The history must pass all of these, or the owner's own estimate is used.
WEEKS_NEEDED = 52  # a whole year, so that every season is in it
LEVELS_NEEDED = 3
WEEKS_AT_A_LEVEL = 4  # in a row
PRICE_SPREAD_NEEDED = 5  # %, highest level above the lowest

YEARLY_WAVES = 2
WEEKS_IN_A_YEAR = 365.25 / 7

# Weekly average prices this close (in %) count as the same price level.
SAME_LEVEL = 1

NOT_PROOF = (
    "This is a pattern in your past sales. It does not prove that price caused "
    "the change. Ramadan, summer, holidays, promotions or a new competitor could "
    "also explain it. Weeks when you were full hide how many more people wanted "
    "to buy. The app allows for smooth yearly seasons. In tests with made-up sales "
    "the range held the true answer about 95 times in 100 when seasons were "
    "smooth, but only 71 to 95 times in 100 when they were uneven, with a summer "
    "dip and a moving Ramadan. Real seasons may be messier still."
)


@dataclass(frozen=True)
class SalesWeek:
    number: int  # weeks since the first one, so a gap in the file stays a gap
    units: float
    price: float  # the average price paid that week


@dataclass(frozen=True)
class Fit:
    """An elasticity with its 95% confidence interval."""

    elasticity: float
    lowest: float  # the strongest reaction, such as -1.4
    highest: float  # the weakest reaction, such as -1.0


@dataclass(frozen=True)
class PriceResponse:
    """What the file says about price. If reasons is not empty, do not use it."""

    weeks: int
    reasons: tuple = ()
    fit: Fit | None = None
    level_prices: tuple = ()  # each price that lasted long enough, lowest first

    @property
    def usable(self):
        return not self.reasons


def _t_for_95(freedom):
    """How many standard errors a 95% interval reaches either side.

    About 1.96 for lots of data and a little more for less. This is a standard
    series for Student's t, right to 3 decimals from 10 upwards.
    """
    z = statistics.NormalDist().inv_cdf(0.975)
    return (
        z
        + (z**3 + z) / (4 * freedom)
        + (5 * z**5 + 16 * z**3 + 3 * z) / (96 * freedom**2)
        + (3 * z**7 + 19 * z**5 + 17 * z**3 - 15 * z) / (384 * freedom**3)
    )


def _other_parts(week_numbers):
    """Everything on the line except price: start, trend and two yearly waves.

    A wave needs a sine and a cosine, so that its peak can fall in any week.
    The second wave goes round twice a year, for seasons that are not even.
    """
    weeks = np.array(week_numbers, dtype=float)
    parts = [np.ones(len(weeks)), weeks]
    for times_a_year in range(1, YEARLY_WAVES + 1):
        angle = 2 * math.pi * times_a_year * weeks / WEEKS_IN_A_YEAR
        parts += [np.sin(angle), np.cos(angle)]
    return np.column_stack(parts)


def fit_line(weeks):
    """The best-fitting line, or None if price cannot be told apart from time.

    Taking the trend and the waves out of both price and sales first, then
    comparing what is left, gives exactly the same elasticity as fitting all the
    parts at once.
    """
    others = _other_parts([week.number for week in weeks])
    freedom = len(weeks) - others.shape[1] - 1  # one more for the price
    if freedom < 1:
        return None

    def left_over(values):
        return values - others @ np.linalg.lstsq(others, values, rcond=None)[0]

    price = left_over(np.log([week.price for week in weeks]))
    units = left_over(np.log([week.units for week in weeks]))
    price_movement = float(price @ price)
    if price_movement < 1e-9:
        return None
    elasticity = float(price @ units) / price_movement
    misses = units - elasticity * price
    standard_error = math.sqrt(float(misses @ misses) / freedom / price_movement)
    reach = _t_for_95(freedom) * standard_error
    return Fit(elasticity, elasticity - reach, elasticity + reach)


def price_levels(weeks):
    """The prices that lasted at least 4 counted weeks in a row, lowest first."""
    lowest_in_level = []
    for price in sorted({week.price for week in weeks}):
        if not lowest_in_level or price > lowest_in_level[-1] * (1 + SAME_LEVEL / 100):
            lowest_in_level.append(price)

    def level(price):
        return max(start for start in lowest_in_level if start <= price)

    lasted, run = {}, []
    for week in weeks:
        if run and level(run[-1]) != level(week.price):
            run = []
        run.append(week.price)
        if len(run) >= WEEKS_AT_A_LEVEL:
            lasted[level(week.price)] = statistics.mean(run)
    return tuple(lasted[start] for start in sorted(lasted))


def estimate(weeks):
    """Check the history, then estimate. weeks are SalesWeeks in date order."""
    weeks = [week for week in weeks if week.units > 0 and week.price > 0]
    levels = price_levels(weeks)
    reasons = []
    if len(weeks) < WEEKS_NEEDED:
        reasons.append(
            f"the history is too short: {len(weeks)} full weeks that can be used, "
            f"and at least {WEEKS_NEEDED} are needed"
        )
    if len(levels) < LEVELS_NEEDED:
        reasons.append(
            f"there are too few price changes: {len(levels)} different prices "
            f"lasted {WEEKS_AT_A_LEVEL} weeks or more, and at least "
            f"{LEVELS_NEEDED} are needed"
        )
    # Half a hair of room, because computers store decimals with tiny errors.
    elif levels[-1] < levels[0] * (1 + PRICE_SPREAD_NEEDED / 100) - 1e-9:
        reasons.append(
            "the prices are too close together: the highest is less than "
            f"{PRICE_SPREAD_NEEDED}% above the lowest"
        )

    fit = None
    if not reasons:
        fit = fit_line(weeks)
        if fit is None:
            reasons.append(
                "the price moved so steadily over time that its effect cannot be "
                "told apart from general growth, decline or the seasons"
            )
        elif fit.highest >= 0:
            reasons.append(
                "the pattern is not clear: the sales do not reliably fall when "
                "the price rises"
            )
    return PriceResponse(len(weeks), tuple(reasons), fit, levels)


def lost_per_100(elasticity):
    """Customers lost per 100 from a 10% price rise (section 5.3 backwards)."""
    return 100 * (1 - 1.10**elasticity)


def summary(response):
    """What the file says about price, in one or two plain sentences."""
    if not response.usable:
        return (
            "Your file cannot show how customers react to price, because "
            f"{'; and '.join(response.reasons)}. Your own estimate is used instead."
        )
    found = answers(response)
    low, likely, high = found.values()
    return (
        f"In your file, a 10% price rise goes with losing about {likely:g} of "
        f"every 100 customers (range {low:g} to {high:g}). This comes from "
        f"{response.weeks} full weeks and {len(response.level_prices)} prices that "
        f"lasted, AED {response.level_prices[0]:,.2f} to "
        f"{response.level_prices[-1]:,.2f} as written in the file."
    )


def answers(response):
    """The low / likely / high boxes the file can fill in."""
    if response is None or not response.usable:
        return {}
    fit = response.fit

    def box(elasticity):
        # Never quite 100: losing every customer is not an answer the app accepts.
        return min(round(lost_per_100(elasticity), 1), 99.9)

    return {
        "lost_if_price_up_10_low": box(fit.highest),
        "lost_if_price_up_10_likely": box(fit.elasticity),
        "lost_if_price_up_10_high": box(fit.lowest),
    }
