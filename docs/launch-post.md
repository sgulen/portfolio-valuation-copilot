# Why a Great Company Can Still Be a Bad Portfolio Trade (and Why Our System Said No)

AI disclosure: I used OpenAI Codex, Gemini, and Purdue GenAI Studio (with deterministic Python validation) to build and pressure-test this integrated financial analysis system. All financial judgments and decisions are mine.  
Educational notice: This article and application are for educational purposes only and are not investment advice.

Most finance projects live in separate silos. Corporate finance models ask: *"What is this business worth?"* Portfolio optimization models ask: *"Which historical weights minimize volatility?"* When you wire those two worlds together—and force every number through real-world cost, data-hygiene, and loss-limit checks—the result is rarely a neat "Buy" signal. More often, an honest integrated system tells the investment committee **"No."**

For my FIN 43900 capstone, I built the **Portfolio & Valuation Copilot**, a Python and Streamlit decision workbench that connects a corporate-finance valuation and 10-K quality gate (`COST`) directly to a personalized robo-advisor and institutional portfolio optimizer (`BIL`, `IEF`, `LQD`, `ACWI`). Along the way, I had to repair several subtle bugs from my earlier standalone models—bugs that illustrate exactly why automated AI finance workflows need hard deterministic guardrails.

### Step 1: Fixing the Hidden Bugs First
Before combining corporate valuation with portfolio optimization, I audited my earlier deliverables and uncovered three issues that distort committee decisions if left unfixed:
1. **The Partial-Month Trap:** In my earlier ETF price file, the final observation (`2026-10-22`) fell only three weeks after `2026-09-01`, yet the return engine annualized that three-week move as a full month (`× 12`). Trimming to the 58 complete monthly returns through `2026-09-01` changed the baseline numbers immediately.
2. **Gross vs. Net-of-Cost Illusion:** A `40% LQD / 60% ACWI` benchmark looked like it cleared a `6.50%` (`CPI + 4%`) return objective at `6.79%` gross—until I deducted `35 bps` of ETF expense ratios and rebalancing costs, dropping its net return to **`6.44%` (FAIL)**, before even counting its `0%` Treasury reserve violation.
3. **Opaque WACC and Gross Cash:** Adding `100%` of balance-sheet cash to enterprise value assumes a retailer needs zero cash to keep the lights on. I added an explicit **2.0% operating-cash policy** (`$6,063.1M` retained for operations, leaving `$5,936.9M` excess cash in the bridge) and built WACC transparently from components (`8.27%` from a `4.25%` risk-free rate, `0.85` beta, and `5.00%` equity risk premium).

### Step 2: Connecting Corporate Valuation to Portfolio Allocation
In the integrated pipeline, Costco (`COST`) passes Warren Buffett's ROE/owner-earnings screens (`3/3`) and Michael Burry's cash-conversion/leverage checks (`2/2`). On business quality alone, it looks attractive. Yet when the corporate DCF runs with `8.27%` WACC and our excess-cash bridge, it values `COST` at **`$466.75/share`** against an **`$880.00`** market reference—an implied 5-year annualized return of **`-11.91%`**.

Because `src/results.py` passes that corporate valuation return directly into the Meridian optimizer (subject to an `8%` single-issuer cap and a `15%` max 12-month loss rule), the optimizer assigns **`COST` a `0%` weight**. Even a wonderful business gets gated out when valuation math offers negative expected return.

### Step 3: Four Stresses and a Honest "Reject"
Even on the remaining core ETFs, the base constrained mix (`60% BIL / 40% ACWI`) clears `CPI + 4%` (`6.50%`) by just **19 basis points** (`6.69%` net of `0.31%` cost drag). When I ran the four mandatory stresses—estimation window (`36` months), equity return haircut (`-150 bps`), implementation cost (`+50 bps`), and tightened constraints—the **36-month window stress** flipped the portfolio from `60% BIL / 40% ACWI` to **`85% BIL / 15% ACWI`**, a **25-percentage-point shift** that breaks our `10%` stop trigger.

### Step 4: Load-Bearing AI With a Number Guard
To handle work Python math cannot do—synthesizing qualitative 10-K risks alongside portfolio stress tension—the app includes a Purdue GenAI Studio integration (`src/ai_advisor.py`). Crucially, every AI-generated paragraph passes through `audit_ai_output()`, which parses every numeral in the response and flags anything not printed by the Python engine, while blocking contradictory "buy" phrasing when the deterministic verdict is `REJECT ALLOCATION`.

### The Takeaway
The best financial AI systems are not black boxes that tell you what you want to hear. By putting deterministic corporate valuation, complete-month data hygiene, explicit cost drags, and numeric output guards around generative AI, our system reached the only defensible call: **Reject immediate allocation, and defer live system adoption** until return expectations stabilize below the `10%` stop trigger.
