// Used by tests/test_web.py: reads businesses as JSON, works each one out with
// the JavaScript and prints the answers as JSON.

"use strict";

const fs = require("node:fs");
const { lab } = require("./helpers.js");

// JSON has no NaN or infinity, so both sides send them as {"$number": "nan"}.
const SPECIAL = { nan: NaN, inf: Infinity, "-inf": -Infinity };
const decode = (key, value) =>
  value !== null && typeof value === "object" && "$number" in value
    ? SPECIAL[value.$number]
    : value;
const encode = (key, value) =>
  typeof value === "number" && !Number.isFinite(value)
    ? { $number: Number.isNaN(value) ? "nan" : value > 0 ? "inf" : "-inf" }
    : value;

function work_out(one) {
  const { business, outside, answers, strategies } = one;
  const result = lab.check_inputs(business, outside, answers, strategies);
  if (result.errors.length > 0) return result;

  result.today = lab.today(business);
  result.points = {};
  for (const point of ["low", "likely", "high"]) {
    const around = lab.at(outside, point);
    const replies = lab.at(answers, point);
    result.points[point] = strategies.map((strategy) => ({
      month: lab.play_out(business, strategy, around, replies),
      break_even: lab.break_even_loss(business, strategy, around, replies),
    }));
  }
  result.matters = strategies.map((strategy) =>
    lab.what_matters_most(business, outside, answers, strategy),
  );
  if (one.run) result.compare = lab.compare(business, outside, answers, strategies);
  return result;
}

const input = JSON.parse(fs.readFileSync(0, "utf8"), decode);
const output = {
  cases: input.cases.map(work_out),
  demo: lab.demo,
};
process.stdout.write(JSON.stringify(output, encode));
