# DECISIONLAB: progress

Read this first in every new chat. Then read only the parts of `PLAN.md` that the step needs.

**Now:** all 10 steps are built (25 December 2026). The app is online: https://nq73ghi99dyanvc5hnqmyq.streamlit.app. One thing waits for the owner: a real owner trying it (`OWNER_FEEDBACK.md`).

## Steps

| Step | Task | Model | Status |
|---|---|---|---|
| 1 | Plan the app, inputs and formulas | Opus 5.6 | **Done, approved** |
| 2 | Project setup, GitHub, blank live page | Sonnet 5.6 | **Done** |
| 3 | Calculation engine and hand-worked tests | Opus 5.6 | **Done** |
| 4 | Input screens and demo café | Sonnet 5.6 | **Done** |
| 5 | 5,000-run simulation and "what matters most" | Opus 5.6 | **Done** |
| 6 | Charts and strategy comparison | Sonnet 5.6 | **Done** |
| 7 | Sales file upload, checks, fake data | Sonnet 5.6 | **Done** |
| 8 | Price response from sales data | Opus 5.6 | **Done** |
| 9 | Review maths and claims, try to break it | Opus 5.6 | **Done** |
| 10 | Polish, deploy, README, learning guide, feedback form | Sonnet 5.6 | **Done** |

## Done in step 1

- `PLAN.md`: inputs, every formula with a worked example, warnings, screens, limits.
- Main worked examples calculated with a throwaway script (not kept in the project).
- Trial runs of the simulation and the fake-data price test. Both gave sensible results.

## Decided by the owner, 25 December 2026 (details in PLAN.md section 1)

- A. Outside events hit every strategy, including "change nothing"
- B. Bad and good case = 1-in-10 months
- C. Ask for quiet / normal / busy month (addition to the brief)
- D. Add a break-even line; an approved extra beyond the brief
- E. Use the demo café numbers in PLAN.md section 3 for now
- Move the project out of OneDrive to `C:\Users\User\Projects\DecisionLab`. **Done**

## Design decisions made in the plan (can still be changed)

- Price response uses a constant-elasticity curve, worked out from the "how many of every 100" answer.
- Competitors "match" = same % change as you. "Cut" = they cut whatever you do.
- Marketing gains follow a log2 curve. Marketing cuts follow a straight line.
- Staff limit how many can be served; they do not create demand.
- Ranges use triangular distributions, a fixed seed, and the same random draws for every strategy.
- "What matters most" moves one assumption at a time and ranks by change in profit.
- Sales-file estimate is used only if it passes the checks in PLAN.md section 6.
- Fake-data test must recover a hidden elasticity of −1.2 within 0.2.

## Done in step 2

- Project folder is now `C:\Users\User\Projects\DecisionLab`.
- `app.py`: a blank page titled DECISIONLAB with one "under construction" line.
- `decisionlab/` (calculation code) and `tests/` (one test that the page shows its title).
- `requirements.txt` (what the app needs) and `requirements-dev.txt` (adds the test tool).
- Python environment in `.venv` with Streamlit 1.69.0 and pytest 9.2.0.
- Private GitHub repository: https://github.com/sqif/DecisionLab (branch `main`).
- Checked: the test passes, and the app answered on this computer without a window (health "ok", page 200).

## Decisions made in step 2

- The repository is private.
- `BRIEF.md` is private. It stays on this computer and is listed in `.gitignore`, so GitHub does not hold a copy.

## Run it on this computer

In PowerShell:

```
cd C:\Users\User\Projects\DecisionLab
.venv\Scripts\python -m streamlit run app.py
```

Press Ctrl+C to stop it. To run the tests: `.venv\Scripts\python -m pytest`

## Done in step 3

