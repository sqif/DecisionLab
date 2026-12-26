// Rejected inputs and warnings: PLAN.md section 7.
// A copy of decisionlab/checks.py, with the same messages.
//
// check_inputs returns { errors, warnings }:
// - errors: the numbers cannot be used until these are fixed
// - warnings: the numbers can be used, but the owner should know something
//
// An empty box must be passed as null ("is missing"), not as NaN or "".
//
// price_seen is the [lowest, highest] price without VAT in the sales file, if
// one was chosen. response_from_data says whether the answer about a price rise
// comes from that file.

(function (lab) {
  "use strict";

  const { HOLD, MATCH, CUT } = lab;

  const LOWEST_PRICE_CHANGE = -50;
  const HIGHEST_PRICE_CHANGE = 100;
  const BIG_PRICE_CHANGE = 20;
  const BIG_MARKETING_MULTIPLE = 3;
  // Bigger numbers are typing mistakes.
  const LARGEST = 1e12;

  const is_number = Number.isFinite; // false for text, true/false, NaN, infinity

  // 2000 -> "2,000". A half goes to the even number, as Python does it.
  function whole(value) {
    const size = Math.abs(value);
    let rounded = Math.round(size);
    if (rounded - size === 0.5 && rounded % 2 === 1) rounded -= 1;
    const digits = String(rounded).replace(/\B(?=(\d{3})+$)/g, ",");
    return value < 0 || Object.is(value, -0) ? `-${digits}` : digits;
  }

  // Collects messages. Each check returns true if the value is usable.
  function error_list() {
    const messages = [];

    function add(message) {
      messages.push(message);
      return false;
    }

    function number(label, value) {
      if (value === null || value === undefined) {
        return add(`${label} is missing. Please enter a number.`);
      }
      if (!is_number(value)) return add(`${label} must be a number.`);
      if (Math.abs(value) > LARGEST) return add(`${label} is too large. Please check it.`);
      return true;
    }

    function zero_or_more(label, value) {
      if (!number(label, value)) return false;
      if (value < 0) return add(`${label} cannot be negative. Please enter 0 or more.`);
      return true;
    }

    function above_zero(label, value) {
      if (!number(label, value)) return false;
      if (value <= 0) return add(`${label} must be above 0.`);
      return true;
    }

    function one_or_more(label, value) {
      if (!number(label, value)) return false;
      if (value < 1) return add(`${label} must be 1 or more. An owner working alone counts as 1.`);
      return true;
    }

    // A change in a cost, in %. Below -100% the cost would be negative.
    function cost_change(label, value) {
      if (!number(label, value)) return false;
      if (value < -100) {
        return add(`${label} cannot be below -100%, because a cost cannot be negative.`);
      }
      return true;
    }

    // Low, likely and high: each one usable, and in order.
    function range(label, value, check_one) {
      if (value === null || value === undefined) {
        return add(`${label}: please give a low, a likely and a high answer.`);
      }
      if (!lab.is_range(value)) return add(`${label} needs a low, a likely and a high answer.`);
      // map, not every: every point gets its own message.
      const usable = ["low", "likely", "high"].map((point) =>
        check_one(`${label} (${point})`, value[point]),
      );
      if (usable.includes(false)) return false;
      if (!(value.low <= value.likely && value.likely <= value.high)) {
        return add(
          `${label}: the answers are out of order. ` +
            "Low must be the smallest and high the largest.",
        );
      }
      return true;
    }

    function customers_lost(label, value) {
      if (!zero_or_more(label, value)) return false;
      if (value >= 100) {
        return add(`${label} must be below 100. You cannot lose every customer or more.`);
      }
      return true;
    }

    return {
      messages,
      add,
      number,
      zero_or_more,
      above_zero,
      one_or_more,
      cost_change,
      range,
      customers_lost,
    };
  }

  function check_business(errors, business) {
    errors.above_zero("Price per unit", business.price);
    if (typeof business.price_includes_vat !== "boolean") {
      errors.add("Please say whether the price includes 5% VAT: yes or no.");
    }

    const units_ok = errors.above_zero("Units sold in a normal month", business.units_sold);
    const quiet_ok = errors.zero_or_more("Units in a quiet month", business.quiet_units);
    const busy_ok = errors.zero_or_more("Units in a busy month", business.busy_units);
    const capacity_ok = errors.above_zero("The most you can serve", business.capacity);

    errors.zero_or_more("Cost per unit", business.cost_per_unit);
    errors.zero_or_more("Fixed costs", business.fixed_costs);
    errors.one_or_more("Number of staff", business.staff);
    errors.zero_or_more("Monthly cost per staff member", business.cost_per_staff);
    errors.zero_or_more("Marketing spend", business.marketing);

    if (units_ok && quiet_ok && business.quiet_units > business.units_sold) {
      errors.add("A quiet month cannot be busier than a normal month. Please check one of them.");
    }
    if (units_ok && busy_ok && business.busy_units < business.units_sold) {
      errors.add("A busy month cannot be quieter than a normal month. Please check one of them.");
    }
    if (units_ok && capacity_ok) {
      if (business.units_sold > business.capacity) {
        errors.add("You sell more than your maximum. Please check one of them.");
      } else if (business.units_sold === business.capacity) {
        const turned_away_ok = errors.zero_or_more(
          "Customers turned away in a normal month",
          business.turned_away,
        );
        // Section 5.9: the busy month must be at least normal + turned away.
        if (
          turned_away_ok &&
          busy_ok &&
          business.units_sold <= business.busy_units &&
          business.busy_units < lab.normal_demand(business)
        ) {
          errors.add(
            "A busy month must be at least your normal sales plus the " +
              "customers you turn away. Please check one of them.",
          );
        }
      }
    }
  }

  function check_strategy(errors, business, strategy) {
    const name = strategy.name;
    if (errors.number(`${name}: price change`, strategy.price_change)) {
      const change = strategy.price_change;
      if (change < LOWEST_PRICE_CHANGE || change > HIGHEST_PRICE_CHANGE) {
        errors.add(
          `${name}: the price change must be between ` +
            `${LOWEST_PRICE_CHANGE}% and +${HIGHEST_PRICE_CHANGE}%.`,
        );
      }
    }
    errors.cost_change(`${name}: your own cost change`, strategy.own_cost_change);
    if (
      errors.number(`${name}: marketing change`, strategy.marketing_change) &&
      is_number(business.marketing) &&
      business.marketing + strategy.marketing_change < 0
    ) {
      errors.add(
        `${name}: you cannot cut more marketing than you spend now ` +
          `(AED ${whole(business.marketing)}).`,
      );
    }
    if (strategy.staff !== null) {
      errors.one_or_more(`${name}: number of staff`, strategy.staff);
    }
  }

  function check_outside(errors, outside) {
    errors.range("Change in supplier cost", outside.supplier_cost_change, errors.cost_change);
    errors.cost_change("Change in fixed costs", outside.fixed_cost_change);
    if (![HOLD, MATCH, CUT].includes(outside.competitors)) {
      errors.add("Please choose what competitors do: hold, match or cut.");
    }
    if (outside.competitors === CUT) {
      const label = "How much competitors cut their prices";
      if (errors.zero_or_more(label, outside.competitor_cut)) {
        if (outside.competitor_cut >= 100) errors.add(`${label} must be below 100%.`);
      }
    }
  }

  // The section 3.4 questions in use: [label, answer, is it a "lose" answer].
  function asked_answers(business, outside, answers, strategies) {
    const price_moves = (s) => is_number(s.price_change) && s.price_change !== 0;
    const more_marketing = (s) => is_number(s.marketing_change) && s.marketing_change > 0;
    const less_marketing = (s) => is_number(s.marketing_change) && s.marketing_change < 0;

    const asked = [];
    if (strategies.some(price_moves)) {
      asked.push(["Customers lost if you raise prices 10%", answers.lost_if_price_up_10, true]);
    }
    if (outside.competitors === MATCH || outside.competitors === CUT) {
      asked.push([
        "Customers lost if competitors cut prices 10%",
        answers.lost_if_competitors_cut_10,
        true,
      ]);
    }
    if (strategies.some(more_marketing)) {
      asked.push(["Extra customers from marketing", answers.gained_from_marketing, false]);
    }
    if (strategies.some(less_marketing)) {
      asked.push([
        "Customers lost if you stop all marketing",
        answers.lost_if_marketing_stopped,
        true,
      ]);
    }
    return asked;
  }

  function find_errors(business, outside, answers, strategies) {
    const errors = error_list();
    check_business(errors, business);
    check_outside(errors, outside);
    for (const strategy of strategies) check_strategy(errors, business, strategy);

    for (const [label, answer, is_loss] of asked_answers(business, outside, answers, strategies)) {
      errors.range(label, answer, is_loss ? errors.customers_lost : errors.zero_or_more);
      if (!is_loss) {
        const amount_label = "The amount in the marketing question";
        const amount = answers.marketing_question_amount;
        if (errors.above_zero(amount_label, amount) && amount < 1) {
          errors.add(`${amount_label} must be 1 or more.`);
        }
      }
    }

    const adds_staff = strategies.some(
      (s) => is_number(s.staff) && is_number(business.staff) && s.staff > business.staff,
    );
    if (adds_staff) {
      const label = "The most the premises could serve with more staff";
      if (
        errors.above_zero(label, business.premises_capacity) &&
        is_number(business.capacity) &&
        business.premises_capacity < business.capacity
      ) {
        errors.add(`${label} cannot be below what you can serve today.`);
      }
    }
    return errors.messages;
  }

  // A warning if a sale does not even cover its own cost, else nothing.
  function earns_too_little(name, month) {
    const earned = lab.earned_per_unit(month);
    if (earned < 0) return [`${name}: you lose money on every sale.`];
    if (earned === 0) return [`${name}: you earn nothing on each sale.`];
    return [];
  }

  // A warning if a new price is beyond what the sales file can tell.
  function outside_the_file(business, strategy, price_seen, response_from_data) {
    if (price_seen === null || strategy.price_change === 0) return [];
    const [low, high] = price_seen;
    const price =
      lab.net_price(business.price, business.price_includes_vat) * (1 + strategy.price_change / 100);
    // Half a fils of room, because computers store decimals with tiny errors.
    if (low - 0.005 <= price && price <= high + 0.005) return [];
    const words = lab.two_decimals;
    const seen = `AED ${words(low)} to ${words(high)}`;
    if (response_from_data) {
      return [
        `${strategy.name}: AED ${words(price)} without VAT is beyond the prices ` +
          `your sales file could learn from (${seen}). How customers react ` +
          "there is a guess, not something your data shows.",
      ];
    }
    return [
      `${strategy.name}: AED ${words(price)} without VAT is outside the prices in ` +
        `your sales file (${seen}), so the result is less certain.`,
    ];
  }

  function find_warnings(business, outside, answers, strategies, price_seen, response_from_data) {
    const warnings = [];

    // Normal always lies between the two, so these being equal means all three are.
    if (business.quiet_units === business.busy_units) {
      warnings.push(
        "Quiet, normal and busy months are all the same. This hides your uncertainty.",
      );
    }

    const ranges = [["Change in supplier cost", outside.supplier_cost_change]];
    ranges.push(...asked_answers(business, outside, answers, strategies));
    for (const [label, answer] of ranges) {
      if (answer.low === answer.high) {
        warnings.push(
          `${label}: low, likely and high are all the same. This hides your uncertainty.`,
        );
      }
    }

    warnings.push(...earns_too_little("Today", lab.today(business)));

    const likely_outside = lab.at(outside, "likely");
    const likely_answers = lab.at(answers, "likely");
    for (const strategy of strategies) {
      const name = strategy.name;
      // With an answer from data, the prices in the file are the better test.
      const data_decides = response_from_data && price_seen !== null;
      if (Math.abs(strategy.price_change) > BIG_PRICE_CHANGE && !data_decides) {
        warnings.push(
          `${name}: this price change is much bigger than the 10% you were ` +
            "asked about, so the result is less certain.",
        );
      }
      if (
        strategy.marketing_change > 0 &&
        strategy.marketing_change > BIG_MARKETING_MULTIPLE * answers.marketing_question_amount
      ) {
        warnings.push(
          `${name}: this is more than ${BIG_MARKETING_MULTIPLE} times the ` +
            "marketing amount you were asked about, so the result is less certain.",
        );
      }
      warnings.push(...outside_the_file(business, strategy, price_seen, response_from_data));
      const month = lab.play_out(business, strategy, likely_outside, likely_answers);
      warnings.push(...earns_too_little(name, month));
      if (month.turned_away > 0.5) {
        warnings.push(`${name}: about ${whole(month.turned_away)} customers would be turned away.`);
      }
    }
    return warnings;
  }

  // outside.supplier_cost_change and the answers in use must be Ranges.
  // Warnings use the likely answers, and are worked out only if nothing is wrong.
  function check_inputs(business, outside, answers, strategies, price_seen = null, response_from_data = false) {
    const errors = find_errors(business, outside, answers, strategies);
    if (errors.length > 0) return { errors, warnings: [] };
    const warnings = find_warnings(business, outside, answers, strategies, price_seen, response_from_data);
    return { errors: [], warnings };
  }

  lab.check_inputs = check_inputs;
})((globalThis.DecisionLab = globalThis.DecisionLab || {}));
