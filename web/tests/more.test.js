// The four closed sections (more.js), drawn into stand-ins for the page's boxes.

"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const { lab } = require("./helpers.js");
require("../more.js");

// A page whose business is the demo café and whose state is only a price
// change and the adverts, which is enough to drive the sections.
function open_page() {
  const boxes = {};
  global.document = {
    getElementById(id) {
      if (!boxes[id]) {
        const listeners = {};
        const body = { innerHTML: "", querySelectorAll: () => [], querySelector: () => null };
        boxes[id] = {
          open: true,
          lastElementChild: body,
          addEventListener: (type, run) => (listeners[type] = run),
          querySelector: () => ({ focus() {} }),
          click: (target) => listeners.click({ target }),
        };
      }
      return boxes[id];
    },
  };
  const { BUSINESS, OUTSIDE, ANSWERS } = lab.demo;
  const today_state = () => ({ price_change: 0, mkt: BUSINESS.marketing });
  let state = today_state();
  const strategy = (s) =>
    lab.Strategy("Your choice", { price_change: s.price_change, marketing_change: s.mkt - BUSINESS.marketing });
  const more = lab.more({
    trying: () => state,
    today_state,
    is_today: (s) => s.price_change === 0 && s.mkt === BUSINESS.marketing,
    evaluate(s) {
      const months = lab.play_out_runs(BUSINESS, OUTSIDE, ANSWERS, [strategy(s)])[0];
      const profits = months.map((m) => m.profit);
      return { errors: [], business: BUSINESS, months, profits, ...lab.spread(profits) };
    },
    strategy,
    outside: () => OUTSIDE,
    answers: () => ANSWERS,
    business_today: () => BUSINESS,
    own_costs: () => [],
    from_data: () => [],
    price_from_data: () => false,
    is_demo: () => true,
  });
  return {
    try_out(changes) {
      state = { ...today_state(), ...changes };
      more.draw();
    },
    keep: () => boxes["m-compare"].click({ id: "keep", dataset: {} }),
    words: (id) => boxes["m-" + id].lastElementChild.innerHTML.replace(/<[^>]+>/g, " "),
  };
}

test("what matters most and break-even cover every kept option as well", () => {
  const page = open_page();
  page.try_out({ price_change: 10 });
  page.keep();
  page.try_out({ price_change: -10 });

  for (const id of ["matters", "even"]) {
    assert.match(page.words(id), /Your choice: /, id);
    assert.match(page.words(id), /Option 1: /, id);
  }
  assert.match(page.words("even"), /Option 1: this beats changing nothing as long as you lose fewer than about 14 /);
  assert.match(page.words("even"), /Your choice: you need at least 20 more customers per 100/);
});

test("a kept option that is still being tried is shown once", () => {
  const page = open_page();
  page.try_out({ price_change: 10 });
  page.keep();

  assert.doesNotMatch(page.words("matters"), /Your choice/);
  assert.equal(page.words("even").match(/this beats changing nothing/g).length, 1);
});

test("break-even answers for an option that changes more than the price", () => {
  const page = open_page();
  page.try_out({ price_change: 10, mkt: 4000 });
  page.keep();
  page.try_out({});

  assert.match(page.words("even"), /Option 1: price \+10%, adverts AED 4,000 a month .*(Good move|In the middle|Bad move)/);
  assert.match(page.words("even"), /What you keep in a month/);
});

test("the sections count in months, as the top of the page does", () => {
  const page = open_page();
  page.try_out({ price_change: 10 });
  page.keep();

  const compare = page.words("compare");
  assert.match(compare, /earned more than changing nothing in most months \(about 82 in 100\)/);
  assert.match(compare, /about 2 in 100/);
  assert.doesNotMatch(compare + page.words("matters"), /\bruns\b|the ranges you gave/);
});
