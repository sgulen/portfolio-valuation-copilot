# Decision Memo — Portfolio & Valuation Copilot

AI disclosure: I used OpenAI Codex, Gemini, and Purdue GenAI Studio (with manual verification) to assist with code integration, test scaffolding, and qualitative risk synthesis. Every number below is generated from `src/results.py` (`docs/visible-output.json`), and the analysis and decision are mine.  
Educational notice: This memo is for educational purposes only and is not investment advice.

## Two-Part Recommendation and Committee Ask
1. **Part 1 — Investment Action: REJECT ALLOCATION.** Do not allocate Meridian capital now. Under the integrated system, `COST` receives **0% weight** (`$466.75/share` DCF value vs. `$880.00` market reference; `-11.91%` implied 5-year annual return), and the core constrained mix (`60% BIL / 40% ACWI`) fails the **36-month estimation-window stop trigger** with a **25-percentage-point shift** (to `85% BIL / 15% ACWI`, exceeding the `10%` limit).
2. **Part 2 — System Approval Verdict: DEFER / REVISE FOR DECISION USE.** Do not approve the system for live committee capital deployment yet. I ask the committee to authorize a methodology revision replacing trailing 58-month sample means with stabilized return expectations and unifying the corporate valuation and ETF market feeds on one automated live as-of date.

## Intended Client, Mandate, and As-Of Boundary
- **Client & Horizon:** Meridian institutional endowment reserve sleeve operating under a **7-year investment horizon**, targeting **CPI + 4.00% net of costs** (`2.50% + 4.00% = 6.50%` nominal net hurdle), at least **3.00%** in liquid Treasury reserves (`BIL + IEF`), an **8.00% single-issuer cap**, and a binding **15.00% maximum 12-month loss limit**.
- **As-Of Dates:** `2026-09-01` for ETF monthly adjusted-close prices (`58` complete monthly returns; the partial `2026-10-22` row from Project 2 was removed); `2026-11-07` retained SEC EDGAR 10-K snapshot for `COST` (`$303,154M` FY2026 revenue, `$9,382M` owner earnings).

## Integrated Evidence (Single Source of Truth: `docs/visible-output.json`)
- **Corporate Research Gate (Project 1 Repaired — `COST`):**
  - Component WACC is **8.27%** (`4.25%` 10-year risk-free rate, `0.85` beta, `5.00%` ERP, `5.25%` pretax debt cost, `25%` tax, `5%` debt weight).
  - Retaining **2.0% of revenue (`$6,063.1M`)** as required operating cash leaves **`$5,936.9M`** excess cash in the bridge (`$209,300.7M` EV → **`$207,237.7M`** equity value → **`$466.75/share`**).
  - Although `COST` passes the Buffett (`3/3`) and Burry (`2/2`) 10-K quality screens (failing Graham only on its `1.06` current ratio), its DCF base case sits **-46.96%** below the `$880.00` market reference (`$337.31` downside case; `0.69x` DCF EV/Revenue vs. `1.25x` declared peer multiple = `$848.83/share`). Its `-11.91%` DCF-implied annual return enters the portfolio optimizer, keeping `COST` at **0%**.
- **Portfolio & Four-Stress Results (Project 2 Repaired):**
  - **Equal weight** (`20%` each across `BIL, IEF, LQD, ACWI, COST`) earns **-0.08% net** (`-22.41%` worst 12 months) and **FAILS**.
  - **Benchmark (`40% LQD / 60% ACWI`)** earns `6.79%` gross, which drops to **6.44% net** after `0.35%` cost drag — **FAILING** both the `6.50%` `CPI + 4%` net hurdle (`-0.06%` margin) and the `3.00%` reserve floor (`0.00%`).
  - **Base Constrained Mix (`60% BIL / 40% ACWI / 0% COST`)** clears all base rules at `7.00%` gross, `0.31%` cost drag, **6.69% net return** (`+0.19%` margin over `CPI + 4%`), `6.05%` volatility, `-6.51%` worst 12-month loss, and `60.00%` reserve.
  - **Four Stresses:** Under `+50 bps` cost stress (`55% BIL / 45% ACWI`, `6.59%` net), `-150 bps` equity-return stress (`50% BIL / 50% ACWI`, `6.74%` net), and tightened constraints (`60% BIL / 40% ACWI`), feasible mixes remain; however, under the **36-month window stress** the mix jumps to **`85% BIL / 15% ACWI` (`25%` shift)**, violating the `10%` stop condition.

## What the System Cannot Establish & Reversal Triggers
- **What the system cannot establish:** Trailing 58-month ETF averages are not forward-looking expected returns; single-stock volatility/correlation (`22%` vol, `0.60` correlation to `ACWI`) is parameterized rather than estimated from daily equity history; and offline mode relies on analyst-entered market price and bridge balances unless live SEC EDGAR is queried.
- **Reversal triggers:** Reconsider capital allocation only when (1) the 36-month estimation-window weight shift drops **below 10 percentage points**, (2) net return clears `CPI + 4%` under `+50 bps` cost stress without increasing equity risk above the `15%` max-loss cap, and (3) `COST` (or a candidate equity sleeve) shows positive DCF-implied return alongside passing Buffett/Burry 10-K checks.

## AI Disclosure Reference
Full prompts, two-model comparison, challenged AI claim, output-guard results, and the Locked Changed-Input Record appear in [docs/validation-and-ai-use.md](validation-and-ai-use.md).
