"""The charts (PLAN.md section 8). Each function describes one chart.

Every label is drawn inside the chart, above its bar, instead of down the left
side. A phone screen is too narrow to give long names a column of their own.
"""

import altair as alt
import pandas as pd

from decisionlab.explain import ASSUMPTION_NAMES

COLOUR = "#1f77b4"  # a mid blue that can be read on light and dark screens
LABEL_COLOUR = "#808495"  # a grey with enough contrast on both
ROW_HEIGHT = 56  # pixels for one label with its bar under it


def _rows_chart(rows):
    """A chart with one slot per row, in the order given, and no left axis."""
    base = alt.Chart(pd.DataFrame(rows)).encode(
        y=alt.Y("name:N", sort=None, axis=None)
    )
    names = base.mark_text(
        align="left", baseline="bottom", dy=-9, fontSize=13, color=LABEL_COLOUR
    ).encode(x=alt.value(0), text="name:N")
    return base, names


def _finish(layers, rows):
    return alt.layer(*layers).properties(height=ROW_HEIGHT * len(rows))


def range_chart(outcomes, measure, percent=False):
    """A line from the bad to the good case, with a dot at the typical one.

    measure is "profit", "units_sold", "revenue" or "margin". Returns None if
    no strategy has a figure to draw.
    """
    rows = []
    for outcome in outcomes:
        spread = getattr(outcome, measure)
        if spread is not None:
            rows.append(
                {
                    "name": outcome.strategy,
                    "bad": spread.bad,
                    "typical": spread.typical,
                    "good": spread.good,
                }
            )
    if not rows:
        return None

    number = ".1%" if percent else ",.0f"
    axis = alt.Axis(format=".0%" if percent else "~s", title=None, tickCount=5)
    base, names = _rows_chart(rows)
    tooltip = [alt.Tooltip("name:N", title="Strategy")] + [
        alt.Tooltip(f"{case}:Q", title=case.capitalize(), format=number)
        for case in ("bad", "typical", "good")
    ]
    lines = base.mark_rule(strokeWidth=6, opacity=0.65, color=COLOUR).encode(
        x=alt.X("bad:Q", axis=axis), x2="good:Q", tooltip=tooltip
    )
    dots = base.mark_point(filled=True, size=130, opacity=1, color=COLOUR).encode(
        x="typical:Q", tooltip=tooltip
    )
    return _finish([lines, dots, names], rows)


def movement_chart(moves):
    """Ranked bars: how far profit moves for each assumption (section 5.11)."""
    rows = [
        {"name": ASSUMPTION_NAMES[move.assumption], "movement": move.movement}
        for move in moves
    ]
    base, names = _rows_chart(rows)
    bars = base.mark_bar(size=14, color=COLOUR).encode(
        x=alt.X("movement:Q", axis=alt.Axis(format="~s", title=None, tickCount=5)),
        tooltip=[
            alt.Tooltip("name:N", title="Assumption"),
            alt.Tooltip("movement:Q", title="Profit moves by", format=",.0f"),
        ],
    )
    return _finish([bars, names], rows)