- `decisionlab/engine.py`: every formula in PLAN.md sections 5.1 to 5.8, and break-even (5.10).
- `decisionlab/checks.py`: the rejected inputs and warnings in section 7. The sales-file price warning waits for steps 7 and 8.
- `tests/test_engine.py` and `tests/test_checks.py`: the plan's worked examples, with the arithmetic written in comments. The section 5.11 profit figures are checked too.
- No wrong sums were found in the worked examples of sections 5.1 to 5.8, 5.10 and 5.11. The 5.9 trial-run table was checked in step 5.
- 20 deliberate mistakes were put into the code one at a time. The tests caught all 20.

How the code is used: percentages are written as 10 for 10%. `check_inputs(...)` returns errors and warnings. `at(answers, "likely")` picks one value from each range. `play_out(...)` works out one month.

## Decided by the owner before step 5 (all built and tested)

1. Break-even for a price cut: show "you need at least X more customers per 100".
2. Quiet, normal and busy months all the same: show the "This hides your uncertainty" warning.
3. Part-time staff such as 2.5: allowed.
4. Net price exactly equal to cost: "You earn nothing on each sale".
5. The "competitors match" safety rule applies to price cuts too.
6. No button to reload the demo café.
7. The "fictional" notice always stays.
8. "Your estimate" stays on the strategy boxes.
9. The premises question stays under the strategies.

Both problems found in the plan in step 3 are fixed: the message in number 4, and the division by zero in section 5.9.

## Limits added because the maths needs them (not in the plan)

- A cost change below −100% is rejected, because the cost would be negative.
- Competitors cutting by 100% or more is rejected, because their price would be zero or less.
- The "competitors match" safety rule sets the sum to 0 for price cuts as well as rises.

## Done in step 4

- `app.py`: two tabs, "Your business" and "What could change" (PLAN.md section 8). Errors and warnings from `check_inputs` show above the tabs. There are no results yet.
- `decisionlab/demo.py`: the fictional demo café. The page opens with it and says it is made up.
- `decisionlab/form.py`: turns what is typed into the inputs the calculation code uses, and decides which extra questions to show.
- Questions appear only when needed (PLAN.md 3.1 and 3.4). A hidden box keeps what was typed in it.
- Every input box says "Your estimate". "From your data" arrives with the sales file (step 7).
- Nothing is saved: refreshing the page brings the demo café back.
- The slow-start test problem is fixed: page tests now allow 30 seconds.
- Checked: all 159 tests pass. Looked at in a browser at computer and phone width.

## Done in step 5

- `decisionlab/simulate.py`: the 5,000 runs (PLAN.md 5.9) and "what matters most" (5.11).
- `decisionlab/explain.py`: the break-even sentence, "about 2 in 100" wording, and plain names for the assumptions. Step 6 adds the rest.
- `app.py`: a third tab, "Results", with plain tables. The page remembers results until an input changes.
- When low, likely and high are the same, that one value is used every time.
- Checked: all 218 tests pass. 23 deliberate mistakes were put into a copy of the code. The tests caught 22; the last one showed a badly chosen example, which was replaced and now catches it.
- A separate calculation, written another way with 4 million runs, agrees with the app: typical profits within AED 80, chances within about 1 in 100.
- Looked at in a browser at computer and phone width.

Demo café results now: change nothing 1,766 / 5,595 / 10,012; raise prices 10% 3,004 / 7,653 / 12,828 (bad / typical / good). These are close to the trial run in PLAN.md 5.9, not identical, because the random numbers differ.

## Small choices made in step 5 (can be changed)

- Chances close to 0 or 100 read "fewer than 1 in 100" or "more than 99 in 100", so rounding never says "never" or "always". Exactly 0 reads "none of the runs".
- Differences under half a fils count as equal, because computers store decimals with tiny errors.
- Each strategy lists only the assumptions that affect it.

## Decided by the owner after step 5 (recorded in PLAN.md section 1)

1. A price cut needing more customers than you can serve: keep the figure, with "That is more than you can serve." (Already built in step 5.)
2. A strategy identical to changing nothing: say "Same as changing nothing." (Built and tested in step 6.)

## Decided by the owner after step 6 (recorded in PLAN.md section 1, built in step 7)

