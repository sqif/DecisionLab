"""The chart descriptions: what goes into them, not how they look."""

from dataclasses import replace

from decisionlab.charts import movement_chart, range_chart
from decisionlab.simulate import compare, what_matters_most
from tests.demo_cafe import ANSWERS, CAFE, OUTSIDE, RAISE_10, STRATEGIES


def rows_of(chart):
    spec = chart.to_dict()
    (rows,) = spec["datasets"].values()
    return rows


def test_range_chart_has_one_row_per_strategy_with_bad_typical_and_good():
    outcomes = compare(CAFE, OUTSIDE, ANSWERS, STRATEGIES)
    rows = rows_of(range_chart(outcomes, "profit"))
    assert [row["name"] for row in rows] == [s.name for s in STRATEGIES]
    for row, outcome in zip(rows, outcomes):
        assert (row["bad"], row["typical"], row["good"]) == (
            outcome.profit.bad,
            outcome.profit.typical,
            outcome.profit.good,
        )


def test_range_chart_leaves_out_a_strategy_without_a_figure():
    outcomes = compare(CAFE, OUTSIDE, ANSWERS, STRATEGIES)
    outcomes[1] = replace(outcomes[1], margin=None)
    rows = rows_of(range_chart(outcomes, "margin", percent=True))
    assert len(rows) == 3
    assert range_chart([outcomes[1]], "margin") is None


def test_movement_chart_is_ranked_largest_first():
    moves = what_matters_most(CAFE, OUTSIDE, ANSWERS, RAISE_10)
    rows = rows_of(movement_chart(moves))
    assert [row["name"] for row in rows] == [
        "How busy the month is",
        "How strongly customers react to your price",
        "Supplier costs",
    ]
    assert round(rows[1]["movement"]) == 9152
