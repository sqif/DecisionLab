"""The sales file must be read the same way in web/ as in the Python app.

The sample files and many made-up ones (tidy sales histories, files full of
mistakes, Excel files, damaged files) go through both. The same ones every
time. Needs Node; skipped without it.

Messages must be exactly the same, figures within 1 part in 1,000,000,000.
"""

import ast
import base64
import io
import json
import math
import random
import subprocess
import zipfile
from dataclasses import asdict
from datetime import date, datetime, time, timedelta
from pathlib import Path
from types import SimpleNamespace

import openpyxl
import pytest

from decisionlab import price_response
from decisionlab.checks import check_inputs
from decisionlab.form import fill_from_sales, from_data, response_from_data, undo_sales
from decisionlab.salesfile import (
    GAP_DAYS,
    MONTHS_FOR_QUIET_AND_BUSY,
    price_range,
    read_sales,
    suggestions,
)
from tests.test_web import NODE, ROOT, differences, make_case, to_json

pytestmark = pytest.mark.skipif(NODE is None, reason="Node is not installed")


def run_node(payload):
    finished = subprocess.run(
        [NODE, str(ROOT / "web" / "tests" / "run_sales.js")],
        input=json.dumps(to_json(payload), allow_nan=False),
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=600,
    )
    assert finished.returncode == 0, finished.stderr
    return json.loads(finished.stdout)


# ------------------------------------------------- made-up sales histories

DATE_STYLES = [
    "%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%y", "%Y/%m/%d", "%d %b %Y",
    "%d-%b-%y", "%d %B %Y", "%Y-%m-%d %H:%M", "%d/%m/%Y %H:%M:%S",
    "%Y-%m-%dT%H:%M:%S", "%m/%d/%Y",
]  # fmt: skip


