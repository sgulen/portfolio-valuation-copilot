# Validation and AI Use Record

## Sources and As-Of Boundary
- **Portfolio prices:** `data/prices.csv` (`BIL`, `IEF`, `LQD`, `ACWI`) monthly adjusted-close prices through **2026-09-01** (`58` complete monthly returns; partial `2026-10-22` observation excluded from analysis).
- **Corporate fundamentals:** Retained `2026-11-07` SEC EDGAR 10-K snapshot for `COST` (`$303,154M` FY2026 revenue, `$9,382M` owner earnings, `1.06` current ratio, `1.49` liabilities/equity), with optional live EDGAR lookup via `src/edgar_facts.py`. Non-10-K DCF bridge/market inputs are explicitly marked as analyst assumptions.

## Automated Verification Results (`python -m unittest discover -s tests -v`)
All **8 tests** passed after my final code edit (`Ran 8 tests in 5.068s — OK`):
1. **Independent Lab 05 DCF known-answer check:** `$27.4974/share` within `$0.01` (`PASS`, separate from `COST`).
2. **Independent 2-asset analytic portfolio check:** `6.00%` expected return and `sqrt(0.0125) = 11.1803%` volatility (`PASS`, separate from `prices.csv`).
3. **Complete-month integrity check:** Confirms `as_of_date == "2026-09-01"` and `observations == 58` (`PASS`).
4. **Loud-failure validation check:** `terminal_growth = 12%` >= `WACC` returns `valid = False` with explicit failure message (`PASS`).
5. **Cross-component contradiction & propagation check:** At `$880.00/share`, `COST` implied return is `-11.91%` and receives `0%` weight; even when forced to a deep discount (`$200.00/share`, corporate gate `PASS`), the `8%` single-issuer cap bounds `COST` weight and the `25%` 36-month window shift still triggers `REJECT ALLOCATION` (`PASS`).
6. **AI Output Guard check:** `audit_ai_output` catches unprinted numeral `$999.99` and contradictory allocation phrases (`PASS`).
7. **Evidence-graph completeness check:** `docs/evidence-graph.csv` has all 11 required columns and no empty cells (`PASS`).

## Locked Changed-Input Record
- **Timestamp (ET) & Pre-Run Git Commit URL:** 2026-12-10 11:08 PM ET | https://github.com/sgulen/portfolio-valuation-copilot/commit/6ec00ba73f93fc82e6682df501cf861bdded75a2
- **Input changed:** market_share_price in CorporateInputs 
- **Old value -> New value (with units):** $880.00/share -> $400.00/share
- **Human AI-off prediction (mechanism, direction, magnitude, decision effect):**
  - *Mechanism:* By lowering market price below $466.75, COST's 5-year DCF implied annual 5-year return becomes positive, making corporate_gate output PASS. The 8% COST cap remains under Meridian's 36-month window shift (>= 10%), keeping the decision to Reject Allocation.
  - **Timestamp (ET) & Post-Run Git Commit URL:*** 2026-12-10 11:44 PM ET | https://github.com/sgulen/portfolio-valuation-copilot/commit/78838a160accb038199d5a01f9a3ea95200b5655 
  **Observed Result After AI-Closed Run:**
  - *Before:*
  - COST DCF value = $466.75/share (-46.96%)
  - implied 5Y annual return = -11.91%
  - Corporate Gate = WATCH
  - Equal weight = -0.08% net (-22.41% worst 12m, FAIL)
  - Constrained mix = 60% BIL / 40% ACWI / 0% COST (6.69% net, 6.05% vol, -6.51% worst 12m, PASS)
  - 36m Window Shift = 25%; Portfolio Action = Reject Allocation
  - System Verdict = Defer/Revise
  **- *After:***
    - COST DCF value = $466.75/share (+16.69% upside)
    - Implied 5Y annual return = +3.13%
    - COST Corporate Gate = PASS; Equal weight improved to 2.93% net (-13.21% worst 12m, still FAIL)
    - Constrained mix stayed 60% BIL / 40% ACWI / 0% COST (6.69% net, 6.05% vol, -6.51% worst 12m, PASS)
    - 36m Window Shift = 25.00%
    - Portfolio Action = Reject Allocation
    - System Verdict = Defer/Revise
  **- *Match & Diagnosis:*** Lowering the market price from $880.00 to $400.00 changed COST's DCF implied 5-year return from -11.91% to +3.13% and moved corporate gate from WATCH to PASS, lifting the equal-weight portfolio return from -0.08% to 2.93%. However, COST stayed at 0% in the constrained minimum-volatility mix because its 3.13% implied return and 22% assumed volatility are dominated by BIL and ACWI, and the 25.00% 36-month window shift kept the committee verdict at Reject Allocation/Defer/Revise.

## Generative AI Use, Two-System Comparison, and Challenged Claim
- **AI Systems Used & Compared:**
  1. **OpenAI Codex / Gemini:** Used for modular development, test scaffolding, and Streamlit integration.
  2. **Purdue GenAI Studio (`src/ai_advisor.py::call_genai_studio` / Manual Protocol):** Used inside the application for qualitative risk synthesis over `printed_evidence_text(bundle)`.
- **Independent Comparison:** When evaluating the same verified evidence, **Codex** initially overlooked the partial `2026-10-22` month in `prices.csv` and allowed sidebar stress tables to stay static on default parameters, whereas **Gemini** caught the partial-month annualization error (`59` vs `58` returns), verified the `25%` vs `20%` shift mechanics, and added the `unprinted_numbers` + verdict-consistency guard in `src/ai_advisor.py`.
- **Key Prompt Used (In-App Load-Bearing AI):** `src/ai_advisor.py::build_committee_prompt` restricts the LLM strictly to `VERIFIED SYSTEM EVIDENCE` and asks for corporate-vs-portfolio tension, qualitative risk synthesis, and 3 committee challenge questions.
- **Documented AI Quality Check:** Early AI-generated drafts placed inconsistent headline numbers in `decision-memo.md` (e.g., `$22.09` vs. `$25.80`; `60/40` from partial-month `2026-10-22` data; and zero cost drag) and wrote `"the student's responsibility"` in third person. The final workflow uses `export_results.py` as a single JSON source of truth, deducts explicit TER + rebalancing costs, and enforces `audit_ai_output()` so unprinted numerals are flagged automatically.
- **Reflection (What AI Did Well vs. Struggled With):** AI accelerated Streamlit scaffolding, test cases, and edge-case checks, but struggled with subtle finance data conventions (partial-month return annualization, net-of-cost vs. gross return comparisons, and keeping written memo numbers synchronized with code output).
