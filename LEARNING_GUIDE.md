# DECISIONLAB: learning guide

For learning the app well enough to explain it. All numbers are from the **fictional demo café**, and were calculated with the app's own code.

**Say this plainly when asked:** the app was built with AI help. I am a beginner in Python. An AI assistant wrote the code with me, and I decided what the app should do. Only claim what you can explain: work through the sums below with a calculator first.

## The two versions

- **New web page:** https://sqif.github.io/DecisionLab/. HTML, CSS and JavaScript from `web/`. The sums run in your browser; GitHub Pages only hands out the files.
- **Streamlit app:** https://nq73ghi99dyanvc5hnqmyq.streamlit.app. Python runs on Streamlit's server.

The maths exists twice, once in each language, and tests check that both give the same figures.

## The idea in one line

> customers who want to buy → customers you can serve → revenue → costs → profit

## The demo café

Price AED 21 (with VAT), 4,000 visits in a normal month (quiet 3,500, busy 4,700), cost per visit AED 7, fixed costs AED 22,000, 5 staff at AED 4,000 each, marketing AED 2,000, can serve 4,500 (6,000 with more staff).

---

## The formulas, each with one example

### 1. Removing VAT

net price = price ÷ 1.05 (only if the price includes VAT)

**Example:** 21 ÷ 1.05 = **AED 20**. The other AED 1 is the government's, so it is not revenue.

### 2. Revenue, profit and margin

revenue = net price × units sold
profit = revenue − cost per unit × units sold − fixed costs − staff − marketing
margin = profit ÷ revenue

**Example:** 20 × 4,000 = 80,000. Then 80,000 − 28,000 − 22,000 − 20,000 − 2,000 = **AED 8,000**. Margin 8,000 ÷ 80,000 = **10%**.

### 3. Price elasticity

The owner says how many of every 100 customers a 10% price rise would lose.

elasticity = ln(1 − lost ÷ 100) ÷ ln(1.10)

**Example:** 8 lost: ln(0.92) ÷ ln(1.10) = **−0.875**.

### 4. The price effect

price effect = (new price ÷ old price) ^ elasticity

**Example:** a 5% rise: 1.05 ^ −0.875 = **0.958**. So 4,000 customers become about 3,833.

### 5. Competitors

sensitivity = ln(1 − lost ÷ 100 when they cut 10%) ÷ ln(0.90)

**Example:** 5 lost: ln(0.95) ÷ ln(0.90) = **0.487**.

With a 10% price rise of your own:

| Competitors | Formula | Customers |
|---|---|---|
| Hold | 4,000 × 1.10 ^ −0.875 | **3,680** |
| Match your rise | 4,000 × 1.10 ^ (−0.875 + 0.487) | **3,855** |
| Cut 10% | 3,680 × 0.90 ^ 0.487 | **3,496** |

Safety rule: if everyone raises prices together, your customers never go up.

### 6. Marketing

More spend: extra customers (%) = owner's answer × log2(1 + extra spend ÷ 1,000)

**Example:** the answer is 4 per 100 for AED 1,000. For AED 2,000 more: 4 × log2(3) = 4 × 1.585 = **6.34%**, about 254 customers. Twice the money does not give twice the customers.

Less spend: customers lost (%) = answer for stopping all marketing × share of spend cut.

**Example:** cut AED 1,000 of 2,000, with 8 lost if stopped: 8 × ½ = **4%**.

### 7. Demand

demand = customers today × price effect × competitor effect × marketing effect

**Example:** 5% rise plus AED 1,000 more marketing: 4,000 × 0.958 × 1.04 = **3,986**.

### 8. Staff and capacity

capacity = staff × (today's capacity ÷ today's staff), up to the premises limit
units sold = the smaller of demand and capacity

**Example:** each person serves 4,500 ÷ 5 = 900. If 5,000 want to buy, 5 staff serve 4,500 and make AED 14,500. A sixth makes capacity 5,400, serves all 5,000 and makes **AED 17,000**. Staff never create demand.

### 9. Costs

