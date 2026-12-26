// Used by tests/test_web_sales.py: reads sales files (and more) as JSON, works
// them out with the JavaScript and prints the answers as JSON.

"use strict";

const fs = require("node:fs");
const { lab } = require("./helpers.js");

// JSON has no NaN or infinity, so both sides send them as {"$number": "nan"}.
const SPECIAL = { nan: NaN, inf: Infinity, "-inf": -Infinity };
const decode = (key, value) =>
  value !== null && typeof value === "object" && "$number" in value
    ? SPECIAL[value.$number]
    : value;

async function view_file({ name, data }) {
  const report = await lab.read_sales(name, new Uint8Array(Buffer.from(data, "base64")));
  const response = report.problem ? null : lab.estimate(report.weeks);
  const levels = response ? response.level_prices : [];
  const price_range = {};
  for (const [vat_name, vat] of [["yes", true], ["no", false], ["unknown", null]]) {
    price_range[vat_name] = [lab.price_range(report, vat), lab.price_range(report, vat, levels)];
  }
  return {
    report: { ...report, left_out: Object.entries(report.left_out) },
    suggestions: lab.suggestions(report),
    notes: lab.sales_notes(report),
    table: lab.month_table(report),
    price_range,
    response,
    answers: lab.price_answers(response),
    summary: response && lab.price_summary(response),
  };
}

function tell({ values, steps }) {
  return steps.map(([step, what]) => {
    if (step === "fill") lab.fill_from_sales(values, what);
    else if (step === "type") Object.assign(values, what);
    else lab.undo_sales(values);
    const { sales_fill, sales_before, ...boxes } = values;
    return {
      values: boxes,
      from_data: [...lab.from_data(values)].sort(),
      response_from_data: lab.response_from_data(values),
    };
  });
}

const check = (one) =>
  lab.check_inputs(
    one.business, one.outside, one.answers, one.strategies, one.price_seen, one.response_from_data,
  );

async function main() {
  const input = JSON.parse(fs.readFileSync(0, "utf8"), decode);
  const files = [];
  for (const file of input.files ?? []) files.push(await view_file(file));
  process.stdout.write(
    JSON.stringify({
      files,
      stories: (input.stories ?? []).map(tell),
      checks: (input.checks ?? []).map(check),
    }),
  );
}

main();
