// PLAN.md section 7: rejected inputs and warnings.

"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const { lab } = require("./helpers.js");

const { BUSINESS: CAFE, OUTSIDE, ANSWERS, STRATEGIES } = lab.demo;
const [NOTHING] = STRATEGIES;

const check = (business = CAFE, strategies = STRATEGIES, answers = ANSWERS) =>
  lab.check_inputs(business, OUTSIDE, answers, strategies);

test("the demo café has no errors or warnings", () => {
  assert.deepEqual(check(), { errors: [], warnings: [] });
});

test("rejected inputs get a plain message", () => {
  for (const [changes, message] of [
    [{ price: 0 }, "Price per unit must be above 0."],
    [{ price: null }, "Price per unit is missing. Please enter a number."],
    [{ price: NaN }, "Price per unit must be a number."],
    [{ price: 1e13 }, "Price per unit is too large. Please check it."],
    [{ units_sold: 4600 }, "You sell more than your maximum. Please check one of them."],
  ]) {
    assert.deepEqual(check({ ...CAFE, ...changes }), { errors: [message], warnings: [] });
  }
});

test("low, likely and high must be in order", () => {
  const answers = { ...ANSWERS, lost_if_price_up_10: lab.Range(9, 8, 20) };
  assert.deepEqual(check(CAFE, STRATEGIES, answers).errors, [
    "Customers lost if you raise prices 10%: the answers are out of order. " +
      "Low must be the smallest and high the largest.",
  ]);
});

test("warnings are allowed through", () => {
  assert.deepEqual(check({ ...CAFE, cost_per_unit: 19 }, [NOTHING]), {
    errors: [],
    warnings: ["Change nothing: you lose money on every sale."],
  });
  const full = { ...CAFE, units_sold: 4500, busy_units: 5500, turned_away: 500 };
  assert.deepEqual(check(full, [NOTHING]).warnings, [
    "Change nothing: about 500 customers would be turned away.",
  ]);
});
