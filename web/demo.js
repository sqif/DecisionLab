// The fictional demo café (PLAN.md section 3). Every number here is made up.
// A copy of decisionlab/demo.py.

(function (lab) {
  "use strict";

  const { Range } = lab;

  lab.demo = {
    NAME: "Demo Café (fictional)",
    UNIT: "visit",

    BUSINESS: lab.Business({
      price: 21,
      price_includes_vat: true,
      units_sold: 4000,
      quiet_units: 3500,
      busy_units: 4700,
      cost_per_unit: 7,
      fixed_costs: 22000,
      staff: 5,
      cost_per_staff: 4000,
      marketing: 2000,
      capacity: 4500,
      premises_capacity: 6000,
    }),

    OUTSIDE: lab.Outside({ supplier_cost_change: Range(5, 10, 18), competitor_cut: 10 }),

    ANSWERS: lab.Answers({
      lost_if_price_up_10: Range(4, 8, 20),
      lost_if_competitors_cut_10: Range(2, 5, 10),
      gained_from_marketing: Range(1, 4, 7),
      marketing_question_amount: 1000,
      lost_if_marketing_stopped: Range(3, 8, 15),
    }),

    STRATEGIES: [
      lab.Strategy("Change nothing"),
      lab.Strategy("Raise prices 10%", { price_change: 10 }),
      lab.Strategy("More marketing", { marketing_change: 2000 }),
      lab.Strategy("5% rise + marketing", { price_change: 5, marketing_change: 1000 }),
    ],
  };
})((globalThis.DecisionLab = globalThis.DecisionLab || {}));
