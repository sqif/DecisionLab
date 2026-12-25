"""Reading and checking the optional sales file (PLAN.md section 6).

All data here is made up.
"""

import io
import time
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
    ],
)
def test_bad_rows_are_left_out_and_counted(line, reason):
    report = read("2026-01-05,10,21", line)
    assert report.problem is None
    assert (report.rows_read, report.rows_used) == (2, 1)
    assert report.left_out == {reason: 1}


@pytest.mark.parametrize(
    "heading", ["receipt", "Receipt Number", "receipt_no", "Invoice No.", "Order ID"]
)
def test_identical_rows_are_removed_when_they_have_a_receipt_number(heading):
    header = f"date,units sold,price,{heading}"
    report = read("2026-01-05,1,21,A1", "2026-01-05,1,21,A1", header=header)
    assert report.rows_used == 1
    assert report.left_out == {"repeated row": 1}
    assert report.repeats_kept == 0


def test_identical_rows_are_kept_and_counted_without_receipt_numbers():
    # Two people can each buy one coffee on the same day.
    report = read(*["2026-01-05,1,21"] * 3)
    assert report.rows_used == 3
    assert report.left_out == {}
    assert report.repeats_kept == 2
    assert report.months[0].units == 3


def test_an_empty_receipt_number_does_not_prove_a_copy():
    header = "date,units sold,price,receipt"
    report = read(*["2026-01-05,1,21,"] * 2, header=header)
    assert (report.rows_used, report.repeats_kept) == (2, 1)


def test_rows_with_different_receipt_numbers_are_not_repeats():
    header = "date,units sold,price,receipt"
    report = read("2026-01-05,1,21,A1", "2026-01-05,1,21,A2", header=header)
    assert (report.rows_used, report.repeats_kept) == (2, 0)


def test_blank_lines_are_not_rows():
    report = read("2026-01-05,10,21", ",,", "")
    assert report.rows_read == 1
    assert report.left_out == {}


def test_a_month_that_lost_rows_is_named_and_still_counts():
    # The owner's decision. Jan 310, Feb 560 (lost a row), Mar 930: middle 560.
    report = read(*months_of(10, 20, 30), "2026-02-03,,21")
    assert report.months_missing_rows == ["February 2026"]
    assert [month.lost_rows for month in report.months] == [False, True, False]
    assert suggestions(report) == {"units_sold": 560}


def test_a_month_that_lost_rows_counts_towards_the_six():
    # It can even be the quiet month, which is why the page warns about it.
    report = read(*months_of(10, 20, 30, 40, 50, 60), "2026-01-03,-1,21")
    assert suggestions(report)["quiet_units"] == 310


def test_a_copy_that_is_removed_does_not_spoil_its_month():
    header = "date,units sold,price,receipt"
    lines = [f"{line},{n}" for n, line in enumerate(months_of(10))]
    report = read(*lines, lines[0], header=header)
    assert report.months_missing_rows == []
    assert suggestions(report) == {"units_sold": 310}


def test_lost_rows_without_a_readable_date_are_counted():
    # Nobody can tell which month these belong to.
    report = read(*months_of(10), "soon,5,21", ",5,21", "2026-01-03,,21")
    assert report.unknown_day == 2


# ------------------------------------------------- weeks, for the price response


def test_sales_are_added_up_in_full_weeks_from_monday_to_sunday():
    # 1 Jan 2026 is a Thursday, so the first full week starts on Monday 5 Jan.
    report = read(*daily(date(2026, 1, 1), date(2026, 1, 20), 10))
    assert [(week.number, week.units) for week in report.weeks] == [(1, 70), (2, 70)]


def test_the_price_of_a_week_is_the_average_paid():
    # 60 at AED 20 and 10 at AED 27: (1,200 + 270) / 70 = 21.
    lines = daily(date(2026, 1, 5), date(2026, 1, 10), 10, 20) + ["2026-01-11,10,27"]
    week = read(*lines).weeks[0]
    assert (week.units, week.price) == (70, 21)


def test_free_sales_are_not_part_of_a_week():
    lines = daily(date(2026, 1, 5), date(2026, 1, 11), 10, 20) + ["2026-01-06,99,0"]
    week = read(*lines).weeks[0]
    assert (week.units, week.price) == (70, 20)


def test_a_week_that_lost_rows_is_skipped_and_leaves_a_gap():
    lines = daily(date(2026, 1, 5), date(2026, 1, 25), 10)
    report = read(*lines, "2026-01-14,,21")
    assert [week.number for week in report.weeks] == [0, 2]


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


def test_prices_that_lasted_replace_the_range_when_given():
    # One day at AED 10 does not tell how customers react to AED 10.
    report = read("2026-01-05,10,10", "2026-01-06,10,24")
    assert price_range(report, False, level_prices=(20, 22, 24)) == (20, 24)


def test_no_price_range_until_vat_is_answered():
    assert price_range(read("2026-01-05,10,21"), includes_vat=None) is None
    assert price_range(None, includes_vat=True) is None


# ------------------------------------------------- step 9: trying to break it


def test_a_long_file_is_read_quickly():
    # Every date used to be tried against 27 patterns. 292,000 rows took minutes.
    lines = [f"{date(2025, 1, 1) + timedelta(n % 365):%d/%m/%Y},1,21" for n in range(20_000)]
    start = time.perf_counter()
    assert read(*lines).rows_used == 20_000
    assert time.perf_counter() - start < 5


