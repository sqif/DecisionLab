# Mission control: new web version of DECISIONLAB

Status: waiting for the owner's approval.

## Why

The owner finds the Streamlit screens basic and outdated. They want something futuristic, unique, interactive and fun, that makes a person feel they are doing something, with much easier choices.

## Decided by the owner (25 December 2026)

- Look: **Mission control**. Dark and futuristic, sliders, live readouts.
- A normal web page, not Streamlit. Rewriting the maths is accepted.
- The owner sees a visual of everything before it is finalised. Mockups: `docs/mockups/mission-control.html`.

## What the person sees (proposal)

1. **Start.** The fictional demo café is already loaded and clearly labelled. Two choices: "Play with the demo" or "Use my numbers".
2. **My numbers.** One short question per screen, with a slider and a box to type in: price, sales in a month, cost per sale, fixed costs, staff, marketing. Unusual questions appear only when needed.
3. **Mission control.**
   - **Move cards:** Raise prices, Boost marketing, Small rise + marketing, Cut prices, Hire one person, Fire one employee (asked for by the owner; saves that person's monthly pay, and the real app must also show what fewer staff does to how many customers can be served), Supplier shock. A tap sets the sliders.
   - **Other (asked for by the owner):** type a name for your own option, then say what you think it changes (price %, customers %, extra monthly cost), labelled "Your estimate". The app does not guess numbers from the words.
   - **Sliders:** price, marketing, staff. Readouts react while dragging.
   - **Readouts:** typical profit large, with bad and good beside it, the chance of losing money, the chance of beating "change nothing", and customers.
   - **Gauge and range bar** that move smoothly. One plain sentence says what just happened.
   - **What matters most:** ranked bars.
   - **Pin and compare:** keep up to 4 strategies side by side.
4. **Under the hood** (closed until opened): every assumption with low / likely / high, competitors and supplier costs, the sums for one month, the formulas and the limits.
5. **Sales file:** drop a CSV or Excel file. It never leaves the device.

"Fun" comes from instant reaction, motion and cards. No points or prizes: a score would suggest one strategy is certainly best.

## Question wording

Decided by the owner: the price question for the café reads "On average, how much does a customer spend each time?", not "What do you charge for one visit?". All questions use everyday words for the kind of business.

## Rules that stay (from the brief)

- Never one profit figure alone: bad, typical and good, plus the chance of losing money.
- Every input is labelled "From your data" or "Your estimate".
- The cautions about patterns, weak data and large changes stay visible.
- Impossible inputs are rejected with a plain message.
- No accounts. Nothing saved. The demo is labelled fictional.

## Keeping it correct

- `PLAN.md` stays the definition of every formula.
- The JavaScript is checked against the Python on thousands of random businesses. One-month sums must match exactly (to rounding).
- The 5,000 runs use a different random generator, so bad / typical / good and chances must agree within a small stated tolerance.
- The worked examples become JavaScript tests.
- The sales-file reader and price estimate are checked against the Python on the sample files and made-up files.
- The Python app and its 442 tests stay in the repository as the reference.

## Also

- Works on phone and laptop. Motion calms down if the device asks for less motion. Usable by keyboard.
- Hosted on GitHub Pages at a new link. The Streamlit app stays up until the owner approves the new one.
- `README.md`, `LEARNING_GUIDE.md` and the invitation are updated to say what now runs the site.
- Excel reading needs one outside library, stored with the site.

## Not doing

No new business features, no accounts, no saved data, no AI chat inside the app.

## Approaches considered

| Way | Trade-off |
|---|---|
| Web page running the existing Python (Pyodide) | Keeps tested maths; slow first load |
| **Web page, maths in JavaScript (chosen)** | Instant and fast; maths must be rewritten and rechecked |
| Restyle Streamlit | Least work; cannot reach this look |

## Build order (one sub-chat each)

1. Screens and look, with placeholder numbers, for the owner to try.
2. Maths in JavaScript, checked against Python (Opus).
3. Join screens to maths.
4. Sales file (Opus for the price estimate).
5. Try to break it, phone and laptop, publish.
