// The calculation engine: PLAN.md sections 5.1 to 5.8 and 5.10.
// A copy of decisionlab/engine.py, with the same names.
//
// customers who want to buy -> customers you can serve -> revenue -> costs -> profit
//
// Percentages are written as people say them (10 means 10%), "customers lost"
// is out of every 100, money is in AED per month and nothing is rounded.
// These functions expect sensible inputs: run check_inputs (checks.js) first.
//
// Every file in web/ adds its functions to one shared object, DecisionLab.
// The brackets around the code keep its other names private to the file.

(function (lab) {
  "use strict";

  const VAT_RATE = 0.05;
  // Amounts closer than half a fils are treated as equal.
  const SAME_MONEY = 0.005;

  const HOLD = "hold";
  const MATCH = "match";
  const CUT = "cut";

  // ------------------------------------------------------------- inputs

  // A low, likely and high answer.
  function Range(low, likely, high) {
    return { low, likely, high };
  }

  function is_range(value) {
    return (
      value !== null &&
      typeof value === "object" &&
      "low" in value &&
      "likely" in value &&
      "high" in value
    );
  }

  // The business today, per month (PLAN.md section 3.1). Pass every number;
  // only these two may be left out.
  function Business(values) {
    return { premises_capacity: null, turned_away: 0, ...values };
  }

  // What the owner does not control (section 3.2). Hits every strategy.
  function Outside(values = {}) {
    return {
      supplier_cost_change: 0,
      fixed_cost_change: 0,
      competitors: HOLD,
      competitor_cut: null,
      ...values,
    };
  }

  // The plain-word questions (section 3.4). null = not answered.
  function Answers(values = {}) {
    return {
      lost_if_price_up_10: null,
      lost_if_competitors_cut_10: null,
      gained_from_marketing: null,
      marketing_question_amount: 1000,
      lost_if_marketing_stopped: null,
      ...values,
    };
  }

  // One decision to test (section 3.3). No changes means "change nothing".
  function Strategy(name, changes = {}) {
    return {
      name,
      price_change: 0, // %
      own_cost_change: 0, // %
      marketing_change: 0, // AED more (+) or less (-) per month
      staff: null, // the new number of staff; null = no change
      ...changes,
    };
  }

  // Copy Outside or Answers with each Range replaced by one of its values:
  // point is "low", "likely" or "high".
  function at(inputs, point) {
    const copy = { ...inputs };
    for (const [name, value] of Object.entries(inputs)) {
      if (is_range(value)) copy[name] = value[point];
    }
    return copy;
  }

  // ------------------------------------------------------------- formulas

  // 5.1: the price without VAT.
  function net_price(price, includes_vat) {
    return includes_vat ? price / (1 + VAT_RATE) : price;
  }

  // 5.3
  function price_elasticity(lost_if_price_up_10) {
    return Math.log(1 - lost_if_price_up_10 / 100) / Math.log(1.1);
  }

  // 5.4
  function competitor_sensitivity(lost_if_competitors_cut_10) {
    return Math.log(1 - lost_if_competitors_cut_10 / 100) / Math.log(0.9);
  }

  // 5.3 and 5.4 together: 0.92 means 92 of every 100 customers remain.
  function price_and_competitor_effect(price_change, outside, answers) {
    const price_ratio = 1 + price_change / 100;

    if (outside.competitors === MATCH) {
      if (price_change === 0) return 1; // you did not move, so they do not either
      const combined =
        price_elasticity(answers.lost_if_price_up_10) +
        competitor_sensitivity(answers.lost_if_competitors_cut_10);
      // Safety rule: everyone raising prices never brings you more customers.
      return price_ratio ** Math.min(combined, 0);
    }

    let effect = 1;
    if (price_change !== 0) {
      effect = price_ratio ** price_elasticity(answers.lost_if_price_up_10);
    }
    if (outside.competitors === CUT) {
      const sensitivity = competitor_sensitivity(answers.lost_if_competitors_cut_10);
      effect *= (1 - outside.competitor_cut / 100) ** sensitivity;
    }
    return effect;
  }

  // 5.5: less gain from each extra dirham; a straight line for cuts.
  function marketing_effect(marketing_change, current_marketing, answers) {
    if (marketing_change > 0) {
      const steps = Math.log2(1 + marketing_change / answers.marketing_question_amount);
      return 1 + (answers.gained_from_marketing / 100) * steps;
    }
    if (marketing_change < 0) {
      const share_cut = -marketing_change / current_marketing;
      return 1 - (answers.lost_if_marketing_stopped / 100) * share_cut;
    }
    return 1;
  }

  // Customers who want to buy in a normal month, including any turned away.
  // "Turned away" only counts when sales equal capacity (section 3.1).
  function normal_demand(business) {
    if (business.units_sold === business.capacity) {
      return business.units_sold + business.turned_away;
    }
    return business.units_sold;
  }

  // 5.7: the most that can be served with this many staff.
  function capacity_with(business, staff) {
    if (staff === business.staff) return business.capacity;
    const capacity = (staff * business.capacity) / business.staff;
    if (staff > business.staff) return Math.min(capacity, business.premises_capacity);
    return capacity;
  }

  // 5.2: revenue, costs, profit and margin.
  function one_month(price, demand, capacity, cost_per_unit, fixed_costs, staff_cost, marketing) {
    const units_sold = Math.min(demand, capacity);
    const revenue = price * units_sold;
    const cost_of_sales = cost_per_unit * units_sold;
    const profit = revenue - cost_of_sales - fixed_costs - staff_cost - marketing;
    return {
      net_price: price,
      demand,
      capacity,
      units_sold,
      turned_away: demand - units_sold,
      revenue,
      cost_per_unit,
      cost_of_sales,
      fixed_costs,
      staff_cost,
      marketing,
      profit,
      // share of revenue (0.10 = 10%); null if revenue is about 0
      margin: revenue >= SAME_MONEY ? profit / revenue : null,
    };
  }

  // What one sale leaves after its own cost. A price equal to the cost counts as
  // exactly 0, even if the computer makes 7 x 1.10 into 7.700000000000001.
  function earned_per_unit(month) {
    const { net_price: price, cost_per_unit: cost } = month;
    const hair = 1e-9 * Math.max(Math.abs(price), Math.abs(cost));
    return Math.abs(price - cost) <= hair ? 0 : price - cost;
  }

  // 5.2: the business as it is now, before anything changes.
  function today(business) {
    return one_month(
      net_price(business.price, business.price_includes_vat),
      normal_demand(business),
      business.capacity,
      business.cost_per_unit,
      business.fixed_costs,
      business.staff * business.cost_per_staff,
      business.marketing,
    );
  }

  // 5.3 to 5.8: one month under one strategy. outside and answers must hold
  // single values, not Ranges (see `at`). starting_demand is how many people
  // want to buy before the strategy has any effect; leave it out for a normal month.
  function play_out(business, strategy, outside, answers, starting_demand = null) {
    const demand_before = starting_demand ?? normal_demand(business);
    const staff = strategy.staff ?? business.staff;

    // 5.6: effects are multiplied, not added.
    const demand =
      demand_before *
      price_and_competitor_effect(strategy.price_change, outside, answers) *
      marketing_effect(strategy.marketing_change, business.marketing, answers);
    const price_today = net_price(business.price, business.price_includes_vat);

    return one_month(
      price_today * (1 + strategy.price_change / 100),
      demand,
      capacity_with(business, staff),
      // 5.8: costs
      business.cost_per_unit *
        (1 + outside.supplier_cost_change / 100) *
        (1 + strategy.own_cost_change / 100),
      business.fixed_costs * (1 + outside.fixed_cost_change / 100),
      staff * business.cost_per_staff,
      business.marketing + strategy.marketing_change,
    );
  }

  // 5.10: the share of customers a price change can lose and still match "change
  // nothing" (0.14 = 14 of every 100). Negative for a price cut: more are needed.
  // null means the formula does not apply.
  function break_even_loss(business, strategy, outside, answers) {
    const only_price_changes =
      strategy.own_cost_change === 0 &&
      strategy.marketing_change === 0 &&
      (strategy.staff === null || strategy.staff === business.staff);
    if (strategy.price_change === 0 || !only_price_changes) return null;

    const before = play_out(business, Strategy("Change nothing"), outside, answers);
    const after = play_out(business, strategy, outside, answers);
    if (before.turned_away > 0 || after.turned_away > 0) return null;

    const before_per_unit = earned_per_unit(before);
    const after_per_unit = earned_per_unit(after);
    if (before_per_unit <= 0 || after_per_unit <= 0) return null;
    return 1 - before_per_unit / after_per_unit;
  }

  Object.assign(lab, {
    SAME_MONEY,
    HOLD,
    MATCH,
    CUT,
    Range,
    is_range,
    Business,
    Outside,
    Answers,
    Strategy,
    at,
    net_price,
    price_elasticity,
    competitor_sensitivity,
    normal_demand,
    earned_per_unit,
    today,
    play_out,
    break_even_loss,
  });
})((globalThis.DecisionLab = globalThis.DecisionLab || {}));