1. Build the "Assumptions and working" tab now (this replaces the earlier choice to leave it to step 10).
2. Supplier costs count as an unknown you can research.
3. A change that is never worse but often only equal: "Never earned less than changing nothing; earned more in X of 100 runs."

## Done in step 6

- Results tab: plain-word sentences first, then for profit, units, revenue and margin a chart comparing up to 4 strategies with the figures under it, the chances, break-even, and ranked "what matters most" charts (figures under "See the figures").
- `decisionlab/charts.py`: the charts. `decisionlab/explain.py`: the comparison, risk and "matters most" sentences.
- A chance of losing money above 20 in 100 shows as a yellow "Risk" box.
- A note appears when a price cut uses the answer about a price rise.
- Checked: all 248 tests pass. Looked at in a browser at phone (375 wide) and laptop (1280 wide) size, dark theme. Not tried on a real phone or in the light theme.

## Small choices made in step 6 (can be changed)

- "Identical to changing nothing" means every one of the 5,000 months comes out the same. A blank strategy, or typing today's staff number, counts.
- Exactly 60 in 100 reads "more often than not" and exactly 40 reads "too close to call".
- "What matters most" is worded as in PLAN.md 5.11: the top one, then the second.
- Two strategies with the same name get "(2)" added, so tables and charts can tell them apart.

## Done in step 7

- A fourth tab, "Assumptions and working": every assumption in use with its label, the sums for one normal month, the formulas and the limits.
- "Never earned less..." and "the biggest unknown you can research" sentences on the Results tab.
- `decisionlab/salesfile.py`: reads CSV and Excel files, leaves bad rows out and says how many and why. The file is not saved.
- On "Your business": upload, month table, and a VAT question for the file. The normal, quiet and busy months are filled in and labelled "From your data".
- A warning when a new price is outside the prices in the file (PLAN.md section 7).
- `decisionlab/fakedata.py` and `sample_data/`: 104 weeks of made-up sales with a hidden elasticity of -1.2, and a copy with one mistake of each kind. Step 8 uses the same data.
- New package: `openpyxl` (for Excel). On another computer run `.venv\Scripts\python -m pip install -r requirements-dev.txt`.
- Checked: all 340 tests pass. Looked at in a browser in the light theme, laptop and phone width. Excel was tested by the automatic tests only, not in the browser. Not tried on a real phone.

## Small choices made in step 7 (can be changed)

- Columns are found by name: date, units sold (or units), price or revenue. Capitals, underscores and "(AED)" do not matter.
- Read dates: 31/01/2026 (day first, decided by the owner; also with - or . and two-digit years), 2026-01-31, 31 Jan 2026 and real Excel dates.
- A full month is one the file starts on or before and ends on or after. A month with no rows is not counted.
- Free or zero-sale rows do not count towards the price range.
- Only .xlsx for Excel, not the old .xls, and only the first sheet.
- Removing the file puts back the numbers that were there, except ones typed over.
- The biggest researchable unknown is named once for each strategy.
- On a phone, the wide "working" table scrolls sideways inside its box.

## Decided by the owner after step 7 (recorded in PLAN.md section 1)

1. Dates like 05/06/2026 are read day first: 5 June. (Built and committed in the step 7 chat.)
2. A month that lost rows still counts, with a warning naming it. (First decided as "skip", changed after step 8.)
3. Identical rows are removed only when they have a receipt number. Otherwise all are kept, with a warning.

## Done in step 8

- Decisions 2 and 3 above, with tests.
- `decisionlab/price_response.py`: finds the price reaction in a sales file (PLAN.md section 6) and fills in the low, likely and high answers, labelled "From your data".
- If the history is too short, has too few price changes, or shows no clear pattern, the app says why and keeps your estimate.
- The caution that a pattern is not proof shows beside the estimate on "Your business", "What could change" and "Results".
- A warning when a new price is beyond the prices that lasted in the file. It needs the VAT answer, and the app asks for it.
- The fake file hides -1.2. The app finds it within the stated margin of 0.2, and in at least 95 of 100 other fake files. The maths also matches a separate calculation with numpy.
- Checked: all 386 tests pass. 23 deliberate mistakes were put into a copy of the code, and the tests caught all 23.
- Looked at in a browser at laptop and phone width, dark theme, with the "mistakes" file. The too-short message and Excel files were checked by automatic tests only. Not tried on a real phone.

