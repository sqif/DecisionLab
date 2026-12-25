"""Reading and checking the optional sales file (PLAN.md section 6).

The file is read from memory and never written anywhere. Nothing in it is
silently fixed: a row that cannot be used is left out, counted and reported.
"""

import calendar
import codecs
import csv
import io
import math
import re
import statistics
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from functools import lru_cache

import openpyxl

from decisionlab.checks import LARGEST
from decisionlab.engine import net_price
from decisionlab.price_response import SalesWeek

MONTHS_FOR_QUIET_AND_BUSY = 6
GAP_DAYS = 7  # this many days in a row with no row at all is worth a warning

# Dates written in numbers are read day first: "05/06/2026" is 5 June.
DATE_FORMATS = (
    "%Y-%m-%d",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%dT%H:%M:%S",
    "%Y/%m/%d",
    "%d %b %Y",
    "%d-%b-%Y",
    "%d %B %Y",
    "%d-%b-%y",
) + tuple(
    f"%d{mark}%m{mark}{year}{time}"
    for mark in "/-."
    for year in ("%Y", "%y")
    for time in ("", " %H:%M", " %H:%M:%S")
)

BAD_DATE = "unreadable date"
FUTURE = "date in the future"
MISSING = "missing value"
NOT_A_NUMBER = "not a number"
NEGATIVE = "negative value"
TOO_LARGE = "number too large"
TOO_MANY = "more values than columns"
REPEATED = "repeated row"

# A column with one of these names, on its own or followed by "number", "no",
# "id" or "#", holds receipt numbers.
RECEIPT_NAMES = ("receipt", "invoice", "order", "transaction", "bill")
RECEIPT_ENDINGS = ("", " number", " no", " no.", " id", " #")


@dataclass(frozen=True)
class SalesMonth:
    name: str  # "January 2026"
    units: float
    rows: int
    full: bool  # the file starts before it (or on its 1st) and ends after it
    lost_rows: bool = False  # some of its rows were left out: may be too low


@dataclass(frozen=True)
class SalesReport:
    """What was found in a file. If problem is set, nothing is filled in."""

    problem: str | None = None
    rows_read: int = 0
    rows_used: int = 0
    left_out: dict = field(default_factory=dict)  # reason -> how many rows
    months: tuple = ()
    months_missing_rows: list = field(default_factory=list)
    unknown_day: int = 0  # rows left out that could belong to any month
    gaps: tuple = ()  # (first day, last day) of each long stretch with no rows
    repeats_kept: int = 0  # identical rows, kept as there is no receipt number
    weeks: tuple = ()  # full weeks with no lost rows or gap, for the price response
    price_low: float | None = None  # as written in the file, VAT and all
    price_high: float | None = None


# ---------------------------------------------------------------- the table


class _OpenQuote(Exception):
    """A quotation mark that is never closed swallows every row after it."""


def _csv_table(data):
    if data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        text = data.decode("utf-16")  # Excel's "Unicode Text"
    else:
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            # What Excel on Windows often saves. A strange letter in a note does
            # not matter; one in a number is reported as "not a number".
            text = data.decode("cp1252", errors="replace")
    first_line = text.split("\n", 1)[0]
    delimiter = max(",;\t", key=first_line.count)
    try:
        for _ in csv.reader(io.StringIO(text), delimiter=delimiter, strict=True):
            pass
    except csv.Error as error:
        if "unexpected end of data" in str(error):
            raise _OpenQuote from error
    return list(csv.reader(io.StringIO(text), delimiter=delimiter))


def _excel_table(data):
    book = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    sheet = book.worksheets[0]
    sheet.reset_dimensions()  # some programs record the wrong size
    return [list(row) for row in sheet.iter_rows(values_only=True)]


def _is_empty(cell):
    return cell is None or (isinstance(cell, str) and not cell.strip())


def _heading(cell):
    """"Units_Sold (AED)" -> "units sold"."""
    text = str(cell or "").lower().replace("(aed)", "").replace("_", " ")
    return " ".join(text.split())


def _columns(headings):
    """Where each needed column is, or a message naming what is missing."""
    names = [_heading(cell) for cell in headings]

    def find(*accepted):
        return next((i for i, name in enumerate(names) if name in accepted), None)

    found = {
        "date": find("date"),
        "units": find("units sold", "units"),
        "price": find("price"),
        "revenue": find("revenue"),
        "receipt": find(*(n + end for n in RECEIPT_NAMES for end in RECEIPT_ENDINGS)),
    }
    missing = []
    if found["date"] is None:
        missing.append("date")
    if found["units"] is None:
        missing.append("units sold")
    if found["price"] is None and found["revenue"] is None:
        missing.append("price or revenue")
    if missing:
        return None, (
            f"The file is missing a column: {', '.join(missing)}. The first line "
            "must name the columns: date, units sold, and price or revenue."
        )
    found["count"] = len(names)
    return found, None


