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
        why: "No picture for this price: the shop would be full, or each sale would earn nothing. " +
          "Try a smaller change.",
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

    // Does it pay for itself? A big green, amber or red answer for any change,
    // then what you keep in a normal month: today, with your guesses, and with
    // the guess that goes worst.
    function picture({ changes, state }) {
      const { business, errors } = page.evaluate(state);
      if (errors.length) return "";
      const [outside, answers] = likely();
      const strategy = page.strategy(state);
      const now = lab.play_out(page.business_today(), NOTHING, outside, answers);
      const months = ["likely", "low", "high"].map((point) =>
        lab.play_out(business, strategy, outside, lab.at(page.answers(), point)));
      const then = months[0];
      const guess = then.profit;
      const worst = Math.min(...months.map((month) => month.profit));
      const unsure = guess - worst > 1;

      const same = Math.abs(guess - now.profit) < Math.max(1, now.revenue / 1000);
      const kind = same ? "near" : guess < now.profit ? "over" : worst < now.profit ? "near" : "good";
      const [title, text] = {
        good: ["Good move", "Above break-even. It boosts your profit" + (unsure ? ", even if it goes badly." : " in a normal month.")],
        near: same
          ? ["In the middle", "About break-even. You’d keep about the same as today."]
          : ["In the middle", "Above break-even with your guess, below it if things go badly."],
        over: ["Bad move", "Below break-even. You’d keep less than today."],
      }[kind];
      const arrow = { good: "M12 3l8 9h-5v9H9v-9H4z", near: "M2 12l6-6v4h8V6l6 6-6 6v-4H8v4z", over: "M12 21l-8-9h5V3h6v9h5z" }[kind];

      const bars = [["Today", now.profit], [unsure ? "Your guess" : "With the change", guess]];
      if (unsure) bars.push(["If it goes badly", worst]);
      const top = Math.max(...bars.map((bar) => bar[1]), 1);

      // Where break-even sits, for the changes that have one simple number.
      const only = Object.keys(changes).join();
      const loss = lab.break_even_loss(business, strategy, outside, answers);
      let line = "";
      if (loss !== null) {
        line = "Break-even: " + (loss > 0 ? "losing " : "gaining ") + lab.fixed(Math.abs(loss) * 100, 0) + " of every 100 customers.";
      } else if (only === "mkt" && lab.earned_per_unit(then) > 0 && state.mkt > page.today_state().mkt) {
        const spend = state.mkt - page.today_state().mkt;
        line = "Break-even: the extra adverts must bring " + figure(Math.ceil(spend / lab.earned_per_unit(then))) +
          " more customers a month.";
      } else if (only === "staff") {
        line = "Pay changes by " + money(Math.abs(then.staff_cost - now.staff_cost)) + " a month, and you could serve up to " +
          figure(then.capacity) + " customers.";
      }

      return (
        "<figure class='even " + kind + "'>" +
        "<div class='verdict'><svg viewBox='0 0 24 24' aria-hidden='true'><path d='" + arrow + "'/></svg>" +
        "<b>" + title + "</b><span>" + text + "</span></div>" +
        "<p class='head'>What you keep in a month</p><div class='bars' style='grid-template-columns:repeat(" + bars.length + ",1fr)'>" +
        bars.map(([label, value], i) =>
          "<div class='" + (i === 0 || Math.abs(value - now.profit) < 1 ? "was" : value > now.profit ? "up" : "down") + "'>" +
          "<b>" + money(value) + "</b><i style='height:" + Math.max(3, (130 * value) / top).toFixed(0) + "px'></i>" +
          "<span>" + label + "</span></div>").join("") +
        "</div>" + para(line, "note") + "</figure>"
      );
    }

    function break_even() {
      const list = subjects();
      const changed = list.filter((subject) => Object.keys(subject.changes).length);
      if (!changed.length) {
        return (
          "<figure class='even empty'><div class='meter' style='--limit:55%'><em class='edge' style='left:55%'></em></div>" +
          "<p>Does a change pay for itself? Try one to see.</p>" +
          "<button type='button' class='main' id='try-price'>Try raising prices 10%</button></figure>"
        );
      }
      const html = changed
        .map((subject, i) => {
          if (page.evaluate(subject.state).errors.length) return para(subject.name + ": please fix the messages above first.");
          const sentence = lab.break_even_sentence(
            page.evaluate(subject.state).business, { ...page.strategy(subject.state), name: subject.name }, ...likely(),
          );
          const only_price = Object.keys(subject.changes).join() === "price_change";
          return (
            (list.length > 1 ? "<h3>" + clean(subject.name + ": " + describe(subject.changes)) + "</h3>" : "") +
            picture(subject) +
            (only_price && sentence ? "<details data-sub='even" + i + "'><summary>Say it in words</summary>" + para(sentence) + "</details>" : "")
          );
        })
        .join("");
      return (
        html +
        para("A normal month with your likely supplier cost. “Goes badly” uses your least hopeful guess.", "note") +
        (page.price_from_data() && changed.some((subject) => subject.state.price_change)
          ? para("About the price reaction: " + lab.NOT_PROOF, "note") : "")
      );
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
