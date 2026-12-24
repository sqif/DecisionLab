# DECISIONLAB: progress

Read this first in every new chat. Then read only the parts of `PLAN.md` that the step needs.

**Now:** step 1 is done and approved (25 December 2026). Step 2 is next. No app code, no GitHub yet.

## Steps

| Step | Task | Model | Status |
|---|---|---|---|
| 1 | Plan the app, inputs and formulas | Opus 5.6 | **Done, approved** |
| 2 | Project setup, GitHub, blank live page | Sonnet 5.6 | Next |
| 3 | Calculation engine and hand-worked tests | Opus 5.6 | Not started |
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
- Move the project out of OneDrive to `C:\Users\User\Projects\DecisionLab`. **Approved, not done yet:** first job of step 2

## Design decisions made in the plan (can still be changed)

- Price response uses a constant-elasticity curve, worked out from the "how many of every 100" answer.
- Competitors "match" = same % change as you. "Cut" = they cut whatever you do.
- Marketing gains follow a log2 curve. Marketing cuts follow a straight line.
- Staff limit how many can be served; they do not create demand.
- Ranges use triangular distributions, a fixed seed, and the same random draws for every strategy.
- "What matters most" moves one assumption at a time and ranks by change in profit.
- Sales-file estimate is used only if it passes the checks in PLAN.md section 6.
- Fake-data test must recover a hidden elasticity of −1.2 within 0.2.

## Next: step 2 (new chat, Sonnet 5.6)

1. Move the folder to `C:\Users\User\Projects\DecisionLab` and check that all three files arrived.
2. Set up Python packages, GitHub and a blank page on Streamlit Community Cloud. The owner will need their own GitHub and Streamlit accounts.

On this computer now: Python 3.13.14 and Git 2.56.1 are installed. NumPy is not.