new cost per unit = cost × (1 + supplier change) × (1 + your own change)

**Example:** supplier costs up 10%: 7 × 1.10 = **AED 7.70**. Changing nothing then makes 80,000 − 30,800 − 44,000 = AED 5,200, not 8,000.

### 10. Picking a value from low / likely / high (triangular distribution)

Draw a random number u from 0 to 1. split = (likely − low) ÷ (high − low).

- below the split: low + √(u × (high − low) × (likely − low))
- otherwise: high − √((1 − u) × (high − low) × (high − likely))

**Example:** 4 / 8 / 20 and u = 0.5. The split is 0.25, so use the second line: 20 − √(0.5 × 16 × 12) = **10.2 lost per 100**.

### 11. Bad, typical and good

Sort the 5,000 results. Bad: 1 in 10 is below it. Typical: the middle. Good: 1 in 10 is above it.

**Small example:** for 2, 4, 5, 6, 7, 8, 9, 10, 12, 15, 18: bad = **4**, typical = **8**, good = **15**.

**Demo café profit:**

| Strategy | Bad | Typical | Good |
|---|---|---|---|
| Change nothing | 1,766 | 5,595 | 10,012 |
| Raise prices 10% | 3,004 | 7,653 | 12,828 |
| More marketing | 2,508 | 6,729 | 9,560 |
| 5% rise + marketing | 3,407 | 7,667 | 12,572 |

### 12. The two chances

chance of losing money = runs with profit below 0 ÷ 5,000
chance of beating "change nothing" = runs where the strategy earns more ÷ 5,000

**Example:** change nothing loses money in 107 runs: 107 ÷ 5,000 = 2.1%, shown as **about 2 in 100**. A 10% rise earns more in 4,101 runs: **about 82 in 100**. Both strategies get the same "luck" in each run, so the difference comes from the decision.

### 13. How accurate 5,000 runs are

margin ≈ 1.96 × √(0.5 × 0.5 ÷ 5,000) = **1.4 percentage points** at worst.

This is only the error from using a limited number of runs. It says nothing about whether the owner's guesses are right.

### 14. What matters most

Move one assumption from low to high, keep the others at likely, and see how far profit moves.

**Example** (raise prices 10%):

| Assumption | At low | At high | Movement |
|---|---|---|---|
| Quiet or busy month | 2,046 | 17,833 | **15,787** |
| Customers lost to the rise | 10,912 | 1,760 | **9,152** |
| Supplier costs | 9,912 | 6,563 | **3,349** |

### 15. Break-even

share of customers you can lose = 1 − old profit per unit ÷ new profit per unit

**Example:** with supplier costs up 10%, profit per visit is 20 − 7.70 = 12.30 now and 22 − 7.70 = 14.30 after a 10% rise. 1 − 12.30 ÷ 14.30 = **14 of every 100**.

For a 10% price cut: 12.30 ÷ 10.30 − 1 = 19.4%, so **at least 20 more per 100**.

### 16. Monthly figures from a sales file

normal = the middle (median) full month; quiet and busy = lowest and highest (needs at least 6 full months)

**Example:** months of 3,500, 3,600, 3,900, 4,000, 4,100, 4,700: normal = (3,900 + 4,000) ÷ 2 = **3,950**, quiet 3,500, busy 4,700.

### 17. Price reaction from a sales file (linear regression)

The idea, with two weeks: price rises 10% and sales go from 1,000 to 896.

elasticity = ln(896 ÷ 1,000) ÷ ln(1.10) = **−1.15**

The app does this across all weeks at once, while also allowing for steady growth and two smooth yearly waves (seasons):

ln(units) = start + elasticity × ln(price) + trend × week number + waves

**Example** (`sample_data/fictional_sales.csv`, 104 weeks): elasticity = **−1.149**, which becomes 100 × (1 − 1.10 ^ −1.149) = **10.4 customers lost per 100**. The file was made with a hidden elasticity of −1.2.

### 18. The 95% confidence interval

interval = estimate ± t × standard error