def history(luck, long=False):
    """A CSV of daily sales: price changes, seasons, gaps and a few mistakes.

    long: enough clean weeks and price changes for a price estimate, usually.
    """
    first = date(2022, 1, 1) + timedelta(luck.randrange(700))
    days = luck.choice([20, 75, 200, 380, 500, 750])
    style = luck.choice(DATE_STYLES[:1] * 6 + DATE_STYLES)
    mark = luck.choice([",", ",", ";", "\t"])
    revenue = luck.random() < 0.25
    receipt = luck.random() < 0.25
    elasticity = luck.choice([-1.2, -2.5, -0.6, 0, 0.8])
    base = luck.choice([20, 21.5, 7.35, 150])
    prices = [
        round(base * luck.choice([1, 1.02, 1.05, 1.1, 0.9]), 2)
        for _ in range(luck.choice([1, 2, 4, 7]))
    ]
    held = luck.choice([3, 5, 9, 18])
    noise = luck.choice([0.01, 0.05, 0.2])
    season = luck.choice([0, 0.15])
    mistakes = luck.choice([0, 0, 0.005, 0.05])
    gap_at, gap = luck.randrange(days), luck.choice([0, 0, 6, 7, 12, 40])
    if long:
        days, mistakes = luck.choice([400, 500, 750]), 0
        held, noise = luck.choice([4, 5, 9]), luck.choice([0.01, 0.05])
        elasticity = luck.choice([-1.2, -2.5, -40])
        prices = [round(base * step, 2) for step in luck.sample([0.95, 1, 1.05, 1.1, 1.15], 4)]

    names = ["date", "units sold", "revenue" if revenue else "price"]
    lines = [mark.join(names + (["receipt"] if receipt else []))]
    for number in range(days):
        if gap_at <= number < gap_at + gap:
            continue
        day = first + timedelta(number)
        price = prices[number // 7 // held % len(prices)]
        units = round(
            130
            * (price / base) ** elasticity
            * (1 + season * math.sin(number / 58))
            * math.exp(luck.gauss(0, noise))
        )
        cells = [day.strftime(style), str(units), str(round(units * price, 2) if revenue else price)]
        if receipt:
            cells.append(f"R{number}")
        if luck.random() < mistakes:
            wrong = luck.choice(["", "closed", "-4", "1e13", "31/02/2024", "2999-01-01"])
            cells[luck.randrange(3)] = wrong
        lines.append(mark.join(cells))
        if luck.random() < mistakes:
            lines.append(lines[-1])
    return "\n".join(lines).encode()


# ------------------------------------------------- files full of odd things

ODD_CELLS = [
    "", " ", "2026-01-05", "2026-1-5", "05/06/2026", "5.6.26", "05-06-2026 14:30",
    "31 Jan 2026", "31 january 2026", "31-JAN-26", "31 Sept 2026", "29/02/2025",
    "29/02/2024", "13/13/2026", "01/13/2026", "2026/01/31 10:00", "2026-01-31 t",
    "2026-01-31 24:00", "2026-01-31 23:59:61", "2026-01-31t23:59:59", "1/1/69",
    "1/1/68", "0000-01-01", "31/12/9999", "1/1/0001", "  2026-01-05  ",
    "10", "21", "21.5", "0", "-0", "-1", "1,200", "12,00", "1,200.50", "+5", ".5",
    "5.", "1e3", "1E-3", "1_000", "1__0", "nan", "inf", "-Infinity", "0x10",
    "AED 21", "١٢", "१२.५", " 7 ", "\xa07\xa0", "\x1f8", "\ufeff9", "1e400",
    "1e12", "1000000000001", "1e-300", '"', '""', '"10"', '"1,200"', 'a"b',
    '"a"b', '"a\nb"', '"unclosed', "\r", "a\rb", "é€", "soon", "x" * 3,
]  # fmt: skip

HEADINGS = [
    "date", "Date", " DATE ", "units sold", "Units_Sold (AED)", "units", "price",
    "Price (AED)", "revenue", "receipt", "Invoice No.", "order_id", "bill #",
    "note", "", "dates",
]  # fmt: skip


def odd_file(luck):
    mark = luck.choice([",", ",", ";", "\t", "|"])
    if luck.random() < 0.7:
        heading = ["date", "units sold", luck.choice(["price", "revenue"])]
        heading += luck.sample(HEADINGS, luck.randrange(3))
        luck.shuffle(heading)
    else:
        heading = luck.sample(HEADINGS, luck.randint(1, 5))
    rows = [heading]
    for _ in range(luck.choice([0, 1, 3, 8, 30])):
        row = []
        for name in heading + [""]:
            plain = {"date": "2026-01-05", "price": "21", "revenue": "210"}
            usual = plain.get(name.strip().lower(), "10")
            row.append(usual if luck.random() < 0.7 else luck.choice(ODD_CELLS))
        if luck.random() < 0.8:
            row.pop()
        if luck.random() < 0.1:
            row = row[: luck.randrange(len(row) + 1)]
        rows.append(row)
        if luck.random() < 0.15:
            rows.append(list(row))
    text = luck.choice(["\n", "\n", "\r\n", "\r"]).join(mark.join(row) for row in rows)
    text += luck.choice(["", "\n", "\r\n", "\n\n"])
    encoding = luck.choice(["utf-8"] * 6 + ["utf-8-sig", "utf-16", "cp1252"])
    data = text.encode(encoding, errors="replace")
    if luck.random() < 0.05:
        data = data[: luck.randrange(len(data) + 1)] + bytes([luck.randrange(256)])
    return data


# ------------------------------------------------- Excel files

EXCEL_CELLS = [
    None, "", "  ", "2026-01-05", "05/06/2026", "01/13/2026", "10", "1,200", "ten",
    10, 0, -3, 21.5, 1e13, True, False, datetime(2026, 1, 5), datetime(2026, 3, 1, 23, 59),
    datetime(1900, 1, 15), datetime(2999, 1, 1), date(2026, 2, 28), time(12, 30),
    timedelta(days=2, hours=3), "=1+1", "#DIV/0!", "café & <b>", " 7 ",
]  # fmt: skip
NUMBER_FORMATS = [
    "General", "0.00", "dd/mm/yyyy", "d-mmm-yy", "[h]:mm:ss", '"AED" #,##0',
    "#,##0;[Red]-#,##0", "0%", "[$-409]d mmm yyyy", "h:mm",
]  # fmt: skip


def saved(book):
    stream = io.BytesIO()
    book.save(stream)
    return stream.getvalue()


def excel_file(luck):
    book = openpyxl.Workbook()
    book.epoch = luck.choice([book.epoch, book.epoch, datetime(1904, 1, 1)])
    sheet = book.active
    heading = ["date", "units sold", luck.choice(["price", "revenue"])]
    if luck.random() < 0.3:
        heading.append(luck.choice(["receipt", "note"]))
    sheet.append(heading)
    start = date(2025, 1, 1) + timedelta(luck.randrange(300))
    odd = luck.choice([0, 0.05, 0.4])
    for number in range(luck.choice([0, 3, 40, 200])):
        day = start + timedelta(number)
        row = [luck.choice([day, f"{day:%d/%m/%Y}", day]), 10 + number % 5, 21]
        row += ["R1"] * (len(heading) - 3)
        row = [luck.choice(EXCEL_CELLS) if luck.random() < odd else cell for cell in row]
        if luck.random() < odd / 4:
            row.append(luck.choice(EXCEL_CELLS))
        sheet.append(row)
    for row in sheet.iter_rows(min_row=2):
        for cell in row:
            if luck.random() < odd / 2 and not isinstance(cell.value, (date, time, timedelta)):
                cell.number_format = luck.choice(NUMBER_FORMATS)
    if luck.random() < 0.2:
        book.create_sheet("other").append(["ignored"])
    if luck.random() < 0.1:
        sheet.insert_rows(1, 2)
    return saved(book)


def by_hand(sheet_xml, *, shared="", prefix=""):
    """An .xlsx written the way other programs might: inline text, no positions."""
    p = f"{prefix}:" if prefix else ""
    ns = f'xmlns{":" + prefix if prefix else ""}="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    office = "http://schemas.openxmlformats.org/officeDocument/2006"
    package = "http://schemas.openxmlformats.org/package/2006"
    files = {
        "[Content_Types].xml": (
            f'<Types xmlns="{package}/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            + (
                '<Override PartName="/xl/sharedStrings.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"/>'
                if shared
                else ""
            )
            + "</Types>"
        ),
        "_rels/.rels": (
            f'<Relationships xmlns="{package}/relationships"><Relationship Id="rId1" '
            f'Type="{office}/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>'
        ),
        "xl/workbook.xml": (
            f'<{p}workbook {ns} xmlns:r="{office}/relationships"><{p}sheets>'
            f'<{p}sheet name="A" sheetId="1" r:id="rId1"/></{p}sheets></{p}workbook>'
        ),
        "xl/_rels/workbook.xml.rels": (
            f'<Relationships xmlns="{package}/relationships"><Relationship Id="rId1" '
            f'Type="{office}/relationships/worksheet" Target="/xl/worksheets/sheet1.xml"/></Relationships>'
        ),
        "xl/worksheets/sheet1.xml": f"<{p}worksheet {ns}>{sheet_xml}</{p}worksheet>",
    }
    if shared:
        files["xl/sharedStrings.xml"] = f"<{p}sst {ns}>{shared}</{p}sst>"
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_STORED) as archive:
        for name, text in files.items():
            archive.writestr(name, text)
    return stream.getvalue()


