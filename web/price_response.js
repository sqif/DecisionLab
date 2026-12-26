// How strongly customers reacted to price in past sales: PLAN.md section 6.
// A copy of decisionlab/price_response.py, with the same messages.
//
// The line that best fits the weeks in a sales file:
//
//     ln(units) = start + elasticity x ln(price) + trend x week number
//                 + two smooth yearly waves
//
// It is a pattern in past sales. It does not prove that price caused it.

(function (lab) {
  "use strict";

  // The history must pass all of these, or the owner's own estimate is used.
  const WEEKS_NEEDED = 52; // a whole year, so that every season is in it
  const LEVELS_NEEDED = 3;
  const WEEKS_AT_A_LEVEL = 4; // in a row
  const PRICE_SPREAD_NEEDED = 5; // %, highest level above the lowest

  const YEARLY_WAVES = 2;
  const WEEKS_IN_A_YEAR = 365.25 / 7;

  // Weekly average prices this close (in %) count as the same price level.
  const SAME_LEVEL = 1;

  // How many standard errors of a normal curve hold 95% of it.
  const Z_95 = 1.959963984540054;

  const NOT_PROOF =
    "This is a pattern in your past sales. It does not prove that price caused " +
    "the change. Ramadan, summer, holidays, promotions or a new competitor could " +
    "also explain it. Weeks when you were full hide how many more people wanted " +
    "to buy. The app allows for smooth yearly seasons. In tests with made-up sales " +
    "the range held the true answer about 95 times in 100 when seasons were " +
    "smooth, but only 71 to 95 times in 100 when they were uneven, with a summer " +
    "dip and a moving Ramadan. Real seasons may be messier still.";

  // About 1.96 for lots of data and a little more for less. A standard series
  // for Student's t, right to 3 decimals from 10 upwards.
  function t_for_95(freedom) {
    const z = Z_95;
    return (
      z +
      (z ** 3 + z) / (4 * freedom) +
      (5 * z ** 5 + 16 * z ** 3 + 3 * z) / (96 * freedom ** 2) +
      (3 * z ** 7 + 19 * z ** 5 + 17 * z ** 3 - 15 * z) / (384 * freedom ** 3)
    );
  }

  // Everything on the line except price: start, trend and two yearly waves, as
  // columns. A wave needs a sine and a cosine, so its peak can fall in any week.
  function other_parts(week_numbers) {
    const parts = [week_numbers.map(() => 1), week_numbers.slice()];
    for (let times = 1; times <= YEARLY_WAVES; times++) {
      const angle = (week) => (2 * Math.PI * times * week) / WEEKS_IN_A_YEAR;
      parts.push(week_numbers.map((w) => Math.sin(angle(w))));
      parts.push(week_numbers.map((w) => Math.cos(angle(w))));
    }
    return parts;
  }

  const dot = (a, b) => a.reduce((total, x, i) => total + x * b[i], 0);

  // Takes out of `values` whatever lies along each of the directions (which
  // are all at right angles to each other and 1 long).
  function take_out(values, directions) {
    let left = values.slice();
    for (const direction of directions) {
      const along = dot(left, direction);
      left = left.map((x, i) => x - along * direction[i]);
    }
    return left;
  }

  // What is left of `values` after the best fit of the columns is taken away
  // ("least squares"). The columns are first turned into right-angled ones; a
  // column that adds nothing new is dropped.
  function left_over(columns) {
    const directions = [];
    for (const column of columns) {
      // Twice, so that rounding errors do not build up.
      const left = take_out(take_out(column, directions), directions);
      const length = Math.sqrt(dot(left, left));
      if (length > 1e-10 * Math.sqrt(dot(column, column))) {
        directions.push(left.map((x) => x / length));
      }
    }
    return (values) => take_out(take_out(values, directions), directions);
  }

  // The best-fitting line, or null if price cannot be told apart from time.
  // Taking the trend and the waves out of both price and sales first, then
  // comparing what is left, gives the same elasticity as fitting all at once.
  function fit_line(weeks) {
    const others = other_parts(weeks.map((w) => w.number));
    const freedom = weeks.length - others.length - 1; // one more for the price
    if (freedom < 1) return null;
    const rest = left_over(others);
    const price = rest(weeks.map((w) => Math.log(w.price)));
    const units = rest(weeks.map((w) => Math.log(w.units)));
    const price_movement = dot(price, price);
    if (price_movement < 1e-9) return null;
    const elasticity = dot(price, units) / price_movement;
    const misses = units.map((u, i) => u - elasticity * price[i]);
    const standard_error = Math.sqrt(dot(misses, misses) / freedom / price_movement);
    const reach = t_for_95(freedom) * standard_error;
    return { elasticity, lowest: elasticity - reach, highest: elasticity + reach };
  }

  // The prices that lasted at least 4 counted weeks in a row, lowest first.
  function price_levels(weeks) {
    const lowest_in_level = [];
    for (const price of [...new Set(weeks.map((w) => w.price))].sort((a, b) => a - b)) {
      const last = lowest_in_level[lowest_in_level.length - 1];
      if (last === undefined || price > last * (1 + SAME_LEVEL / 100)) lowest_in_level.push(price);
    }
    const level = (price) => lowest_in_level.findLast((start) => start <= price);
    // The first price plus the average difference: exact if all are the same.
    const average = (run) => run[0] + run.reduce((total, p) => total + (p - run[0]), 0) / run.length;

    const lasted = new Map();
    let run = [];
    for (const week of weeks) {
      if (run.length && level(run[run.length - 1]) !== level(week.price)) run = [];
      run.push(week.price);
      if (run.length >= WEEKS_AT_A_LEVEL) lasted.set(level(week.price), average(run));
    }
    return [...lasted.keys()].sort((a, b) => a - b).map((start) => lasted.get(start));
  }

  // Check the history, then estimate. weeks are in date order. If reasons is
  // not empty, do not use the fit.
  function estimate(all_weeks) {
    const weeks = all_weeks.filter((w) => w.units > 0 && w.price > 0);
    const levels = price_levels(weeks);
    const reasons = [];
    if (weeks.length < WEEKS_NEEDED) {
      reasons.push(
        `the history is too short: ${weeks.length} full weeks that can be used, ` +
          `and at least ${WEEKS_NEEDED} are needed`,
      );
    }
    if (levels.length < LEVELS_NEEDED) {
      reasons.push(
        `there are too few price changes: ${levels.length} different prices ` +
          `lasted ${WEEKS_AT_A_LEVEL} weeks or more, and at least ` +
          `${LEVELS_NEEDED} are needed`,
      );
    } else if (levels[levels.length - 1] < levels[0] * (1 + PRICE_SPREAD_NEEDED / 100) - 1e-9) {
      // Half a hair of room, because computers store decimals with tiny errors.
      reasons.push(
        "the prices are too close together: the highest is less than " +
          `${PRICE_SPREAD_NEEDED}% above the lowest`,
      );
    }

    let fit = null;
    if (!reasons.length) {
      fit = fit_line(weeks);
      if (fit === null) {
        reasons.push(
          "the price moved so steadily over time that its effect cannot be " +
            "told apart from general growth, decline or the seasons",
        );
      } else if (fit.highest >= 0) {
        reasons.push(
          "the pattern is not clear: the sales do not reliably fall when the price rises",
        );
      }
    }
    return { weeks: weeks.length, reasons, fit, level_prices: levels, usable: !reasons.length };
  }

  // Customers lost per 100 from a 10% price rise (section 5.3 backwards).
  const lost_per_100 = (elasticity) => 100 * (1 - 1.1 ** elasticity);

  // To 1 decimal. An exact half (only .25 and .75 can be one) goes to the even
  // figure, as Python does it.
  function one_decimal(value) {
    const quarters = value * 4;
    if (Number.isInteger(quarters) && quarters % 2 !== 0) {
      const below = Math.floor(value * 10);
      return (below % 2 === 0 ? below : below + 1) / 10;
    }
    return Number(value.toFixed(1));
  }

  // The low / likely / high boxes the file can fill in.
  function price_answers(response) {
    if (response === null || !response.usable) return {};
    // Never quite 100: losing every customer is not an answer the app accepts.
    const box = (elasticity) => Math.min(one_decimal(lost_per_100(elasticity)), 99.9);
    return {
      lost_if_price_up_10_low: box(response.fit.highest),
      lost_if_price_up_10_likely: box(response.fit.elasticity),
      lost_if_price_up_10_high: box(response.fit.lowest),
    };
  }

  // What the file says about price, in one or two plain sentences.
  function price_summary(response) {
    if (!response.usable) {
      return (
        "Your file cannot show how customers react to price, because " +
        `${response.reasons.join("; and ")}. Your own estimate is used instead.`
      );
    }
    const [low, likely, high] = Object.values(price_answers(response));
    const levels = response.level_prices;
    return (
      `In your file, a 10% price rise goes with losing about ${likely} of ` +
      `every 100 customers (range ${low} to ${high}). This comes from ` +
      `${response.weeks} full weeks and ${levels.length} prices that ` +
      `lasted, AED ${lab.two_decimals(levels[0])} to ` +
      `${lab.two_decimals(levels[levels.length - 1])} as written in the file.`
    );
  }

  Object.assign(lab, { NOT_PROOF, fit_line, price_levels, estimate, lost_per_100, price_answers, price_summary });
})((globalThis.DecisionLab = globalThis.DecisionLab || {}));
