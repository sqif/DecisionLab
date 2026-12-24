# DECISIONLAB: progress

Read this first in every new chat. Then read only the parts of `PLAN.md` that the step needs.

**Now:** step 2 is done except the live page, which waits for the owner's Streamlit sign-in (25 December 2026). Step 3 is next and does not depend on it.

## Steps

| Step | Task | Model | Status |
|---|---|---|---|
| 1 | Plan the app, inputs and formulas | Opus 5.6 | **Done, approved** |
| 2 | Project setup, GitHub, blank live page | Sonnet 5.6 | **Done, except the live page** |
| 3 | Calculation engine and hand-worked tests | Opus 5.6 | Next |
| 4 | Input screens and demo café | Sonnet 5.6 | Not started |
| 5 | 5,000-run simulation and "what matters most" | Opus 5.6 | Not started |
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
- `decisionlab/` (calculation code, empty for now) and `tests/` (one test that the page shows its title).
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

## Next: step 3 (new chat, Opus 5.6)

Build `decisionlab/engine.py` (PLAN.md sections 5.1 to 5.8 and 5.10) and `decisionlab/checks.py` (section 7), with the worked examples as tests in `tests/`.
