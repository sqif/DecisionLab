// The four closed sections under the tabs: what matters most, break-even,
// compare and "Assumptions and working". The sums and sentences come from the
// other files; this one only draws what is open. Nothing is saved.

(function (lab) {
  "use strict";

  const NOTHING = lab.Strategy("Change nothing");
  const CHOICE = "Your choice";
  const MOST_KEPT = 3; // 4 options, counting "Change nothing"
  const FIX = "<p class='bad'>Please fix the messages above first.</p>";

  const clean = (t) => String(t).replace(/[&<>"']/g, (c) => "&#" + c.charCodeAt(0) + ";");
  const figure = (n) => (Math.round(n) < 0 ? "−" : "") + lab.fixed(Math.abs(Math.round(n)), 0);
  const money = (n) => (Math.round(n) < 0 ? "−" : "") + "AED " + lab.fixed(Math.abs(Math.round(n)), 0);
  const trim = (n) => lab.fixed(n, 2).replace(/\.?0+$/, "");
  const para = (text, kind) => (text ? "<p" + (kind ? " class='" + kind + "'" : "") + ">" + clean(text) + "</p>" : "");

  // The page counts in months throughout; the Python app, whose sentences these
  // are, says "runs".
  const as_months = (text) =>
    text && text.replace(/(none|all) of the runs, with the ranges you gave/g, "$1 of the months tried").replace(/\bruns\b/g, "months");

  // How each part of a state differs from today, in words.
  const CHANGES = {
    price_change: (v) => "price " + (v > 0 ? "+" : "−") + trim(Math.abs(+v.toFixed(1))) + "%",
    cust: (v) => lab.fixed(v, 0) + " customers a month",
    cost: (v) => "cost of one sale AED " + lab.fixed(v, 2),
    rent: (v) => "rent and bills " + money(v) + " a month",
    staff: (v) => trim(v) + " staff",
    mkt: (v) => "adverts " + money(v) + " a month",
  };

  lab.more = function (page) {
    let kept = []; // each is only what differs from today, such as { price_change: 10 }

    const part = (id) => document.getElementById("m-" + id);
    const changes_in = (state) => {
      const today = page.today_state();
      return Object.fromEntries(Object.entries(state).filter(([key, value]) => value !== today[key]));
    };
    const describe = (changes) => Object.entries(changes).map(([key, value]) => CHANGES[key](value)).join(", ");
    const tried_name = () => (page.is_today(page.trying()) ? NOTHING.name : CHOICE);
    const likely = () => [lab.at(page.outside(), "likely"), lab.at(page.answers(), "likely")];

    // What you are trying, unless it is one of the kept options, then each kept
    // option. What matters most and break-even are worked out for all of them.
    function subjects() {
      const state = page.trying();
      const words = describe(changes_in(state));
      const list = kept.map((changes, i) => ({
        name: "Option " + (i + 1), changes, state: { ...page.today_state(), ...changes },
      }));
      if (!kept.some((k) => describe(k) === words)) {
        list.unshift({ name: tried_name(), changes: changes_in(state), state });
      }
      return list;
    }

    // ----------------------------------------------------------- what matters most

    function matters_for({ name, changes, state }, several) {
      const result = page.evaluate(state);
      const heading = several ? "<h3>" + name + (describe(changes) ? ": " + clean(describe(changes)) : "") + "</h3>" : "";
      if (result.errors.length) return heading + FIX;
      const rows = lab.what_matters_most(result.business, page.outside(), page.answers(), page.strategy(state));
      const top = Math.max(...rows.map((r) => r.movement));
      return (
        heading +
        para(lab.matters_most_sentence(name, rows) ?? "Nothing you are unsure about moves the profit here.") +
        para(lab.researchable_sentence(name, rows)) +
        "<ol class='matters'>" +
        rows.map((r) =>
          "<li>" + clean(lab.ASSUMPTION_NAMES[r.assumption]) +
          "<div class='bar'><i style='width:" + (top > lab.SAME_MONEY ? (100 * r.movement) / top : 0) + "%'></i></div>" +
          "<small>Profit moves " + money(r.movement) + ": " + money(r.profit_at_low) + " at low, " +
          money(r.profit_at_high) + " at high</small></li>").join("") +
        "</ol>"
      );
    }

    function matters() {
      const list = subjects();
      return (
        list.map((subject) => matters_for(subject, list.length > 1)).join("") +
        para(
          "Each bar shows how far monthly profit moves when one answer goes from low to high and the rest stay at " +
            "likely. It does not show two things going wrong together. The 5,000 months do.",
          "note",
        )
      );
    }

    // ----------------------------------------------------------- break-even

    // { sentence } or, where the simple sum cannot be used, { why }.
    function break_even_for({ name, changes, state }) {
      const result = page.evaluate(state);
      if (result.errors.length) return { why: "Please fix the messages above first." };
      if (Object.keys(changes).length > 1) {
        return { why: "Break-even works only when the price is the only change from today." };
      }
      const sentence = lab.break_even_sentence(result.business, { ...page.strategy(state), name }, ...likely());
      if (sentence !== null) return { sentence };
      return {
        why: "The simple break-even sum does not work here. It needs a month when you are not full, " +
          "and each sale must earn something.",
      };
    }

    // The picture. Customers lost (or, for a price cut, gained) out of every
    // 100 at your likely guess, with the most and least it could be.
    function reaction(state, point) {
      const [outside] = likely();
      const answers = lab.at(page.answers(), point);
      const { business } = page.evaluate(state);
      const now = lab.play_out(business, NOTHING, outside, answers);
      const then = lab.play_out(business, page.strategy(state), outside, answers);
      return Math.abs(1 - then.demand / now.demand) * 100;
    }

    function picture({ state }) {
      const { business, errors } = page.evaluate(state);
      if (errors.length) return "";
      const loss = lab.break_even_loss(business, page.strategy(state), ...likely());
      if (loss === null) return "";
      const rise = loss > 0;
      const limit = Math.abs(loss) * 100;
      const guess = reaction(state, "likely");
      const both = [reaction(state, "low"), reaction(state, "high")];
      const [least, most] = [Math.min(...both), Math.max(...both)];
      const top = Math.min(100, Math.ceil((Math.max(limit, most) * 1.25 + 1) / 5) * 5);
      const at = (n) => Math.min(100, (100 * n) / top).toFixed(1) + "%";
      // The same rounding as the sentence underneath.
      const shown = rise ? lab.fixed(limit, 0) : String(Math.ceil(Number(limit.toFixed(6))));
      const whole = (n) => lab.fixed(n, 0);
      // Safe: a rise that loses fewer than the limit, a cut that gains more.
      const safe = (n) => (rise ? n < limit : n >= limit);
      const verdict = safe(least) && safe(most)
        ? ["good", "Even your worst guess is on the safe side."]
        : safe(guess)
          ? ["near", "Your likely guess is safe, but your worst guess is not."]
          : ["over", "Your likely guess is on the wrong side."];

      let people = "";
      if (rise) {
        const lose = Math.round(guess), room = Math.round(limit);
        for (let i = 0; i < 100; i++) {
          people += "<i class='" + (i < lose ? "gone" : i < room ? "room" : "") + "'></i>";
        }
        people =
          "<div class='people' role='img' aria-label='Of 100 customers, you expect to lose " + lose +
          " and can afford to lose " + room + "'>" + people + "</div>" +
          "<p class='key'><span><i></i>Stay</span><span><i class='gone'></i>You expect to lose</span>" +
          "<span><i class='room'></i>More you could lose</span></p>";
      }

      return (
        "<figure class='even'>" +
        "<p class='big'><b>" + shown + "</b><span>" +
        (rise ? "customers in every 100 is the most you can lose" : "more customers per 100 is the least you need") +
        "</span></p>" +
        people +
        "<div class='meter" + (rise ? "" : " cut") + "' style='--limit:" + at(limit) + "' role='img' aria-label='Break-even at " +
        shown + ". Your guess is " + whole(guess) + ", from " + whole(least) + " to " + whole(most) + "'>" +
        "<em class='range-guess' style='left:" + at(least) + ";width:calc(" + at(most) + " - " + at(least) + ")'></em>" +
        "<em class='dot' style='left:" + at(guess) + "'></em><em class='edge' style='left:" + at(limit) + "'></em></div>" +
        "<p class='scale'><span>0</span><span>" + top + (rise ? " lost" : " gained") + "</span></p>" +
        "<p class='note'>Line: break-even. Dot: your likely guess, " + whole(guess) + ". Shaded: " + whole(least) +
        " to " + whole(most) + ".</p>" +
        "<p class='verdict " + verdict[0] + "'>" + verdict[1] + "</p>" +
        "</figure>"
      );
    }

    function break_even() {
      const list = subjects();
      const priced = list.filter((subject) => subject.state.price_change);
      if (!priced.length) {
        return (
          "<figure class='even empty'><div class='meter' style='--limit:55%'><em class='edge' style='left:55%'></em></div>" +
          "<p>How many customers can you lose before a higher price stops paying? Try a price to see.</p>" +
          "<button type='button' class='main' id='try-price'>Try raising prices 10%</button></figure>"
        );
      }
      const found = priced.map((subject) => ({ name: subject.name, ...break_even_for(subject) }));
      let html = found
        .map((f, i) => (f.sentence ? picture(priced[i]) : "") + para(f.sentence ?? (list.length > 1 ? f.name + ": " : "") + f.why))
        .join("");
      if (found.some((f) => f.sentence)) {
        html += para(
          "Worked out with your likely supplier cost, for a month when you are not full. " +
            "Customers lost or gained are compared with changing nothing.",
          "note",
        );
        if (page.price_from_data()) html += para("About the price reaction: " + lab.NOT_PROOF, "note");
      }
      return html;
    }

    // ----------------------------------------------------------- compare

    function columns() {
      const today = page.evaluate(page.today_state());
      return [
        { name: NOTHING.name, result: today, outcome: lab.outcome(NOTHING.name, today.months, null) },
        ...kept.map((changes, i) => {
          const name = "Option " + (i + 1);
          const result = page.evaluate({ ...page.today_state(), ...changes });
          const outcome = result.errors.length ? null : lab.outcome(name, result.months, today.months);
          return { name, changes, result, outcome };
        }),
      ];
    }

    function compare() {
      if (page.evaluate(page.today_state()).errors.length) return FIX;
      const shown = columns();
      const nothing = shown[0].outcome;
      const good = shown.filter((c) => c.outcome);
      const any_both_lose = good.slice(1).some((c) => lab.both_lose(c.outcome, nothing));
      const beating = (o) =>
        o.chance_of_beating_nothing === null ? "–" : o.same_as_nothing ? lab.SAME : as_months(lab.in_100(o.chance_of_beating_nothing));
      const row = (label, show) =>
        "<tr><th scope='row'>" + label + "</th>" +
        shown.map((c) => "<td>" + clean(c.outcome ? show(c.outcome) : "–") + "</td>").join("") + "</tr>";

      const state = page.trying();
      const words = describe(changes_in(state));
      let why = "";
      if (page.is_today(state)) why = "Try a change above, then keep it here to compare.";
      else if (kept.some((k) => describe(k) === words)) why = "What you are trying is already kept.";
      else if (kept.length === MOST_KEPT) why = "4 options is the most. Remove one to keep another.";
      else if (page.evaluate(state).errors.length) why = "Fix the messages above before keeping this.";

      return (
        "<p><button type='button' id='keep'" + (why ? " disabled" : "") + ">Keep what I’m trying</button></p>" +
        para(why, "note") +
        "<table><thead><tr><th scope='col'>AED a month</th>" +
        shown.map((c) => "<th scope='col'>" + c.name + "</th>").join("") + "</tr></thead><tbody>" +
        row("Bad month", (o) => figure(o.profit.bad)) +
        row("Typical", (o) => figure(o.profit.typical)) +
        row("Good month", (o) => figure(o.profit.good)) +
        row("Loses money", (o) => as_months(lab.in_100(o.chance_of_loss))) +
        row((any_both_lose ? "Does better" : "Earns more") + " than changing nothing", beating) +
        "</tbody></table>" +
        "<ul class='kept'>" +
        shown.slice(1).map((c, i) =>
          "<li><span><b>" + c.name + "</b>: " + clean(describe(c.changes)) +
          (c.outcome ? "" : " <span class='bad'>" + clean(c.result.errors.join(" ")) + "</span>") +
          "</span><button type='button' data-drop='" + i + "' aria-label='Remove " + c.name + "'>Remove</button></li>").join("") +
        "</ul>" +
        good.map((c) => para(as_months(lab.risk_sentence(c.outcome)), "risk")).join("") +
        good.map((c) => para(as_months(lab.comparison_sentence(c.outcome, nothing)))).join("") +
        para(
          "Each option was played out over 5,000 months with your ranges. Bad: 1 month in 10 is worse than this. " +
            "Typical: half are better, half are worse. Good: 1 month in 10 is better than this. Options are not saved.",
          "note",
        )
      );
    }

    // ----------------------------------------------------------- assumptions and working

    // The formulas are written as paragraphs, the limits as a list.
    const bold = (text) => clean(text).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>");
    const FORMULAS_HTML = lab.FORMULAS.trim().split(/\n\n+/).map((p) => "<p>" + bold(p) + "</p>").join("");
    const LIMITS_HTML =
      "<ul>" + lab.LIMITS.trim().slice(2).split("\n- ").map((p) => "<li>" + bold(p) + "</li>").join("") + "</ul>";

    function assumptions() {
      const state = page.trying();
      const today = page.evaluate(page.today_state());
      const tried = page.evaluate(state);
      const rest =
        "<details data-sub='formulas'><summary>The formulas</summary>" + FORMULAS_HTML + "</details>" +
        "<details data-sub='limits'><summary>The limits</summary>" + LIMITS_HTML + "</details>";
      if (today.errors.length || tried.errors.length) {
        return "<p>Your assumptions appear here once the messages above are fixed.</p>" + rest;
      }
      const business = page.business_today();
      const unit = page.is_demo() ? lab.demo.UNIT : "sale";

      // Change nothing, what you are trying, then the options kept in Compare.
      const used = [{ strategy: NOTHING }];
      const add = (name, s) =>
        used.push({ strategy: { ...page.strategy(s), name }, words: describe(changes_in(s)) });
      if (!page.is_today(state)) add(CHOICE, state);
      kept.forEach((changes, i) => add("Option " + (i + 1), { ...page.today_state(), ...changes }));
      const rows = lab.assumption_rows(
        business, page.outside(), page.answers(), used.map((u) => u.strategy), unit, page.from_data(),
      );
      // A choice may also move customers, sale cost or rent, which a strategy
      // cannot say, so each is described in full here.
      for (const { strategy, words } of used) {
        const found = rows.find((row) => row[0] === "Strategy: " + strategy.name);
        if (words) found[1] = words;
      }
      for (const cost of page.own_costs()) {
        rows.push([
          "Your own cost: " + cost.name,
          "AED " + trim(cost.amt) + (cost.per === "sale" ? " on every sale" : " every month"),
          lab.ESTIMATE,
        ]);
      }

      const working = lab.working_rows(business, page.outside(), page.answers(), [NOTHING]);
      const columns = [["Today", working, 0], [NOTHING.name, working, 1]];
      const months = [[NOTHING.name, today]];
      if (!page.is_today(state)) {
        const mine = lab.working_rows(tried.business, page.outside(), page.answers(), [page.strategy(state)]);
        columns.push([CHOICE, mine, 1]);
        months.push([CHOICE, tried]);
      }

      return (
        "<h3>Your assumptions</h3><ul class='known'>" +
        rows.map(([name, value, source]) =>
          "<li><span>" + clean(name) + "</span><b>" + clean(value) + "</b><i class='tag'>" + source + "</i></li>").join("") +
        "</ul>" +
        (page.own_costs().length
          ? para("In the sums below, your own costs are counted inside fixed costs or cost per unit.", "note")
          : "") +
        "<h3>The sums for one month</h3>" +
        para("One normal month with every answer at “likely”, in AED.", "note") +
        "<table><thead><tr><th></th>" + columns.map(([name]) => "<th scope='col'>" + name + "</th>").join("") +
        "</tr></thead><tbody>" +
        working.lines.map(([label], line) =>
          "<tr><th scope='row'>" + label + "</th>" +
          columns.map(([, table, i]) => "<td>" + table.lines[line][1][i] + "</td>").join("") + "</tr>").join("") +
        "</tbody></table>" +
        months.map(([name, r]) =>
          para(
            name + ", over 5,000 possible months: " + money(r.typical) + " typical, " + money(r.bad) + " bad, " +
              money(r.good) + " good.",
            "note",
          )).join("") +
        rest
      );
    }

    // ----------------------------------------------------------- drawing

    const PARTS = { matters, even: break_even, compare, working: assumptions };

    function draw_one(id) {
      const box = part(id);
      const body = box.lastElementChild;
      if (!box.open) return;
      const open = [...body.querySelectorAll("details[open]")].map((d) => d.dataset.sub);
      body.innerHTML = PARTS[id]();
      for (const sub of open) {
        const found = body.querySelector("[data-sub='" + sub + "']");
        if (found) found.open = true;
      }
    }
    const draw = () => Object.keys(PARTS).forEach(draw_one);

    for (const id of Object.keys(PARTS)) part(id).addEventListener("toggle", () => draw_one(id));

    part("even").addEventListener("click", (e) => {
      if (e.target.id === "try-price") document.querySelector("#moves .move[data-k='price']").click();
    });

    part("compare").addEventListener("click", (e) => {
      const drop = e.target.dataset.drop;
      if (e.target.id === "keep") kept.push(changes_in(page.trying()));
      else if (drop !== undefined) kept.splice(+drop, 1);
      else return;
      draw();
      part("compare").querySelector("summary").focus();
    });

    return {
      draw,
      forget: () => (kept = []),
    };
  };
})((globalThis.DecisionLab = globalThis.DecisionLab || {}));