# ---------------------------------------------------------------- one row


def _shape(text):
    """"31/01/2026" -> "9/9/9" and "31 Jan 2026" -> "9 a 9"."""
    return re.sub(r"\d+", "9", re.sub(r"[^\W\d_]+", "a", " ".join(text.split())))


@lru_cache(maxsize=1000)
def _formats_for(shape):
    """The few date formats worth trying. Trying them all is very slow."""
    today = datetime(2026, 1, 31)
    return [f for f in DATE_FORMATS if _shape(today.strftime(f)) == shape]


@lru_cache(maxsize=10_000)
def _written_date(text):
    for pattern in _formats_for(_shape(text)):
        try:
            return datetime.strptime(text.strip(), pattern).date()
        except ValueError:
            pass
    return None


def _date(cell):
    if isinstance(cell, datetime):
        return cell.date()
    if isinstance(cell, date):
        return cell
    return _written_date(cell) if isinstance(cell, str) else None


def _number(cell):
    if isinstance(cell, bool):
        return None
    if isinstance(cell, str):
        cell = cell.strip()
        if re.fullmatch(r"-?\d{1,3}(,\d{3})+(\.\d+)?", cell):  # 1,200
            cell = cell.replace(",", "")
    try:
        value = float(cell)
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) else None


def _looks_month_first(cells):
    """Whether more dates make sense only month first than only day first.

    01/13/2026 can only be month first. 01/05/2026 could be either, so it does
    not count. Every other readable date is certain.
    """
    month_first = certain = 0
    for cell in cells:
        if isinstance(cell, str):
            parts = re.match(r"\s*(\d{1,2})([/.-])(\d{1,2})\2(\d{4}|\d{2})(?!\d)", cell)
            if parts:
                first, second = int(parts[1]), int(parts[3])
                if first <= 12 < second <= 31:
                    month_first += 1
                    continue
                if first <= 12 and second <= 12:
                    continue
        certain += _date(cell) is not None
    return month_first > certain


def _gaps(days):
    """Stretches of 7 days or more between the first and last day with no rows."""
    days = sorted(set(days))
    return tuple(
        (before + timedelta(1), after - timedelta(1))
        for before, after in zip(days, days[1:])
        if (after - before).days > GAP_DAYS
    )


def _in_future(day):
    """Past sales cannot be. One day of room, as the app may run elsewhere."""
    return day > date.today() + timedelta(1)


def _read_row(row, columns):
    """((day, units, price or None), None), or (None, why it cannot be used)."""
    money = "price" if columns["price"] is not None else "revenue"
    cells = [
        row[i] if i < len(row) else None
        for i in (columns["date"], columns["units"], columns[money])
    ]
    if any(_is_empty(cell) for cell in cells):
        return None, MISSING
    day = _date(cells[0])
    if day is None:
        return None, BAD_DATE
    if _in_future(day):
        return None, FUTURE
    if not all(_is_empty(cell) for cell in row[columns["count"] :]):
        return None, TOO_MANY  # such as 1,200 without quotation marks
    units, amount = _number(cells[1]), _number(cells[2])
    if units is None or amount is None:
        return None, NOT_A_NUMBER
    if units < 0 or amount < 0:
        return None, NEGATIVE
    if money == "price":
        price = amount
    else:
        price = amount / units if units else None
    if max(units, amount, price or 0) > LARGEST:
        return None, TOO_LARGE
    return (day, units, price), None


# ---------------------------------------------------------------- the file


def _months(rows, lost_days):
    """Month totals, in order. rows are (day, units, price)."""
    lost = {(day.year, day.month) for day in lost_days}
    first = min(day for day, _, _ in rows)
    last = max(day for day, _, _ in rows)
    totals = {}
    for day, units, _ in rows:
        total, count = totals.get((day.year, day.month), (0, 0))
        totals[day.year, day.month] = total + units, count + 1

    months = []
    for (year, month), (units, count) in sorted(totals.items()):
        start = date(year, month, 1)
        end = date(year, month, calendar.monthrange(year, month)[1])
        months.append(
            SalesMonth(
                _month_name(start),
                units,
                count,
                full=first <= start and last >= end,
                lost_rows=(year, month) in lost,
            )
        )
    return tuple(months)


