"""Made-up sales for testing (PLAN.md section 6). No real business is behind it.

The data hides a known price elasticity, so that step 8 can check the app finds
it again. To remake the example file:

    .venv\\Scripts\\python -m decisionlab.fakedata
"""

import math
import random
from datetime import date, timedelta
from pathlib import Path

ELASTICITY = -1.2
PRICES = (22, 20, 23, 21, 24)  # AED, each held for 8 weeks, then round again
WEEKS_AT_EACH_PRICE = 8
WEEKLY_UNITS_AT_22 = 920  # about 4,000 a month, like the demo cafe
FIRST_DAY = date(2024, 1, 1)  # a Monday


def fake_sales(
    weeks=104, elasticity=ELASTICITY, noise=0.05, seed=2026, prices=PRICES, growth=0
):
    """(day, units sold, price) for every day.

    noise=0.05 means about 5%. growth=0.003 means about 0.3% more every week.
    """
    luck = random.Random(seed)
    rows = []
    for week in range(weeks):
        price = prices[week // WEEKS_AT_EACH_PRICE % len(prices)]
        weekly = (
            WEEKLY_UNITS_AT_22
            * (price / 22) ** elasticity
            * math.exp(luck.gauss(0, noise) + growth * week)
        )
        total = round(weekly)
        for day in range(7):
            # Shares the week's sales over 7 days without losing any.
            units = total * (day + 1) // 7 - total * day // 7
            rows.append((FIRST_DAY + timedelta(weeks=week, days=day), units, price))
    return rows


def to_csv(rows):
    lines = [f"{day},{units},{price}" for day, units, price in rows]
    return "\n".join(["date,units sold,price", *lines]) + "\n"


if __name__ == "__main__":
    folder = Path(__file__).resolve().parents[1] / "sample_data"
    folder.mkdir(exist_ok=True)
    good = to_csv(fake_sales())
    (folder / "fictional_sales.csv").write_text(good, encoding="utf-8", newline="\n")

    # The same data with one mistake of each kind, to see the messages. The
    # repeated row is kept, because the file has no receipt numbers.
    lines = good.splitlines()
    lines[40] = lines[40].replace("2024-02-09", "30/02/2024")  # no such day
    lines[75] = ",".join([lines[75].split(",")[0], "", lines[75].split(",")[2]])
    lines[110] = ",".join([lines[110].split(",")[0], "closed", lines[110].split(",")[2]])
    lines[150] = ",".join([lines[150].split(",")[0], "-5", lines[150].split(",")[2]])
    lines.insert(200, lines[199])
    (folder / "fictional_sales_with_mistakes.csv").write_text(
        "\n".join(lines) + "\n", encoding="utf-8", newline="\n"
    )
