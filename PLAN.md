# DECISIONLAB: the plan

Step 1 of 10. This file says what the app asks, what it calculates and what it shows. No code exists yet. Later steps build from this file.

**Status:** approved on 25 December 2026, with every suggestion in section 1 accepted.

---

## 1. Choices that were yours (all decided)

You accepted every suggestion below on 25 December 2026.

| # | Question | My suggestion | Why, and what changes otherwise |
|---|---|---|---|
| A | When supplier costs rise or competitors cut prices, does that hit **every** strategy, including "change nothing"? | **Yes** | It is the fair comparison. If costs rise, they rise whether or not you act. Otherwise "change nothing" looks better than it really is. |
| B | What counts as a "bad case" and a "good case"? | **The 1-in-10 bad month and the 1-in-10 good month** | Easy to say aloud. A stricter choice (1 in 20) gives wider, scarier ranges. |
| C | Should the app ask for a **quiet, normal and busy month**, not just one monthly sales number? | **Yes** | This is an addition to your brief. Without it, the chance of losing money would ignore ordinary ups and downs, and look too low. |
| D | Should the app also show a **break-even line**, such as "this price rise beats changing nothing as long as you lose fewer than 14 of every 100 customers"? | **Yes, but it is an extra** | It is an addition to your brief, which you approved. It is one simple formula (section 5.10) and very useful to an owner. |
| E | Are the demo café's numbers (section 3) believable for Dubai? | **Use them for now** | I made them up. You know local cafés better than I do, and they can be changed at any time. |

One more was decided: **where the project folder lives.** It was planned inside OneDrive. Coding projects contain thousands of small files, and OneDrive can lock or duplicate them while syncing. The project moves to `C:\Users\User\Projects\DecisionLab` at the start of step 2. GitHub will then be the backup.

**Decided later, before step 5 (25 December 2026):**

| Question | Your decision | Where |
|---|---|---|
| Break-even for a price cut | Show "you need at least X more customers per 100" | 5.10 |
| Quiet, normal and busy months all the same | Show "This hides your uncertainty" | 7 |
| Part-time staff, such as 2.5 | Allowed | 3.1 |
| Net price exactly equal to cost | Say "You earn nothing on each sale" | 7 |
| "Competitors match" safety rule | Applies to price cuts too | 5.4 |
| Button to reload the demo café | None | 8 |
| "Fictional" notice | Always stays on the page | 8 |
| "Your estimate" on strategy boxes | Keep it | 3.4 |
| Where the premises question goes | Under the strategies | 3.1 |

**Decided after step 5, built in step 6 (25 December 2026):**

| Question | Your decision | Where |
|---|---|---|
| A price cut needing more customers than you can serve | Keep the break-even figure and add "That is more than you can serve" | 5.10 |
| A strategy identical to changing nothing | Say "Same as changing nothing" | 8 |

**Decided after step 6, built in step 7 (25 December 2026):**

| Question | Your decision | Where |
|---|---|---|
| The "Assumptions and working" tab | Build it now, not in step 10 | 8 |
| Which unknowns can you research, for "the biggest unknown you can research" | The customer questions and supplier costs, not how busy the month is | 8 |
| A change that is never worse but often only equal | "Never earned less than changing nothing; earned more in X of 100 runs." | 8 |

**Decided after step 7, built in step 8 (25 December 2026):**

| Question | Your decision | Where |
|---|---|---|
| Dates written like 05/06/2026 | Day first: 5 June | 6 |
| A month that lost rows | Keep it, with a warning naming it (changed after step 8; at first it was skipped) | 6 |
| Identical rows | Remove them only when they have a receipt number. Otherwise keep both and warn | 6 |

**Decided after step 8 (25 December 2026):**

| Question | Your decision | Where |
|---|---|---|
| Sales files with strong seasons | Ask for at least 52 full weeks, instead of 26. The warning stays | 6 |
| Weeks that lost rows, in the price estimate | Skip them, although months that lost rows are kept | 6 |

**Decided after step 9 (25 December 2026):**

