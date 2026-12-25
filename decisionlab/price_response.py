"""How strongly customers reacted to price in past sales (PLAN.md section 6).

The line that best fits the weeks in a sales file:

    ln(units) = start + elasticity x ln(price) + trend x week number

It is a pattern in past sales. It does not prove that price caused it.
"""

import math
import statistics
from dataclasses import dataclass

# The history must pass all of these, or the owner's own estimate is used.
WEEKS_NEEDED = 52  # a whole year, so that every season is in it
LEVELS_NEEDED = 3
WEEKS_AT_A_LEVEL = 4  # in a row
PRICE_SPREAD_NEEDED = 5  # %, highest level above the lowest

# Weekly average prices this close (in %) count as the same price level.
SAME_LEVEL = 1

NOT_PROOF = (
    "This is a pattern in your past sales. It does not prove that price caused "
    "the change. Ramadan, summer, holidays, promotions or a new competitor could "
    "also explain it. Weeks when you were full hide how many more people wanted "
    "to buy. The range covers ordinary week-to-week luck. It does not allow for "
    "seasons. If your sales rise and fall with the seasons, do not rely on it: in "
    "tests with made-up seasonal sales the true answer was outside the range up "
    "to about 4 times in 5, even with two years of sales."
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


def _without_trend(week_numbers, values):
    """What is left of values after taking out a straight line over time."""
    line = statistics.linear_regression(week_numbers, values)
    return [
        value - (line.intercept + line.slope * week)
        for week, value in zip(week_numbers, values)
    ]


def fit_line(weeks):
    """The best-fitting line, or None if price and time cannot be told apart.

    Taking the trend out of both price and sales first, then comparing what is
    left, gives exactly the same elasticity as fitting all three parts at once.
    """
    numbers = [week.number for week in weeks]
    price = _without_trend(numbers, [math.log(week.price) for week in weeks])
    units = _without_trend(numbers, [math.log(week.units) for week in weeks])

    price_movement = sum(p * p for p in price)
    freedom = len(weeks) - 3  # three things are estimated: start, price, trend
    if freedom < 1 or price_movement < 1e-9:
        return None
    elasticity = sum(p * u for p, u in zip(price, units)) / price_movement
    misses = sum((u - elasticity * p) ** 2 for p, u in zip(price, units))
    standard_error = math.sqrt(misses / freedom / price_movement)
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
                "told apart from general growth or decline"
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