def test_a_number_split_by_a_comma_is_left_out_not_misread():
    # 1,200 without quotes makes two cells: it was read as 1 unit at AED 200.
    report = read("2026-01-05,10,21", "2026-01-06,1,200,21")
    assert report.left_out == {"more values than columns": 1}
    assert report.price_high == 21
    assert report.months_missing_rows == ["January 2026"]


def test_empty_cells_after_the_last_column_do_no_harm():
    assert read("2026-01-05,10,21,,").rows_used == 1


def test_a_quotation_mark_that_is_never_closed_is_reported():
    # Everything after it is swallowed into one cell, so rows vanish uncounted.
    report = read("2026-01-05,10,21", '2026-01-06,"10,21', *["2026-01-07,10,21"] * 50)
    assert "quotation mark" in report.problem


def test_dates_in_the_future_are_left_out():
    # One mistyped year would make the last, half-finished month look full.
    lines = daily(date(2026, 1, 1), date(2026, 2, 10), 10)
    report = read(*lines, "10/02/2926,10,21")
    assert report.left_out == {"date in the future": 1}
    assert report.unknown_day == 1
    assert [month.full for month in report.months] == [True, False]


def test_the_last_day_of_the_calendar_does_not_crash():
    assert read("2026-01-05,10,21", "31/12/9999,10,21").rows_used == 1


@pytest.mark.parametrize("line", ["2026-01-06,1e308,21", "2026-01-06,10,1e200"])
def test_absurdly_large_numbers_are_left_out(line):
    assert read("2026-01-05,10,21", *[line] * 3).left_out == {"number too large": 3}


def test_a_price_worked_out_from_almost_no_units_is_left_out():
    report = read("2026-01-05,1e-300,21", header="date,units,revenue")
    assert report.left_out == {"number too large": 1}


def test_a_unicode_text_file_from_excel_is_read():
    data = csv("2026-01-05,10,21").decode().encode("utf-16")
    assert read_sales("a.csv", data).rows_used == 1


def test_a_strange_letter_in_a_note_does_not_stop_the_file():
    data = b"date,units sold,price,note\n2026-01-05,10,21,\x81\x8d"
    assert read_sales("a.csv", data).rows_used == 1


# ------------------------------------------------- after step 9: owner's decisions


def test_american_dates_stop_the_file():
    days = [date(2026, 1, 1) + timedelta(n) for n in range(60)]
    report = read(*[f"{day:%m/%d/%Y},10,21" for day in days])
    assert "month first" in report.problem
    assert suggestions(report) == {}


def test_american_dates_with_times_stop_the_file_too():
    assert "month first" in read("1/13/26 09:30,10,21", "1/14/26 09:30,10,21").problem


def test_one_mistyped_date_does_not_make_a_file_american():
    days = [date(2026, 1, 1) + timedelta(n) for n in range(60)]
    report = read(*[f"{day:%d/%m/%Y},10,21" for day in days], "02/28/2026,10,21")
    assert report.problem is None
    assert report.left_out == {"unreadable date": 1}


def test_dates_that_could_be_either_are_read_day_first():
    assert read("05/06/2026,10,21", "06/06/2026,10,21").months[0].name == "June 2026"


def test_seven_days_with_no_rows_is_a_gap_and_six_is_not():
    # 6 to 12 January is 7 days; 14 to 19 January is 6.
    report = read("2026-01-05,1,21", "2026-01-13,1,21", "2026-01-20,1,21")
    assert report.gaps == ((date(2026, 1, 6), date(2026, 1, 12)),)


def test_one_row_a_week_has_no_gaps():
    assert read(*[f"{date(2026, 1, 5) + timedelta(7 * n)},1,21" for n in range(9)]).gaps == ()


def test_a_row_left_out_is_not_a_missing_day():
    assert read("2026-01-05,1,21", "2026-01-09,,21", "2026-01-13,1,21").gaps == ()


def test_a_very_old_mistyped_date_shows_up_as_a_gap():
    report = read("1926-01-04,1,21", "2026-01-05,1,21")
    assert report.gaps == ((date(1926, 1, 5), date(2026, 1, 4)),)


def test_weeks_that_touch_a_gap_are_skipped_but_months_are_kept():
    # No rows from Wednesday 14 to Wednesday 21 January 2026 (8 days).
    lines = daily(date(2026, 1, 1), date(2026, 1, 13), 10) + daily(
        date(2026, 1, 22), date(2026, 2, 1), 10
    )
    report = read(*lines)
    # Mondays: 5 Jan is week 1. Weeks 2 and 3 touch the gap.
    assert [week.number for week in report.weeks] == [1, 4]
    assert suggestions(report) == {"units_sold": 230}  # 23 days of January


def test_a_shorter_break_does_not_skip_a_week():
    # Six days without rows, Tuesday 13 to Sunday 18 January.
    lines = daily(date(2026, 1, 5), date(2026, 1, 12), 10) + daily(
        date(2026, 1, 19), date(2026, 1, 25), 10
    )
    assert [week.number for week in read(*lines).weeks] == [0, 1, 2]
