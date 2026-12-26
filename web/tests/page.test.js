// A page opened straight from disk runs these as classic scripts: one shared
// space, with no require and no modules.

"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

test("the scripts load the way a page loads them", () => {
  const page = vm.createContext({});
  for (const name of ["engine", "checks", "random", "simulate", "demo", "price_response", "xlsx", "salesfile", "salesform", "explain", "assumptions"]) {
    const code = fs.readFileSync(path.join(__dirname, "..", `${name}.js`), "utf8");
    vm.runInContext(code, page);
  }
  const profit = vm.runInContext(
    "DecisionLab.today(DecisionLab.demo.BUSINESS).profit",
    page,
  );
  assert.ok(Math.abs(profit - 8000) < 1e-6);
});