| Question | Your decision | Where |
|---|---|---|
| Seasons in the price estimate | Add two smooth yearly waves, keep the warning, and say how often the range held the truth in tests | 6 |
| Upload limit | 10 MB | 10 |
| American (month-first) dates | Stop and say so | 6 |
| Days with no rows | Warn about any gap of 7 days or more | 6 |
| "All of the runs" | Add "with the ranges you gave" | 8 |
| "Earned more" when both options lose money | Say "did better than changing nothing" | 8 |
| Quiet and busy months include past price changes | List it as a limit | 10 |
| Weeks that touch a gap of 7 days or more | Skip them in the price estimate. Months still count | 6 |
| "None of the runs" | Add "with the ranges you gave" there too | 8 |

---

## 2. How the app works, in one minute

1. The owner describes the business **today**.
2. The owner says what might happen **outside their control**: supplier costs and competitors.
3. The owner builds up to 4 **strategies**. The first is always "Change nothing".
4. The owner answers a few "how many of every 100 customers…" questions with a low, likely and high answer.
5. The app plays out each strategy 5,000 times, picking different values from those ranges each time.
6. It shows a bad, typical and good month, the chance of losing money, and which assumptions matter most.

The heart of the app is one chain:

> **customers who want to buy → customers you can serve → revenue → costs → profit**

### Words used here

| Word | Meaning |
|---|---|
| Unit | One sale: an item, a visit or a month of membership |
| Revenue | Money from sales, **without VAT** |
| Cost per unit | What one extra sale costs you, such as beans, milk and a cup |
| Fixed costs | Costs that stay the same however much you sell, such as rent |
| Profit | Revenue minus all the costs entered |
| Margin | Profit as a share of revenue |
| Demand | How many people want to buy, even if you cannot serve them all |
| Capacity | The most you can serve in a month |
| Elasticity | How strongly customers react to price. −0.87 means a 1% price rise loses about 0.87% of customers |

---

## 3. What the owner enters

The examples are the **fictional demo café**, used for every sum in this file.

### 3.1 The business today (per month)

| Input | Demo café | Rules |
|---|---|---|
| Business name and what a "unit" is | Demo Café (fictional), visit | Text |
| Price per unit | AED 21 | Above 0 |
| Does this price include 5% VAT? | Yes | Yes / No. Choose No if you are not VAT registered |
| Units sold in a normal month | 4,000 | Above 0, not above capacity |
| Units wanted in a quiet / busy month | 3,500 / 4,700 | Quiet ≤ normal ≤ busy |
| Cost per unit | AED 7 | 0 or more |
| Fixed costs (rent, power, licences) | AED 22,000 | 0 or more. **Not** staff or marketing, so nothing is counted twice |
| Number of staff | 5 | 1 or more. An owner working alone counts as 1. Part-time is fine, such as 2.5 |
| Average monthly cost per staff member | AED 4,000 | 0 or more |
| Marketing spend | AED 2,000 | 0 or more |
| Most you can serve with today's staff | 4,500 | Above 0 |
| Most the premises could serve with more staff | 6,000 | At least the number above. Asked only if a strategy adds staff, below the strategies |
| Turned away in a normal month | 0 | Asked only if normal sales equal capacity |

If prices include VAT, costs should be entered without the VAT the business claims back. The screen will say so.

### 3.2 What might happen around you (applies to every strategy, see choice A)

| Input | Demo café |
|---|---|
| Change in supplier cost per unit: low / likely / high | +5% / +10% / +18% |
| Change in fixed costs | 0% |
| Competitors: hold, match or cut | Hold |
| If they cut, by how much | 10% |

### 3.3 The strategies (up to 4)

Each strategy can change any mix of these:

- price (%)
- your own cost per unit (%), such as switching supplier
- marketing (AED more or less per month)
- number of staff

| Demo strategy | Price | Marketing | Staff |
|---|---|---|---|
| 1. Change nothing | – | – | – |
| 2. Raise prices 10% | +10% | – | – |
| 3. More marketing | – | +AED 2,000 | – |
| 4. Small rise plus marketing | +5% | +AED 1,000 | – |

