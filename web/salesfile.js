// Reading and checking the optional sales file: PLAN.md section 6.
// A copy of decisionlab/salesfile.py, with the same messages.
//
// The file is read on this device and never sent or saved. Nothing in it is
// silently fixed: a row that cannot be used is left out, counted and reported.
//
// Needs xlsx.js for Excel files. Dates are kept as "2026-01-31".

(function (lab) {
  "use strict";

  const MONTHS_FOR_QUIET_AND_BUSY = 6;
  const GAP_DAYS = 7; // this many days in a row with no row at all is worth a warning
  const LARGEST = 1e12; // the same limit as in checks.js

  const BAD_DATE = "unreadable date";
  const FUTURE = "date in the future";
  const MISSING = "missing value";
  const NOT_A_NUMBER = "not a number";
  const NEGATIVE = "negative value";
  const TOO_LARGE = "number too large";
  const TOO_MANY = "more values than columns";
  const REPEATED = "repeated row";

  // A column with one of these names, on its own or followed by "number",
  // "no", "id" or "#", holds receipt numbers.
  const RECEIPT_NAMES = ["receipt", "invoice", "order", "transaction", "bill"];
  const RECEIPT_ENDINGS = ["", " number", " no", " no.", " id", " #"];

  const MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June", "July",
    "August", "September", "October", "November", "December",
  ];

  // What Python calls a space. (JavaScript's own list is a little different.)
  const SPACE = "\\t-\\r\\x1c-\\x20\\x85\\xa0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000";
  const OUTER_SPACES = new RegExp(`^[${SPACE}]+|[${SPACE}]+$`, "g");
  const SPACES = new RegExp(`[${SPACE}]+`, "g");
  const strip = (text) => text.replace(OUTER_SPACES, "");

  // ---------------------------------------------------------------- the table

  // The rows of a CSV file, split exactly as Python's csv module splits them.
  // open_quote: a quotation mark is never closed, so rows were swallowed.
  function csv_table(data) {
    let text;
    const utf16 = data[0] === 0xff && data[1] === 0xfe ? "utf-16le"
      : data[0] === 0xfe && data[1] === 0xff ? "utf-16be" : null;
    if (utf16) text = new TextDecoder(utf16, { fatal: true }).decode(data); // Excel's "Unicode Text"
    else {
      try {
        text = new TextDecoder("utf-8", { fatal: true }).decode(data);
      } catch {
        // What Excel on Windows often saves. A strange letter in a note does
        // not matter; one in a number is reported as "not a number".
        text = new TextDecoder("windows-1252").decode(data).replace(/[\x81\x8d\x8f\x90\x9d]/g, "\ufffd");
      }
    }
    const first_line = text.split("\n", 1)[0];
    const count = (mark) => first_line.split(mark).length;
    const delimiter = [",", ";", "\t"].reduce((best, mark) => (count(mark) > count(best) ? mark : best));

    const rows = [];
    let row = [], field = "", state = "record"; // where we are in the row
    let odd_quoting = false; // text straight after a closing quote
    const save = () => { row.push(field); field = ""; };
    const add = (c) => {
      // Python refuses a single value longer than this.
      if (field.length >= 131072 && [...field].length >= 131072) throw new Error("value too long");
      field += c;
    };
    const newline = (c) => c === "\n" || c === "\r";
    const END = null; // the end of a line
    const step = (c) => {
      if (state === "record" || state === "field") {
        if (state === "record") {
          if (c === END) return;
          if (newline(c)) { state = "eat"; return; }
        }
        if (c === END || newline(c)) { save(); state = c === END ? "record" : "eat"; }
        else if (c === '"') state = "quoted";
        else if (c === delimiter) { save(); state = "field"; }
        else { add(c); state = "plain"; }
      } else if (state === "plain") {
        if (c === END || newline(c)) { save(); state = c === END ? "record" : "eat"; }
        else if (c === delimiter) { save(); state = "field"; }
        else add(c);
      } else if (state === "quoted") {
        if (c === '"') state = "quote";
        else if (c !== END) add(c);
      } else if (state === "quote") { // a quote inside a quoted value
        if (c === '"') { add(c); state = "quoted"; }
        else if (c === delimiter) { save(); state = "field"; }
        else if (c === END || newline(c)) { save(); state = c === END ? "record" : "eat"; }
        else { odd_quoting = true; add(c); state = "plain"; }
      } else { // "eat": only the rest of the line ending may follow
        if (c === END) state = "record";
        else if (!newline(c)) throw new Error("new line inside a value");
      }
    };

    for (const line of text.split(/(?<=\n)/)) {
      if (!line) continue;
      for (const c of line) step(c);
      step(END);
      if (state === "record") { rows.push(row); row = []; }
    }
    let open_quote = false;
    if (state !== "record") {
      open_quote = !odd_quoting && (state === "quoted" || field !== "");
      if (state === "quoted" || field !== "") { save(); rows.push(row); }
    }
    return { rows, open_quote };
  }

  const is_empty = (cell) =>
    cell === null || cell === undefined || (typeof cell === "string" && !strip(cell));

  // "Units_Sold (AED)" -> "units sold".
  function heading(cell) {
    const text = String(cell || "").toLowerCase().replaceAll("(aed)", "").replaceAll("_", " ");
    return strip(text.replace(SPACES, " "));
  }

  // Where each needed column is, or a message naming what is missing.
  function find_columns(headings) {
    const names = headings.map(heading);
    const find = (...accepted) => {
      const i = names.findIndex((name) => accepted.includes(name));
      return i < 0 ? null : i;
    };
    const found = {
      date: find("date"),
      units: find("units sold", "units"),
      price: find("price"),
      revenue: find("revenue"),
      receipt: find(...RECEIPT_NAMES.flatMap((n) => RECEIPT_ENDINGS.map((end) => n + end))),
    };
    const missing = [];
    if (found.date === null) missing.push("date");
    if (found.units === null) missing.push("units sold");
    if (found.price === null && found.revenue === null) missing.push("price or revenue");
    if (missing.length) {
      return {
        problem:
          `The file is missing a column: ${missing.join(", ")}. The first line ` +
          "must name the columns: date, units sold, and price or revenue.",
      };
    }
    found.count = names.length;
    return { found };
  }

  // ---------------------------------------------------------------- dates

  const DAY = 86400000;
  // A day as a whole number, to count with. Works for years 1 to 9999.
  const day_number = (iso) => Date.parse(iso + "T00:00:00Z") / DAY;
  const iso = (number) => new Date(number * DAY).toISOString().slice(0, 10);

  // "2026-02-30" -> null, as there is no such day.
  function real_day(year, month, day) {
    if (year < 1 || month < 1 || month > 12 || day < 1) return null;
    const text = `${String(year).padStart(4, "0")}-${String(month).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
    const number = day_number(text);
    return Number.isNaN(number) || iso(number) !== text ? null : text;
  }

  // The ways of writing a date that are accepted. Dates written in numbers are
  // read day first: "05/06/2026" is 5 June.
  const CLOCK = "(?:[01]?\\d|2[0-3]):[0-5]?\\d";
  const DAY_PART = "(3[01]|[12]\\d|0?[1-9])";
  const MONTH_PART = "(1[0-2]|0?[1-9])";
  const TIME = `(?:[${SPACE}]+${CLOCK}(?::[0-5]?\\d)?)?`;
  const YEAR_FIRST = [
    new RegExp(`^(\\d{4})-${MONTH_PART}-${DAY_PART}(?:${TIME}|T${CLOCK}:[0-5]?\\d)$`, "i"),
    new RegExp(`^(\\d{4})/${MONTH_PART}/${DAY_PART}$`),
  ];
  const DAY_FIRST = new RegExp(`^${DAY_PART}([/.-])${MONTH_PART}\\2(\\d{4}|\\d{2})${TIME}$`);
  // "31 Jan 2026", "31-Jan-2026", "31-Jan-26" and "31 January 2026".
  const NAMED = new RegExp(`^${DAY_PART}(-|[${SPACE}]+)([a-z]+)(-|[${SPACE}]+)(\\d{4}|\\d{2})$`, "i");

  const short_year = (text) => (text.length === 4 ? +text : +text + (+text <= 68 ? 2000 : 1900));

  // The day a text means, or null.
  function written_date(written) {
    const text = strip(written);
    for (const pattern of YEAR_FIRST) {
      const parts = text.match(pattern);
      if (parts) return real_day(+parts[1], +parts[2], +parts[3]);
    }
    let parts = text.match(DAY_FIRST);
    if (parts) return real_day(short_year(parts[4]), +parts[3], +parts[1]);
    parts = text.match(NAMED);
    if (!parts) return null;
    const [, day, mark, name, mark_2, year] = parts;
    const word = name.toLowerCase();
    const short = MONTH_NAMES.findIndex((m) => m.slice(0, 3).toLowerCase() === word);
    const full = MONTH_NAMES.findIndex((m) => m.toLowerCase() === word);
    const dashes = mark === "-" && mark_2 === "-";
    const spaces = mark !== "-" && mark_2 !== "-";
    let month = null;
    if (spaces && year.length === 4) month = short >= 0 ? short : full >= 0 ? full : null;
    else if (dashes && short >= 0) month = short;
    return month === null ? null : real_day(short_year(year), month + 1, +day);
  }

  function read_date(cell) {
    if (typeof cell === "string") return written_date(cell);
    return cell?.day ?? null; // a date cell from Excel
  }

  // Any language's digits as 0-9, as Python reads them.
  const plain_digits = (text) =>
    text.replace(/\p{Nd}/gu, (digit) => {
      let start = digit.codePointAt(0);
      while (/\p{Nd}/u.test(String.fromCodePoint(start - 1))) start--;
      return (digit.codePointAt(0) - start) % 10;
    });

  const DIGITS = "\\d(?:_?\\d)*";
  const A_NUMBER = new RegExp(`^[+-]?(?:${DIGITS}(?:\\.(?:${DIGITS})?)?|\\.${DIGITS})(?:[eE][+-]?${DIGITS})?$`);

  // The number in a cell, or null.
  function read_number(cell) {
    if (typeof cell === "number") return Number.isFinite(cell) ? cell : null;
    if (typeof cell !== "string") return null;
    let text = plain_digits(strip(cell));
    if (/^-?\d{1,3}(,\d{3})+(\.\d+)?$/.test(text)) text = text.replaceAll(",", ""); // 1,200
    if (!A_NUMBER.test(text)) return null;
    const value = Number(text.replaceAll("_", ""));
    return Number.isFinite(value) ? value : null;
  }

  // Whether more dates make sense only month first than only day first.
  // 01/13/2026 can only be month first. 01/05/2026 could be either, so it does
  // not count. Every other readable date is certain.
  function looks_month_first(cells) {
    let month_first = 0, certain = 0;
    for (const cell of cells) {
      if (typeof cell === "string") {
        const parts = cell.match(new RegExp(`^[${SPACE}]*(\\d{1,2})([/.-])(\\d{1,2})\\2(\\d{4}|\\d{2})(?!\\d)`));
        if (parts) {
          const first = +parts[1], second = +parts[3];
          if (first <= 12 && 12 < second && second <= 31) { month_first++; continue; }
          if (first <= 12 && second <= 12) continue;
        }
      }
      if (read_date(cell) !== null) certain++;
    }
    return month_first > certain;
  }

  // Stretches of 7 days or more between the first and last day with no rows.
  function find_gaps(days) {
    const numbers = [...new Set(days)].sort().map(day_number);
    const gaps = [];
    for (let i = 1; i < numbers.length; i++) {
      if (numbers[i] - numbers[i - 1] > GAP_DAYS) gaps.push([iso(numbers[i - 1] + 1), iso(numbers[i] - 1)]);
    }
    return gaps;
  }

  // Past sales cannot be. One day of room, as clocks may be set differently.
  function in_future(day) {
    const now = new Date();
    const today = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate()) / DAY;
    return day_number(day) > today + 1;
  }

  // ---------------------------------------------------------------- one row

  // { values: [day, units, price or null] }, or { reason } it cannot be used.
  function read_row(row, columns) {
    const money = columns.price !== null ? "price" : "revenue";
    const cells = [columns.date, columns.units, columns[money]].map((i) => row[i] ?? null);
    if (cells.some(is_empty)) return { reason: MISSING };
    const day = read_date(cells[0]);
    if (day === null) return { reason: BAD_DATE };
    if (in_future(day)) return { reason: FUTURE };
    if (!row.slice(columns.count).every(is_empty)) {
      return { reason: TOO_MANY }; // such as 1,200 without quotation marks
    }
    const units = read_number(cells[1]), amount = read_number(cells[2]);
    if (units === null || amount === null) return { reason: NOT_A_NUMBER };
    if (units < 0 || amount < 0) return { reason: NEGATIVE };
    const price = money === "price" ? amount : units ? amount / units : null;
    if (Math.max(units, amount, price || 0) > LARGEST) return { reason: TOO_LARGE };
    return { values: [day, units, price] };
  }

  // ---------------------------------------------------------------- the file

  const month_name = (day) => `${MONTH_NAMES[+day.slice(5, 7) - 1]} ${+day.slice(0, 4)}`;

  const first_and_last = (rows) =>
    rows.reduce(([first, last], [day]) => [day < first ? day : first, day > last ? day : last],
      [rows[0][0], rows[0][0]]);

  // Month totals, in order. rows are [day, units, price].
  function month_totals(rows, lost_days) {
    const lost = new Set(lost_days.map((day) => day.slice(0, 7)));
    const [first, last] = first_and_last(rows);
    const totals = new Map(); // "2026-01" -> [units, rows]
    for (const [day, units] of rows) {
      const key = day.slice(0, 7);
      const [total, count] = totals.get(key) ?? [0, 0];
      totals.set(key, [total + units, count + 1]);
    }
    return [...totals.keys()].sort().map((key) => {
      const [units, count] = totals.get(key);
      const start = key + "-01";
      const [year, month] = key.split("-").map(Number);
      const length = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][month - 1];
      const leap = month === 2 && real_day(year, 2, 29) ? 1 : 0;
      const end = `${key}-${length + leap}`;
      return {
        name: month_name(start),
        units,
        rows: count,
        full: first <= start && last >= end, // the file starts before and ends after it
        lost_rows: lost.has(key), // some of its rows were left out: may be too low
      };
    });
  }

  // The Monday of a day's week, as a day number. Day 0 was a Thursday.
  const monday = (day) => {
    const number = day_number(day);
    return number - ((((number + 3) % 7) + 7) % 7);
  };

  // Full Monday-to-Sunday weeks that lost no rows and touch no gap, in order.
  // Free and zero-sale rows are left out: they say nothing about price.
  function full_weeks(rows, lost_days, gaps) {
    const [first, last] = first_and_last(rows);
    // The weeks at the two ends of a gap have only some of their days. The ones
    // in between have no rows, so they are not here anyway.
    const lost = new Set([...lost_days, ...gaps.flat()].map(monday));
    const totals = new Map(); // Monday -> [units, money]
    for (const [day, units, price] of rows) {
      if (units > 0 && price) {
        const start = monday(day);
        const [total, money] = totals.get(start) ?? [0, 0];
        totals.set(start, [total + units, money + units * price]);
      }
    }
    return [...totals.keys()]
      .sort((a, b) => a - b)
      .filter((start) => day_number(first) <= start && day_number(last) >= start + 6 && !lost.has(start))
      .map((start) => {
        const [units, money] = totals.get(start);
        // number: weeks since the first one, so a gap in the file stays a gap.
        return { number: (start - monday(first)) / 7, units, price: money / units };
      });
  }

  // What was found in a file. If problem is set, nothing is filled in.
  const report_of = (found) => ({
    problem: null,
    rows_read: 0,
    rows_used: 0,
    left_out: {}, // reason -> how many rows
    months: [],
    months_missing_rows: [],
    unknown_day: 0, // rows left out that could belong to any month
    gaps: [], // [first day, last day] of each long stretch with no rows
    repeats_kept: 0, // identical rows, kept as there is no receipt number
    weeks: [], // full weeks with no lost rows or gap, for the price response
    price_low: null, // as written in the file, VAT and all
    price_high: null,
    ...found,
  });
  const problem = (text) => report_of({ problem: text });

  // Check a CSV or Excel file. data is a Uint8Array; filename is only used to
  // tell which kind it is.
  async function read_sales(filename, data) {
    const kind = filename.toLowerCase();
    if (!kind.endsWith(".csv") && !kind.endsWith(".xlsx")) {
      return problem("Please upload a CSV or Excel (.xlsx) file.");
    }
    if (!data.length) return problem("This file is empty.");
    let table, open_quote = false;
    try {
      if (kind.endsWith(".xlsx")) table = await lab.xlsx_table(data);
      else ({ rows: table, open_quote } = csv_table(data));
    } catch {
      return problem("This file could not be opened. Please save it again as CSV or .xlsx.");
    }
    if (open_quote) {
      return problem(
        "A quotation mark in this file is opened but never closed, so the rows " +
          "after it cannot be told apart. Please remove it and upload the file again.",
      );
    }

    table = table.filter((row) => !row.every(is_empty));
    if (!table.length) return problem("This file is empty.");
    const { found: columns, problem: missing } = find_columns(table[0]);
    if (missing) return problem(missing);
    if (table.length === 1) return problem("This file has column names but no rows.");

    const where = columns.date;
    if (looks_month_first(table.slice(1).filter((row) => where < row.length).map((row) => row[where]))) {
      return problem(
        "The dates in this file look American, with the month first, such as " +
          "01/13/2026. This app reads the day first, so it would put many sales in " +
          "the wrong month. Please write the dates like 13/01/2026 or 2026-01-13 " +
          "and upload the file again.",
      );
    }

    const used = [], left_out = {}, seen = new Set(), lost_days = [];
    let unknown_day = 0, repeats_kept = 0;
    for (const row of table.slice(1)) {
      // Date and time cells from Excel are compared with their time of day.
      const whole_row = row.map((cell) =>
        strip(typeof cell === "object" && cell !== null ? JSON.stringify(cell) : String(cell ?? "")));
      const key = JSON.stringify(whole_row);
      const repeated = seen.has(key);
      seen.add(key);
      // Without a receipt number, two real sales can look exactly the same.
      const has_receipt = columns.receipt !== null && Boolean(whole_row[columns.receipt]);
      const { values, reason } = repeated && has_receipt ? { reason: REPEATED } : read_row(row, columns);
      if (!reason) {
        used.push(values);
        if (repeated) repeats_kept++;
        continue;
      }
      left_out[reason] = (left_out[reason] ?? 0) + 1;
      // A repeat adds nothing to a month; other lost rows make it too low.
      if (reason !== REPEATED) {
        const day = read_date(row[columns.date] ?? null);
        if (day === null || in_future(day)) unknown_day++;
        else lost_days.push(day);
      }
    }

    const counts = {
      rows_read: table.length - 1,
      rows_used: used.length,
      left_out,
      unknown_day,
      repeats_kept,
    };
    if (!used.length) return report_of({ problem: "No row could be used.", ...counts });

    const months = month_totals(used, lost_days);
    const gaps = find_gaps([...used.map(([day]) => day), ...lost_days]);
    let price_low = null, price_high = null;
    for (const [, units, price] of used) {
      if (units > 0 && price) {
        if (price_low === null || price < price_low) price_low = price;
        if (price_high === null || price > price_high) price_high = price;
      }
    }
    return report_of({
      months,
      months_missing_rows: months.filter((m) => m.lost_rows).map((m) => m.name),
      weeks: full_weeks(used, lost_days, gaps),
      gaps,
      price_low,
      price_high,
      ...counts,
    });
  }

  // ---------------------------------------------------------------- what it gives

  // A half goes to the even number, as Python rounds.
  function to_even(value) {
    const down = Math.floor(value);
    if (value - down !== 0.5) return Math.round(value);
    return down % 2 === 0 ? down : down + 1;
  }

  // The numbers for the business that the file can fill in.
  function suggestions(report) {
    const totals = report.months.filter((m) => m.full).map((m) => m.units).sort((a, b) => a - b);
    if (report.problem || !totals.length) return {};
    const middle = totals.length >> 1;
    const normal = to_even(totals.length % 2 ? totals[middle] : (totals[middle - 1] + totals[middle]) / 2);
    if (normal <= 0) return {};
    const found = { units_sold: normal };
    if (totals.length >= MONTHS_FOR_QUIET_AND_BUSY) {
      found.quiet_units = to_even(totals[0]);
      found.busy_units = to_even(totals[totals.length - 1]);
    }
    return found;
  }

  // [lowest, highest] price without VAT, or null until it can be known.
  // level_prices: the prices that lasted, if the file's price response is used.
  // Then a one-day offer does not count as a price the file knows about.
  function price_range(report, includes_vat, level_prices = []) {
    if (report === null || includes_vat === null || report.price_low === null) return null;
    const prices = level_prices.length ? level_prices : [report.price_low, report.price_high];
    const low = prices.reduce((a, b) => Math.min(a, b));
    const high = prices.reduce((a, b) => Math.max(a, b));
    return [lab.net_price(low, includes_vat), lab.net_price(high, includes_vat)];
  }

  Object.assign(lab, { MONTHS_FOR_QUIET_AND_BUSY, GAP_DAYS, read_sales, suggestions, price_range, to_even });
})((globalThis.DecisionLab = globalThis.DecisionLab || {}));