## Small choices made in step 8 (can be changed)

Listed in PLAN.md section 6 under "Details settled when it was built (step 8)". Also: with a price reaction from the file, the "much bigger than 10%" warning gives way to the "beyond the prices" one, and the note about price cuts being an assumption is hidden.

## Decided by the owner after step 8 (recorded in PLAN.md section 1, built)

- Months that lost rows are kept, with a warning naming them. This replaces the earlier decision to skip them.
- Strong seasons: the app asks for at least 52 full weeks instead of 26, and keeps the warning. A file of exactly one calendar year can fall one week short.
- Weeks that lost rows stay out of the price estimate, although months are kept. A week that is too low could look like a reaction to price.

Rows with no readable date: the app cannot tell which month they belong to. It warns and uses the months, in line with the decision to keep months that lost rows.

## Decided by the owner for step 9

- Confirmed: the price estimate keeps skipping weeks that lost rows. Months that lost rows still count, with a warning.

## Done in step 9

**The maths is right.** The formulas were written again from PLAN.md by another method and compared on 20,000 random businesses: no difference. The 5,000 runs agree with 1 million runs made with other random numbers (chances within 2 in 100). Break-even was checked on 4,651 random cases.

**Problems found and fixed, each with a test:**

- A 5 MB sales file (292,000 rows) hung the app for minutes. It now takes about 15 seconds.
- A quotation mark that was never closed silently swallowed every row after it. The app now says so and stops.
- `1,200` without quotation marks was read as 1 unit at AED 200. Such rows are now left out and counted.
- One mistyped year, such as 2062, made a half-finished month count as full and changed the price estimate. Future dates are now left out and counted.
- Absurdly large numbers, typed or in a file, crashed the page. Above 1 trillion is now rejected.
- Files saved as "Unicode" were said to have no columns, and one strange letter could stop a whole file. Both are read now.
- "You need at least 11 more customers" when exactly 10 were enough.
- "lost money in all of the runs runs", and "fewer than about 0 of every 100 customers".
- Names with symbols such as $ or * were shown as formulas or slanted text.
- Two strategies called "Today" and "Today (strategy)" crashed the page.
- A second file kept the first file's VAT answer.
- Margins of trillions of % when almost nothing is sold now read "not available".
- An extreme price reaction from a file could fill in 100, which the app then rejected.
- The break-even sentence now says what it assumes.

**The season problem is confirmed, and it is not only about one year.** The true answer was inside the range about 1 time in 5 in the worst cases, with one year of sales or two (PLAN.md section 6). Fixed after the owner's decision, below.

- Checked: all 418 tests pass, 33 of them new.
- Looked at in a browser at laptop and phone width, dark theme, including an Excel file for the first time.

**The brief, item by item.** Rules: all met, apart from the weak spots listed below. "Done" list: calculations, repeatable results: met. Still to do: live link, learning guide, real owner, final report.

**Not tested:** a real phone, the light theme (this step), the live website, several people using it at once, files near the upload limit, real sales data.

## Decided by the owner after step 9 (recorded in PLAN.md section 1, all built with tests)

1. Seasons: two smooth yearly waves in the price estimate. The warning stays, with the test results. In tests the range now holds the truth about 95 times in 100 with smooth seasons and 71 to 95 with uneven ones (it was about 20 in the worst cases). The hidden price response in the fake file is still found within 0.2.
2. Upload limit: 10 MB.
3. American (month-first) dates stop the file, with a message.
4. A gap of 7 days or more with no rows gets a warning naming the dates.
5. "All of the runs, with the ranges you gave".
6. "Did better than changing nothing" when both options lose money.
7. Possible double counting in quiet and busy months is listed as a limit.

