"""The JavaScript in web/ must give the same answers as the Python.

Thousands of random businesses, some valid and some with mistakes, are worked
out by both. The same ones every time. Needs Node; skipped without it.

How close is close enough:
- error and warning messages: exactly the same
- one month, break-even and "what matters most": within 1 part in 1,000,000,000
- the 5,000 runs: the same, because web/random.js makes Python's random
  numbers. The same limit for money, and 1 run in 5,000 for the chances.
"""

import json
import math
import random
import shutil
import subprocess
from dataclasses import asdict, replace
from pathlib import Path

import pytest

from decisionlab import demo
from decisionlab.checks import check_inputs
from decisionlab.engine import (
    CUT,
    HOLD,
    MATCH,
    Answers,
    Business,
    Outside,
    Range,
    Strategy,
    at,
    break_even_loss,
    play_out,
    today,
)
from decisionlab.simulate import compare, what_matters_most

NODE = shutil.which("node")
ROOT = Path(__file__).resolve().parent.parent
CASES = 6000
RUN_EVERY = 25  # the 5,000 runs are slow in Python, so only some cases get them

pytestmark = pytest.mark.skipif(NODE is None, reason="Node is not installed")


# ------------------------------------------------- random businesses


def make_range(luck, low, high):
    three = sorted(round(luck.uniform(low, high), 1) for _ in range(3))
    if luck.random() < 0.1:
        three = [three[1]] * 3  # no uncertainty
    elif luck.random() < 0.1:
        three[1] = three[luck.choice([0, 2])]  # likely at one end
    return Range(*three)


def make_business(luck):
    units = luck.choice([luck.randint(1, 20), luck.randint(100, 20000)])
    full = luck.random() < 0.2
    turned_away = luck.randint(0, 500) if full else 0
    quiet = units if luck.random() < 0.1 else round(units * luck.uniform(0, 1))
    busy = units if luck.random() < 0.1 else round(units * luck.uniform(1, 1.6))
    if full:
        busy = max(busy, units + turned_away)
    capacity = units if full else round(units * luck.uniform(1.001, 1.5)) + 1
    price = round(luck.uniform(1, 200), 2)
    includes_vat = luck.random() < 0.5
    cost = round(price * luck.uniform(0, 1.2), 2)
    if luck.random() < 0.05:
        includes_vat, cost = False, price  # each sale earns exactly nothing
    return Business(
        price=price,
        price_includes_vat=includes_vat,
        units_sold=units,
        quiet_units=quiet,
        busy_units=busy,
        cost_per_unit=cost,
        fixed_costs=luck.choice([0, round(units * price * luck.uniform(0, 0.7))]),
        staff=luck.choice([1, 2.5, 3, 5, 12]),
        cost_per_staff=luck.choice([0, 2500, 4000.5]),
        marketing=luck.choice([0, 500, 2000, 2000.5, 7321]),
        capacity=capacity,
        premises_capacity=round(capacity * luck.uniform(1, 2)),
        turned_away=turned_away,
    )


def make_strategy(luck, business, name):
    changes = {}
    if luck.random() < 0.6:
        changes["price_change"] = luck.choice(
            [-50, -20, -10, -5, 5, 10, 20, 21, 100, round(luck.uniform(-50, 100), 1)]
        )
    if luck.random() < 0.3:
        changes["own_cost_change"] = round(luck.uniform(-60, 60), 1)
    if luck.random() < 0.4:
        more = round(luck.uniform(0, 8000))
        less = -round(business.marketing * luck.random())
        changes["marketing_change"] = luck.choice([more, less, -business.marketing])
    if luck.random() < 0.3:
        changes["staff"] = luck.choice([1, 2.5, business.staff, 7, 20])
    return Strategy(name, **changes)


def make_case(luck):
    business = make_business(luck)
    outside = Outside(
        supplier_cost_change=make_range(luck, -30, 60),
        fixed_cost_change=luck.choice([0, -10, 5, round(luck.uniform(-100, 50), 1)]),
        competitors=luck.choice([HOLD, MATCH, CUT]),
        competitor_cut=luck.choice([0, 10, round(luck.uniform(0, 90), 1)]),
    )
    answers = Answers(
        lost_if_price_up_10=make_range(luck, 0, 40),
        lost_if_competitors_cut_10=make_range(luck, 0, 30),
        gained_from_marketing=make_range(luck, 0, 20),
        marketing_question_amount=luck.choice([1, 500, 1000, 2500]),
        lost_if_marketing_stopped=make_range(luck, 0, 40),
    )
    strategies = [Strategy("Change nothing")]
    strategies += [
        make_strategy(luck, business, f"Plan {number}")
        for number in range(1, luck.randint(1, 4))
    ]
    return business, outside, answers, strategies


# Values a mistaken owner (or a broken screen) might send.
JUNK = [
    None, "lots", True, math.nan, math.inf, -math.inf, -1000000, -101, -51, -1,
    0, 0.5, 1, 99, 100, 101, 5000, 1e12, 1e13,
]  # fmt: skip