### 3.4 The plain-word questions (low / likely / high)

| Question | Demo café | Asked when |
|---|---|---|
| "If you raised prices 10% and competitors did **not** change theirs, how many of every 100 customers would you lose?" | 4 / 8 / 20 | Any price change |
| "If you kept your prices and competitors cut theirs 10%, how many of every 100 would you lose?" | 2 / 5 / 10 | Competitors match or cut |
| "If you spent AED 1,000 more a month on marketing, how many **extra** customers for every 100 you have now?" (the owner can change the 1,000) | 1 / 4 / 7 | A strategy raises marketing |
| "If you stopped all marketing, how many of every 100 would you lose?" | 3 / 8 / 15 | A strategy cuts marketing |

Every input carries a label: **"Your estimate"** or **"From your data"**.

---

## 4. Rules behind the design

- **Changes have settled.** Each result is one possible month after customers have got used to the change, not the first week.
- **"Today" and "Change nothing" can differ.** If supplier costs rise, changing nothing still costs you money. The app shows both.
- **Profit means profit before** corporate tax, loan payments and any owner's pay that was not entered. The screen says this.

---

## 5. Every formula

Unless a line says otherwise, examples use the "likely" answers and nothing else changed.

### 5.1 Remove VAT from the price

> If the price includes VAT: **net price = price ÷ 1.05**. If not: net price = price.

AED 21 ÷ 1.05 = **AED 20**. The other AED 1 belongs to the government, so it is never revenue.

### 5.2 Profit today

> Revenue = net price × units sold
> Profit = revenue − (cost per unit × units sold) − fixed costs − staff cost − marketing
> Margin = profit ÷ revenue

| | AED |
|---|---|
| Revenue: 20 × 4,000 | 80,000 |
| Cost of sales: 7 × 4,000 | −28,000 |
| Fixed costs | −22,000 |
| Staff: 5 × 4,000 | −20,000 |
| Marketing | −2,000 |
| **Profit** | **8,000** |
| **Margin**: 8,000 ÷ 80,000 | **10%** |

If revenue is zero (or rounds to nothing), margin shows as "not available" because you cannot divide by zero.

### 5.3 How customers react to your price

First turn the plain answer into an elasticity:

> **elasticity = ln(1 − customers lost ÷ 100) ÷ ln(1.10)**

"ln" is the natural logarithm, a button on any scientific calculator. We use it because the same curve then works for any size of price change, and customers can never go below zero.

Losing 8 of 100: ln(0.92) ÷ ln(1.10) = −0.0834 ÷ 0.0953 = **−0.875**

Then use it for any price change:

> **price effect = (new price ÷ old price) ^ elasticity**

| Price change | Price effect | Customers from 4,000 |
|---|---|---|
| +10% | 1.10 ^ −0.875 = 0.920 | 3,680 (exactly the 8 in 100 the owner said) |
| +5% | 0.958 | 3,833 |
| −10% | 1.097 | 4,386 |

**Raise prices 10%, with nothing else changing:** net price AED 22, customers 3,680.
Revenue 80,960 − cost of sales 25,760 − other costs 44,000 = **profit AED 11,200**, up from 8,000.

**Weak spot:** the owner is asked about a rise. Using the same curve for a price *cut* is an assumption, and the app will say so.

### 5.4 Competitors

Turn the second answer into a "competitor sensitivity":

> **sensitivity = ln(1 − customers lost ÷ 100) ÷ ln(0.90)**

Losing 5 of 100: ln(0.95) ÷ ln(0.90) = **0.487**

| Competitors… | Effect on customers | +10% price rise: customers | Profit |
|---|---|---|---|
| **Hold** their prices | price effect only | 4,000 × 0.920 = 3,680 | 11,200 |
| **Match** your % change | (new ÷ old price) ^ (elasticity + sensitivity) | 4,000 × 1.10^(−0.388) = 3,855 | 13,822 |
| **Cut** by 10% | price effect × 0.90 ^ sensitivity | 4,000 × 0.920 × 0.95 = 3,496 | 8,440 |

