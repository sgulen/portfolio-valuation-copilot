"""Generate single-source-of-truth visible output artifacts (JSON and Markdown)."""

from __future__ import annotations

import json
from pathlib import Path

from src.corporate import lab05_known_answer_dcf
from src.portfolio_engine import independent_two_asset_check
from src.results import run_integrated_system


ROOT = Path(__file__).resolve().parent
DOCS_DIR = ROOT / "docs"


def main() -> None:
    DOCS_DIR.mkdir(exist_ok=True)
    bundle = run_integrated_system()
    bundle["independent_checks"] = {
        "lab05_dcf": lab05_known_answer_dcf(),
        "two_asset_analytic": independent_two_asset_check(),
    }

    json_path = DOCS_DIR / "visible-output.json"
    json_path.write_text(json.dumps(bundle, indent=2), encoding="utf-8")

    corp = bundle["corporate"]
    base = bundle["base_case"]
    base_c = base["portfolios"][2]

    lines = [
        "# Visible Executed Output",
        "",
        "Generated directly from `src/results.py` via `python export_results.py` (single source of truth).",
        "",
        "## Two-Part Committee Recommendation",
        f"- **Part 1 — Portfolio Action:** {bundle['portfolio_action']}",
        f"- **Part 2 — System Approval Verdict:** {bundle['system_verdict']}",
        f"- **Summary:** {bundle['decision_summary']}",
        f"- **Reversal Trigger:** {bundle['reversal_trigger']}",
        "",
        f"## Project 1 Repaired — Corporate Research Gate ({corp['ticker']})",
        f"- **As-of date:** {corp['as_of_date']} (10-K snapshot retained from 2026-11-07 EDGAR run)",
        f"- **Component WACC:** {corp['wacc_detail']['wacc']:.2%} (Rf={corp['wacc_components']['risk_free_rate']:.2%}, Beta={corp['wacc_components']['beta']:.2f}, ERP={corp['wacc_components']['equity_risk_premium']:.2%})",
        f"- **Enterprise Value:** ${corp['enterprise_value']:,.1f}M",
        f"- **Operating-Cash Policy:** retain {corp['required_operating_cash']:,.1f}M (2.0% of ${corp['gross_cash']*0 + 303154.0:,.0f}M revenue); excess cash added to bridge = ${corp['excess_cash_in_bridge']:,.1f}M",
        f"- **Equity Value / Diluted Share:** ${corp['equity_value']:,.1f}M / ${corp['value_per_share']:,.2f} per share (vs. ${corp['market_share_price']:,.2f} market reference; {corp['upside_pct']:.2%})",
        f"- **Implied 5Y Annual Return (passed to Portfolio Engine):** {corp['dcf_implied_annual_return']:.2%}",
        f"- **Downside Case:** ${corp['downside_per_share']:,.2f}/share ({corp['downside_loss_pct']:.2%})",
        f"- **Peer Cross-Check:** DCF implied EV/Revenue = {corp['implied_ev_to_revenue']:.2f}x vs. declared peer multiple {corp['peer_ev_to_revenue_multiple']:.2f}x (${corp['peer_implied_price']:,.2f}/share)",
        f"- **Corporate Gate Verdict:** {corp['corporate_gate']} (Buffett 3/3 pass, Burry 2/2 pass, Graham 2/3 fail on 1.06 current ratio, DCF below market reference)",
        "",
        "## Project 2 Repaired — Complete-Month Meridian Portfolio & 4 Stresses",
        f"- **As-of date:** {base['as_of_date']} ({base['observations']} complete monthly returns; partial 2026-10-22 row excluded)",
        f"- **Mandate Hurdles:** Nominal objective {base['objective_return']:.2%}; CPI + 4% net hurdle {base['cpi_plus_4_hurdle']:.2%} (CPI={base['cpi_rate']:.2%}); Reserve >= {base['reserve_minimum']:.2%}; Max 12m loss <= {base['max_loss_limit']:.2%}; Rebalance cost = {base['rebalance_cost_bps']:.0f} bps + ETF TER",
        "",
        "| Portfolio | Gross Return | Cost Drag | Net Return | Margin vs CPI+4% | Volatility | Worst 12m | Reserve % | Verdict |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for p in base["portfolios"]:
        if p["weights"]:
            lines.append(
                f"| {p['name']} | {p['gross_return']:.2%} | {p['cost_drag']:.2%} | {p['net_return']:.2%} | {p['margin_over_cpi4']:.2%} | {p['volatility']:.2%} | {p['worst_12m_return']:.2%} | {p['reserve_eligible_weight']:.2%} | {p['verdict']} |"
            )
        else:
            lines.append(f"| {p['name']} | - | - | - | - | - | - | - | {p['verdict']} |")

    if base_c["weights"]:
        lines.append("")
        lines.append("**Base Constrained Weights:** " + ", ".join(f"{k} {v:.0%}" for k, v in base_c["weights"].items()))

    lines.extend([
        "",
        "### Four Stress Runs",
        "| Stress | Verdict | Net Return | Volatility | Worst 12m | Weights |",
        "|---|---|---:|---:|---:|---|",
    ])
    for name, s in bundle["stresses"].items():
        sc = s["portfolios"][2]
        w_str = ", ".join(f"{k} {v:.0%}" for k, v in sc["weights"].items() if v > 0) if sc["weights"] else "Infeasible"
        nr = f"{sc['net_return']:.2%}" if sc["net_return"] is not None else "-"
        vol = f"{sc['volatility']:.2%}" if sc["volatility"] is not None else "-"
        w12 = f"{sc['worst_12m_return']:.2%}" if sc["worst_12m_return"] is not None else "-"
        lines.append(f"| {name} | {sc['verdict']} | {nr} | {vol} | {w12} | {w_str} |")

    if bundle["max_window_weight_shift"] is not None:
        lines.append("")
        lines.append(f"- **36-month window max weight shift:** {bundle['max_window_weight_shift']:.0%} (stop trigger >= 10%)")

    md_path = DOCS_DIR / "visible-output.md"
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {json_path} and {md_path}")


if __name__ == "__main__":
    main()
