"""Reading and checking the optional sales file (PLAN.md section 6).

All data here is made up.
"""

import io
from datetime import date, datetime, timedelta

import openpyxl
import pytest

from decisionlab.salesfile import price_range, read_sales, suggestions


def csv(*lines, header="date,units sold,price"):
    return "\n".join([header, *lines]).encode("utf-8")


def read(*lines, **options):
    return read_sales("sales.csv", csv(*lines, **options))


def daily(start, end, units, price=21):
    """One line a day from start to end, both included."""
    days = (end - start).days + 1
    return [f"{start + timedelta(n)},{units},{price}" for n in range(days)]


def months_of(*units_per_day):
    """Full months of 2026 from January, with the same sales every day."""
    lines = []
    for month, units in enumerate(units_per_day, start=1):
        first = date(2026, month, 1)
        last = date(2026, month + 1, 1) - timedelta(1)
        lines += daily(first, last, units)
    return lines


# ------------------------------------------------- what it fills in


def test_months_are_added_up_and_the_middle_one_is_normal():
    # Jan 31x10=310, Feb 28x20=560, Mar 31x30=930. Middle month = 560.
    report = read(*months_of(10, 20, 30))
    assert [month.units for month in report.months] == [310, 560, 930]
    assert suggestions(report) == {"units_sold": 560}


def test_quiet_and_busy_need_six_full_months():
    # 310, 560, 930, 1200, 1550, 1800. Middle of 930 and 1200 = 1065.
    report = read(*months_of(10, 20, 30, 40, 50, 60))
    assert suggestions(report) == {
        "units_sold": 1065,
        "quiet_units": 310,
        "busy_units": 1800,
    }


def test_part_months_at_either_end_are_not_counted():
    lines = (
        daily(date(2026, 1, 15), date(2026, 1, 31), 99)
        + daily(date(2026, 2, 1), date(2026, 2, 28), 10)
        + daily(date(2026, 3, 1), date(2026, 3, 10), 99)
    )
    report = read(*lines)
    assert [month.full for month in report.months] == [False, True, False]
    assert suggestions(report) == {"units_sold": 280}


def test_no_full_month_fills_nothing():
    report = read(*daily(date(2026, 1, 5), date(2026, 1, 20), 10))
    assert report.problem is None
    assert suggestions(report) == {}


def test_a_month_of_no_sales_fills_nothing():
    # 0 is not a usable "normal month".
    report = read(*months_of(0))
    assert suggestions(report) == {}


def test_a_middle_month_with_no_rows_is_not_counted():
    lines = daily(date(2026, 1, 1), date(2026, 1, 31), 10) + daily(
        date(2026, 3, 1), date(2026, 3, 31), 20
    )
    report = read(*lines)
    assert [month.name for month in report.months] == ["January 2026", "March 2026"]


# ------------------------------------------------- columns and formats


def test_revenue_gives_the_price():
    report = read("2026-01-05,10,210", "2026-01-06,4,92", header="date,units,revenue")
    assert (report.price_low, report.price_high) == (21, 23)


def test_headings_can_have_capitals_underscores_and_aed():
    report = read("2026-01-05,10,21", header="Date,Units_Sold,Price (AED)")
    assert report.problem is None
    assert report.rows_used == 1


def test_other_columns_are_ignored_and_semicolons_work():
    report = read("2026-01-05;x;10;21", header="date;note;units sold;price")
    assert report.rows_used == 1


@pytest.mark.parametrize(
    "text",
    [
        "2026-01-31",
        "2026/01/31",
        "2026-01-31 14:30:00",
        "31 Jan 2026",
        "31-Jan-2026",
        "31-Jan-26",
        "31 January 2026",
    ],
)
def test_dates_that_can_only_mean_one_day_are_read(text):
    report = read(f"{text},10,21")
    assert [month.name for month in report.months] == ["January 2026"]


@pytest.mark.parametrize(
    "text",
    [
        "05/06/2026",
        "5/6/2026",
        "05-06-2026",
        "05.06.2026",
        "05/06/26",
        "05/06/2026 14:30",
        "05/06/2026 14:30:00",
    ],
)
def test_dates_in_numbers_are_read_day_first(text):
    # The owner's decision: 05/06/2026 is 5 June, not 6 May.
    report = read(f"{text},10,21")
    assert [month.name for month in report.months] == ["June 2026"]