def break_something(luck, business, outside, answers, strategies):
    """Put one to three odd values somewhere. Not every one of them is wrong."""
    for _ in range(luck.randint(1, 3)):
        where = luck.choice(["business", "outside", "answers", "strategy"])
        junk = luck.choice(JUNK)
        if where == "business":
            field = luck.choice(list(asdict(business)))
            business = replace(business, **{field: junk})
        elif where == "strategy":
            index = luck.randrange(len(strategies))
            field = luck.choice(
                ["price_change", "own_cost_change", "marketing_change", "staff"]
            )
            strategies = list(strategies)
            strategies[index] = replace(strategies[index], **{field: junk})
        else:
            inputs = outside if where == "outside" else answers
            field = luck.choice(list(asdict(inputs)))
            value = getattr(inputs, field)
            if field == "competitors":
                junk = luck.choice([None, "both", "", HOLD, MATCH, CUT])
            elif isinstance(value, Range):
                if luck.random() < 0.7:
                    point = luck.choice(["low", "likely", "high"])
                    junk = replace(value, **{point: junk})
                elif luck.random() < 0.5:
                    junk = Range(value.high + 1, value.likely, value.low)
            inputs = replace(inputs, **{field: junk})
            if where == "outside":
                outside = inputs
            else:
                answers = inputs
    return business, outside, answers, strategies


def make_cases():
    luck = random.Random(1)
    demo_case = (demo.BUSINESS, demo.OUTSIDE, demo.ANSWERS, demo.STRATEGIES)
    cases = [demo_case]
    while len(cases) < CASES:
        case = make_case(luck)
        if luck.random() < 0.4:
            case = break_something(luck, *case)
        cases.append(case)
    return cases


# ------------------------------------------------- the Python answers


def python_answers(case, run):
    business, outside, answers, strategies = case
    errors, warnings = check_inputs(business, outside, answers, strategies)
    result = {"errors": errors, "warnings": warnings}
    if errors:
        return result

    result["today"] = asdict(today(business))
    result["points"] = {}
    for point in ("low", "likely", "high"):
        around, replies = at(outside, point), at(answers, point)
        result["points"][point] = [
            {
                "month": asdict(play_out(business, strategy, around, replies)),
                "break_even": break_even_loss(business, strategy, around, replies),
            }
            for strategy in strategies
        ]
    result["matters"] = [
        [
            {**asdict(row), "movement": row.movement}
            for row in what_matters_most(business, outside, answers, strategy)
        ]
        for strategy in strategies
    ]
    if run:
        result["compare"] = [
            asdict(outcome)
            for outcome in compare(business, outside, answers, strategies)
        ]
    return result


# ------------------------------------------------- comparing


def to_json(value):
    """JSON has no NaN or infinity, so they are sent as {"$number": "nan"}."""
    if isinstance(value, float) and not math.isfinite(value):
        return {"$number": str(value)}
    if isinstance(value, dict):
        return {key: to_json(item) for key, item in value.items()}
    if isinstance(value, list):
        return [to_json(item) for item in value]
    return value


def differences(python, javascript, where="case"):
    """Every place where the two answers are not the same."""
    if isinstance(python, dict):
        if not isinstance(javascript, dict) or python.keys() != javascript.keys():
            return [f"{where}: Python {python!r}, JavaScript {javascript!r}"]
        pairs = [(key, python[key], javascript[key]) for key in python]
    elif isinstance(python, list):
        if not isinstance(javascript, list) or len(python) != len(javascript):
            return [f"{where}: Python {python!r}, JavaScript {javascript!r}"]
        pairs = [(i, a, b) for i, (a, b) in enumerate(zip(python, javascript))]
    else:
        if isinstance(python, (bool, str)) or python is None:
            same = type(python) is type(javascript) and python == javascript
        else:
            chance = ".chance_of_" in where
            same = isinstance(javascript, (int, float)) and math.isclose(
                python,
                javascript,
                rel_tol=1e-9,
                abs_tol=1 / 5000 + 1e-12 if chance else 1e-6,
            )
        return [] if same else [f"{where}: Python {python!r}, JavaScript {javascript!r}"]
    return [
        found
        for key, a, b in pairs
        for found in differences(a, b, f"{where}.{key}")
    ]


@pytest.fixture(scope="module")
def both():
    cases = make_cases()
    sent = [
        {
            "business": asdict(business),
            "outside": asdict(outside),
            "answers": asdict(answers),
            "strategies": [asdict(strategy) for strategy in strategies],
        }
        for business, outside, answers, strategies in cases
    ]
    expected = []
    for number, case in enumerate(cases):
        answer = python_answers(case, run=number % RUN_EVERY == 0)
        sent[number]["run"] = "compare" in answer
        expected.append(answer)

    finished = subprocess.run(
        [NODE, str(ROOT / "web" / "tests" / "run_cases.js")],
        input=json.dumps({"cases": to_json(sent)}, allow_nan=False),
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=600,
    )
    assert finished.returncode == 0, finished.stderr
    return expected, json.loads(finished.stdout)


def test_there_are_plenty_of_valid_and_invalid_businesses(both):
    expected, _ = both
    invalid = sum(bool(answer["errors"]) for answer in expected)
    warned = sum(bool(answer["warnings"]) for answer in expected)
    runs = sum("compare" in answer for answer in expected)
    assert len(expected) - invalid > 2000
    assert invalid > 1000
    assert warned > 1000
    assert runs > 100


def test_every_answer_matches(both):
    expected, javascript = both
    assert len(javascript["cases"]) == len(expected)
    found = []
    for number, (python, other) in enumerate(zip(expected, javascript["cases"])):
        found += differences(python, other, f"case {number}")
    assert not found, f"{len(found)} differences, such as:\n" + "\n".join(found[:10])


def test_the_demo_cafe_is_the_same(both):
    _, javascript = both
    python = {
        "NAME": demo.NAME,
        "UNIT": demo.UNIT,
        "BUSINESS": asdict(demo.BUSINESS),
        "OUTSIDE": asdict(demo.OUTSIDE),
        "ANSWERS": asdict(demo.ANSWERS),
        "STRATEGIES": [asdict(strategy) for strategy in demo.STRATEGIES],
    }
    assert not differences(python, javascript["demo"], "demo")
