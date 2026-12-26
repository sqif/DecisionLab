"""The sentences and rows in web/explain.js and web/assumptions.js must be
exactly the ones decisionlab/explain.py and decisionlab/assumptions.py write.

Made-up businesses and results, the same ones every time. Needs Node.
"""

import json
import random
import subprocess
from dataclasses import asdict, replace

import pytest

from decisionlab import assumptions, explain
from decisionlab.checks import check_inputs
from decisionlab.engine import at
from decisionlab.simulate import Outcome, Spread, what_matters_most
from tests.test_web import NODE, ROOT, differences, make_cases, to_json

pytestmark = pytest.mark.skipif(NODE is None, reason="Node is not installed")

FROM_FILE = [
    "units_sold",
    "quiet_units",
    "busy_units",
    "lost_if_price_up_10",
]

# Shares where rounding is easy to get wrong, then any share of 5,000 runs.
SHARES = [0, 1, 0.0002, 0.005, 0.01, 0.015, 0.025, 0.2, 0.2002, 0.205, 0.4, 0.6]
SHARES += [0.8, 0.99, 0.995, 0.9998]

# Numbers where Python's and JavaScript's usual rounding differ.
AWKWARD = [0, -0.0, 0.125, 0.375, 2.5, 3.5, -2.5, 1.005, 2.675, -0.001, 1234567.125]


def share(luck):
    if luck.random() < 0.5:
        return luck.choice(SHARES)
    return luck.randint(0, 5000) / 5000


def outcome(luck, name, nothing=False):
    typical = luck.choice([-500.0, 0.0, 500.0])
    spread = Spread(typical - 100, typical, typical + 100)
    return Outcome(
        strategy=name,
        profit=spread,
        units_sold=spread,
        revenue=spread,
        margin=None,
        chance_of_loss=share(luck),
        chance_of_beating_nothing=None if nothing else share(luck),
        same_as_nothing=not nothing and luck.random() < 0.1,
        ever_earns_less=luck.random() < 0.5,
    )


def only_numbers(business, outside, answers, strategies):
    """A screen's number boxes never send words or true/false. The made-up cases
    do, in boxes that no choice uses, so those cases are left out here."""
    values = [*asdict(outside).values(), *asdict(answers).values()]
    values.remove(outside.competitors)
    values += [v for k, v in asdict(business).items() if k != "price_includes_vat"]
    for strategy in strategies:
        values += [v for k, v in asdict(strategy).items() if k != "name"]
    flat = []
    for value in values:
        flat += value.values() if isinstance(value, dict) else [value]
    return all(v is None or type(v) in (int, float) for v in flat)


def make_explain_cases():
    luck = random.Random(2)
    cases = []
    for business, outside, answers, strategies in make_cases()[:2500]:
        case = business, outside, answers, strategies
        if not only_numbers(*case) or check_inputs(*case)[0]:
            continue
        if luck.random() < 0.3:
            # So that awkward roundings and two columns called "Today" turn up.
            business = replace(business, cost_per_staff=luck.choice(AWKWARD[2:5]))
            strategies = [replace(strategies[0])] + [
                replace(s, name="Today") for s in strategies[1:]
            ]
        source = [key for key in FROM_FILE if luck.random() < 0.3]
        cases.append(
            {
                "inputs": (business, outside, answers, strategies),
                "from_data": source,
                "nothing": outcome(luck, "Change nothing", nothing=True),
                "outcomes": [outcome(luck, s.name) for s in strategies[1:]],
            }
        )
    return cases


def python_answers(case):
    business, outside, answers, strategies = case["inputs"]
    likely = at(outside, "likely"), at(answers, "likely")
    nothing = case["nothing"]
    moves = [what_matters_most(business, outside, answers, s) for s in strategies]
    columns, lines = assumptions.working_rows(business, outside, answers, strategies)
    return {
        "break_even": [
            explain.break_even_sentence(business, s, *likely) for s in strategies
        ],
        "matters": [
            explain.matters_most_sentence(s.name, rows)
            for s, rows in zip(strategies, moves)
        ],
        "research": [
            explain.researchable_sentence(s.name, rows)
            for s, rows in zip(strategies, moves)
        ],
        "comparison": [
            explain.comparison_sentence(o, nothing)
            for o in [nothing, *case["outcomes"]]
        ],
        "both_lose": [explain.both_lose(o, nothing) for o in case["outcomes"]],
        "risk": [explain.risk_sentence(o) for o in case["outcomes"]],
        "in_100": [explain.in_100(o.chance_of_loss) for o in case["outcomes"]],
        "rows": [
            list(row)
            for row in assumptions.assumption_rows(
                business,
                outside,
                answers,
                strategies,
                "visit",
                from_data=case["from_data"],
            )
        ],
        "columns": columns,
        "lines": [[label, figures] for label, figures in lines],
    }


@pytest.fixture(scope="module")
def both():
    cases = make_explain_cases()
    sent = []
    for case in cases:
        business, outside, answers, strategies = case["inputs"]
        sent.append(
            {
                "business": asdict(business),
                "outside": asdict(outside),
                "answers": asdict(answers),
                "strategies": [asdict(s) for s in strategies],
                "from_data": case["from_data"],
                "nothing": asdict(case["nothing"]),
                "outcomes": [asdict(o) for o in case["outcomes"]],
            }
        )
    finished = subprocess.run(
        [NODE, str(ROOT / "web" / "tests" / "run_explain.js")],
        input=json.dumps({"cases": to_json(sent), "numbers": AWKWARD}),
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=600,
    )
    assert finished.returncode == 0, finished.stderr
    return [python_answers(case) for case in cases], json.loads(finished.stdout)


def test_the_cases_reach_every_kind_of_sentence(both):
    expected, _ = both
    assert len(expected) > 1000
    text = json.dumps(expected)
    for words in (
        "you lose fewer than",
        "almost no customers",
        "you need at least",
        "That is more than you can serve.",
        "matters most.",
        "you can research",
        "too close to call",
        "usually earned less",
        "did better",
        "Never earned less",
        "Same as changing nothing",
        "Risk:",
        "Today (strategy)",
    ):
        assert words in text, words


@pytest.mark.parametrize(
    "key",
    [
        "break_even",
        "matters",
        "research",
        "comparison",
        "both_lose",
        "risk",
        "in_100",
        "rows",
        "columns",
        "lines",
    ],
)
def test_the_words_match(both, key):
    expected, javascript = both
    assert len(javascript["cases"]) == len(expected)
    found = []
    for number, (python, other) in enumerate(zip(expected, javascript["cases"])):
        found += differences(python[key], other[key], f"case {number}.{key}")
    assert not found, f"{len(found)} differences, such as:\n" + "\n".join(found[:5])


def test_numbers_are_rounded_as_python_rounds_them(both):
    _, javascript = both
    for places in (0, 1, 2):
        expected = [f"{value:,.{places}f}" for value in AWKWARD]
        assert javascript["fixed"][places] == expected


def test_formulas_and_limits_are_the_same_words(both):
    _, javascript = both
    assert javascript["formulas"] == assumptions.FORMULAS
    assert javascript["limits"] == assumptions.LIMITS
