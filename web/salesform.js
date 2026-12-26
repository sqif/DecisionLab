// The sales file and the boxes on the screen.
// A copy of the "sales file" parts of decisionlab/form.py and app.py.
//
// values is one flat list of the boxes a file can fill, such as
// values.units_sold. "sales_fill" is what the file put in them; "sales_before"
// is what was there, so that removing the file can put it back.

(function (lab) {
  "use strict";

  // The boxes that still hold the number from the sales file.
  const from_data = (values) =>
    new Set(Object.entries(values.sales_fill ?? {}).filter(([k, v]) => values[k] === v).map(([k]) => k));

  // Whether all three answers about a price rise are still the file's own.
  function response_from_data(values) {
    const found = from_data(values);
    return ["low", "likely", "high"].every((point) => found.has(`lost_if_price_up_10_${point}`));
  }

  // Take the file's numbers out again, but keep anything typed over them.
  function undo_sales(values) {
    const before = values.sales_before ?? {};
    for (const key of from_data(values)) values[key] = before[key];
    values.sales_fill = {};
    values.sales_before = {};
  }

  // Put the numbers found in a sales file into the boxes.
  function fill_from_sales(values, found) {
    undo_sales(values);
    values.sales_before = Object.fromEntries(Object.keys(found).map((key) => [key, values[key]]));
    values.sales_fill = { ...found };
    Object.assign(values, found);
  }

  // ---------------------------------------------------------------- what is said

  // 1234.5 -> "1,234.50". An exact half goes to the even figure, as in Python.
  function two_decimals(value) {
    let text = value.toFixed(2);
    const eighths = value * 8;
    if (Number.isInteger(eighths) && eighths % 2 !== 0) {
      const below = Math.floor(value * 100);
      text = ((below % 2 === 0 ? below : below + 1) / 100).toFixed(2);
    }
    return text.replace(/\B(?=(\d{3})+\.)/g, ",");
  }

  const count = (n) => lab.to_even(n).toLocaleString("en-US");

  const day_words = (iso) =>
    `${+iso.slice(8)} ${["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][+iso.slice(5, 7) - 1]} ${iso.slice(0, 4)}`;

  function gap_warning(gaps) {
    let shown = gaps
      .slice(0, 3)
      .map(([first, last]) =>
        `${day_words(first)} to ${day_words(last)} (${count((Date.parse(last) - Date.parse(first)) / 86400000 + 1)} days)`)
      .join("; ");
    if (gaps.length > 3) shown += `; and ${count(gaps.length - 3)} more`;
    return (
      `Your file has no rows for ${lab.GAP_DAYS} days or more in a row: ${shown}. If you ` +
      "sold something then, add it and upload the file again. If you were closed, " +
      "those months look quieter than usual. The price estimate skips the weeks " +
      "that touch a gap. A mistyped date can also cause this."
    );
  }

  // The messages about a file, in order, as [kind, text]. kind is "warning",
  // "error", "info" or "success".
  function sales_notes(report) {
    const notes = [];
    const warn = (text) => notes.push(["warning", text]);

    const left = Object.entries(report.left_out);
    if (left.length) {
      const reasons = left.map(([reason, n]) => `${reason}: ${count(n)}`).join(", ");
      warn(
        `${count(left.reduce((total, [, n]) => total + n, 0))} of ${count(report.rows_read)} rows were ` +
          `left out (${reasons}). Nothing was changed or guessed.`,
      );
    }
    if (report.problem) return [...notes, ["error", report.problem]];
    if (report.months_missing_rows.length) {
      warn(
        "Rows were left out of these months, so their totals may be too low: " +
          `${report.months_missing_rows.join(", ")}. Any that are full months ` +
          "still count below.",
      );
    }
    if (report.unknown_day) {
      warn(
        `Rows left out with no usable date: ${count(report.unknown_day)}. The app ` +
          "cannot tell which month they belong to, so a month's total may be too low.",
      );
    }
    if (report.gaps.length) warn(gap_warning(report.gaps));
    if (report.repeats_kept) {
      warn(
        `Rows identical to an earlier row: ${count(report.repeats_kept)}. There is ` +
          "no receipt number, so the app cannot tell a copy from a second real " +
          "sale. All were kept. If they are copies, remove them from " +
          "the file and upload it again.",
      );
    }

    const full = report.months.filter((m) => m.full).length;
    if (!Object.keys(lab.suggestions(report)).length) {
      notes.push([
        "info",
        "The file has no full month with sales, so no monthly sales were " +
          "filled in. A full month means the file starts on or before its first " +
          "day and ends on or after its last day.",
      ]);
    } else {
      let text =
        `Read ${count(report.rows_used)} rows with ${full} full months. The normal ` +
        "month below is the middle one.";
      text += full >= lab.MONTHS_FOR_QUIET_AND_BUSY
        ? " Quiet and busy are the lowest and highest."
        : ` Quiet and busy need ${lab.MONTHS_FOR_QUIET_AND_BUSY} full months, so please check yours.`;
      notes.push(["success", text + " Every other number is still yours to check."]);
    }
    return notes;
  }

  // One row per month: name, units sold, rows, whether it is used.
  const month_table = (report) =>
    report.months.map((m) => [
      m.name,
      count(m.units),
      count(m.rows),
      !m.full ? "No, part month" : m.lost_rows ? "Yes, but rows were left out" : "Yes",
    ]);

  Object.assign(lab, {
    from_data, response_from_data, undo_sales, fill_from_sales, sales_notes, month_table, two_decimals,
  });
})((globalThis.DecisionLab = globalThis.DecisionLab || {}));