def _weeks(rows, lost_days, gaps):
    """Full Monday-to-Sunday weeks that lost no rows and touch no gap, in order.

    Free and zero-sale rows are left out: they say nothing about price.
    """
    first = min(day for day, _, _ in rows)
    last = max(day for day, _, _ in rows)

    def monday(day):
        return day - timedelta(day.weekday())

    lost = {monday(day) for day in lost_days}
    # The weeks at the two ends of a gap have only some of their days. The ones
    # in between have no rows, so they are not here anyway.
    lost |= {monday(day) for gap in gaps for day in gap}
    totals = {}
    for day, units, price in rows:
        if units > 0 and price:
            total, money = totals.get(monday(day), (0, 0))
            totals[monday(day)] = total + units, money + units * price
    return tuple(
        SalesWeek((start - monday(first)).days // 7, units, money / units)
        for start, (units, money) in sorted(totals.items())
        if first <= start and last >= start + timedelta(6) and start not in lost
    )


def _month_name(day):
    return f"{calendar.month_name[day.month]} {day.year}"


def read_sales(filename, data):
    """Check a CSV or Excel file. filename is only used to tell which it is."""
    kind = filename.lower()
    if not kind.endswith((".csv", ".xlsx")):
        return SalesReport("Please upload a CSV or Excel (.xlsx) file.")
    if not data:
        return SalesReport("This file is empty.")
    try:
        table = _excel_table(data) if kind.endswith(".xlsx") else _csv_table(data)
    except _OpenQuote:
        return SalesReport(
            "A quotation mark in this file is opened but never closed, so the rows "
            "after it cannot be told apart. Please remove it and upload the file again."
        )
    except Exception:  # a damaged file can fail in many ways inside the readers
        return SalesReport(
            "This file could not be opened. Please save it again as CSV or .xlsx."
        )

    table = [row for row in table if not all(_is_empty(cell) for cell in row)]
    if not table:
        return SalesReport("This file is empty.")
    columns, problem = _columns(table[0])
    if problem:
        return SalesReport(problem)
    if len(table) == 1:
        return SalesReport("This file has column names but no rows.")

    where = columns["date"]
    if _looks_month_first(row[where] for row in table[1:] if where < len(row)):
        return SalesReport(
            "The dates in this file look American, with the month first, such as "
            "01/13/2026. This app reads the day first, so it would put many sales in "
            "the wrong month. Please write the dates like 13/01/2026 or 2026-01-13 "
            "and upload the file again."
        )

    used, left_out, seen, lost_days = [], {}, set(), []
    unknown_day = repeats_kept = 0
    for row in table[1:]:
        whole_row = tuple(str(cell if cell is not None else "").strip() for cell in row)
        repeated = whole_row in seen
        seen.add(whole_row)
        # Without a receipt number, two real sales can look exactly the same.
        receipt = columns["receipt"]
        has_receipt = receipt is not None and receipt < len(row) and whole_row[receipt]
        if repeated and has_receipt:
            values, reason = None, REPEATED
        else:
            values, reason = _read_row(row, columns)
        if reason is None:
            used.append(values)
            repeats_kept += repeated
            continue
        left_out[reason] = left_out.get(reason, 0) + 1
        # A repeat adds nothing to a month; other lost rows make it too low.
        if reason != REPEATED:
            day = _date(row[columns["date"]]) if columns["date"] < len(row) else None
            if day is None or _in_future(day):
                unknown_day += 1
            else:
                lost_days.append(day)

    counts = dict(
        rows_read=len(table) - 1,
        rows_used=len(used),
        left_out=left_out,
        unknown_day=unknown_day,
        repeats_kept=repeats_kept,
    )
    if not used:
        return SalesReport("No row could be used.", **counts)

    months = _months(used, lost_days)
    gaps = _gaps([day for day, _, _ in used] + lost_days)
    prices = [price for _, units, price in used if units > 0 and price]
    return SalesReport(
        months=months,
        months_missing_rows=[month.name for month in months if month.lost_rows],
        weeks=_weeks(used, lost_days, gaps),
        gaps=gaps,
        price_low=min(prices, default=None),
        price_high=max(prices, default=None),
        **counts,
    )


# ---------------------------------------------------------------- what it gives


def suggestions(report):
    """The Business fields the file can fill in (section 6)."""
    totals = [month.units for month in report.months if month.full]
    if report.problem or not totals:
        return {}
    normal = round(statistics.median(totals))
    if normal <= 0:
        return {}
    found = {"units_sold": normal}
    if len(totals) >= MONTHS_FOR_QUIET_AND_BUSY:
        found["quiet_units"] = round(min(totals))
        found["busy_units"] = round(max(totals))
    return found


def price_range(report, includes_vat, level_prices=()):
    """(lowest, highest) price without VAT, or None until it can be known.

    level_prices: the prices that lasted, if the file's price response is used.
    Then a one-day offer does not count as a price the file knows about.
    """
    if report is None or includes_vat is None or report.price_low is None:
        return None
    prices = level_prices or (report.price_low, report.price_high)
    return (
        net_price(min(prices), includes_vat),
        net_price(max(prices), includes_vat),
    )
