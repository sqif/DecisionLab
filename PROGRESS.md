# DECISIONLAB: progress

Read this first in every new chat. Then read only the parts of `PLAN.md` that the step needs.

**Now:** step 2 is done except the live page, which waits for the owner's Streamlit sign-in (25 December 2026). Steps 3 and 4 are done, with some small questions open (below). Step 5 is next.

## Steps

| Step | Task | Model | Status |
|---|---|---|---|
| 1 | Plan the app, inputs and formulas | Opus 5.6 | **Done, approved** |
| 2 | Project setup, GitHub, blank live page | Sonnet 5.6 | **Done, except the live page** |
| 3 | Calculation engine and hand-worked tests | Opus 5.6 | **Done**, 4 questions open |
| 4 | Input screens and demo café | Sonnet 5.6 | **Done**, 4 questions open |
| 5 | 5,000-run simulation and "what matters most" | Opus 5.6 | Next |
| 6 | Charts and strategy comparison | Sonnet 5.6 | Not started |
| 7 | Sales file upload, checks, fake data | Sonnet 5.6 | Not started |
| 8 | Price response from sales data | Opus 5.6 | Not started |
| 9 | Review maths and claims, try to break it | Opus 5.6 | Not started |
| 10 | Polish, deploy, README, learning guide, feedback form | Sonnet 5.6 | Not started |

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

## Waiting for the owner: the live page

Not done. It needs your own sign-in, and can be done at any later point.

1. Go to https://share.streamlit.io and sign in with GitHub.
2. Allow Streamlit to see private repositories if it asks.
3. Choose **Create app**, then deploy from GitHub.
4. Repository `sqif/DecisionLab`, branch `main`, main file `app.py`. Under advanced settings pick Python 3.13.
5. Press **Deploy**. An app from a private repository may be visible only to you until you change its sharing settings.

## Run it on this computer

In PowerShell:

```
cd C:\Users\User\Projects\DecisionLab
.venv\Scripts\python -m streamlit run app.py
```

Press Ctrl+C to stop it. To run the tests: `.venv\Scripts\python -m pytest`

## Done in step 3

- `decisionlab/engine.py`: every formula in PLAN.md sections 5.1 to 5.8, and break-even (5.10) for price rises.
- `decisionlab/checks.py`: the rejected inputs and warnings in section 7. The sales-file price warning waits for steps 7 and 8.
- `tests/test_engine.py` and `tests/test_checks.py`: the plan's worked examples, with the arithmetic written in comments. The section 5.11 profit figures are checked too.
- No wrong sums were found in the worked examples of sections 5.1 to 5.8, 5.10 and 5.11. The 5.9 trial-run table was not checked; that is step 5.
- 20 deliberate mistakes were put into the code one at a time. The tests caught all 20.

How the code is used: percentages are written as 10 for 10%. `check_inputs(...)` returns errors and warnings. `at(answers, "likely")` picks one value from each range. `play_out(...)` works out one month.

## Questions for the owner (nothing decided yet)

1. **Break-even for a price cut.** The formula in 5.10 gives a negative "share you can lose", which really means "share you must gain". Show it as "you need at least X more customers per 100", or show nothing? Until then the code gives no figure for price cuts.
2. **Quiet, normal and busy months all the same.** Should this also give the "This hides your uncertainty" warning? Section 7 only says "low, likely and high". Until then there is no warning.
3. **Part-time staff.** Is 2.5 staff allowed? The plan only says "1 or more", so the code accepts it.
4. **Net price exactly equal to cost.** See the first plan problem below. What should the message say?

## Problems found in the plan (not changed)

- Section 7 shows "You lose money on every sale" when net price is **at** or below cost. At exactly equal, a sale earns nothing but does not lose money. The code follows the plan for now.
- Section 5.9 divides by (high − low). If low, likely and high are the same, which section 7 allows, that divides by zero. Step 5 must handle it, most simply by always using that one value.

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

## Questions from step 4 (nothing decided, current behaviour in brackets)

1. **Start over.** Should there be a button to empty the boxes, or to go back to the demo café? (No button: type over the numbers, or refresh for the demo.)
2. **The "fictional" notice.** Should it disappear once the owner types their own numbers? (It always shows. The demo name stays until changed.)
3. **"Your estimate" on decisions.** A strategy's price change is a choice, not an estimate. Should strategy boxes drop the label? (They show it, because the plan says every input does.)
4. **Where to ask about the premises.** It belongs to "the business today" but only matters when a strategy adds staff. (Asked in "What could change", below the strategies.)

## Next: step 5 (new chat, Opus 5.6)

Build `decisionlab/simulate.py` (PLAN.md sections 5.9 and 5.11). `read_form` in `decisionlab/form.py` gives the inputs, and only run it when `check_inputs` reports no errors. Handle low = likely = high (see the second plan problem above). Ask the owner the open questions first.
