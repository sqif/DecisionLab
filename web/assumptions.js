// "Assumptions and working" (PLAN.md section 8): every assumption with its
// label, the sums for a month with the likely answers, the formulas and the
// limits. A copy of decisionlab/assumptions.py, with the same names and words.

(function (lab) {
  "use strict";

  const { HOLD, MATCH, CUT, fixed } = lab;

  const FROM_DATA = "From your data";
  const ESTIMATE = "Your estimate";

  const COMPETITORS = {
    [HOLD]: "Hold their prices",
    [MATCH]: "Match your price change",
    [CUT]: "Cut their prices",
  };

  // 4000 -> "4,000", 2.5 -> "2.5".
  const number = (value) => fixed(value, 2).replace(/0+$/, "").replace(/\.$/, "");
  const aed = (value) => "AED " + number(value);
  const signed = (value) => (value > 0 ? "+" : "") + number(value);
  const three = (answer, show = number) => [answer.low, answer.likely, answer.high].map(show).join(" / ");

  function strategy_changes(business, strategy) {
    const changes = [];
    if (strategy.price_change) changes.push("price " + signed(strategy.price_change) + "%");
    if (strategy.own_cost_change) changes.push("your own cost per unit " + signed(strategy.own_cost_change) + "%");
    if (strategy.marketing_change) {
      const sign = strategy.marketing_change > 0 ? "+" : "-";
      changes.push("marketing " + sign + aed(Math.abs(strategy.marketing_change)) + " a month");
    }
    if (strategy.staff !== null && strategy.staff !== business.staff) {
      changes.push(number(strategy.staff) + " staff");
    }
    return changes.join(", ") || "No changes";
  }

  // [assumption, value, where it came from] for everything in use. from_data
  // holds the names of the Business fields and questions that came from a sales
  // file. Give it only inputs that check_inputs has accepted.
  function assumption_rows(business, outside, answers, strategies, unit, from_data = []) {
    const found = new Set(from_data);
    const rows = [];
    const add = (name, value, field) => rows.push([name, value, found.has(field) ? FROM_DATA : ESTIMATE]);

    add("Price per " + unit, aed(business.price));
    add("Does the price include 5% VAT?", business.price_includes_vat ? "Yes" : "No");
    add("Units sold in a normal month", number(business.units_sold), "units_sold");
    add("Units wanted in a quiet month", number(business.quiet_units), "quiet_units");
    add("Units wanted in a busy month", number(business.busy_units), "busy_units");
    add("Most you can serve with today's staff", number(business.capacity));
    if (business.units_sold === business.capacity) {
      add("Customers turned away in a normal month", number(business.turned_away));
    }
    add("Cost per " + unit, aed(business.cost_per_unit));
    add("Fixed costs a month", aed(business.fixed_costs));
    add("Number of staff", number(business.staff));
    add("Average monthly cost per staff member", aed(business.cost_per_staff));
    add("Marketing spend a month", aed(business.marketing));
    if (strategies.some((s) => s.staff !== null && s.staff > business.staff)) {
      add("Most the premises could serve with more staff", number(business.premises_capacity));
    }

    add(
      "Change in supplier cost per unit (low / likely / high)",
      three(outside.supplier_cost_change, (v) => signed(v) + "%"),
    );
    add("Change in fixed costs", signed(outside.fixed_cost_change) + "%");
    add("What competitors do", COMPETITORS[outside.competitors]);
    if (outside.competitors === CUT) {
      add("How much competitors cut their prices", number(outside.competitor_cut) + "%");
    }

    const used = new Set(strategies.flatMap((s) => lab.answers_used(s, outside)));
    const amount = answers.marketing_question_amount;
    const questions = {
      lost_if_price_up_10: "Customers lost per 100 if you raise prices 10%",
      lost_if_competitors_cut_10: "Customers lost per 100 if competitors cut 10%",
      gained_from_marketing: "Extra customers per 100 from " + aed(amount || 0) + " more marketing",
      lost_if_marketing_stopped: "Customers lost per 100 if you stop all marketing",
    };
    for (const [key, question] of Object.entries(questions)) {
      if (used.has(key)) add(question + " (low / likely / high)", three(answers[key]), key);
    }

    for (const strategy of strategies) {
      add("Strategy: " + strategy.name, strategy_changes(business, strategy));
    }
    return rows;
  }

  // The sums for one normal month with the likely answers:
  // { columns: [name], lines: [[line, [one figure per column]]] }.
  function working_rows(business, outside, answers, strategies) {
    const likely = [lab.at(outside, "likely"), lab.at(answers, "likely")];
    const months = [
      lab.today(business),
      ...strategies.map((s) => lab.play_out(business, s, ...likely, lab.normal_demand(business))),
    ];
    // A strategy may itself be called "Today", and no two columns may match.
    const names = strategies.map((s) => s.name);
    let other = "Today (strategy)";
    while (names.includes(other)) other += " 2";
    const columns = ["Today", ...names.map((name) => (name === "Today" ? other : name))];

    // round(-0.4) is the whole number 0 in Python, never "-0".
    const whole = (value) => fixed(value, 0).replace(/^-0$/, "0");
    const fils = (value) => fixed(value, 2);
    const margin = (m) => (m === null ? "not available" : fixed(m * 100, 1).replace(/,/g, "") + "%");

    const lines = [
      ["Price without VAT", "net_price", fils],
      ["Customers who want to buy", "demand", whole],
      ["Most you can serve", "capacity", whole],
      ["Units sold", "units_sold", whole],
      ["Revenue", "revenue", whole],
      ["Cost per unit", "cost_per_unit", fils],
      ["Cost of sales", "cost_of_sales", whole],
      ["Fixed costs", "fixed_costs", whole],
      ["Staff cost", "staff_cost", whole],
      ["Marketing", "marketing", whole],
      ["Profit", "profit", whole],
      ["Margin", "margin", margin],
    ];
    return {
      columns,
      lines: lines.map(([label, name, show]) => [label, months.map((month) => show(month[name]))]),
    };
  }

  const FORMULAS = `
**1. VAT.** If the price includes VAT: net price = price ÷ 1.05. VAT is never revenue.

**2. Price.** elasticity = ln(1 − customers lost per 100 from a 10% rise ÷ 100) ÷ ln(1.10).
Price effect = (new price ÷ old price) ^ elasticity.

**3. Competitors.** sensitivity = ln(1 − customers lost per 100 if they cut 10% ÷ 100) ÷ ln(0.90).
If they match you: effect = (new ÷ old price) ^ (elasticity + sensitivity), and that sum is
never allowed above 0. If they cut: effect = price effect × (1 − their cut) ^ sensitivity.

**4. Marketing.** More spend: extra customers (%) = your answer × log2(1 + extra spend ÷
amount in the question). Less spend: customers lost (%) = your answer for stopping all
marketing × (amount cut ÷ spend today).

**5. Demand.** demand = customers today × price effect × competitor effect × marketing effect.

**6. Staff.** capacity = the smaller of (staff × capacity per person) and the premises limit.
Units sold = the smaller of demand and capacity. Staff do not create demand.

**7. Money.** revenue = net price × units sold. profit = revenue − cost per unit × units sold
− fixed costs − staff cost − marketing. margin = profit ÷ revenue.

**8. The 5,000 runs.** Each low / likely / high answer becomes a triangular distribution:
values near likely come up most. The quiet, normal and busy months are used the same way.
Every strategy gets the same luck in the same run. Bad case: 1 run in 10 is worse.
Typical: half are better. Good: 1 in 10 is better.

**9. What matters most.** One assumption at a time goes from low to high while the others
stay at likely. The bigger the move in profit, the higher it ranks.

**10. Break-even** (price changes only): share of customers you can lose = 1 − old profit
per unit ÷ new profit per unit.

**11. Price response from a sales file.** The app adds up sales by week and finds the line
that best fits ln(units) = start + elasticity × ln(price) + trend × week number +
two smooth yearly waves, which stand for the seasons. Customers lost per 100 from a 10% rise = 100 × (1 − 1.10 ^ elasticity). Low and high come from the 95%
confidence interval. It is used only with at least 52 full weeks, at least 3 prices that each
lasted 4 weeks in a row, a highest price at least 5% above the lowest, and a whole interval
that says "higher price, fewer customers".
`;

  const LIMITS = `
- Nothing here proves cause and effect or promises a result.
- One average price and one average cost stand for everything you sell.
- Each result is a month after customers have got used to the change, not the first week.
- Your answer about a price rise is also used for price cuts. That is an assumption.
- A pattern in past sales does not prove that price caused it. The app
  allows for smooth yearly seasons only. In tests with made-up sales, the low and high held
  the true reaction about 95 times in 100 with smooth seasons, but only 71 to 95 times in 100
  with uneven ones. Real seasons may be messier still.
- Quiet and busy months from a sales file already include the effect of your past price
  changes. Used together with a price reaction, that effect may be partly counted twice.
- Each value is picked separately, so quiet months and competitor cuts are not linked.
- More runs cannot fix a poor estimate.
- No month-by-month seasons, one-off costs, corporate tax or loans.
- Charges taken as a share of price, such as delivery-app commission, do not rise with
  your price. Include them in cost per unit.
- Profit means profit before corporate tax, loan payments and any owner's pay you did not
  enter.
`;

  Object.assign(lab, { FROM_DATA, ESTIMATE, assumption_rows, working_rows, FORMULAS, LIMITS });
})((globalThis.DecisionLab = globalThis.DecisionLab || {}));