- "Match" means they move by the same percentage as you. If you do not change your price, neither do they.
- "Cut" means they cut whatever you do, so it also hurts "Change nothing".
- **Safety rule:** if everyone raises prices together, the app never lets your customers go *up*. If the answers imply that, elasticity + sensitivity is set to 0. The same rule applies when everyone cuts prices: customers then stay the same.

### 5.5 Marketing, with less gain from each extra dirham

> **extra customers (%) = the owner's answer × log2(1 + extra spend ÷ 1,000)**

"log2" asks "how many times do I double to get here?". The 1,000 is the amount in the question. The answer here is 4 in 100.

| Extra spend | Extra customers | Extra profit after paying for it |
|---|---|---|
| AED 1,000 | 4% = 160 | 160 × 13 − 1,000 = **+1,080** |
| AED 2,000 | 6.34% = 254 | **+1,297** |
| AED 3,000 | 8% = 320 | **+1,160** (more customers, less profit) |

The 13 is what one more visit earns: 20 − 7. This shows the point of the formula: past some level, extra marketing stops paying.

**Cutting marketing** uses a straight line:

> customers lost (%) = answer for stopping everything × (amount cut ÷ current marketing)

Cutting 1,000 of 2,000 when stopping would lose 8%: 8% × ½ = **4% lost**. This is slightly pessimistic for small cuts, on purpose.

### 5.6 Demand: putting it together

> **demand = customers who want to buy today × price effect × competitor effect × marketing effect**

A 4% marketing gain is an effect of 1.04. Effects are multiplied, not added, because each applies to the customers left after the others.

A 5% price rise plus AED 1,000 of marketing: 4,000 × 0.958 × 1.04 = **3,986 customers**.

### 5.7 Staff and capacity

> each staff member's capacity = today's capacity ÷ today's staff
> **new capacity = the smaller of (new staff × capacity each) and the premises limit**
> **units sold = the smaller of demand and capacity**

Each person can serve 4,500 ÷ 5 = 900. Suppose 5,000 people wanted to buy:

| | 5 staff | 6 staff |
|---|---|---|
| Capacity | 4,500 | 5,400 |
| Sold | 4,500 (500 turned away) | 5,000 |
| Profit | 14,500 | **17,000** |

The sixth person brings 500 × 13 = 6,500 and costs 4,000, so profit rises by 2,500. With demand at only 4,000, the same hire would lose AED 4,000 a month. **Staff do not create demand in this app; they only let you serve it.**

### 5.8 Costs

> new cost per unit = cost × (1 + supplier change) × (1 + your own change)
> new fixed costs = fixed costs × (1 + fixed cost change)
> new staff cost = new staff number × average cost per staff member

Supplier costs up 10%: 7 × 1.10 = **AED 7.70**.

**The example from your brief** (price +10%, competitors hold, ingredients +10%):

| | Today | Change nothing | Raise prices 10% |
|---|---|---|---|
| Net price | 20.00 | 20.00 | 22.00 |
| Customers | 4,000 | 4,000 | 3,680 |
| Revenue | 80,000 | 80,000 | 80,960 |
| Cost per unit | 7.00 | 7.70 | 7.70 |
| **Profit** | **8,000** | **5,200** | **8,624** |
| Margin | 10.0% | 6.5% | 10.7% |

### 5.9 The 5,000 runs

One answer hides the risk, so the app does the whole calculation 5,000 times per strategy.

**Picking values.** Each low/likely/high answer becomes a *triangular distribution*: values near "likely" come up most, and nothing falls outside low and high. To pick a value, the computer draws a random number *u* between 0 and 1:

> split = (likely − low) ÷ (high − low)
> if u is below the split: value = low + √(u × (high − low) × (likely − low))
> otherwise: value = high − √((1 − u) × (high − low) × (high − likely))

