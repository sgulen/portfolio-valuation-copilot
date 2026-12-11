# Visible Executed Output

Generated directly from `src/results.py` via `python export_results.py` (single source of truth).

## Two-Part Committee Recommendation
- **Part 1 — Portfolio Action:** REJECT ALLOCATION
- **Part 2 — System Approval Verdict:** DEFER / REVISE
- **Summary:** Reject immediate allocation and defer system adoption for live capital: 36-month window shifts weights by 25% (>= 10% stop trigger).
- **Reversal Trigger:** Reconsider allocation only if 36-month weight shift falls below 10 percentage points, net return clears both 6.50% and CPI+4% (6.50%) under +50 bps cost stress, and COST DCF implied annual return turns positive with Buffett/Burry screens passing.

## Project 1 Repaired — Corporate Research Gate (COST)
- **As-of date:** 2026-09-01 (10-K snapshot retained from 2026-11-07 EDGAR run)
- **Component WACC:** 8.27% (Rf=4.25%, Beta=0.85, ERP=5.00%)
- **Enterprise Value:** $209,300.7M
- **Operating-Cash Policy:** retain 6,063.1M (2.0% of $303,154M revenue); excess cash added to bridge = $5,936.9M
- **Equity Value / Diluted Share:** $207,237.7M / $466.75 per share (vs. $880.00 market reference; -46.96%)
- **Implied 5Y Annual Return (passed to Portfolio Engine):** -11.91%
- **Downside Case:** $337.31/share (-61.67%)
- **Peer Cross-Check:** DCF implied EV/Revenue = 0.69x vs. declared peer multiple 1.25x ($848.83/share)
- **Corporate Gate Verdict:** WATCH (Buffett 3/3 pass, Burry 2/2 pass, Graham 2/3 fail on 1.06 current ratio, DCF below market reference)

## Project 2 Repaired — Complete-Month Meridian Portfolio & 4 Stresses
- **As-of date:** 2026-09-01 (58 complete monthly returns; partial 2026-10-22 row excluded)
- **Mandate Hurdles:** Nominal objective 6.50%; CPI + 4% net hurdle 6.50% (CPI=2.50%); Reserve >= 3.00%; Max 12m loss <= 15.00%; Rebalance cost = 10 bps + ETF TER

| Portfolio | Gross Return | Cost Drag | Net Return | Margin vs CPI+4% | Volatility | Worst 12m | Reserve % | Verdict |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Equal weight | 0.17% | 0.25% | -0.08% | -6.58% | 8.58% | -22.41% | 40.00% | FAIL |
| Benchmark (40% LQD / 60% ACWI) | 6.79% | 0.35% | 6.44% | -0.06% | 12.37% | -18.07% | 0.00% | FAIL |
| Constrained lowest-volatility portfolio | 7.00% | 0.31% | 6.69% | 0.19% | 6.05% | -6.51% | 60.00% | PASS |

**Base Constrained Weights:** BIL 60%, IEF 0%, LQD 0%, ACWI 40%, COST 0%

### Four Stress Runs
| Stress | Verdict | Net Return | Volatility | Worst 12m | Weights |
|---|---|---:|---:|---:|---|
| window_36m | PASS | 6.52% | 1.77% | 5.35% | BIL 85%, ACWI 15% |
| estimates_minus_150bps | PASS | 6.74% | 7.53% | -8.49% | BIL 50%, ACWI 50% |
| costs_plus_50bps | PASS | 6.59% | 6.79% | -7.50% | BIL 55%, ACWI 45% |
| constraints_tightened | PASS | 6.69% | 6.05% | -6.51% | BIL 60%, ACWI 40% |

- **36-month window max weight shift:** 25% (stop trigger >= 10%)
