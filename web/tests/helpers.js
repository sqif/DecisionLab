// Loads the calculation scripts in the same order a page would.

"use strict";

require("../engine.js");
require("../checks.js");
require("../random.js");
require("../simulate.js");
require("../demo.js");
require("../price_response.js");
require("../xlsx.js");
require("../salesfile.js");
require("../salesform.js");
require("../explain.js");
require("../assumptions.js");

const assert = require("node:assert/strict");
const lab = globalThis.DecisionLab;

function near(actual, expected, within) {
  assert.ok(
    Math.abs(actual - expected) <= within,
    `${actual} is not within ${within} of ${expected}`,
  );
}

module.exports = { lab, near };