**Example:** −1.149 ± 1.985 × 0.0878 = **−1.32 to −0.97**, which becomes **8.9 to 11.8 lost per 100**. These fill the low and high boxes.

The estimate is used only if there are at least 52 full weeks, at least 3 prices that each lasted 4 weeks, a highest price at least 5% above the lowest, and the whole interval says higher prices mean fewer customers.

In tests with made-up sales, the range held the true answer about 95 times in 100 with smooth seasons, but only 71 to 95 times in 100 with uneven ones.

---

## Glossary

| Word | Meaning |
|---|---|
| Unit | One sale: an item, a visit or a month of membership |
| Revenue | Money from sales, without VAT |
| Cost per unit (variable cost) | What one more sale costs you |
| Fixed cost | A cost that stays the same however much you sell |
| Profit | Revenue minus all the costs entered |
| Margin | Profit as a share of revenue |
| Profit per unit (contribution margin) | Net price minus cost per unit |
| Demand | How many want to buy |
| Capacity | The most you can serve |
| Elasticity | How strongly customers react to price |
| Scenario | One set of things that might happen |
| Strategy | A choice the owner could make |
| Simulation (Monte Carlo) | Trying the calculation many times with different random values |
| Triangular distribution | A range with a low, likely and high value, where likely comes up most |
| Seed | A starting number that makes random numbers repeat |
| Percentile | The value that a given share of results fall below |
| Median | The middle value |
| Sensitivity analysis | Changing one assumption to see how much the result moves |
| Break-even | The point where a change leaves you no better and no worse off |
| Linear regression | Finding the line that best fits the data |
| Confidence interval | A range showing how unsure an estimate is |
| Correlation and causation | Two things moving together does not prove one caused the other |
| Streamlit | The Python tool that turns the code into a web page |
| Unit test | Code that checks other code gives the right answer |

---

## Likely interview questions

**Did you write this yourself?**
I built it with AI help. The AI wrote the code with me. I set the brief, made the choices and checked the results. I am still learning Python, and I can explain the method.

**What problem does it solve?**
Owners often decide without seeing the range of outcomes. The app shows what could happen under their own assumptions, before they spend money.

**Why a range and not one forecast?**
One number hides the risk. In the demo, a 10% rise makes AED 8,624 if every answer is at "likely", but the typical simulated month is AED 7,653, because the owner's worst answers are further from likely than the best ones.

**Why Monte Carlo?**
Several things are uncertain together: demand, costs and customer reaction. Running many combinations shows how often each result happens. It is easy to explain and needs no advanced maths.

**Why a triangular distribution?**
An owner can give a low, likely and high answer. Asking for a standard deviation would not work.

**Why the same random numbers for every strategy?**
So a difference between strategies comes from the decision and not from luck.

**What is price elasticity?**
The percentage change in demand for a 1% change in price. At about −0.87, a 1% rise loses about 0.87% of customers.

**How did you test it?**
Hand-worked examples became automated tests. A fake-data test hides a known price reaction and checks the app finds it. A review step tried to break it, and the problems found were fixed, such as a large file that froze the app.

**Tell me about a problem you found.**
The price estimate was badly wrong for seasonal businesses: in the worst tests the range held the truth only about 1 time in 5. Adding two yearly waves improved it to 71 to 95 in 100, depending on how uneven the seasons were. The app still warns about this.

**Does past data prove price caused the change?**
No. Ramadan, summer, a promotion or a new competitor could explain it. The app says so beside the estimate.

**What are the main weaknesses?**
It depends on the owner's guesses, uses one average product, ignores links between unknowns, assumes the price curve works for cuts as it does for rises, and has not been tested on real sales data.

**Is this optimization?**
Not in the mathematical sense. It compares up to 4 strategies that the owner chooses. It does not search for the best price.

**Is this predictive analytics?**
Partly. It estimates price reaction from past data and simulates outcomes. It does not forecast next month's sales.

**Why is there no AI inside the app?**
The results need to be repeatable and explainable. The sentences come from fixed rules.

**What would you do next?**
Get feedback from a real owner, then check the estimates against real sales data. Several products and monthly seasons would come after that.
