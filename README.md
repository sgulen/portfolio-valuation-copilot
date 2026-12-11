# Portfolio & Valuation Copilot

An explainable Python and Streamlit decision workbench that connects corporate valuation, 10-K quality screens, portfolio construction, mandate constraints, cost treatment, stress testing, and a guarded generative-AI committee brief.

I built this capstone to answer a practical question: **can a portfolio recommendation still pass when a company-level valuation gate, portfolio rules, implementation costs, and estimation-window stress are evaluated together?** In this run, the system’s answer is no: it rejects immediate allocation and defers live decision use until the methodology is revised.

> Educational purposes only. This project is not investment advice.

## Decision at a glance

| Decision | Result |
| --- | --- |
| Portfolio action | **REJECT ALLOCATION** |
| System approval verdict | **DEFER / REVISE** |
| COST constrained weight | **0.00%** |
| Base constrained mix | **60% BIL / 40% ACWI** |
| 36-month stress mix | **85% BIL / 15% ACWI** |
| Weight shift | **25 percentage points** |
| Stop trigger | **10 percentage points** |

The base constrained mix clears its `CPI + 4%` net hurdle, but the 36-month estimation-window stress moves the recommended mix by 25 percentage points—well above the 10-point stop trigger. That instability is why the system does not approve live capital deployment.

## What the workbench does

The application connects three decision layers:

1. **Corporate finance gate** — builds a component WACC, bridges enterprise value to equity value, runs a DCF and peer cross-check, and evaluates Buffett, Graham, and Burry-style 10-K screens for Costco Wholesale Corp. (`COST`).
2. **Portfolio and robo-advisor engine** — loads complete monthly ETF returns, applies a client mandate, deducts explicit costs, enforces reserve and issuer limits, and selects a constrained lowest-volatility mix.
3. **AI committee brief** — supplies verified Python evidence to Purdue GenAI Studio or the documented manual protocol, then audits generated text for unsupported numbers and verdict contradictions.

The Streamlit app exposes the inputs, intermediate calculations, four required stress cases, visible evidence, and final recommendation in one place.

## Key results from the current run

### Corporate valuation gate

| Measure | Result |
| --- | ---: |
| WACC | **8.27%** |
| DCF value per COST share | **$466.75** |
| Market reference | **$880.00** |
| DCF gap to market | **-46.96%** |
| DCF-implied annual return | **-11.91%** |
| Corporate gate | **WATCH** |
| COST weight in constrained portfolio | **0.00%** |

The DCF retains 2.0% of revenue as required operating cash, leaving `$5,936.9M` of excess cash in the equity bridge. The peer cross-check is `0.69x` DCF-implied EV/Revenue versus a declared `1.25x` peer multiple.

### Base constrained portfolio

| Measure | Result |
| --- | ---: |
| Allocation | **60% BIL / 40% ACWI** |
| Gross return | **7.00%** |
| Cost drag | **0.31%** |
| Net return | **6.69%** |
| Margin over CPI + 4% | **+0.19%** |
| Volatility | **6.05%** |
| Worst 12-month loss | **-6.51%** |
| Reserve-eligible weight | **60.00%** |
| Verdict | **PASS** |

### Four stress cases

The engine also evaluates a 36-month estimation window, a `-150 bps` equity-return haircut, a `+50 bps` implementation-cost shock, and tightened constraints. The 36-month case is the binding failure: it changes the constrained mix from `60% BIL / 40% ACWI` to `85% BIL / 15% ACWI`, a 25-point shift.

## Quick start

### First run

Open PowerShell and run:

```powershell
cd "C:\Users\roseg\OneDrive\Desktop\Finance_AI_Selin_Gulen\portfolio-valuation-copilot"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### Run the app again

```powershell
cd "C:\Users\roseg\OneDrive\Desktop\Finance_AI_Selin_Gulen\portfolio-valuation-copilot"
.\.venv\Scripts\Activate.ps1
python -m streamlit run app.py
```

Open <http://localhost:8501>. Press `Ctrl+C` in PowerShell to stop Streamlit.

If PowerShell blocks activation, use the environment’s interpreter directly:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

### Re-run validation and exports

```powershell
python -m unittest discover -s tests -v
python export_results.py
```

`export_results.py` regenerates [`docs/visible-output.json`](docs/visible-output.json) and [`docs/visible-output.md`](docs/visible-output.md) from the calculation results. The fresh-environment commands, timings, and headless HTTP check are recorded in [`docs/cold-run-log.md`](docs/cold-run-log.md).

## Data boundary and assumptions

- ETF prices for `BIL`, `IEF`, `LQD`, and `ACWI` use monthly adjusted-close data through **2026-09-01**, producing **58 complete monthly returns**. The partial `2026-10-22` observation is excluded.
- The `COST` quality screen uses the retained **2026-11-07** SEC EDGAR 10-K snapshot, including `$303,154M` FY2026 revenue and `$9,382M` owner earnings.
- DCF bridge cash, debt, diluted shares, market price, and peer multiple are explicit analyst assumptions in offline mode unless a live SEC EDGAR fetch is enabled.
- Trailing historical returns are estimates from the selected sample, not forward-looking forecasts. `COST` volatility and covariance inputs are parameterized rather than estimated from daily equity history.

## Validation and evidence

The project is designed so that important claims can be traced from visible output to a calculation, validation test, owner, and reversal trigger.

- [`docs/visible-output.json`](docs/visible-output.json) — machine-readable source of truth for displayed results.
- [`docs/visible-output.md`](docs/visible-output.md) — readable export of the same results.
- [`docs/evidence-graph.csv`](docs/evidence-graph.csv) — claim-to-evidence graph with validation and ownership fields.
- [`docs/decision-memo.md`](docs/decision-memo.md) — committee recommendation and reversal conditions.
- [`docs/validation-and-ai-use.md`](docs/validation-and-ai-use.md) — AI disclosure, prompts, output guard, and validation record.
- [`docs/cold-run-log.md`](docs/cold-run-log.md) — fresh environment and application verification log.

The test suite covers known-answer calculations, complete-month handling, loud failure behavior, cross-component wiring, the AI output guard, and the evidence-graph schema. The current suite passes **8/8 tests**.

## Repository map

| Path | Purpose |
| --- | --- |
| [`app.py`](app.py) | Streamlit decision workbench |
| [`src/corporate.py`](src/corporate.py) | WACC, DCF, reverse DCF, peer check, and 10-K screens |
| [`src/edgar_facts.py`](src/edgar_facts.py) | SEC EDGAR XBRL parsing and quality panels |
| [`src/portfolio_engine.py`](src/portfolio_engine.py) | Complete-month loader, optimizer, costs, hurdle, and loss checks |
| [`src/results.py`](src/results.py) | Single source of truth connecting corporate and portfolio outputs |
| [`src/ai_advisor.py`](src/ai_advisor.py) | AI prompt builder, integration, manual fallback, and output audit |
| [`export_results.py`](export_results.py) | Regenerates visible JSON and Markdown outputs |
| [`tests/test_capstone.py`](tests/test_capstone.py) | Automated validation suite |
| [`docs/manifest.md`](docs/manifest.md) | Submission and evidence checklist |

## Further reading

- [Decision memo](docs/decision-memo.md)
- [Launch post](docs/launch-post.md)
- [Validation and AI-use record](docs/validation-and-ai-use.md)
- [Visible output](docs/visible-output.md)
- [Evidence graph](docs/evidence-graph.csv)

I built this as an educational financial-analysis system. It is not a recommendation to buy, sell, or hold any security, and it should not be used for live investment decisions without independent review.