def hand_made_files():
    def text(value):
        return f'<c t="inlineStr"><is><t>{value}</t></is></c>'

    heading = "<row>" + text("date") + text("units sold") + text("price") + "</row>"
    day = text("2026-01-05")
    rows = (
        f"<row>{day}<c><v>10</v></c><c><v>2.15E1</v></c></row>"
        f'<row>{day}<c t="str"><f>A1</f><v>12</v></c><c><v>21</v></c></row>'
        f'<row>{day}<c t="e"><v>#N/A</v></c><c><v>21</v></c></row>'
        f'<row><c t="d"><v>2026-02-07T00:00:00</v></c><c><v>5</v></c><c><v>21</v></c></row>'
        f"<row>{day}<c><v></v></c><c><v>21</v></c></row>"
        f"<row>{day}<c><f>1+1</f></c><c><v>21</v></c></row>"
        f'<row r="12"><c r="A12" t="inlineStr"><is><r><t>2026-</t></r><r><t>01-06</t></r>'
        f'<rPh sb="0" eb="1"><t>x</t></rPh></is></c><c r="B12"><v>3</v></c>'
        f'<c r="C12"><v>21</v></c></row>'
    )
    plain = f"<sheetData>{heading}{rows}</sheetData>"
    shared = (
        "<si><t>date</t></si><si><t xml:space=\"preserve\">units </t></si>"
        "<si><r><t>pri</t></r><r><t>ce</t></r></si><si><t>05/01/2026</t></si>"
    )
    with_shared = (
        '<sheetData><row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c>'
        '<c r="C1" t="s"><v>2</v></c></row><row r="2"><c r="A2" t="s"><v>3</v></c>'
        '<c r="B2" t="b"><v>1</v></c><c r="C2"><v>21</v></c></row><row r="3">'
        '<c r="A3" t="s"><v>3</v></c><c r="B3"><v>4</v></c><c r="C3" s="0"/></row>'
        '<row r="4"/></sheetData>'
    )
    prefixed = plain.replace("</", "</x:").replace("<", "<x:").replace("<x:/x:", "</x:")
    good = by_hand(plain)
    return [
        ("inline.xlsx", good),
        ("shared.xlsx", by_hand(with_shared, shared=shared)),
        ("prefixed.xlsx", by_hand(prefixed, prefix="x")),
        ("cut short.xlsx", good[: len(good) // 2]),
        ("not a zip.xlsx", b"date,units sold,price\n2026-01-05,1,2"),
        ("broken number.xlsx", by_hand(plain.replace("<v>10</v>", "<v>ten</v>"))),
        ("no sheets.xlsx", by_hand("<sheetData></sheetData>")),
    ]


# ------------------------------------------------- what each side makes of a file


def app_notes():
    """The messages app.py shows about a file, taken from the app itself."""
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    wanted = {"month_use", "day_words", "gap_warning", "sales_file_section"}
    functions = [
        node
        for node in ast.parse(source).body
        if isinstance(node, ast.FunctionDef) and node.name in wanted
    ]
    code = compile(ast.Module(body=functions, type_ignores=[]), "app.py", "exec")

    def notes(report, response):
        shown, table = [], []
        st = SimpleNamespace(
            session_state={"sales": report, "price_response": response},
        )

        class Box:
            def __enter__(self):
                return self

            def __exit__(self, *error):
                return False

        st.expander = lambda label: Box()
        for kind in ("warning", "error", "info", "success"):
            setattr(st, kind, lambda text, kind=kind: shown.append([kind, text]))
        for quiet in ("subheader", "file_uploader", "caption", "table", "markdown", "write", "radio"):
            setattr(st, quiet, lambda *args, **options: None)

        def data_frame(rows, index, columns):
            table.extend([name, *row] for name, row in zip(index, rows))

        space = {
            "st": st,
            "pd": SimpleNamespace(DataFrame=data_frame),
            "suggestions": suggestions,
            "price_response": price_response,
            "GAP_DAYS": GAP_DAYS,
            "MONTHS_FOR_QUIET_AND_BUSY": MONTHS_FOR_QUIET_AND_BUSY,
            "read_upload": None,
        }
        exec(code, space)
        space["sales_file_section"]()
        return shown, table

    return notes


NOTES = app_notes()


def python_view(name, data):
    report = read_sales(name, data)
    response = None if report.problem else price_response.estimate(report.weeks)
    shown, table = NOTES(report, response)
    found = asdict(report)
    found["left_out"] = [list(item) for item in report.left_out.items()]
    found["months"] = [asdict(month) for month in report.months]
    found["weeks"] = [asdict(week) for week in report.weeks]
    found["gaps"] = [[day.isoformat() for day in gap] for gap in report.gaps]
    view = {
        "report": found,
        "suggestions": suggestions(report),
        "notes": shown,
        "table": table,
        "price_range": {},
        "response": None,
        "answers": {},
        "summary": None,
    }
    levels = () if response is None else response.level_prices
    for vat_name, vat in (("yes", True), ("no", False), ("unknown", None)):
        both = [price_range(report, vat), price_range(report, vat, levels)]
        view["price_range"][vat_name] = [None if one is None else list(one) for one in both]
    if response is not None:
        view["response"] = asdict(response) | {
            "reasons": list(response.reasons),
            "level_prices": list(response.level_prices),
            "usable": response.usable,
        }
        view["answers"] = price_response.answers(response)
        view["summary"] = price_response.summary(response)
    return view


def made_up_files():
    luck = random.Random(3)
    files = [
        (path.name, path.read_bytes())
        for path in sorted((ROOT / "sample_data").glob("*.csv"))
    ]
    files += [(f"history {n}.csv", history(luck)) for n in range(250)]
    files += [(f"long history {n}.csv", history(luck, long=True)) for n in range(100)]
    files += [(f"odd {n}.CSV", odd_file(luck)) for n in range(900)]
    files += [(f"excel {n}.xlsx", excel_file(luck)) for n in range(150)]
    files += hand_made_files()
    files += [("empty.csv", b""), ("a.pdf", b"%PDF"), ("blank.csv", b"\n \n,,\n")]
    files += [("long cell.csv", b"date,units sold,price\n" + b"x" * 200_000 + b",1,2")]
    return files


@pytest.fixture(scope="module")
def both():
    files = made_up_files()
    expected = [python_view(name, data) for name, data in files]
    sent = [{"name": name, "data": base64.b64encode(data).decode()} for name, data in files]
    return files, expected, run_node({"files": sent})["files"]


def test_the_made_up_files_cover_the_interesting_cases(both):
    _, expected, _ = both
    notes = " ".join(text for view in expected for _, text in view["notes"])
    for words in (
        "left out", "no rows for 7 days", "identical to an earlier row",
        "no full month", "Quiet and busy are the lowest", "month first",
        "quotation mark", "could not be opened", "No row could be used",
    ):  # fmt: skip
        assert words in notes, words
    usable = sum(bool(view["answers"]) for view in expected)
    assert usable > 30
    reasons = " ".join(view["summary"] or "" for view in expected)
    for words in ("too short", "too few", "too close", "not clear"):
        assert words in reasons, words


def test_every_file_is_read_the_same(both):
    files, expected, javascript = both
    assert len(javascript) == len(expected)
    found = []
    for (name, _), python, other in zip(files, expected, javascript):
        found += differences(python, other, name)
    assert not found, f"{len(found)} differences, such as:\n" + "\n".join(found[:10])


# ------------------------------------------------- filling the boxes, and undoing

BOXES = ["units_sold", "quiet_units", "busy_units"] + [
    f"lost_if_price_up_10_{point}" for point in ("low", "likely", "high")
]


def test_filling_and_removing_match():
    luck = random.Random(4)
    stories, expected = [], []
    for _ in range(400):
        values = {key: float(luck.randint(1, 5)) for key in BOXES}
        story = {"values": dict(values), "steps": []}
        after = []
        for _ in range(luck.randint(1, 6)):
            step = luck.choice(["fill", "type", "undo"])
            found = {
                key: luck.randint(1, 5)
                for key in luck.sample(BOXES, luck.randint(0, len(BOXES)))
            }
            typed = {luck.choice(BOXES): luck.choice([None, 1.0, 3.0])}
            if step == "fill":
                fill_from_sales(values, found)
                story["steps"].append(["fill", found])
            elif step == "type":
                values.update(typed)
                story["steps"].append(["type", typed])
            else:
                undo_sales(values)
                story["steps"].append(["undo", None])
            after.append(
                {
                    "values": {key: values[key] for key in BOXES},
                    "from_data": sorted(from_data(values)),
                    "response_from_data": response_from_data(values),
                }
            )
        stories.append(story)
        expected.append(after)
    found = differences(expected, run_node({"stories": stories})["stories"], "story")
    assert not found, found[:5]


# ------------------------------------------------- warnings about prices in the file


def test_the_warnings_about_prices_outside_the_file_match():
    luck = random.Random(5)
    cases, expected = [], []
    for _ in range(3000):
        business, outside, answers, strategies = make_case(luck)
        net = business.price / (1.05 if business.price_includes_vat else 1)
        low = net * luck.choice([0.8, 0.95, 1, 1.1])
        seen = luck.choice([None, (low, low * luck.choice([1, 1.05, 1.2]))])
        from_file = luck.random() < 0.5
        cases.append(
            {
                "business": asdict(business),
                "outside": asdict(outside),
                "answers": asdict(answers),
                "strategies": [asdict(s) for s in strategies],
                "price_seen": None if seen is None else list(seen),
                "response_from_data": from_file,
            }
        )
        errors, warnings = check_inputs(
            business, outside, answers, strategies, seen, from_file
        )
        expected.append({"errors": errors, "warnings": warnings})
    assert sum("your sales file" in " ".join(e["warnings"]) for e in expected) > 300
    found = differences(expected, run_node({"checks": cases})["checks"], "checks")
    assert not found, found[:5]
