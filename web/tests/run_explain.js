// Used by tests/test_web_explain.py: reads businesses and results as JSON and
// prints the sentences and rows the JavaScript writes about them.

"use strict";

const fs = require("node:fs");
const { lab } = require("./helpers.js");

function work_out(one) {
  const { business, outside, answers, strategies, nothing, outcomes } = one;
  const likely = [lab.at(outside, "likely"), lab.at(answers, "likely")];
  const moves = strategies.map((s) => lab.what_matters_most(business, outside, answers, s));
  const working = lab.working_rows(business, outside, answers, strategies);
  return {
    break_even: strategies.map((s) => lab.break_even_sentence(business, s, ...likely)),
    matters: strategies.map((s, i) => lab.matters_most_sentence(s.name, moves[i])),
    research: strategies.map((s, i) => lab.researchable_sentence(s.name, moves[i])),
    comparison: [nothing, ...outcomes].map((o) => lab.comparison_sentence(o, nothing)),
    both_lose: outcomes.map((o) => lab.both_lose(o, nothing)),
    risk: outcomes.map((o) => lab.risk_sentence(o)),
    in_100: outcomes.map((o) => lab.in_100(o.chance_of_loss)),
    rows: lab.assumption_rows(business, outside, answers, strategies, "visit", one.from_data),
    columns: working.columns,
    lines: working.lines,
  };
}

// JSON turns -0.0 into 0 when read by JavaScript unless it is written "-0.0".
const input = JSON.parse(fs.readFileSync(0, "utf8"));
process.stdout.write(
  JSON.stringify({
    cases: input.cases.map(work_out),
    fixed: [0, 1, 2].map((places) => input.numbers.map((n) => lab.fixed(n, places))),
    formulas: lab.FORMULAS,
    limits: lab.LIMITS,
  }),
);
