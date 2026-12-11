# Portfolio & Valuation Copilot — Integrated Financial Analysis Capstone

AI disclosure: I used AI coding assistants (OpenAI Codex and Gemini) to help develop, test, and integrate the Python modules, and Purdue GenAI Studio (with a documented manual-protocol fallback) for qualitative 10-K and mandate risk synthesis. All financial assumptions, model choices, validation checks, and final recommendations are mine.  
Educational notice: This system is for educational purposes only and is not investment advice.

## Committee Decision (Two-Part Recommendation)
- **Part 1 — Portfolio Action:** **REJECT ALLOCATION.** Keep capital unallocated (`COST` weight = `0%`; core `BIL 60% / ACWI 40%` stays unallocated).
- **Part 2 — System Approval Verdict:** **DEFER / REVISE.** Do not approve the integrated system for live decision use until the `25%` 36-month estimation-window weight shift is reduced below the `10%` stop trigger (e.g., via shrinkage or regime-conditioned return inputs) and market/10-K valuation inputs share one automated live as-of feed.

## What This System Integrates
- **Corporate Finance Module (`src/corporate.py`):** Provides component-built valuation and 10-K quality screens for **Costco Wholesale Corp. (`COST`)** (or any user-entered ticker). Core design decisions:
  1. Component-built **WACC** (`8.27%` from `4.25%` risk-free rate, `0.85` beta, `5.00%` ERP, and after-tax debt).
  2. Explicit **operating-cash policy** retaining `2.0%` of revenue (`$6,063.1M`) as required working liquidity so only excess cash (`$5,936.9M`) enters the equity bridge.
  3. Declared **peer EV/Revenue cross-check** (`0.69x` DCF-implied vs. `1.25x` peer multiple).
  4. Outputs **`dcf_implied_annual_return` (`-11.91%`)**, **`downside_loss_pct` (`-61.67%`)**, and **`corporate_gate` (`WATCH`)** directly into the portfolio optimizer.
- **Portfolio & Robo-Advisor Investment Management (`src/portfolio_engine.py`, `src/results.py`):** Combines historical return analysis, mandate personalization, cost-aware optimization, and stress testing. Core controls:
  1. **Complete-month discipline:** Excludes the partial `2026-10-22` row from analysis, retaining `58` complete monthly returns through `2026-09-01`.
  2. **Explicit cost deduction & `CPI + 4%` hurdle:** Deducts ETF TER (`14–32 bps`) + rebalancing cost (`10 bps`) and compares net return (`6.69%`) against `CPI + 4%` (`6.50%`, leaving `+0.19%` margin).
  3. **Binding 12-month loss limit (`15.00%`)** + **8% single-issuer cap**.
  4. **Dynamic sidebar wiring across all 4 required stresses:** 36-month window, `-150 bps` equity estimate haircut, `+50 bps` cost shock, and tightened constraints.
- **Load-Bearing Generative AI & Guard (`src/ai_advisor.py`):**
  - Function: `src/ai_advisor.py::call_genai_studio` (Purdue GenAI Studio API / documented Manual AI Protocol fallback) + `src/ai_advisor.py::audit_ai_output` (numeric grounding + verdict-consistency guard).

## Setup and Run

Open PowerShell and move into the repository:

```powershell
cd "C:\Users\roseg\OneDrive\Desktop\Finance_AI_Selin_Gulen\portfolio-valuation-copilot"

# First run only: create the local environment and install dependencies.
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

For later runs, activate the existing environment and launch the app:

```powershell
cd "C:\Users\roseg\OneDrive\Desktop\Finance_AI_Selin_Gulen\portfolio-valuation-copilot"
.\.venv\Scripts\Activate.ps1
python -m streamlit run app.py
```

Open `http://localhost:8501` in a browser. Press `Ctrl+C` in PowerShell to stop Streamlit.

Run the validation and export steps when you want to recheck or refresh the visible outputs:

```powershell
python -m unittest discover -s tests -v
python export_results.py
```

If PowerShell blocks environment activation, run Streamlit directly from the existing environment:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

For the documented fresh-environment timing and headless HTTP check, see [`docs/cold-run-log.md`](docs/cold-run-log.md).

### Cold-run command sequence

The complete first-run sequence is:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python export_results.py
python -m streamlit run app.py
```

## Repository Map
- `app.py` — Streamlit web application combining corporate research gate, portfolio/4-stress engine, and GenAI brief + output audit.
- `src/corporate.py` — Component WACC, operating-cash bridge, FCFF DCF, reverse DCF, peer check, and Lab 05 benchmark.
- `src/edgar_facts.py` — SEC EDGAR 10-K XBRL parser and Buffett/Graham/Burry panel screens.
- `src/portfolio_engine.py` — Complete-month loader, cost-adjusted optimizer, `CPI + 4%`, worst-12-month loss check, and analytic 2-asset test.
- `src/results.py` — Single source of truth connecting corporate outputs into portfolio scenarios and 4 stresses.
- `src/ai_advisor.py` — Purdue GenAI Studio integration, manual protocol prompt builder, and `audit_ai_output` guard.
- `export_results.py` — Generates `docs/visible-output.json` and `docs/visible-output.md`.
- `tests/test_capstone.py` — Independent known-answer, complete-month, loud-failure, cross-component, and AI-guard tests.
- `docs/` — Visible output, decision memo, validation & AI-use record, launch post, evidence graph, cold-run log, and manifest.

## Data Sources and Limitations
- ETF monthly adjusted-close prices (`BIL`, `IEF`, `LQD`, `ACWI`) from Yahoo Finance through `2026-09-01` (`58` complete monthly returns).
- `COST` 10-K quality snapshot retained from my `2026-11-07` SEC EDGAR run (`$303,154M` FY2026 revenue, `$9,382M` owner earnings, `1.06` current ratio, `1.49` liabilities/equity). Non-10-K DCF bridge cash/debt/shares/price and peer multiple are explicit analyst assumptions in offline mode unless live SEC EDGAR fetch is enabled.
- Trailing historical return estimates are not forward-looking forecasts, and single-stock covariance to ETFs is parameterized rather than estimated from daily equity history.