- Checked: all 439 tests pass, 21 of them new.
- Looked at in a browser: the American and gap messages (laptop and phone width, dark theme). The 10 MB limit was checked in the settings only, not with a big file.

Small choices made here (can be changed):

- "Both lose money" means a typical month is below zero with and without the change.
- A file counts as American when more dates can only be month first than are certain some other way, so one mistyped date does not stop a file.
- A file with one row a month always gets the gap warning. One row a week does not.

## Last two decisions by the owner on step 9 (recorded in PLAN.md section 1, built with tests)

1. The price estimate skips weeks that touch a gap of 7 days or more. Months still count, and the warning says both. In 60 made-up files with a 10-day gap, good answers rose from 37 to 59.
2. "None of the runs" also says "with the ranges you gave".

Checked: all 442 tests pass, 3 of them new. No questions are open.

## Done in step 10 (25 December 2026)

- Looked at in a browser at phone (375 wide) and laptop (1280 wide) size, in the light and dark themes. No sideways page scrolling at phone width.
- One polish: the lines in the range charts were faint on the dark theme, so they are stronger now.
- `README.md`, `LEARNING_GUIDE.md`, `OWNER_FEEDBACK.md` (invitation, 5 questions, empty record) and `DEPLOY.md`.
- Checked: all 442 tests pass. A fresh copy with only `requirements.txt` installed opened the page with no errors.
- The GitHub repository is still private.

**Not tested:** a real phone, the live website, several people at once, files near the 10 MB limit, real sales data. The sales-file upload was not repeated in the browser in this step.

## Put online (25 December 2026)

- Live on Streamlit Community Cloud, Python 3.13, from `main`: https://nq73ghi99dyanvc5hnqmyq.streamlit.app
- The owner chose to make the GitHub repository public, because Community Cloud allows one private app per workspace. Earlier notes that call it private are out of date.
- Checked on the live site: the demo café loads, typical profit for "Change nothing" (5,595) and "Raise prices 10%" (7,653) match, and the fictional sales file reports about 10 customers lost per 100.
- Not checked: a real phone, a browser that is not signed in, a page refresh after upload.

## Waiting for the owner

1. Open the live link in a private window on a phone.
2. Send the invitation in `OWNER_FEEDBACK.md` to one local owner, and record what they say.

The brief's "Done" list: a real owner trying it is still open. The rest is done.

## The maths in JavaScript, for the plain web page (26 December 2026)

- `web/` holds a copy of the calculations: `engine.js`, `checks.js`, `simulate.js`, `demo.js`, and `random.js`, which makes the same random numbers as Python so the 5,000 runs match. Plain scripts, nothing to install, no build step. No screen yet.
- A page loads them in this order: engine, checks, random, simulate, demo. Everything is under `DecisionLab`. An empty box must be passed as `null`.
- Check them: `node --test "web/tests/*.test.js"` (the PLAN.md examples) and `.venv\Scripts\python -m pytest tests/test_web.py` (6,000 made-up businesses through both languages, about 3 minutes).
- Not copied yet: the sales file and price estimate (with its two price warnings), the plain-word sentences (`explain.py`) and the "Assumptions and working" rows (`assumptions.py`).
- **A change to the Python maths or messages must be made in `web/` too.** `tests/test_web.py` fails if they differ.

## The money river page, on the real maths (26 December 2026)

- `web/index.html` is the approved money river running on the maths in `web/`. Open the file in a browser: no install, no build, no internet. The screen code is `page.js`, the look `page.css`, the fonts `fonts.css`. The mockup in `docs/mockups/` is unchanged.
- Checked: the demo café's bad, typical and good months and chance of loss match the Python app, also for the three "moves". Every tab, "Use my numbers" and the error messages were tried in a browser at desktop and 375 px phone width, light and dark, with no console errors. Not tried on a real phone.
- The river is one month with the likely guesses (demo: keep AED 5,200); the headline is the typical of 5,000 months (AED 5,595). Both are labelled.
- Still to come: the sales file and price estimate, "what matters most", break-even, comparing up to 4 strategies, "Assumptions and working".

