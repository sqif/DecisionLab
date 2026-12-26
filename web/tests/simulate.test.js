// PLAN.md sections 5.9 and 5.11: the 5,000 runs and "what matters most".

"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const { lab, near } = require("./helpers.js");

const { BUSINESS: CAFE, OUTSIDE, ANSWERS, STRATEGIES } = lab.demo;
const [NOTHING, RAISE_10] = STRATEGIES;

test("the random numbers are the same as Python's", () => {
  // python -c "import random; r = random.Random(2026); print([r.random() for _ in range(3)])"
  const luck = lab.random_numbers(2026);
  assert.deepEqual(
    [luck(), luck(), luck()],
    [0.11911988496396309, 0.5025157552312506, 0.511822712773071],
  );
});

test("picking a value from low / likely / high", () => {
  const answer = lab.Range(4, 8, 20);
  for (const [u, value] of [[0, 4], [0.1, 6.529822], [0.25, 8], [0.5, 10.202041], [1, 20]]) {
    near(lab.pick(answer, u), value, 1e-6);
  }
  assert.equal(lab.pick(lab.Range(8, 8, 8), 0.5), 8);
});

test("bad, typical and good", () => {
  assert.deepEqual(lab.spread([50, 30, 100, 0, 20, 10, 40, 60, 80, 70, 90]), {
    bad: 10,
    typical: 50,
    good: 90,
  });
});

test("close to the trial run in PLAN.md section 5.9", () => {
  const results = lab.compare(CAFE, OUTSIDE, ANSWERS, STRATEGIES);
  [
    [1600, 5600, 9900, 0.02, null],
    [2800, 7500, 12600, 0.02, 0.82],
    [2400, 6700, 9500, 0.01, 0.72],
    [3200, 7600, 12600, 0.01, 0.95],
  ].forEach(([bad, typical, good, loss, beats], index) => {
    const result = results[index];
    near(result.profit.bad, bad, 250);
    near(result.profit.typical, typical, 250);
    near(result.profit.good, good, 250);
    near(result.chance_of_loss, loss, 0.01);
    if (beats === null) assert.equal(result.chance_of_beating_nothing, null);
    else near(result.chance_of_beating_nothing, beats, 0.03);
  });
});

test("what matters most for raising prices (PLAN.md section 5.11)", () => {
  const rows = lab.what_matters_most(CAFE, OUTSIDE, ANSWERS, RAISE_10);
  assert.deepEqual(
    rows.map((row) => [
      row.assumption,
      Math.round(row.profit_at_low),
      Math.round(row.profit_at_high),
      Math.round(row.movement),
    ]),
    [
      ["demand", 2046, 17833, 15787],
      ["lost_if_price_up_10", 10912, 1760, 9152],
      ["supplier_cost_change", 9912, 6563, 3349],
    ],
  );
});

test("knows which strategies are the same as changing nothing", () => {
  const same = (changes) =>
    lab.compare(CAFE, OUTSIDE, ANSWERS, [NOTHING, lab.Strategy("s", changes)])[1]
      .same_as_nothing;
  assert.equal(same({}), true);
  assert.equal(same({ staff: 5 }), true);
  assert.equal(same({ price_change: 10 }), false);
});