@pytest.mark.parametrize("text", ["06/25/2026", "30/02/2026", "46053", "soon"])
def test_dates_that_are_not_real_days_are_left_out(text):
    report = read(f"{text},10,21", "2026-01-05,10,21")
    assert report.rows_used == 1
    assert report.left_out == {"unreadable date": 1}


def test_thousands_separators_are_read():
    report = read('2026-01-05,"1,200",21')
    assert report.months[0].units == 1200


def test_excel_files_are_read():
    book = openpyxl.Workbook()
    book.active.append(["date", "units sold", "price"])
    book.active.append([datetime(2026, 1, 5), 10, 21])
    book.active.append(["2026-01-06", 12, 22.5])
    stream = io.BytesIO()
    book.save(stream)
    report = read_sales("Sales.XLSX", stream.getvalue())
    assert report.rows_used == 2
    assert report.months[0].units == 22
    assert (report.price_low, report.price_high) == (21, 22.5)


def test_a_windows_csv_is_read():
    data = "date,units sold,price,note\n2026-01-05,10,21,café".encode("cp1252")
    assert read_sales("a.csv", data).rows_used == 1


# ------------------------------------------------- rows left out, with reasons


@pytest.mark.parametrize(
    "line, reason",
    [
        ("2026-01-06,,21", "missing value"),
        ("2026-01-06,10,", "missing value"),
        (",10,21", "missing value"),
        ("2026-01-06,ten,21", "not a number"),
        ("2026-01-06,nan,21", "not a number"),
        ("2026-01-06,10,AED 21", "not a number"),
        ("2026-01-06,-1,21", "negative value"),
        ("2026-01-06,10,-21", "negative value"),
        ("2026-01-05,10,21", "repeated row"),
    ],
)
def test_bad_rows_are_left_out_and_counted(line, reason):
    report = read("2026-01-05,10,21", line)
    assert report.problem is None
    assert (report.rows_read, report.rows_used) == (2, 1)
    assert report.left_out == {reason: 1}


def test_rows_that_differ_in_another_column_are_not_repeats():
    header = "date,units sold,price,receipt"
    report = read("2026-01-05,1,21,A1", "2026-01-05,1,21,A2", header=header)
    assert report.rows_used == 2


def test_blank_lines_are_not_rows():
    report = read("2026-01-05,10,21", ",,", "")
    assert report.rows_read == 1
    assert report.left_out == {}


def test_months_that_lost_rows_are_named():
    report = read(*months_of(10, 20), "2026-02-03,,21")
    assert report.months_missing_rows == ["February 2026"]


def test_free_or_closed_days_do_not_set_the_price_range():
    report = read("2026-01-05,10,21", "2026-01-06,0,99", "2026-01-07,5,0")
    assert (report.price_low, report.price_high) == (21, 21)
    assert report.rows_used == 3


# ------------------------------------------------- files that cannot be used


@pytest.mark.parametrize(
    "name, data, words",
    [
        ("a.csv", b"", "empty"),
        ("a.csv", b"date,units sold,price\n", "no rows"),
        ("a.csv", b"day,sold,price\n1,2,3", "date, units sold"),
        ("a.csv", b"date,units sold\n2026-01-05,2", "price or revenue"),
        ("a.csv", b"date,units sold,price\nx,y,z", "No row could be used"),
        ("a.xlsx", b"not a spreadsheet", "could not be opened"),
        ("a.pdf", b"%PDF", "CSV or Excel"),
    ],
)
def test_a_file_that_cannot_be_used_says_why(name, data, words):
    report = read_sales(name, data)
    assert words in report.problem
    assert suggestions(report) == {}


def test_when_no_row_can_be_used_the_reasons_are_still_counted():
    report = read("x,1,2")
    assert report.left_out == {"unreadable date": 1}


# ------------------------------------------------- prices and VAT


def test_the_price_range_is_given_without_vat():
    report = read("2026-01-05,10,21", "2026-01-06,10,23.1")
    assert price_range(report, includes_vat=True) == pytest.approx((20, 22))
    assert price_range(report, includes_vat=False) == pytest.approx((21, 23.1))


def test_no_price_range_until_vat_is_answered():
    assert price_range(read("2026-01-05,10,21"), includes_vat=None) is None
    assert price_range(None, includes_vat=True) is None
