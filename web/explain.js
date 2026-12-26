// Plain-word sentences made by fixed rules (PLAN.md section 8). No AI.
// A copy of decisionlab/explain.py, with the same names and the same words.

(function (lab) {
  "use strict";

  const { SAME_MONEY } = lab;

  // ------------------------------------------------- numbers, as Python writes them

  // Python's f"{value:,.2f}" (with places = 2). The one difference in JavaScript
  // is a value exactly half way, such as 2.5 or 0.125: Python rounds it to the
  // even neighbour, JavaScript away from 0.
  function fixed(value, places) {
    let text = Math.abs(value).toFixed(places);
    const doubled = value * 2 ** (places + 1); // exact, being a power of 2
    const half_way = Number.isInteger(doubled) && Math.abs(doubled % 2) === 1;
    if (half_way && Number(text.slice(-1)) % 2 === 1) {
      text = text.slice(0, -1) + (Number(text.slice(-1)) - 1);
    }
    const [whole, rest] = text.split(".");
    const minus = value < 0 || Object.is(value, -0) ? "-" : "";
    return minus + whole.replace(/\B(?=(\d{3})+$)/g, ",") + (rest ? "." + rest : "");
  }

  // Python's f"{value:.2g}" for a value between 0 and 1.
  function two_figures(value) {
    const power = Number(value.toExponential(1).split("e")[1]);
    if (power < -4) {
      const [digits] = value.toExponential(1).split("e");
      return digits.replace(/\.0$/, "") + "e-" + String(-power).padStart(2, "0");
    }
    return fixed(value, 1 - power).replace(/\.?0+$/, "");
  }

  // ------------------------------------------------------------- the words

  // The names simulate.js uses for the assumptions, in words.
  const ASSUMPTION_NAMES = {
    demand: "How busy the month is",
    supplier_cost_change: "Supplier costs",
    lost_if_price_up_10: "How strongly customers react to your price",
    lost_if_competitors_cut_10: "How many customers leave when competitors cut prices",
    gained_from_marketing: "How many customers extra marketing brings",
    lost_if_marketing_stopped: "How many customers leave without marketing",
  };

  // 0.017 -> "about 2 in 100".
  function in_100(share) {
    if (share === 0) return "none of the runs, with the ranges you gave";
    if (share === 1) return "all of the runs, with the ranges you gave";
    if (share < 0.01) return "fewer than 1 in 100";
    if (share > 0.99) return "more than 99 in 100";
    return "about " + fixed(share * 100, 0) + " in 100";
  }

  // 0.017 -> "about 2 in 100 runs".
  function in_runs(share) {
    const words = in_100(share);
    return share === 0 || share === 1 ? words : words + " runs";
  }

  // 0.3 -> "30". A few runs never round down to "0".
  function out_of_100(share) {
    if (0 < share && share < 0.01) return "fewer than 1";
    return fixed(share * 100, 0);
  }

  // Section 5.10 in words, or null if the simple formula does not apply.
  // outside and answers hold single values, normally the likely ones.
  function break_even_sentence(business, strategy, outside, answers) {
    const loss = lab.break_even_loss(business, strategy, outside, answers);
    if (loss === null) return null;
    if (0 < loss && loss < 0.005) {
      return (
        strategy.name + ": this beats changing nothing only if you lose almost " +
        "no customers (fewer than about " + two_figures(loss * 100) + " of every 100)."
      );
    }
    if (loss > 0) {
      return (
        strategy.name + ": this beats changing nothing as long as you lose " +
        "fewer than about " + fixed(loss * 100, 0) + " of every 100 customers."
      );
    }

    // Rounded up, because "at least 19" would be too few if 19.4 are needed.
    // The inner round stops an exact 10 becoming 11 through tiny computer errors.
    const gain = Math.ceil(Number((-loss * 100).toFixed(6)));
    let text =
      strategy.name + ": you need at least " + gain + " more customers per 100 to do " +
      "as well as changing nothing.";
    const now = lab.play_out(business, lab.Strategy("Change nothing"), outside, answers);
    if (now.demand * (1 - loss) > now.capacity) text += " That is more than you can serve.";
    return text;
  }

  // The unknowns an owner can find out more about, for example by asking
  // customers or suppliers. "How busy the month is" is not one of them.
  const RESEARCHABLE = {
    supplier_cost_change: "how much your supplier costs will change",
    lost_if_price_up_10: "how many customers would leave after a price rise",
    lost_if_competitors_cut_10: "how many customers would leave if competitors cut prices",
    gained_from_marketing: "how many customers extra marketing would bring",
    lost_if_marketing_stopped: "how many customers would leave with less marketing",
  };

  const SAME = "Same as changing nothing";

  // Whether a typical month loses money both with and without the change.
  function both_lose(outcome, nothing) {
    return outcome.profit.typical < 0 && nothing.profit.typical < 0;
  }

  // How a strategy did against "Change nothing". When both lose money, "earned
  // more" would sound like a profit, so the words change to "did better".
  // null for "Change nothing" itself.
  function comparison_sentence(outcome, nothing) {
    const share = outcome.chance_of_beating_nothing;
    if (share === null) return null;
    if (outcome.same_as_nothing) return outcome.strategy + ": " + SAME + ".";
    let [more, less] = ["earned more", "earned less"];
    if (both_lose(outcome, nothing)) [more, less] = ["did better", "did worse"];
    if (!outcome.ever_earns_less && share < 0.8) {
      // Never worse, but often exactly equal: not "usually earned less".
      return (
        outcome.strategy + ": Never " + less + " than changing nothing; " +
        more + " in " + out_of_100(share) + " of 100 runs."
      );
    }

    const name = outcome.strategy;
    if (share >= 0.8) return name + " " + more + " than changing nothing in most runs (" + in_100(share) + ").";
    if (share >= 0.6) return name + " " + more + " than changing nothing more often than not (" + in_100(share) + ").";
    const how_often = in_runs(share);
    if (share >= 0.4) {
      return name + " against changing nothing: too close to call. It " + more + " in " + how_often + ".";
    }
    return name + " usually " + less + " than changing nothing. It " + more + " in " + how_often + ".";
  }

  // A chance of losing money above 20 in 100 is always shown (section 8).
  function risk_sentence(outcome) {
    if (outcome.chance_of_loss <= 0.2) return null;
    return "Risk: " + outcome.strategy + " lost money in " + in_runs(outcome.chance_of_loss) + ".";
  }

  // Section 5.11 in words. rows are ranked, largest movement first.
  function matters_most_sentence(name, rows) {
    const moving = rows.filter((r) => r.movement > SAME_MONEY).map((r) => ASSUMPTION_NAMES[r.assumption]);
    if (!moving.length) return null;
    let text = name + ": \u201c" + moving[0] + "\u201d matters most.";
    if (moving.length > 1) text += " After that, \u201c" + moving[1] + "\u201d.";
    return text;
  }

  // The unknown that moves profit most among those the owner can research.
  function researchable_sentence(name, rows) {
    for (const row of rows) {
      if (row.assumption in RESEARCHABLE && row.movement > SAME_MONEY) {
        return name + ": the biggest unknown you can research is " + RESEARCHABLE[row.assumption] + ".";
      }
    }
    return null;
  }

  Object.assign(lab, {
    fixed,
    ASSUMPTION_NAMES,
    SAME,
    in_100,
    break_even_sentence,
    both_lose,
    comparison_sentence,
    risk_sentence,
    matters_most_sentence,
    researchable_sentence,
  });
})((globalThis.DecisionLab = globalThis.DecisionLab || {}));
