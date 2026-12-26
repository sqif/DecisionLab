# DECISIONLAB: The Business Decision Simulator

Test a business decision before making it for real.

**New web page:** https://sqif.github.io/DecisionLab/

**Live app (first version):** https://nq73ghi99dyanvc5hnqmyq.streamlit.app

The new page is plain HTML, CSS and JavaScript from `web/`, run by your own browser and hosted on GitHub Pages: no Python, no server, nothing to install. The Streamlit app runs on Python. Both do the same sums, and tests check that they agree. The sections below about running and privacy are for the Streamlit app; on the new page a sales file stays on your device.

A café owner thinks about raising prices by 10%. DECISIONLAB shows what could happen to customers, revenue, profit and margin in a month: a bad case, a typical case, a good case, and the chance of losing money. It can also test supplier cost rises, competitors changing their prices, more or less marketing, and more or fewer staff.

**This app was built with AI help.** I am a beginner in Python. An AI assistant (Claude) wrote the code with me, step by step, and I made the decisions about what the app should do.

**The demo café in the app is fictional.** So are its numbers and the sample sales files.

## What it does

- Works for any small business that sells items, visits or memberships at a price.
- Compares up to 4 strategies side by side, including "change nothing".
- Asks for guesses in plain words, with a low, likely and high answer.
- Plays out each strategy 5,000 times with values picked from those ranges.
- Optionally reads a sales file (CSV or Excel) to fill in monthly sales and, if the history is good enough, how customers reacted to price.
- Shows every assumption, the sums for one month and the formulas.
- Money is in AED. Prices can include 5% VAT, which is never counted as revenue.

All the maths is in the code. There is no AI model inside the app and no paid service.

## Run it on your computer

You need Python 3.13. In PowerShell, from the project folder:

```powershell
python -m venv .venv
```

```powershell
.venv\Scripts\python -m pip install -r requirements-dev.txt
```

```powershell
.venv\Scripts\python -m streamlit run app.py
```

Press Ctrl+C to stop it. To run the tests:

```powershell
.venv\Scripts\python -m pytest
```

## How it is checked

- Automated tests compare the code with examples worked by hand.
- A test with made-up sales hides a price reaction (elasticity −1.2) and checks that the app recovers it within 0.2.
- The same inputs always give the same results, because the random numbers start from a fixed seed.

None of this shows that the app predicts a real business. It has not been tested against real sales data.

## What it cannot do

- Prove that price caused a change in sales, or promise a result.
- Handle several products. It uses one average price and one average cost.
- Show month-by-month seasons, one-off costs, corporate tax or loans.
- Raise a commission, such as a delivery-app fee, when your price rises.
- Link unknowns: it does not know that quiet months and competitor price cuts may arrive together.
- Be right when the guesses are wrong. More runs do not fix a poor estimate.

## Privacy

No accounts, and nothing is saved by the app. An uploaded file is sent to the computer running the app, held in memory and not written to disk. Remove customer names first.

## What is in the folder

| File | Job |
|---|---|
| `app.py` | The screens |
| `decisionlab/` | The maths, checks, file reading, charts and wording |
| `web/` | The new web page, with its own copy of the maths in JavaScript |
| `.github/workflows/pages.yml` | Publishes `web/` (without its tests) when a change to it is pushed |
| `tests/` | Automated tests |
| `sample_data/` | Fictional sales files for trying the upload |
| `PLAN.md` | Every input, formula and decision |
| `LEARNING_GUIDE.md` | Each formula with a worked example, a glossary and interview questions |
| `OWNER_FEEDBACK.md` | Invitation, 5 questions and room to record a real owner's feedback |
| `DEPLOY.md` | How to put the app online |
| `PROGRESS.md` | What was built at each step |
