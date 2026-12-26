// The screen: the "money river" page. All the maths is in the other files
// (engine, checks, random, simulate, demo, price_response, xlsx, salesfile,
// salesform, explain, assumptions); this file only reads the boxes, asks those
// files for the answers, and draws them. more.js draws the four closed
// sections. Nothing is saved.

(function (lab) {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const f = (n) => (Math.round(n) + 0).toLocaleString("en-US");
  const money = (n) => (Math.round(n) < 0 ? "−" : "") + "AED " + f(Math.abs(n));
  const signed = (d) => (d >= 0 ? "+" : "−") + "AED " + f(Math.abs(d));
  const price_words = (v) => "AED " + (+v).toFixed(2);
  const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, t) => a + (b - a) * t;
  const ease = (t) => t * t * (3 - 2 * t);
  const clean = (t) => String(t).replace(/[&<>"']/g, (c) => "&#" + c.charCodeAt(0) + ";");
  const typed = (input) => (input.value.trim() === "" ? null : +input.value); // empty box = null
  const round9 = (n) => Math.round(n * 1e9) / 1e9;
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const TAG = "<span class='tag'>Your estimate</span>";
  const NOTHING = lab.Strategy("Change nothing");
  const CHOICE = "Your choice";

  // "about 2 in 100", worded as the Python app does it.
  function in_100(share) {
    if (share === 0) return "none";
    if (share === 1) return "all";
    if (share < 0.01) return "fewer than 1 in 100";
    if (share > 0.99) return "more than 99 in 100";
    return "about " + lab.fixed(share * 100, 0) + " in 100";
  }
  const months_in = (share) =>
    share === 0 ? "none of the months tried" : share === 1 ? "all of the months tried" : in_100(share) + " months";

  // ------------------------------------------------------------- what is known

  let base = { ...lab.demo.BUSINESS }; // the business today, without your own costs
  let guess = {
    supplier_cost_change: { ...lab.demo.OUTSIDE.supplier_cost_change },
    fixed_cost_change: 0,
    competitors: lab.HOLD,
    competitor_cut: lab.demo.OUTSIDE.competitor_cut,
  };
  let answers = { ...lab.demo.ANSWERS };
  let extras = []; // your own costs: { name, amt, per: "month" | "sale" }
  let is_demo = true;
  const touched = new Set(); // guesses you have typed yourself
  // The sales file in use, or null: { name, report, response, includes_vat,
  // sales_fill, sales_before }.
  let sales = null;
  let S; // what you are trying: price change in %, the rest as amounts

  const customers = (business) => lab.normal_demand(business);
  const today_state = () => ({
    price_change: 0,
    cust: customers(base),
    cost: base.cost_per_unit,
    rent: base.fixed_costs,
    staff: base.staff,
    mkt: base.marketing,
  });
  const is_today = (s) => Object.entries(today_state()).every(([k, v]) => s[k] === v);

  const own_total = (per) => extras.filter((x) => x.per === per).reduce((t, x) => t + x.amt, 0);

  // Your own costs are part of the business: per month with the rent and bills,
  // per sale with the cost of one sale.
  const with_own = (business) => ({
    ...business,
    // An empty box stays empty, so that it is reported and not counted as 0.
    fixed_costs: business.fixed_costs === null ? null : business.fixed_costs + own_total("month"),
    cost_per_unit: business.cost_per_unit === null ? null : business.cost_per_unit + own_total("sale"),
  });

  // The business as the "Change numbers" sliders describe it. More customers
  // than you can serve are turned away, and quiet and busy months move in step.
  function what_if(s) {
    const business = { ...base, cost_per_unit: s.cost, fixed_costs: s.rent };
    const now = customers(base);
    if (s.cust !== now) {
      const served = Math.min(s.cust, base.capacity);
      business.units_sold = served;
      business.turned_away = s.cust - served;
      business.quiet_units = Math.min(Math.round((base.quiet_units * s.cust) / now), served);
      business.busy_units = Math.max(Math.round((base.busy_units * s.cust) / now), s.cust);
    }
    return with_own(business);
  }

  const strategy = (s) =>
    lab.Strategy(CHOICE, {
      price_change: s.price_change,
      marketing_change: s.mkt - base.marketing,
      staff: s.staff === base.staff ? null : s.staff,
    });

  const outside = () => lab.Outside(guess);

  // ------------------------------------------------------------- the sales file

  const POINTS = ["low", "likely", "high"];
  const FILE_BOXES = ["units_sold", "quiet_units", "busy_units"];
  const PRICE_BOXES = POINTS.map((p) => "lost_if_price_up_10_" + p);

  // The boxes a file can fill, as they are now, with what the file put there.
  function file_values() {
    const values = { sales_fill: sales ? sales.sales_fill : {} };
    for (const key of FILE_BOXES) values[key] = base[key];
    POINTS.forEach((p, i) => (values[PRICE_BOXES[i]] = answers.lost_if_price_up_10[p]));
    return values;
  }

  const price_from_data = () => lab.response_from_data(file_values());

  // The prices the file knows about, without VAT, or null.
  const price_seen = () =>
    sales && lab.price_range(sales.report, sales.includes_vat, price_from_data() ? sales.response.level_prices : []);

  // "Your estimate" or "From your data".
  const source = (is_data) => (is_data ? "From your data" : "Your estimate");

  // ------------------------------------------------------------- the answers

  let remembered = new Map(); // until something changes, so 5,000 runs are not redone

  // Check the numbers, then play 5,000 months and one "likely guesses" month.
  function evaluate(s) {
    const key = JSON.stringify(s);
    if (remembered.has(key)) return remembered.get(key);
    const business = what_if(s);
    const move = strategy(s);
    const list = is_today(s) ? [NOTHING] : [NOTHING, move];
    const { errors, warnings } = lab.check_inputs(business, outside(), answers, list, price_seen(), price_from_data());
    let result = { errors, warnings };
    if (!errors.length) {
      const months = lab.play_out_runs(business, outside(), answers, [move])[0];
      const profits = months.map((m) => m.profit);
      result = {
        errors,
        warnings,
        months,
        profits,
        ...lab.spread(profits),
        lose: lab.share_losing(profits),
        likely: lab.play_out(business, move, lab.at(outside(), "likely"), lab.at(answers, "likely")),
        business,
      };
    }
    if (remembered.size > 60) remembered.clear();
    remembered.set(key, result);
    return result;
  }

  // One likely month, split into the parts of the river.
  function river_month(result) {
    const m = result.likely;
    const per_unit = result.business.cost_per_unit;
    const own_sale = per_unit > 0 ? (m.cost_of_sales * own_total("sale")) / per_unit : 0;
    const own_month = own_total("month") * (1 + guess.fixed_cost_change / 100);
    return {
      served: m.units_sold,
      income: m.revenue,
      goods: m.cost_of_sales - own_sale,
      rent: m.fixed_costs - own_month,
      staff: m.staff_cost,
      mkt: m.marketing,
      other: own_sale + own_month,
      keep: m.profit,
      lost: m.turned_away,
    };
  }

  let stats; // what you are trying
  let now; // today
  let target; // the river being moved towards

  // ------------------------------------------------------------- the dock

  function result_html() {
    if (stats.errors.length) {
      return (
        "<p><b>Please fix this first:</b></p>" +
        stats.errors.map((e) => "<p class='bad'>" + clean(e) + "</p>").join("")
      );
    }
    const same = is_today(S);
    const d = stats.typical - now.typical;
    const beat = lab.share_better(stats.profits, now.profits);
    const lost = stats.likely.turned_away;
    let verdict = "This is your business today.";
    if (!same) {
      verdict =
        (Math.abs(d) < 1 ? "About the same as today." : "<b>" + money(Math.abs(d)) + (d > 0 ? " more" : " less") + "</b> than today.") +
        " Better than today in " + months_in(beat) + ".";
    }
    verdict += "<span class='loss'>Loses money in " + months_in(stats.lose) + ".</span>";
    if (lost > 0.5) verdict += "<i>About " + f(lost) + " customers a month turned away: not enough room to serve them.</i>";
    const notes = stats.warnings.filter((w) => !w.includes("turned away"));
    const from_file = price_from_data();
    if (from_file && S.price_change !== 0 && price_seen() === null) {
      notes.push(
        "Please say whether the prices in your sales file include VAT (in “Use my numbers”). Until then " +
          "the app cannot warn you when a new price is beyond the prices in the file.",
      );
    }
    if (lab.from_data(file_values()).size) {
      notes.push(
        "The numbers marked “From your data” come from your sales file. " +
          (from_file
            ? "How customers react to price also comes from it. Everything else is your estimate."
            : "Everything else, including how customers react to price, is your estimate.") +
          " Past sales are not a promise.",
      );
      if (from_file && S.price_change !== 0) notes.push("About the price reaction: " + lab.NOT_PROOF);
    }
    if (!from_file && S.price_change < 0) notes.push("Using your answer about a price rise for a price cut is an assumption.");
    return (
      "<small>In a typical month you " + (stats.typical < 0 ? "lose" : "keep") + "</small>" +
      "<span class='num' style='color:var(" + (stats.typical < 0 ? "--short" : "--keep") + ")'>" + money(stats.typical) + "</span>" +
      "<div class='range'><span><small>Bad month</small><b>" + money(stats.bad) + "</b></span>" +
      "<span style='text-align:right'><small>Good month</small><b>" + money(stats.good) + "</b></span></div>" +
      "<div id='verdict'>" + verdict + "</div>" +
      (notes.length ? "<ul>" + notes.map((w) => "<li>" + clean(w) + "</li>").join("") + "</ul>" : "")
    );
  }

  const MOVES = [
    { id: "price", key: "price_change", name: "Raise prices 10%", why: "Some customers leave, the rest pay more", to: () => 10 },
    { id: "staff", key: "staff", name: "Let one person go", why: "Save their pay, but serve fewer people", to: () => base.staff - 1 },
    { id: "mkt", key: "mkt", name: "Advertise more", why: "AED 2,000 more a month brings more people", to: () => base.marketing + 2000 },
    { id: "cost", key: "cost", name: "Find a cheaper supplier", why: "If you can pay 10% less for what you sell", to: () => round9(base.cost_per_unit * 0.9) },
  ];
  const possible = (move) =>
    move.id === "staff" ? base.staff >= 2 : move.id !== "cost" || base.cost_per_unit > 0;

  // Your own moves are kept as how much more or less each thing gets, so they
  // still make sense after your numbers change. Nothing is saved.
  const mine_moves = [];
  const OWN_PARTS = [["price", "price_change"], ["mkt", "mkt"], ["staff", "staff"], ["cost", "cost"], ["rent", "rent"]];
  const own_words = {
    price_change: (v) => "price " + signed_number(v) + "%",
    mkt: (v) => "adverts " + signed(v),
    staff: (v) => "staff " + signed_number(v),
    cost: (v) => "cost of one sale " + (v > 0 ? "+" : "−") + "AED " + lab.fixed(Math.abs(v), 2),
    rent: (v) => "rent and bills " + signed(v),
  };
  const signed_number = (v) => (v > 0 ? "+" : "−") + Math.abs(v);

  // What a move would set each thing to, from today's numbers.
  function changes_of(move) {
    if (!move.more) return { [move.key]: move.to() };
    const today = today_state();
    return Object.fromEntries(Object.entries(move.more).map(([key, v]) => [key, round9(today[key] + v)]));
  }
  const all_moves = () => [...MOVES, ...mine_moves];
  const chosen = (move) => Object.entries(changes_of(move)).every(([key, v]) => S[key] === v);

  // Why these numbers cannot be used, or "".
  function move_wrong(changes) {
    if (changes.price_change <= -100) return "A price cannot fall by 100% or more.";
    if (changes.mkt < 0) return "Adverts cannot go below AED 0.";
    if (changes.staff < 1 || !Number.isInteger(changes.staff ?? 1)) return "Staff must be a whole number, at least 1.";
    if (changes.cost < 0) return "The cost of one sale cannot go below AED 0.";
    if (changes.rent < 0) return "Rent and bills cannot go below AED 0.";
    return "";
  }

  function move_html(move) {
    const usable = move.more ? !move_wrong(changes_of(move)) : possible(move);
    const on = usable && chosen(move);
    let change = "";
    if (usable && !now.errors.length) {
      const one = evaluate({ ...today_state(), ...changes_of(move) });
      if (!one.errors.length) {
        const d = one.typical - now.typical;
        change = "<em style='color:var(" + (d >= 0 ? "--keep" : "--short") + ")'>" + signed(d) + "</em>";
      }
    }
    const why = move.more
      ? Object.entries(move.more).map(([key, v]) => own_words[key](v)).join(", ")
      : move.why;
    const button =
      "<button type='button' class='move' data-k='" + move.id + "' aria-pressed='" + on + "'" + (usable ? "" : " disabled") +
      "><span><b>" + clean(move.name) + "</b><small>" + clean(why) + "</small></span>" + change + "</button>";
    if (!move.more) return button;
    return "<div class='ownmove'>" + button + "<button type='button' data-rm='" + move.id +
      "' aria-label='Remove " + clean(move.name) + "'>×</button></div>";
  }

  const moves_html = () => all_moves().map(move_html).join("");

  let next_own = 1;
  const close_move_form = () => {
    $("newmove").reset();
    $("newmove").hidden = true;
    $("addmove").hidden = false;
    $("m-wrong").textContent = "";
  };
  $("addmove").onclick = () => {
    $("newmove").hidden = false;
    $("addmove").hidden = true;
    $("m-name").focus();
  };
  $("m-cancel").onclick = close_move_form;
  $("newmove").onsubmit = (e) => {
    e.preventDefault();
    const name = $("m-name").value.trim();
    const more_of = {};
    let bad = false;
    for (const [box, key] of OWN_PARTS) {
      const input = $("m-" + box);
      const v = typed(input);
      if (input.validity.badInput || (v !== null && !(Math.abs(v) <= 1e12))) bad = true;
      else if (v) more_of[key] = v;
    }
    const move = { id: "own" + next_own, name, more: more_of };
    const wrong = !name ? "Please give the move a name."
      : bad ? "One of the numbers cannot be read. Please check it."
      : !Object.keys(more_of).length ? "Please fill in at least one change."
      : move_wrong(changes_of(move));
    $("m-wrong").textContent = wrong;
    if (wrong) return;
    next_own++;
    mine_moves.push(move);
    close_move_form();
    S = { ...S, ...changes_of(move) }; // show what it does straight away
    $("said").innerHTML = "";
    update();
  };

  function update() {
    now = evaluate(today_state());
    stats = evaluate(S);
    if (!stats.errors.length) target = river_month(stats);
    $("result").innerHTML = result_html();
    $("movelist").innerHTML = moves_html();
    show_sliders();
    $("premises").hidden = !(S.staff > base.staff);
    if (document.activeElement !== $("premises-in")) $("premises-in").value = base.premises_capacity ?? "";
    $("ask-competitors-answer").hidden = guess.competitors === lab.HOLD;
    $("ask-cut").hidden = guess.competitors !== lab.CUT;
    $("ask-stopped").hidden = !(S.mkt < base.marketing);
    for (const note of document.querySelectorAll(".example-answer")) {
      note.hidden = is_demo || touched.has(note.dataset.k) || (note.dataset.k === "lost_if_price_up_10" && price_from_data());
    }
    show_sources();
    $("back").hidden = is_today(S);
    $("example").hidden = !is_demo;
    $("source").textContent = is_demo
      ? "Example business, made-up numbers"
      : (lab.from_data(file_values()).size ? "Your estimates and sales file." : "Your estimates.") + " Nothing is saved.";
    story_words();
    more.draw();
    sprites = null;
  }

  // What matters most, break-even, compare and assumptions.
  const more = lab.more({
    trying: () => S,
    today_state,
    is_today,
    evaluate,
    strategy,
    outside,
    answers: () => answers,
    business_today: () => with_own(base),
    own_costs: () => extras,
    from_data: () => [...lab.from_data(file_values()), ...(price_from_data() ? ["lost_if_price_up_10"] : [])],
    price_from_data,
    is_demo: () => is_demo,
  });

  // Which of the numbers on the page still come from the sales file.
  function show_sources() {
    const found = lab.from_data(file_values());
    const from_file = price_from_data();
    $("ask-price").querySelector(".tag").textContent = source(from_file);
    const response = sales && sales.response;
    $("price-file").textContent = from_file
      ? "From your sales file. " + lab.NOT_PROOF
      : response && !response.usable ? lab.price_summary(response) : "";
    const months = ["Quiet", "Normal", "Busy"];
    const known = [found.has("quiet_units"), found.has("units_sold"), found.has("busy_units")];
    $("ask-busy").querySelector(".tag").textContent = known.every(Boolean)
      ? "From your data"
      : known.some(Boolean)
        ? months.filter((_, i) => known[i]).join(" and ") + ": from your data"
        : "Your estimate";
    $("k-cust").closest(".knob").querySelector(".tag").textContent =
      source(found.has("units_sold") && S.cust === customers(base));
  }

  // Something about the business or the guesses changed.
  function changed() {
    remembered = new Map();
    $("said").innerHTML = "";
    update();
  }

  // ------------------------------------------------------------- change numbers

  const KNOBS = [
    { id: "spend", label: "Average spend per customer", show: price_words },
    { id: "cust", label: "Customers a month", show: f },
    { id: "cost", label: "Cost of one sale", show: price_words },
    { id: "rent", label: "Rent and bills a month", show: (v) => "AED " + f(v) },
    { id: "staff", label: "People on staff", show: f },
    { id: "mkt", label: "Adverts a month", show: (v) => "AED " + f(v) },
  ];

  const knob_value = (id) => (id === "spend" ? base.price * (1 + S.price_change / 100) : S[id]);

  // A slider from about `down` below today to `up` above it, with today on a step.
  function span(value, step, down, up, lowest = 0) {
    const min = value - Math.floor(Math.min(down, value - lowest) / step + 1e-9) * step;
    return { min: round9(min), max: round9(value + Math.ceil(up / step) * step), step };
  }

  // 1, 2 or 5 times a power of ten, near x.
  function nice(x) {
    const power = 10 ** Math.floor(Math.log10(x));
    return (x / power < 1.5 ? 1 : x / power < 3.5 ? 2 : x / power < 7.5 ? 5 : 10) * power;
  }

  function ranges() {
    const b = today_state();
    const set = {
      spend: span(base.price, base.price < 5 ? 0.05 : base.price < 20 ? 0.25 : 0.5, base.price * 0.2, base.price * 0.4, base.price * 0.5),
      cust: span(b.cust, Math.max(1, nice(b.cust / 80)), b.cust * 0.5, b.cust * 0.5, 1),
      cost: span(b.cost, b.cost < 2 ? 0.05 : 0.25, b.cost * 0.4, Math.max(1, b.cost * 0.6)),
      rent: span(b.rent, Math.max(1, nice(b.rent / 40)), b.rent * 0.5, Math.max(1000, b.rent * 0.6)),
      staff: span(b.staff, 1, 3, 3, 1),
      mkt: span(b.mkt, 250, b.mkt, Math.max(8000, b.mkt * 3) - b.mkt),
    };
    for (const { id } of KNOBS) Object.assign($("k-" + id), set[id]);
  }

  function show_sliders() {
    for (const { id, show } of KNOBS) {
      $("k-" + id).value = knob_value(id);
      $("o-" + id).textContent = show(knob_value(id));
    }
  }

  for (const { id, label } of KNOBS) {
    const box = document.createElement("div");
    box.className = "knob";
    box.innerHTML =
      "<label for='k-" + id + "'>" + label + " " + TAG + "</label><output id='o-" + id + "'></output>" +
      "<div><button type='button' aria-label='Less: " + label + "'>−</button><input type='range' id='k-" + id + "' autocomplete='off'>" +
      "<button type='button' aria-label='More: " + label + "'>+</button></div>";
    $("sliders").append(box);
    const input = box.querySelector("input");
    const [less, more] = box.querySelectorAll("button");
    const set = () => {
      const v = round9(+input.value);
      if (id === "spend") S.price_change = round9((v / base.price - 1) * 100);
      else S[id] = v;
      $("said").innerHTML = "";
      update();
    };
    input.oninput = set;
    less.onclick = () => { input.stepDown(); set(); };
    more.onclick = () => { input.stepUp(); set(); };
  }

  $("premises-in").onchange = (e) => {
    base.premises_capacity = typed(e.target);
    changed();
  };

  // ------------------------------------------------------------- your own costs

  function list_own() {
    $("own").innerHTML = extras
      .map((x, i) =>
        "<div class='mine'><span>" + clean(x.name) + " " + TAG + "<small>AED, " + (x.per === "sale" ? "on every sale" : "every month") + "</small></span>" +
        "<input type='number' min='0' step='any' value='" + x.amt + "' data-i='" + i + "' aria-label='Amount for " + clean(x.name) + "'>" +
        "<button type='button' data-x='" + i + "' aria-label='Remove " + clean(x.name) + "'>×</button></div>")
      .join("") + "<p class='bad' id='own-wrong' role='alert'></p>";
  }

  const amount_wrong = (amt) =>
    amt === null ? "The amount is missing. Please enter a number."
    : !(amt >= 0) ? "The amount cannot be negative. Please enter 0 or more."
    : amt > 1e12 ? "The amount is too large. Please check it."
    : "";

  $("add").onclick = () => {
    $("new").hidden = false;
    $("add").hidden = true;
    $("n-name").focus();
  };
  $("new").onsubmit = (e) => {
    e.preventDefault();
    const name = $("n-name").value.trim();
    const amt = typed($("n-amt"));
    const wrong = !name ? "Please give the cost a name." : amount_wrong(amt);
    $("n-wrong").textContent = wrong;
    if (wrong) return;
    extras.push({ name, amt, per: $("n-per").value });
    $("new").reset();
    $("new").hidden = true;
    $("add").hidden = false;
    list_own();
    changed();
  };
  $("own").onchange = (e) => {
    const amt = typed(e.target);
    const wrong = amount_wrong(amt);
    $("own-wrong").textContent = wrong && wrong + " Nothing changed yet.";
    if (wrong) return;
    $("own-wrong").textContent = "";
    extras[e.target.dataset.i].amt = amt;
    changed();
  };
  $("own").onclick = (e) => {
    const i = e.target.dataset.x;
    if (i === undefined) return;
    extras.splice(i, 1);
    list_own();
    changed();
  };

  // ------------------------------------------------------------- your guesses

  function three(key, values, names = ["At least", "Likely", "At most"]) {
    return (
      "<div class='three'>" +
      values.map((v, i) => "<label>" + names[i] + "<input type='number' step='any' data-g='" + key + "' data-i='" + i + "' value='" + (v ?? "") + "'></label>").join("") +
      "</div>"
    );
  }

  const example_note = (key) =>
    "<p class='example-answer' data-k='" + key + "' hidden>Still the example’s made-up answer. Please check it.</p>";

  function ask(id, key, question, body) {
    return (
      "<fieldset id='" + id + "'><legend>" + question + " " + TAG + "</legend>" + body + (key ? example_note(key) : "") + "</fieldset>"
    );
  }

  const range_values = (r) => POINTS.map((p) => r[p]);
  const competitor_choice = [
    [lab.HOLD, "Keep their prices as they are"],
    [lab.MATCH, "Do what I do with my price"],
    [lab.CUT, "Cut their prices"],
  ];

  function show_guesses() {
    $("asks").innerHTML =
      ask("ask-price", "lost_if_price_up_10",
        "If you raise prices 10% and competitors do not change theirs, how many of every 100 customers would you lose?",
        three("lost_if_price_up_10", range_values(answers.lost_if_price_up_10)) +
        "<p class='example-answer' id='price-file'></p>") +
      ask("ask-competitors", null, "What will your competitors do?",
        "<label class='one'><select data-g='competitors' aria-label='What will your competitors do?'>" +
        competitor_choice.map(([v, words]) => "<option value='" + v + "'" + (guess.competitors === v ? " selected" : "") + ">" + words + "</option>").join("") +
        "</select></label>") +
      ask("ask-cut", "competitor_cut", "How much would competitors cut their prices? (%)",
        "<label class='one'><input type='number' step='any' data-g='competitor_cut' aria-label='Competitor price cut in percent' value='" + (guess.competitor_cut ?? "") + "'></label>") +
      ask("ask-competitors-answer", "lost_if_competitors_cut_10",
        "If you kept your prices and competitors cut theirs 10%, how many of every 100 customers would you lose?",
        three("lost_if_competitors_cut_10", range_values(answers.lost_if_competitors_cut_10))) +
      ask("ask-marketing", "gained_from_marketing",
        "If you spend this much more on adverts, how many extra customers for every 100 you have?",
        "<label class='one'>Extra adverts a month, AED<input type='number' step='any' data-g='marketing_question_amount' value='" + (answers.marketing_question_amount ?? "") + "'></label>" +
        "<div style='margin-top:8px'>" + three("gained_from_marketing", range_values(answers.gained_from_marketing)) + "</div>") +
      ask("ask-stopped", "lost_if_marketing_stopped",
        "If you stopped all adverts, how many of every 100 customers would you lose?",
        three("lost_if_marketing_stopped", range_values(answers.lost_if_marketing_stopped))) +
      ask("ask-supplier", "supplier_cost_change",
        "How much could your suppliers raise their prices? (%) Use a minus sign for cheaper.",
        three("supplier_cost_change", range_values(guess.supplier_cost_change))) +
      ask("ask-fixed", null, "Will your rent and bills change? (%) Put 0 if not.",
        "<label class='one'><input type='number' step='any' data-g='fixed_cost_change' aria-label='Change in rent and bills in percent' value='" + guess.fixed_cost_change + "'></label>") +
      ask("ask-busy", "busy", "How many customers in a quiet, normal and busy month?",
        three("busy", [base.quiet_units, customers(base), base.busy_units], ["Quiet", "Normal", "Busy"]));
    $("wrong").textContent = "";
  }

  // Would these numbers be accepted, whatever you go on to try? Asks every
  // question at once, so a mistake is caught as soon as it is typed.
  function problems(business, out, replies) {
    const every = [NOTHING, lab.Strategy(CHOICE, { price_change: 10, marketing_change: 1 })];
    if (business.marketing > 0) every.push(lab.Strategy(CHOICE, { marketing_change: -business.marketing }));
    const check = (competitors) =>
      lab.check_inputs(with_own(business), lab.Outside({ ...out, competitors }), replies, every).errors;
    return [...new Set([...check(out.competitors), ...check(lab.MATCH)])];
  }

  $("asks").onchange = (e) => {
    const key = e.target.dataset.g;
    let business = { ...base };
    const out = { ...guess };
    const replies = { ...answers };
    if (key === "competitors") out.competitors = e.target.value;
    else if (key === "competitor_cut" || key === "fixed_cost_change") out[key] = typed(e.target);
    else if (key === "marketing_question_amount") replies[key] = typed(e.target);
    else {
      const [low, likely, high] = [...$("asks").querySelectorAll("[data-g='" + key + "']")].map(typed);
      if (key === "supplier_cost_change") out[key] = lab.Range(low, likely, high);
      else if (key === "busy") {
        business = { ...base, quiet_units: low, busy_units: high };
        if (likely !== customers(base)) Object.assign(business, { units_sold: likely, turned_away: 0 });
      }
      else replies[key] = lab.Range(low, likely, high);
    }
    const errors = problems(business, out, replies);
    // A choice of competitors is always kept: it opens the boxes that fix it.
    if (errors.length && key !== "competitors") {
      $("wrong").textContent = errors.join(" ") + " Nothing changed yet.";
      return;
    }
    $("wrong").textContent = errors.join(" ");
    const normal_changed = key === "busy" && business.units_sold !== base.units_sold;
    base = business;
    guess = out;
    answers = replies;
    if (key === "marketing_question_amount") touched.add("gained_from_marketing");
    else touched.add(key);
    if (normal_changed) {
      S = today_state();
      ranges();
    } else if (key === "busy") {
      S.cust = customers(base);
    }
    changed();
  };

  // ------------------------------------------------------------- reach a goal

  function chips() {
    let amounts = [8000, 10000, 15000];
    if (!is_demo && !now.errors.length) {
      const step = nice(Math.max(100, Math.abs(now.typical) / 4));
      const first = Math.max(step, Math.ceil(now.typical / step) * step);
      amounts = [first, first + step, first + 3 * step];
    }
    document.querySelector(".chips").innerHTML = amounts
      .map((v) => "<button type='button' data-g='" + v + "'>AED " + f(v) + "</button>")
      .join("");
    $("target").value = amounts[1];
  }

  // Try every mix of a price change, more or less adverts and one person more or
  // less, and keep the one that reaches the goal in the most months.
  function search(goal) {
    let best = null;
    let hiring_skipped = false;
    for (let p = -10; p <= 20; p += 2)
      for (let a = -1000; a <= 4000; a += 1000)
        for (let st = -1; st <= 1; st++) {
          const s = { ...today_state(), price_change: p, mkt: base.marketing + a, staff: base.staff + st };
          if (s.mkt < 0 || s.staff < 1) continue;
          const business = what_if(s);
          const move = strategy(s);
          if (lab.check_inputs(business, outside(), answers, [NOTHING, move]).errors.length) {
            if (st > 0) hiring_skipped = true;
            continue;
          }
          const months = lab.play_out_runs(business, outside(), answers, [move])[0];
          let hit = 0;
          for (const month of months) if (month.profit >= goal - lab.SAME_MONEY) hit++;
          const size = Math.abs(p) / 2 + Math.abs(a) / 1000 + Math.abs(st) * 3;
          if (!best || hit > best.hit || (hit === best.hit && size < best.size)) best = { s, hit, p, a, st, size };
        }
    return { best, hiring_skipped };
  }

  function show_goal(goal) {
    const { best, hiring_skipped } = search(goal);
    if (!best) {
      $("said").innerHTML = "<p class='bad'>Please fix the messages above first.</p>";
      return;
    }
    S = best.s;
    update();
    const share = best.hit / lab.RUNS;
    const steps = [
      best.p ? (best.p > 0 ? "Raise prices " : "Cut prices ") + Math.abs(best.p) + "%" : "",
      best.a ? "Spend AED " + f(Math.abs(best.a)) + (best.a > 0 ? " more" : " less") + " on adverts" : "",
      best.st > 0 ? "Hire one person" : best.st < 0 ? "Let one person go" : "",
    ].filter(Boolean);
    $("said").innerHTML =
      "<b>" + (share < 0.15 ? "Not reachable with price, adverts and staff alone. The closest:" : "One way to get there:") + "</b>" +
      "<ul>" + (steps.length ? steps : ["Keep doing what you do"]).map((x) => "<li>" + x + "</li>").join("") + "</ul>" +
      "You keep " + money(goal) + " or more in " + months_in(share) + "." +
      (hiring_skipped ? "<p class='note'>Hiring was not tried. To include it, move “People on staff” up once and say how many customers your premises could serve.</p>" : "") +
      (best.p < 0 ? "<p class='note'>Using your answer about a price rise for a price cut is an assumption.</p>" : "");
  }

  $("goal").onsubmit = (e) => {
    e.preventDefault();
    const goal = typed($("target"));
    if (goal === null || !(Math.abs(goal) <= 1e12)) {
      $("said").innerHTML = "<p class='bad'>Please type the amount you want to keep.</p>";
      return;
    }
    $("said").textContent = "Working it out…";
    setTimeout(() => show_goal(goal), 30); // let the line above appear first
  };
  document.querySelector(".chips").onclick = (e) => {
    const v = e.target.dataset.g;
    if (v) {
      $("target").value = v;
      $("goal").requestSubmit();
    }
  };

  // ------------------------------------------------------------- buttons

  $("tabs").onclick = (e) => {
    const t = e.target.dataset.t;
    if (!t) return;
    for (const b of $("tabs").children) b.setAttribute("aria-selected", b.dataset.t === t);
    for (const n of ["moves", "knobs", "guesses", "goal"]) $(n).hidden = n !== t;
  };
  $("moves").onclick = (e) => {
    const gone = e.target.dataset.rm;
    if (gone) {
      const i = mine_moves.findIndex((m) => m.id === gone);
      if (chosen(mine_moves[i])) for (const key of Object.keys(mine_moves[i].more)) S[key] = today_state()[key];
      mine_moves.splice(i, 1);
      update();
      $("addmove").focus();
      return;
    }
    const button = e.target.closest(".move");
    if (!button) return;
    const move = all_moves().find((m) => m.id === button.dataset.k);
    const on = chosen(move);
    for (const [key, v] of Object.entries(changes_of(move))) S[key] = on ? today_state()[key] : v;
    $("said").innerHTML = "";
    update();
    $("moves").querySelector("[data-k='" + move.id + "']").focus();
  };
  $("back").onclick = () => {
    S = today_state();
    $("said").innerHTML = "";
    update();
  };

  // ------------------------------------------------------------- your numbers

  const FIELDS = [
    ["price", "Average spend per customer, AED"],
    ["price_includes_vat", "Does that include 5% VAT?"],
    ["units_sold", "Customers in a normal month"],
    ["quiet_units", "Customers in a quiet month"],
    ["busy_units", "Customers in a busy month"],
    ["capacity", "The most you can serve in a month with today’s staff"],
    ["turned_away", "Customers turned away in a normal month"],
    ["cost_per_unit", "Cost of one sale, AED"],
    ["fixed_costs", "Rent and bills a month, AED (not staff or adverts)"],
    ["staff", "People on staff (an owner working alone counts as 1)"],
    ["cost_per_staff", "Average monthly cost of one staff member, AED"],
    ["marketing", "Adverts a month, AED"],
  ];

  // "Turned away" is only asked when you are full.
  function show_turned_away() {
    const units = typed($("f-units_sold"));
    $("row-turned_away").hidden = !(units !== null && units === typed($("f-capacity")));
  }

  $("mine").onclick = () => {
    $("fields").innerHTML = FIELDS.map(([key, label]) => {
      const box = key === "price_includes_vat"
        ? "<select id='f-" + key + "'><option value='yes'>Yes</option><option value='no'>No</option></select>"
        : "<input type='number' min='0' step='any' id='f-" + key + "' value='" + (base[key] ?? "") + "'>";
      return (
        "<label id='row-" + key + "'><span>" + label + " <span class='tag'>Your estimate</span></span>" + box + "</label>" +
        (key === "price_includes_vat" ? "<p class='hint'>Choose No if you are not VAT registered. If Yes, give costs without the VAT you claim back.</p>" : "")
      );
    }).join("");
    $("f-price_includes_vat").value = base.price_includes_vat ? "yes" : "no";
    $("dlg-wrong").textContent = "";
    show_turned_away();

    // The file is tried out here, and kept only if you press "Show my river".
    draft = {
      ...(sales ?? { name: "", report: null, response: null, includes_vat: null, sales_fill: {}, sales_before: {} }),
      lost: { ...answers.lost_if_price_up_10 },
    };
    $("f-file").value = "";
    reading++;
    SUBMIT.disabled = false;
    show_file();

    // Until you type your own, quiet and busy months move with the normal month.
    own_spread = "quiet_units" in draft.sales_fill;
    const from = { now: customers(base), quiet: base.quiet_units, busy: base.busy_units };
    $("fields").oninput = (e) => {
      if (e.target.id === "f-quiet_units" || e.target.id === "f-busy_units") own_spread = true;
      const units = typed($("f-units_sold"));
      if (e.target.id === "f-units_sold" && !own_spread && units !== null) {
        $("f-quiet_units").value = Math.round((from.quiet * units) / from.now);
        $("f-busy_units").value = Math.round((from.busy * units) / from.now);
      }
      show_turned_away();
      label_boxes();
    };
    $("dlg").showModal();
  };
  $("cancel").onclick = () => $("dlg").close();
  $("dlg").onclose = () => reading++; // a file still being read is no longer wanted

  let draft; // the sales file as tried out in the dialog
  let own_spread = false;
  let reading = 0; // counts files, so that only the last one chosen is used

  // The dialog's boxes and the draft answers, as one list.
  function draft_values() {
    const values = { sales_fill: draft.sales_fill, sales_before: draft.sales_before };
    for (const key of FILE_BOXES) values[key] = typed($("f-" + key));
    POINTS.forEach((p, i) => (values[PRICE_BOXES[i]] = draft.lost[p]));
    return values;
  }

  // Puts what the file gives into the boxes. An empty "found" takes it out.
  function fill_boxes(found) {
    const values = draft_values();
    lab.fill_from_sales(values, found);
    for (const key of FILE_BOXES) $("f-" + key).value = values[key] ?? "";
    POINTS.forEach((p, i) => (draft.lost[p] = values[PRICE_BOXES[i]]));
    draft.sales_fill = values.sales_fill;
    draft.sales_before = values.sales_before;
    if ("quiet_units" in values.sales_fill) own_spread = true;
    show_turned_away();
    label_boxes();
  }

  function label_boxes() {
    const found = lab.from_data(draft_values());
    for (const key of FILE_BOXES) $("row-" + key).querySelector(".tag").textContent = source(found.has(key));
  }

  // What was found in the file.
  function show_file() {
    const { report, response, name } = draft;
    $("f-remove").hidden = !report;
    if (!report) {
      $("file-said").innerHTML = "";
      return;
    }
    let html = "<p><b>" + clean(name) + "</b></p>" +
      lab.sales_notes(report).map(([kind, text]) => "<p class='" + kind + "'>" + clean(text) + "</p>").join("");
    if (!report.problem) {
      const row = (cells, tag) => "<tr>" + cells.map((c) => "<" + tag + ">" + clean(c) + "</" + tag + ">").join("") + "</tr>";
      const radio = (value, words) =>
        "<label><input type='radio' name='file-vat' value='" + value + "'" + (draft.includes_vat === value ? " checked" : "") + ">" + words + "</label>";
      html +=
        "<details><summary>See the months in your file</summary><table>" +
        row(["Month", "Units sold", "Rows", "Used"], "th") + lab.month_table(report).map((m) => row(m, "td")).join("") +
        "</table></details>" +
        "<h4>How customers reacted to price</h4><p>" + clean(lab.price_summary(response)) + "</p>" +
        (response.usable ? "<p class='hint'>" + clean(lab.NOT_PROOF) + "</p><p>The three answers are filled in under “Your guesses”.</p>" : "") +
        "<fieldset><legend>Do the prices or revenue in this file include 5% VAT?</legend>" + radio(true, "Yes") + radio(false, "No") +
        "<p class='hint'>Needed to compare your new prices with the prices in the file, and to warn you when a new price is beyond them.</p></fieldset>";
    }
    $("file-said").innerHTML = html;
  }

  $("file-said").onchange = (e) => {
    if (e.target.name === "file-vat") draft.includes_vat = e.target.value === "true";
  };

  const SUBMIT = $("dlg").querySelector(".buttons .main");

  $("f-file").onchange = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    const mine = ++reading;
    $("file-said").textContent = "Reading the file…";
    SUBMIT.disabled = true;
    let report, response = null;
    try {
      // The same limit as the Python app.
      if (file.size > 10 * 1024 * 1024) {
        throw new Error(file.name + " is larger than 10 MB. Please use a smaller file.");
      }
      report = await lab.read_sales(file.name, new Uint8Array(await file.arrayBuffer()));
      if (!report.problem) response = lab.estimate(report.weeks);
    } catch (error) {
      if (mine === reading) {
        show_file();
        $("file-said").insertAdjacentHTML("beforeend", "<p class='error'>" + clean(error.message) + "</p>");
        SUBMIT.disabled = false;
      }
      return;
    }
    if (mine !== reading) return;
    SUBMIT.disabled = false;
    Object.assign(draft, { name: file.name, report, response, includes_vat: null });
    fill_boxes({ ...lab.suggestions(report), ...lab.price_answers(response) });
    show_file();
  };

  $("f-remove").onclick = () => {
    fill_boxes({});
    Object.assign(draft, { name: "", report: null, response: null, includes_vat: null });
    $("f-file").value = "";
    show_file();
    $("f-file").focus();
  };

  $("dlg").querySelector("form").onsubmit = (e) => {
    e.preventDefault();
    const business = { ...base };
    for (const [key] of FIELDS) {
      if (key === "price_includes_vat") business[key] = $("f-" + key).value === "yes";
      else business[key] = typed($("f-" + key));
    }
    if ($("row-turned_away").hidden) business.turned_away = 0;
    // The example's premises say nothing about yours: ask when it is needed.
    if (is_demo) business.premises_capacity = null;
    const { lost, ...file } = draft;
    const replies = { ...answers, lost_if_price_up_10: lost };
    const errors = problems(business, guess, replies);
    if (business.staff !== null && !Number.isInteger(business.staff)) errors.push("Number of staff must be a whole number.");
    if (errors.length) {
      $("dlg-wrong").textContent = errors.join(" ");
      return;
    }
    base = business;
    answers = replies;
    sales = file.report ? file : null;
    is_demo = false;
    touched.add("busy"); // the quiet and busy months are now yours
    S = today_state();
    more.forget(); // options kept for the old numbers would mislead
    $("dlg").close();
    ranges();
    show_guesses();
    shown = null;
    changed();
    chips();
  };

  $("theme").onclick = () => {
    const to_dark = document.documentElement.dataset.theme === "light";
    document.documentElement.dataset.theme = to_dark ? "dark" : "light";
    $("theme").textContent = to_dark ? "Light" : "Dark";
    colours();
  };
  $("skip").onclick = () => scrollTo({ top: $("story").offsetHeight - innerHeight, behavior: calm ? "auto" : "smooth" });

  // ------------------------------------------------------------- the story

  const cv = $("c");
  const g = cv.getContext("2d");
  let C = {}, BF, HF, W = 0, H = 0, sprites = null, shown = null, chapter = -1, clock = 0, enter = 0;

  // The headline words. The river is one likely month, so every chapter that
  // shows what you keep also gives the range around it.
  function story_words() {
    if (chapter < 0 || stats.errors.length) return;
    const spread =
      "Over " + f(lab.RUNS) + " possible months: " + money(stats.typical) + " typical, " +
      money(stats.bad) + " bad, " + money(stats.good) + " good. Money is lost in " + months_in(stats.lose) + ".";
    const short = target.keep < 0;
    const text = [
      ["This is the money coming in.", (is_demo ? "An example café, all numbers made up. " : "") + "Customers pay you through the month. Scroll to see where it goes."],
      ["This is where it goes.", "Each colour is one cost taking its share of a likely month. " + spread],
      [short ? "Nothing is left over." : "The green part is yours.", (short ? "In a likely month the costs are more than the money coming in. " : "It is what you keep after every cost in a likely month. ") + spread],
      ["Some months are better than others.", "Each dot is one possible month. Further right means you keep more."],
      ["Now try a change.", ""],
    ][chapter];
    $("head").firstElementChild.textContent = text[0];
    $("head").lastElementChild.textContent = text[1];
  }

  function colours() {
    const s = getComputedStyle(document.documentElement);
    BF = s.getPropertyValue("--body");
    HF = s.getPropertyValue("--head");
    for (const n of ["--bg", "--card", "--ink", "--dim", "--rule", "--in", "--goods", "--rent", "--staff", "--mkt", "--other", "--keep", "--short"]) {
      C[n] = s.getPropertyValue(n).trim();
    }
  }

  // ------------------------------------------------------------- drawing

  // For the moving specks only; the figures use web/random.js.
  let seed = 5;
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const P = Array.from({ length: 2600 }, () => ({ u: rnd(), t: rnd(), v: rnd(), w: 0.6 + rnd() * 0.8 }));

  const PARTS = [
    ["goods", "Cost of what you sell", "--goods"],
    ["rent", "Rent and bills", "--rent"],
    ["staff", "Staff", "--staff"],
    ["mkt", "Adverts", "--mkt"],
    ["other", "Your own costs", "--other"],
    ["keep", "You keep", "--keep"],
  ];
  const bez = (a, b, t) => a + (b - a) * ease(t);

  function label(x, y, name, val, sub, col, small) {
    g.textAlign = "left";
    g.fillStyle = C["--dim"];
    g.font = (small ? 12 : 14) + "px " + BF;
    g.fillText(name, x, y - 6);
    g.fillStyle = col;
    g.font = "700 " + (small ? 17 : 25) + "px " + HF;
    g.fillText(val, x, y + (small ? 13 : 19));
    if (sub && !small) {
      const w = g.measureText(val).width;
      g.fillStyle = C["--dim"];
      g.font = "13px " + BF;
      g.fillText(sub, x + w + 10, y + 18);
    }
  }

  function river(reveal, focus, alpha) {
    const small = W < 700, x0 = small ? 14 : Math.max(40, W * 0.07), xm = x0 + (small ? 8 : 14);
    const x1 = small ? W * 0.46 : Math.min(W * 0.68, W - 300), bar = small ? 8 : 14;
    const v = shown, incoming = Math.max(1, v.income), out = v.goods + v.rent + v.staff + v.mkt + v.other;
    const total = Math.max(incoming, out + Math.max(0, v.keep));
    const gap = small ? 30 : Math.min(34, H * 0.055), room = H - 72, pad = 44;
    const scale = Math.min((room - gap * 5) / total, (room * 0.72) / Math.max(1, now.likely.revenue));
    const srcH = total * scale, srcY = Math.max(30, (H - srcH) / 2 - 6);
    const parts = PARTS.filter(([k]) => k !== "other" || v.other >= 0.5).map(([k, n, c]) => ({ k, n, c: C[c], h: Math.max(k === "keep" ? 0 : 1, v[k]) * scale, amt: v[k] }));
    const slot = Math.max(30, Math.min(40, (H - pad) / PARTS.length - 4)); // tighter rows on short screens, so "You keep" stays visible
    let need = 0;
    parts.forEach((p) => (need += Math.max(p.h, slot)));
    const g2 = Math.max(6, Math.min(gap, (H - pad - need) / (parts.length - 1)));
    let y = Math.max(22, (H - need - g2 * (parts.length - 1)) / 2 - 6), s = srcY;
    parts.forEach((p) => {
      const box = Math.max(p.h, slot);
      p.y = y + (box - p.h) / 2;
      p.mid = y + box / 2;
      y += box + g2;
      p.s = s;
      s += p.h;
    });
    g.globalAlpha = alpha;
    /* source */
    g.fillStyle = C["--in"];
    g.beginPath();
    g.roundRect(x0, srcY, bar, Math.min(srcH, incoming * scale), 4);
    g.fill();
    if (out > incoming) {
      g.fillStyle = C["--short"];
      g.fillRect(x0, srcY + incoming * scale, bar, (out - incoming) * scale);
    }
    g.textAlign = "left";
    g.fillStyle = C["--dim"];
    g.font = (small ? 13 : 14) + "px " + BF;
    g.fillText(
      (small ? "Likely month: AED " : "Money in, a likely month: AED ") + f(v.income) + " from " + f(v.served) + " customers" +
        (!small && base.price_includes_vat ? " (without VAT)" : ""),
      x0, 14,
    );
    /* ribbons */
    parts.forEach((p, i) => {
      const r = clamp(reveal * parts.length - i);
      if (r <= 0) return;
      const dim = focus && p.k !== focus ? 0.22 : 1, a = xm, b = x1, end = a + (b - a) * r;
      g.save();
      g.beginPath();
      g.rect(0, 0, end + (r === 1 ? bar + 2 : 0), H);
      g.clip();
      const grad = g.createLinearGradient(a, 0, b, 0);
      grad.addColorStop(0, C["--in"]);
      grad.addColorStop(0.55, p.c);
      grad.addColorStop(1, p.c);
      const mx = (a + b) / 2;
      g.globalAlpha = alpha * dim * 0.34;
      g.fillStyle = grad;
      g.beginPath();
      g.moveTo(a, p.s);
      g.bezierCurveTo(mx, p.s, mx, p.y, b, p.y);
      g.lineTo(b, p.y + p.h);
      g.bezierCurveTo(mx, p.y + p.h, mx, p.s + p.h, a, p.s + p.h);
      g.closePath();
      g.fill();
      g.globalAlpha = alpha * dim;
      g.fillStyle = p.c;
      g.beginPath();
      g.roundRect(b, p.y, bar, Math.max(2, p.h), 4);
      g.fill();
      g.restore();
      if (r > 0.92) {
        g.globalAlpha = alpha * Math.max(dim, 0.6) * clamp((r - 0.92) / 0.08);
        const short = p.k === "keep" && v.keep < 0;
        label(b + bar + (small ? 8 : 16), p.mid, short ? "You are short" : p.n, (short ? "−AED " : "AED ") + f(Math.abs(p.amt)),
          "AED " + Math.round((100 * Math.abs(p.amt)) / incoming) + " of every 100",
          short ? C["--short"] : p.k === "keep" ? C["--keep"] : C["--ink"], small);
      }
    });
    /* particles */
    const dark = document.documentElement.dataset.theme === "dark";
    g.globalCompositeOperation = dark ? "lighter" : "source-over";
    const weights = parts.map((p) => p.h), sum = weights.reduce((a, b) => a + b, 0) || 1, count = small ? 900 : P.length;
    for (let n = 0; n < count; n++) {
      const d = P[n];
      let q = d.u * sum, i = 0;
      while (i < parts.length - 1 && q > weights[i]) {
        q -= weights[i];
        i++;
      }
      const p = parts[i], r = clamp(reveal * parts.length - i);
      const t = (d.t + clock * 0.07 * d.w) % 1, off = weights[i] ? q / weights[i] : 0;
      if (t < 0.18) {
        const k = t / 0.18;
        g.globalAlpha = alpha * k * 0.8;
        g.fillStyle = C["--in"];
        const sy = p.s + off * p.h;
        g.fillRect(lerp(x0 - (small ? 14 : 60), x0, k), sy + (d.v - 0.5) * (1 - k) * 90, 2.2, 2.2);
        continue;
      }
      const u = (t - 0.18) / 0.82;
      if (u > r || r <= 0) continue;
      g.globalAlpha = alpha * (focus && p.k !== focus ? 0.15 : 0.95);
      g.fillStyle = u < 0.3 ? C["--in"] : p.c;
      const px = lerp(xm, x1, u), py = bez(p.s + off * p.h, p.y + off * p.h, u), sz = small ? 1.8 : 2.4;
      g.beginPath();
      g.arc(px, py, sz * d.w, 0, 6.283);
      g.fill();
    }
    g.globalCompositeOperation = "source-over";
    g.globalAlpha = 1;
  }

  function futures(p, alpha) {
    const { bad, typical, good, profits, lose } = stats;
    const width = Math.max(good - bad, Math.abs(typical) * 0.1, 1000);
    const lo = Math.min(bad - width * 0.6, 0), hi = good + width * 0.6, small = W < 700;
    const bins = small ? 46 : 96, x = (i) => 20 + ((i + 0.5) * (W - 40)) / bins, floor = H - 94, rows = Array(bins).fill(0), bw = (W - 40) / bins;
    if (!sprites) {
      // Every other month is drawn; the three figures use all of them.
      const count = Array(bins).fill(0);
      let s = 7;
      const jitter = () => (s = (s * 16807) % 2147483647) / 2147483647;
      sprites = profits.filter((_, i) => i % 2 === 0).map((v) => {
        const b = clamp(Math.floor(((v - lo) / (hi - lo)) * bins), 0, bins - 1);
        return { b, r: count[b]++, v, j: jitter() };
      });
      sprites.top = Math.max(...count, 1);
    }
    const step = (floor - 90) / sprites.top, sz = Math.max(2, Math.min(bw - 1.5, step * 1.6));
    for (const s of sprites) {
      const t = clamp((p * 1.5 - s.j * 0.6) / 0.9);
      if (!t) continue;
      const fall = 1 - (1 - t) ** 3;
      g.globalAlpha = alpha * (0.35 + 0.65 * fall);
      g.fillStyle = s.v < 0 ? C["--short"] : s.v < bad ? C["--goods"] : s.v > good ? C["--keep"] : C["--in"];
      g.beginPath();
      g.arc(x(s.b), lerp(-10 - s.j * 200, floor - s.r * step, fall), sz / 2, 0, 6.283);
      g.fill();
    }
    g.globalAlpha = alpha;
    g.fillStyle = C["--rule"];
    g.fillRect(20, floor + 6, W - 40, 2);
    const px = (v) => 20 + ((v - lo) / (hi - lo)) * (W - 40), t = clamp((p - 0.55) / 0.3);
    g.globalAlpha = alpha * t;
    [["Bad month", bad, "--goods"], ["Typical", typical, "--ink"], ["Good month", good, "--keep"]].forEach(([n, v, c], i) => {
      const X = small ? (W * (2 * i + 1)) / 6 : clamp(px(v), 56, W - 56);
      g.fillStyle = C[c];
      g.fillRect(px(v) - 1, floor - 4, 2, 20);
      g.textAlign = "center";
      g.font = "13px " + BF;
      g.fillStyle = C["--dim"];
      g.fillText(n, X, floor + 32);
      g.fillStyle = C[c];
      g.font = "700 " + (small ? 16 : 22) + "px " + HF;
      g.fillText(money(v), X, floor + 55);
    });
    g.font = (small ? 12 : 14) + "px " + BF;
    g.fillStyle = C["--dim"];
    g.textAlign = "center";
    g.fillText("8 of 10 months land between the bad and the good one", W / 2, 24);
    g.fillText("Loses money in " + months_in(lose), W / 2, 44);
    g.globalAlpha = 1;
  }

  let last = performance.now();
  function loop(t) {
    const dt = Math.min(0.05, (t - last) / 1000);
    last = t;
    if (!calm) clock += dt;
    const story = $("story"), v = clamp(scrollY / (story.offsetHeight - innerHeight));
    const ch = v < 0.16 ? 0 : v < 0.45 ? 1 : v < 0.6 ? 2 : v < 0.82 ? 3 : 4;
    if (ch !== chapter) {
      chapter = ch;
      enter = 0;
      story_words();
      $("dock").hidden = ch !== 4;
      $("stage").classList.toggle("play", ch === 4);
      $("skip").hidden = ch === 4;
      [...$("dots").children].forEach((d, i) => (d.className = i === ch ? "on" : ""));
      $("dots").hidden = ch === 4;
    }
    enter = calm ? 1 : Math.min(1, enter + dt * 2.2);
    const w = cv.clientWidth, h = cv.clientHeight, d = devicePixelRatio || 1;
    if (cv.width !== Math.round(w * d) || cv.height !== Math.round(h * d)) {
      cv.width = w * d;
      cv.height = h * d;
      sprites = null;
    }
    W = w;
    H = h;
    g.setTransform(d, 0, 0, d, 0, 0);
    g.clearRect(0, 0, w, h);
    // With impossible numbers, nothing is drawn: the messages say why.
    if (target && !stats.errors.length && !now.errors.length) {
      if (!shown) shown = { ...target };
      for (const k in target) shown[k] = calm ? target[k] : lerp(shown[k], target[k], Math.min(1, dt * 7));
      if (H > 60) {
        if (ch === 3) futures(calm ? 1 : clamp((v - 0.6) / 0.17), 1);
        else river(ch === 0 ? 0 : ch === 1 ? clamp((v - 0.16) / 0.26) : 1, ch === 2 ? "keep" : null, ch === 4 ? enter : 1);
      }
    }
    requestAnimationFrame(loop);
  }

  document.fonts.ready.then(colours);
  colours();
  S = today_state();
  show_guesses();
  ranges();
  update();
  chips();
  requestAnimationFrame(loop);
})(globalThis.DecisionLab);