If low, likely and high are all the same, the formula would divide by zero. In that case the app uses that single value (corrected in step 5).

For 4 / 8 / 20, the split is 4 ÷ 16 = 0.25. If u = 0.5: 20 − √(0.5 × 16 × 12) = 20 − 9.80 = **10.2 customers lost per 100**.

**What is picked:** normal monthly demand, supplier cost change, and the answers to the section 3.4 questions in use. For demand, the three points are the quiet, normal and busy month. If people are turned away, they are added to the normal month, and the busy month must be at least that high.

**What is shown:**

- **Bad case:** 1 month in 10 is worse than this.
- **Typical case:** half the months are better and half are worse.
- **Good case:** 1 month in 10 is better than this.
- **Chance of losing money:** runs with profit below 0 ÷ 5,000. If 85 of 5,000 lose money, that is 1.7%, shown as "about 2 in 100".
- **Chance of beating "Change nothing":** runs where the strategy earns more ÷ 5,000.

**Trial run on the demo café** (a throwaway check; the app's figures will differ slightly because its random numbers differ):

| Strategy | Bad | Typical | Good | Chance of a loss | Beats changing nothing |
|---|---|---|---|---|---|
| Change nothing | 1,600 | 5,600 | 9,900 | about 2 in 100 | – |
| Raise prices 10% | 2,800 | 7,500 | 12,600 | about 2 in 100 | about 82 in 100 |
| More marketing | 2,400 | 6,700 | 9,500 | about 1 in 100 | about 72 in 100 |
| 5% rise + marketing | 3,200 | 7,600 | 12,600 | about 1 in 100 | about 95 in 100 |

Raising prices 10% has a typical profit of 7,500, not the 8,624 in section 5.8. The demo owner's "high" answer (20) is much further from "likely" (8) than the "low" one (4), and costs lean the same way. A single "likely" figure would have been too hopeful.

**Two rules that keep it fair:**

- **Same luck for everyone.** Run 1 uses the same quiet or busy month and the same costs for all strategies. The difference between them then comes from the decision, not from luck.
- **Same inputs, same results.** The random numbers start from a fixed "seed", so they come out the same every time.

**Limits to state in the app:** 5,000 runs make a percentage accurate to about 1.4 points at worst, *if the owner's ranges are right*. More runs cannot fix a poor estimate. The app also picks each value separately, so it does not know that, say, quiet months and competitor cuts may arrive together.

### 5.10 Break-even (choice D, approved)

> **share of customers you can lose = 1 − (old profit per unit sold ÷ new profit per unit sold)**

Here "profit per unit sold" is net price minus cost per unit. With supplier costs up 10%: 1 − (12.30 ÷ 14.30) = **14%**. So a 10% price rise beats changing nothing if you lose fewer than about 14 of every 100 customers. For a price **cut**, the same sum turned around gives the customers you must gain:

> **extra customers needed = (old profit per unit sold ÷ new profit per unit sold) − 1**

A 10% cut makes the net price AED 18: 12.30 ÷ 10.30 − 1 = 19.4%. The app rounds up and says "you need at least 20 more customers per 100". If that is more than the business can serve, the figure stays and the app adds "That is more than you can serve."

This simple version covers price changes only, and only when capacity is not the limit.

### 5.11 What matters most

For each uncertain answer: set it to low, then high, keep the rest at "likely", and see how far profit moves. Rank the movements from largest to smallest.

For "Raise prices 10%":

| Assumption | Profit at low | Profit at high | Movement |
|---|---|---|---|
| Quiet or busy month | 2,046 | 17,833 | 15,787 |
| Customers lost to the price rise | 10,912 | 1,760 | 9,152 |
| Supplier costs | 9,912 | 6,563 | 3,349 |

In plain words: "How busy the month is matters most. After that, it is how many customers leave." This changes one thing at a time, so it does not show two things going wrong together. The 5,000 runs cover that.

---

## 6. The optional sales file (steps 7 and 8)

**Columns needed:** date, units sold, and either price or revenue. If only revenue is given, price = revenue ÷ units. The owner says whether these include VAT.

**Checks, each with a plain message:** missing columns, unreadable dates, missing or negative values, dates in the future, numbers above 1 trillion, rows with more values than columns (such as 1,200 without quotation marks), a quotation mark that is never closed, duplicate rows and an empty file. A file is stopped if more of its dates make sense only month first (American) than are certain some other way. A stretch of 7 days or more with no rows gets a warning that names it. Nothing is silently fixed: the app says how many rows it left out and why. Identical rows are left out only if they have a receipt number. Without one they are kept, with a warning, because two real sales can look the same (your decision).

**What it fills in:** normal month = the median (middle) full month; quiet and busy = the lowest and highest full months, if there are at least 6. A month that lost rows still counts, and the app names it and warns that its total may be too low (your decision). These are labelled "From your data". The owner can overwrite them, and the label then changes to "Your estimate". Removing the file puts the earlier numbers back.

**Details settled when it was built (step 7, can be changed):** CSV or .xlsx (first sheet only). Column names: date, units sold (or units), price or revenue. Dates written in numbers are read day first, so 05/06/2026 is 5 June (your decision). A full month is one the file starts on or before and ends on or after. A repeated row is one identical in every column. A receipt column is one called receipt, invoice, order, transaction or bill, alone or with "number", "no", "id" or "#".

### Estimating price response

Sales are grouped by week. The app then finds the line that best fits:

> **ln(units) = start + elasticity × ln(price) + trend × week number + two yearly waves**

The trend stops general growth being mistaken for a price effect. The two waves do the same for seasons (your decision after step 9). One goes up and down once a year and the other twice, each adding a sine and a cosine of the week number, so that the peak can fall in any week. The method is called *linear regression*. The result is turned back into the same plain question:

> customers lost per 100 from a 10% rise = 100 × (1 − 1.10 ^ elasticity)

An elasticity of −0.875 gives 8, the same number as in section 5.3. Low and high come from the 95% confidence interval, a range showing how unsure the estimate is.

**The estimate is used only if all of these are true.** Otherwise the app says why and uses the owner's answer:

- at least 52 full weeks of sales (your decision; it was 26 at first). One calendar year often holds only 51 full Monday-to-Sunday weeks, so a file needs slightly more than a year
- at least 3 different price levels, each lasting at least 4 weeks (in a row)
- highest price at least 5% above the lowest
- the whole confidence interval says "higher price, fewer customers"

These cut-offs are my judgement, not a law. They were tested on 1,000 fake files each (5% noise and hidden elasticity −1.2 unless it says otherwise). "Held the truth" is how often the true answer was between low and high, among files where the estimate was used. "Wrongly used" is how often the app would use an estimate when price really has **no** effect:

| Fake history | Estimate used | Within 0.2 of the truth | Held the truth | Wrongly used |
|---|---|---|---|---|
| No seasons, 104 weeks, 5 prices | 100% | 98% | 96% | 3% |
| The same with 10% noise | 100% | 78% | 96% | – |
| No seasons, 52 weeks, 3 prices changed every 9 weeks | 100% | 68% | 94% | – |
| No seasons, 52 weeks, 3 prices 5% apart | 88% | 40% | 96% | – |
| **Smooth** seasons of ±15%, 104 weeks, 5 prices | 100% | 98% | 96% | 3% |
| Smooth, 52 weeks, changed every 9 weeks | 100% | 68% | 94% | 4% |
| Smooth, 52 weeks, held 18 weeks (22, 20, 24) | 100% | 56% | 96% | 2% |
| Smooth, 52 weeks, held 18 weeks, only rising | 89% | 44% | 97% | 3% |
| Smooth, 104 weeks, held 18 weeks | 100% | 78% | 95% | 2% |
| **Uneven** seasons, 104 weeks, 5 prices | 100% | 79% | **86%** | 6% |
| Uneven, 52 weeks, changed every 9 weeks | 95% | 38% | **86%** | 12% |
| Uneven, 52 weeks, held 18 weeks (22, 20, 24) | 79% | 30% | **95%** | 4% |
| Uneven, 52 weeks, held 18 weeks, only rising | 53% | 10% | **71%** | 16% |
| Uneven, 104 weeks, held 18 weeks | 99% | 44% | **87%** | 6% |

"Within 0.2" counts all files, used or not. Uneven seasons are a 10-week summer dip, a 4-week Ramadan-like dip that comes earlier each year, and a 3-week festive peak.

Before the yearly waves were added, the range held the truth only about 1 time in 5 in the worst cases, even with two years of sales. Now it is about 95 in 100 with smooth seasons and 71 to 95 in 100 with uneven ones. **Real seasons may be messier than these made-up ones, so the warning stays.** The shortest history allowed still gives a rough answer.

**Details settled when it was built (step 8, can be changed):**

- Weeks run Monday to Sunday. A week that lost rows, that touches a gap of 7 days or more with no rows, or that the file covers only partly, is skipped. (Gaps: your decision. In 60 made-up files, a 10-day gap left a good answer in only 37. Skipping those weeks gave 59, the same as with no gap.) (Months that lost rows are kept. The difference is your decision: a week that is too low could look like a reaction to price.) Free and zero-sale rows are ignored.
- A week's price is the average paid. Weekly prices within 1% of each other count as one level.
- The answers are rounded to one decimal, such as 10.8 customers lost per 100.
- All three answers must still be the file's own for the price reaction to be called "From your data".

**Always shown beside it:** "This is a pattern in your past sales. It does not prove that price caused the change. Ramadan, summer, holidays, promotions or a new competitor could also explain it." Weeks when the business was full also hide real demand, and the app mentions that. It also gives the test results above for smooth and uneven seasons, and says that real ones may be messier.

**Fake-data test:** I create 104 weeks of sales with a hidden elasticity of −1.2, prices from AED 20 to 24 and 5% random noise. The app must recover it **within 0.2**. In a trial of 1,000 fake files, 98% landed inside that margin. With noise doubled to 10%, only 78% did, so messy data really does give weaker answers.

---

## 7. Warnings and rejected inputs

**Rejected, with a message saying how to fix it:**

- missing or non-number values; negative values; a price of 0
- any number above 1 trillion ("too large"), or a marketing question about less than AED 1
- sales above capacity ("You sell more than your maximum. Please check one of them.")
- low, likely and high out of order
- a "lose" answer of 100 or more
- a price change below −50% or above +100%
- cutting more marketing than is spent now; fewer than 1 staff member

**Allowed, with a warning:**

- a price change beyond ±20% when there is no data, because the question was about 10%
- a price outside the range seen in the sales file. If the price reaction comes from the file, this replaces the ±20% warning, and only prices that lasted 4 weeks count
- a price reaction from the file, but no answer yet on whether its prices include VAT
- extra marketing above 3 times the amount in the question
- net price below cost per unit ("You lose money on every sale")
- net price exactly equal to cost per unit ("You earn nothing on each sale")
- low, likely and high all the same, or quiet, normal and busy months all the same ("This hides your uncertainty")
- demand above capacity ("About 500 customers would be turned away")

---

## 8. What the owner sees

One page with four tabs, readable on a phone:

1. **Your business:** the numbers today, and the optional file upload.
2. **What could change:** costs, competitors, strategies and the plain-word questions.
3. **Results:** compare strategies side by side.
4. **Assumptions and working:** every assumption with its label, the formulas and the limits.

```
RESULTS                     Demo Café (fictional)
Monthly profit in AED     bad      typical     good
Change nothing          1,600 ------ 5,600 ------  9,900
Raise prices 10%        2,800 ------ 7,500 ------ 12,600
Chance of losing money: about 2 in 100 for both

In plain words: Raising prices 10% earned more than changing
nothing in about 82 of 100 runs. The biggest unknown you can
research is how many customers would leave.
Based on your estimates, not sales data. [See and change them]
```

Customers, revenue and margin are shown the same way: bad, typical and good.

**Plain-word explanations come from fixed rules**, not AI. Examples:

- beats changing nothing in 80%+ of runs → "earned more in most runs"
- 60–80% → "earned more more often than not"
- 40–60% → "too close to call"
- below 40% → "usually earned less"
- a strategy identical to changing nothing → "Same as changing nothing" instead of any of the above
- when a typical month loses money both with and without the change → "did better" and "did worse" replace "earned more" and "earned less"
- true in every run or in none → "all of the runs, with the ranges you gave" or "none of the runs, with the ranges you gave"
- never earned less, but earned more in fewer than 80% → "Never earned less than changing nothing; earned more in X of 100 runs."
- the biggest unknown you can research = the customer answer or supplier cost that moves profit most (section 5.11)
- chance of losing money above 20% → always shown as a risk, even if typical profit is higher

The app never says "you should" or "you will earn".

**Charts (step 6).** For profit, units sold, revenue and margin: one line per strategy from the bad to the good case, with a dot at the typical one, and the figures in a table underneath. For "what matters most": ranked bars for each strategy. Names are written above the bars so that they fit on a phone.

---

## 9. How it will be built

**Ways I considered:**

| Way | For | Against |
|---|---|---|
| **Maths in its own files, screens separate (chosen)** | The maths can be tested and explained without opening the app | A few more files |
| Everything in one Streamlit file | Quickest start | Hard to test, easy to break |
| Do the maths in Excel, with the app as a front | Familiar | Slow for 5,000 runs, and hard to test |

| File | Job | Step |
|---|---|---|
| `app.py` | The screens | 2, 4, 6 |
| `decisionlab/engine.py` | Sections 5.1 to 5.8, and 5.10 | 3 |
| `decisionlab/checks.py` | Section 7 | 3, 4 |
| `decisionlab/demo.py` | The fictional café | 4 |
| `decisionlab/simulate.py` | Sections 5.9 and 5.11 | 5 |
| `decisionlab/explain.py` | Plain-word rules (sentences on the Results tab) | 5, 6 |
| `decisionlab/charts.py` | The charts | 6 |
| `decisionlab/salesfile.py` | Reading and checking files | 7 |
| `decisionlab/assumptions.py` | The "Assumptions and working" tab | 7 |
| `decisionlab/fakedata.py`, `sample_data/` | Made-up sales for testing | 7 |
| `decisionlab/price_response.py` | Section 6 estimate | 8 |
| `tests/` | The worked examples in this file, as automatic tests | 3 onwards |

**Rounding:** the maths keeps full decimals. Only what is shown on screen is rounded.

---

## 10. What the app will not do

- Prove cause and effect, or promise a result.
- Separate past price changes from busy and quiet months. In a sales file, those months already include them, so using them with the price reaction may count part of the effect twice.
- Model several products at once. It uses one average price and one average cost.
- Show month-by-month effects, seasons, one-off costs (such as new menus), corporate tax or loans.
- Handle costs charged as a share of price, such as delivery-app commission, automatically. The owner can include them in cost per unit, but they will not rise with the price.

**Two honest points about free hosting:**

- **Uploads:** a file travels to Streamlit's servers and is held in memory while the page is in use. Our app will not save it. Files can be up to 10 MB, so that one huge file cannot stop the site for everyone. The screen will say this and ask owners to remove customer names first.
- **Sleeping:** free apps go to sleep when nobody visits. The first visitor may have to press a button and wait. Open the link yourself before an interview.

---

## 11. How to check this plan yourself

About 15 minutes with a phone calculator:

1. **Section 5.2:** add up today's profit. You should get 8,000.
2. **Section 5.8, last column:** 22 × 3,680 = 80,960. Then 7.70 × 3,680 = 28,336. Then 80,960 − 28,336 − 44,000 = **8,624**.
3. **Section 5.7:** 5,000 × 13 − 48,000 = **17,000** (other costs are 48,000 with the sixth person).
4. **Section 3:** read each question as if you owned a café. Could you answer it without looking anything up?