## The sales file on the web page (26 December 2026)

- "Use my numbers" now takes the optional CSV or .xlsx file. It is read on the device, never sent or saved, with no library. New: `web/salesfile.js`, `web/xlsx.js`, `web/price_response.js`, `web/salesform.js`; the warnings about prices outside the file are now in `web/checks.js`.
- `.venv\Scripts\python -m pytest tests/test_web_sales.py` puts the sample files and about 1,400 made-up files through Python and JavaScript and expects the same figures and messages (about a minute). Tried in a browser at desktop and 375 px, light and dark, with no console errors. Not tried on a real phone or with a file saved by Excel itself.

## The four extras on the web page (26 December 2026)

- Under the tabs, four sections that stay closed until opened: "What matters most", "Break-even", "Compare options" (keep up to 3 of what you try, beside "Change nothing"; not saved) and "Assumptions and working". New: `web/explain.js`, `web/assumptions.js` (copies of the Python, same words) and `web/more.js` (the screen).
- `.venv\Scripts\python -m pytest tests/test_web_explain.py` puts about 1,000+ made-up businesses through both and expects the same sentences and rows. **A change to `explain.py` or `assumptions.py` must be made in `web/` too.**
- Also: the desktop side panel now scrolls below the header buttons, not under them.
- Tried in a browser at desktop and 375 px, light and dark, with no console errors. Not tried on a real phone.
- Later, at the owner's request: "What matters most" and "Break-even" also cover every kept option, and these sections say "months" like the rest of the page (the formulas and limits keep the Python wording).
- The owner chose Bahnschrift as the web page's font. It comes with Windows; phones and Macs show their own plain font instead. `web/fonts.css` (the Century Gothic backup) is gone.
- A second layout to try, with the four extra sections as tabs at the side: open `web/tabs.html`. The usual page is unchanged. New: `web/layout.js`.

## The web page is online (27 December 2026)

- Live at https://sqif.github.io/DecisionLab/. `.github/workflows/pages.yml` publishes `web/` without `web/tests` whenever a change to `web/` is pushed to `main`. The side-tab trial is online too, at `tabs.html`.
- Checked on the live link at desktop and 375 px: demo figures AED 1,766 / 5,595 / 10,012, the four tabs, the four closed sections, no errors. Not tried on a real phone.

## Top tabs (27 December 2026)

- The owner did not want the four sections opening one under another. They are now tabs along the top of the web page (`web/layout.js`); the river stays and only the panel beside it changes. The side-tab trial (`web/tabs.html`) is removed. Not yet published.
- Break-even tab redone at the owner's request: it now answers for any change (price, staff, adverts, own numbers) with good, in the middle or bad, and bars for today, the likely guess and the worst guess. Thresholds: within a thousandth of the month's sales of today counts as the middle. Not yet published.
- A "Full screen" button at the top right of the panel puts the river away and lists all five views down one page; pressing it again brings the river back. Not yet published.
- Added a fourth suggested move, "Find a cheaper supplier" (10% less per sale), which shows as a good move.
- Added "+ Add your own move" under the suggested moves (price, adverts, staff, cost of one sale, rent). Moves are not saved.
- Full test of the web page (every control, odd inputs, sales files, phone size, dark mode). Fixed: an empty "cost of one sale" or "rent and bills" box was counted as AED 0; a minus sign in the goal result; the heading crowding the river on a phone.
- Phone layout (iPhone 13 mini): the whole page under the header scrolls as one, so swipes no longer get stuck; the Full screen button no longer floats over content; tabs stay on top in an even grid; long move names wrap.
- From real iPhone screenshots: wider phone fonts pushed the header off screen; shorter header words on phones and tabs that size themselves.
- Each page file now carries a version tag (?v=2 in index.html): raise it on every publish, so a phone never mixes a new page with an old style file.
