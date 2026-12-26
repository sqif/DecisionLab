// The worked examples in PLAN.md sections 5.1 to 5.8, 5.10 and 5.11.
// The sums behind each number are in the comments of tests/test_engine.py.

"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const { lab, near } = require("./helpers.js");

const CAFE = lab.demo.BUSINESS;
const [NOTHING, RAISE_10, MORE_MARKETING, SMALL_RISE] = lab.demo.STRATEGIES;
const LIKELY = lab.at(lab.demo.ANSWERS, "likely");
const LIKELY_OUTSIDE = lab.at(lab.demo.OUTSIDE, "likely");
const CALM = lab.Outside(); // no cost changes, competitors hold

const play = (strategy, outside = CALM, business = CAFE, demand = null) =>
  lab.play_out(business, strategy, outside, LIKELY, demand);

test("5.1 VAT is removed from the price", () => {
  near(lab.net_price(21, true), 20, 1e-9);
  assert.equal(lab.net_price(21, false), 21);
});

test("5.2 profit today", () => {
  const month = lab.today(CAFE);
  near(month.revenue, 80000, 1e-6);
  near(month.cost_of_sales, 28000, 1e-6);
  assert.equal(month.staff_cost, 20000);
  near(month.profit, 8000, 1e-6);
  near(month.margin, 0.1, 1e-9);
});

test("5.2 margin is not available when there is no revenue", () => {
  const month = play(NOTHING, CALM, CAFE, 0);
  assert.equal(month.margin, null);
  assert.equal(month.profit, -44000);
  assert.equal(play(NOTHING, CALM, CAFE, 1e-9).margin, null);
});

test("5.3 price", () => {
  near(lab.price_elasticity(8), -0.874845, 1e-5);
  for (const [change, customers] of [[10, 3680], [5, 3832.86], [-10, 4386.22]]) {
    near(play(lab.Strategy("s", { price_change: change })).demand, customers, 0.02);
  }
  near(play(RAISE_10).profit, 11200, 1e-6);
});

test("5.4 competitors hold, match or cut", () => {
  near(lab.competitor_sensitivity(5), 0.486836, 1e-5);
  for (const [competitors, customers, profit] of [
    [lab.HOLD, 3680, 11200],
    [lab.MATCH, 3854.78, 13821.7],
    [lab.CUT, 3496, 8440],
  ]) {
    const month = play(RAISE_10, lab.Outside({ competitors, competitor_cut: 10 }));
    near(month.demand, customers, 0.02);
    near(month.profit, profit, 0.3);
  }
});

test("5.4 a competitor cut also hurts changing nothing", () => {
  const outside = lab.Outside({ competitors: lab.CUT, competitor_cut: 10 });
  near(play(NOTHING, outside).profit, 5400, 1e-6);
});

test("5.4 the safety rule when everyone moves together", () => {
  const answers = lab.Answers({ lost_if_price_up_10: 2, lost_if_competitors_cut_10: 10 });
  const outside = lab.Outside({ competitors: lab.MATCH });
  for (const price_change of [10, -10]) {
    const strategy = lab.Strategy("s", { price_change });
    assert.equal(lab.play_out(CAFE, strategy, outside, answers).demand, 4000);
  }
});

test("5.5 extra marketing has less and less effect", () => {
  for (const [extra, customers, extraProfit] of [
    [1000, 4160, 1080],
    [2000, 4253.594, 1296.72],
    [3000, 4320, 1160],
  ]) {
    const month = play(lab.Strategy("s", { marketing_change: extra }));
    near(month.demand, customers, 0.001);
    near(month.profit - 8000, extraProfit, 0.02);
  }
});

test("5.5 cutting marketing follows a straight line", () => {
  const month = play(lab.Strategy("s", { marketing_change: -1000 }));
  near(month.demand, 3840, 1e-6);
  near(month.profit, 6920, 1e-6);
});

test("5.6 effects are multiplied", () => {
  near(play(SMALL_RISE).demand, 3986.17, 0.02);
});

test("5.7 staff and capacity when 5,000 people want to buy", () => {
  for (const [staff, capacity, sold, profit] of [
    [5, 4500, 4500, 14500],
    [6, 5400, 5000, 17000],
    [7, 6000, 5000, 13000],
    [4, 3600, 3600, 6800],
    [2.5, 2250, 2250, -4750],
  ]) {
    const month = play(lab.Strategy("s", { staff }), CALM, CAFE, 5000);
    near(month.capacity, capacity, 1e-6);
    near(month.units_sold, sold, 1e-6);
    near(month.profit, profit, 1e-6);
  }
});

test("5.7 people turned away today still want to buy", () => {
  const full = { ...CAFE, units_sold: 4500, busy_units: 5500, turned_away: 500 };
  assert.equal(lab.today(full).demand, 5000);
  assert.equal(lab.today(full).units_sold, 4500);
  // Ignored when the business is not full.
  assert.equal(lab.today({ ...CAFE, turned_away: 500 }).demand, 4000);
});

test("5.8 the table from the brief", () => {
  near(play(NOTHING, LIKELY_OUTSIDE).profit, 5200, 1e-6);
  const raise = play(RAISE_10, LIKELY_OUTSIDE);
  near(raise.revenue, 80960, 1e-6);
  near(raise.cost_of_sales, 28336, 1e-6);
  near(raise.profit, 8624, 1e-6);
  near(raise.margin, 0.10652, 1e-5);
});

test("5.10 break-even", () => {
  const even = (strategy, business = CAFE) =>
    lab.break_even_loss(business, strategy, LIKELY_OUTSIDE, LIKELY);
  near(even(RAISE_10), 0.13986, 1e-6);
  near(even(lab.Strategy("s", { price_change: -10 })), -0.194175, 1e-6);
  assert.equal(even(NOTHING), null);
  assert.equal(even(MORE_MARKETING), null);
  assert.equal(even(SMALL_RISE), null);
  const full = { ...CAFE, units_sold: 4500, busy_units: 5500, turned_away: 500 };
  assert.equal(even(RAISE_10, full), null);
});

test("5.11 one answer at a time", () => {
  for (const [demand, lost, supplier, profit] of [
    [3500, 8, 10, 2046],
    [4700, 8, 10, 17833.2],
    [4000, 4, 10, 10912],
    [4000, 20, 10, 1760],
    [4000, 8, 5, 9912],
    [4000, 8, 18, 6563.2],
  ]) {
    const month = lab.play_out(
      CAFE,
      RAISE_10,
      lab.Outside({ supplier_cost_change: supplier }),
      lab.Answers({ lost_if_price_up_10: lost }),
      demand,
    );
    near(month.profit, profit, 1e-6);
  }
});
