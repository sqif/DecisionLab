// The 5,000 runs and "what matters most": PLAN.md sections 5.9 and 5.11.
// A copy of decisionlab/simulate.py, with the same names.
//
// Give it only inputs that check_inputs has accepted. The first strategy passed
// to compare must be "Change nothing".

(function (lab) {
  "use strict";

  const { MATCH, CUT, SAME_MONEY, Range } = lab;

  const RUNS = 5000;
  const SEED = 2026; // any fixed number works; keeping it makes results repeatable

  // Everything that can be uncertain. Each run draws one random number for each,
  // used or not, so adding a strategy never changes another one's results.
  const DEMAND = "demand";
  const SUPPLIER = "supplier_cost_change";
  const ANSWERS = [
    "lost_if_price_up_10",
    "lost_if_competitors_cut_10",
    "gained_from_marketing",
    "lost_if_marketing_stopped",
  ];
  const ASSUMPTIONS = [DEMAND, SUPPLIER, ...ANSWERS];

  // ------------------------------------------------------------- picking

  // 5.9: turn a random number u (0 to 1) into a value from low/likely/high.
  function pick(answer, u) {
    const { low, likely, high } = answer;
    if (low === high) return likely; // the formula would divide by zero
    const split = (likely - low) / (high - low);
    if (u < split) return low + Math.sqrt(u * (high - low) * (likely - low));
    return high - Math.sqrt((1 - u) * (high - low) * (high - likely));
  }

  // Customers in a quiet, normal and busy month.
  function demand_range(business) {
    return Range(business.quiet_units, lab.normal_demand(business), business.busy_units);
  }

  // The section 3.4 questions that affect this strategy.
  function answers_used(strategy, outside) {
    const used = {
      lost_if_price_up_10: strategy.price_change !== 0,
      lost_if_competitors_cut_10:
        outside.competitors === CUT ||
        (outside.competitors === MATCH && strategy.price_change !== 0),
      gained_from_marketing: strategy.marketing_change > 0,
      lost_if_marketing_stopped: strategy.marketing_change < 0,
    };
    return ANSWERS.filter((name) => used[name]);
  }

  // ------------------------------------------------------------- the runs

  // One list of RUNS months per strategy. Run 1 uses the same picked values for
  // all strategies, and so on.
  function play_out_runs(business, outside, answers, strategies) {
    const demand = demand_range(business);
    const used = new Set(strategies.flatMap((s) => answers_used(s, outside)));
    const luck = lab.random_numbers(SEED);
    const results = strategies.map(() => []);

    for (let run = 0; run < RUNS; run++) {
      const u = {};
      for (const name of ASSUMPTIONS) u[name] = luck();

      const picked_outside = {
        ...outside,
        supplier_cost_change: pick(outside.supplier_cost_change, u[SUPPLIER]),
      };
      const picked_answers = { ...answers };
      for (const name of used) picked_answers[name] = pick(answers[name], u[name]);
      const starting_demand = pick(demand, u[DEMAND]);

      strategies.forEach((strategy, i) => {
        results[i].push(
          lab.play_out(business, strategy, picked_outside, picked_answers, starting_demand),
        );
      });
    }
    return results;
  }

  // ------------------------------------------------------------- the summary

  // { bad, typical, good }: 1 month in 10 is worse than bad, half are worse than
  // typical, and 1 in 10 is better than good. Needs at least 2 values.
  function spread(values) {
    const sorted = [...values].sort((a, b) => a - b);
    // The value that many tenths of the way from the first to the last
    // (Python's statistics.quantiles with method="inclusive").
    function tenth(tenths) {
      const position = tenths * (sorted.length - 1);
      const j = Math.floor(position / 10);
      const rest = position % 10;
      if (rest === 0) return sorted[j];
      return (sorted[j] * (10 - rest) + sorted[j + 1] * rest) / 10;
    }
    return { bad: tenth(1), typical: tenth(5), good: tenth(9) };
  }

  function share_losing(profits) {
    return profits.filter((profit) => profit < -SAME_MONEY).length / profits.length;
  }

  // How often a strategy earns more than "Change nothing" in the same run.
  function share_better(profits, nothing_profits) {
    const wins = profits.filter((profit, i) => profit - nothing_profits[i] > SAME_MONEY);
    return wins.length / profits.length;
  }

  function same_months(first, second) {
    return first.every((month, i) =>
      Object.keys(month).every((key) => month[key] === second[i][key]),
    );
  }

  // One strategy's months summed up against the months of "Change nothing"; pass
  // null for "Change nothing" itself. Chances are shares: 0.02 = 2%. margin is
  // null if no run had any revenue.
  function outcome(name, months, nothing) {
    const profits = months.map((month) => month.profit);
    const margins = months.map((month) => month.margin).filter((margin) => margin !== null);
    const nothing_profits = (nothing ?? months).map((month) => month.profit);
    return {
      strategy: name,
      profit: spread(profits),
      units_sold: spread(months.map((month) => month.units_sold)),
      revenue: spread(months.map((month) => month.revenue)),
      margin: margins.length > 1 ? spread(margins) : null,
      chance_of_loss: share_losing(profits),
      chance_of_beating_nothing: nothing === null ? null : share_better(profits, nothing_profits),
      same_as_nothing: nothing !== null && same_months(months, nothing),
      ever_earns_less: share_better(nothing_profits, profits) > 0,
    };
  }

  // One result per strategy, in order; the first must be "Change nothing".
  function compare(business, outside, answers, strategies) {
    const runs = play_out_runs(business, outside, answers, strategies);
    return strategies.map((strategy, index) =>
      outcome(strategy.name, runs[index], index === 0 ? null : runs[0]),
    );
  }

  // ------------------------------------------------------------- 5.11

  // Move one assumption at a time, keep the rest at likely, rank by effect.
  // movement is how far profit moves when it goes from its low to its high.
  function what_matters_most(business, outside, answers, strategy) {
    const likely_outside = lab.at(outside, "likely");
    const likely_answers = lab.at(answers, "likely");

    function profit(name, point) {
      let demand = null;
      let around = likely_outside;
      let replies = likely_answers;
      if (name === DEMAND) demand = demand_range(business)[point];
      else if (name === SUPPLIER) around = { ...around, [name]: outside[name][point] };
      else replies = { ...replies, [name]: answers[name][point] };
      return lab.play_out(business, strategy, around, replies, demand).profit;
    }

    const rows = [DEMAND, SUPPLIER, ...answers_used(strategy, outside)].map((assumption) => {
      const profit_at_low = profit(assumption, "low");
      const profit_at_high = profit(assumption, "high");
      const movement = Math.abs(profit_at_high - profit_at_low);
      return { assumption, profit_at_low, profit_at_high, movement };
    });
    return rows.sort((a, b) => b.movement - a.movement);
  }

  Object.assign(lab, {
    RUNS,
    SEED,
    pick,
    answers_used,
    play_out_runs,
    spread,
    share_losing,
    share_better,
    outcome,
    compare,
    what_matters_most,
  });
})((globalThis.DecisionLab = globalThis.DecisionLab || {}));
