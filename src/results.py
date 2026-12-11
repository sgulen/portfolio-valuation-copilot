"""Single source of truth combining corporate valuation and portfolio mandate analysis."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from src.corporate import CorporateInputs, WaccComponents, run_corporate_valuation
from src.portfolio_engine import DEFAULT_REBALANCE_COST_BPS, run_portfolio_scenario


ROOT_DIR = Path(__file__).resolve().parent.parent
PRICES_PATH = ROOT_DIR / "data" / "prices.csv"


def run_integrated_system(
    *,
    corporate_inputs: CorporateInputs | None = None,
    objective_return: float = 0.065,
    cpi_rate: float = 0.025,
    reserve_minimum: float = 0.03,
    max_loss_limit: float = 0.15,
    rebalance_cost_bps: float = DEFAULT_REBALANCE_COST_BPS,
    include_corporate_sleeve: bool = True,
    issuer_limit: float = 0.08,
    edgar_user_agent: str = "",
    use_live_edgar: bool = False,
) -> dict[str, Any]:
    """Execute the corporate valuation, base portfolio, and all 4 required stress runs."""
    corp_in = corporate_inputs or CorporateInputs()
    corp = run_corporate_valuation(corp_in, edgar_user_agent=edgar_user_agent, use_live_edgar=use_live_edgar)

    common_kwargs = {
        "objective_return": objective_return,
        "cpi_rate": cpi_rate,
        "reserve_minimum": reserve_minimum,
        "max_loss_limit": max_loss_limit,
        "rebalance_cost_bps": rebalance_cost_bps,
        "corporate_result": corp,
        "include_corporate_sleeve": include_corporate_sleeve,
        "issuer_limit": issuer_limit,
    }

    base = run_portfolio_scenario(PRICES_PATH, last_36_months=False, **common_kwargs)
    stress_window = run_portfolio_scenario(PRICES_PATH, last_36_months=True, **common_kwargs)
    stress_estimates = run_portfolio_scenario(PRICES_PATH, last_36_months=False, equity_return_haircut=-0.015, **common_kwargs)
    stress_costs = run_portfolio_scenario(
        PRICES_PATH,
        last_36_months=False,
        objective_return=objective_return,
        cpi_rate=cpi_rate,
        reserve_minimum=reserve_minimum,
        max_loss_limit=max_loss_limit,
        rebalance_cost_bps=rebalance_cost_bps + 50.0,
        corporate_result=corp,
        include_corporate_sleeve=include_corporate_sleeve,
        issuer_limit=issuer_limit,
    )
    stress_constraints = run_portfolio_scenario(
        PRICES_PATH,
        last_36_months=False,
        objective_return=objective_return,
        cpi_rate=cpi_rate,
        reserve_minimum=min(0.95, reserve_minimum + 0.05),
        max_loss_limit=max(0.02, max_loss_limit - 0.02),
        rebalance_cost_bps=rebalance_cost_bps,
        corporate_result=corp,
        include_corporate_sleeve=include_corporate_sleeve,
        issuer_limit=issuer_limit,
    )

    base_c = base["portfolios"][2]
    win_c = stress_window["portfolios"][2]
    max_weight_shift = None
    if base_c["weights"] and win_c["weights"]:
        all_assets = set(base_c["weights"]) | set(win_c["weights"])
        max_weight_shift = max(abs(base_c["weights"].get(a, 0.0) - win_c["weights"].get(a, 0.0)) for a in all_assets)

    est_pass = stress_estimates["portfolios"][2]["verdict"] == "PASS"
    cost_pass = stress_costs["portfolios"][2]["verdict"] == "PASS"
    const_pass = stress_constraints["portfolios"][2]["verdict"] == "PASS"
    window_breach = max_weight_shift is None or max_weight_shift >= 0.10 - 1e-12

    if base_c["verdict"] != "PASS":
        portfolio_action = "REJECT ALLOCATION"
        system_verdict = "REVISE"
        decision_summary = (
            "Reject current allocation: no 5% portfolio meets net return, CPI+4%, reserve, and loss-limit rules."
        )
    elif window_breach or not est_pass or not cost_pass:
        portfolio_action = "REJECT ALLOCATION"
        system_verdict = "DEFER / REVISE"
        reasons = []
        if window_breach and max_weight_shift is not None:
            reasons.append(f"36-month window shifts weights by {max_weight_shift:.0%} (>= 10% stop trigger)")
        if not est_pass:
            reasons.append("fails under -150 bps equity return stress")
        if not cost_pass:
            reasons.append("fails under +50 bps cost stress")
        decision_summary = (
            "Reject immediate allocation and defer system adoption for live capital: "
            + "; ".join(reasons)
            + "."
        )
    else:
        portfolio_action = "APPROVE PILOT ALLOCATION"
        system_verdict = "APPROVE WITH CONDITIONS"
        decision_summary = (
            "Approve limited pilot allocation under quarterly WACC, 10-K quality, and cost-cushion monitoring."
        )

    corp_weight_in_base = base_c["weights"].get(corp["ticker"], 0.0) if corp.get("valid") and base_c["weights"] else 0.0

    return {
        "corporate": corp,
        "base_case": base,
        "stresses": {
            "window_36m": stress_window,
            "estimates_minus_150bps": stress_estimates,
            "costs_plus_50bps": stress_costs,
            "constraints_tightened": stress_constraints,
        },
        "max_window_weight_shift": max_weight_shift,
        "corporate_weight_in_constrained": corp_weight_in_base,
        "portfolio_action": portfolio_action,
        "system_verdict": system_verdict,
        "decision_summary": decision_summary,
        "stress_passes": {
            "window_below_10pp": not window_breach,
            "estimates_pass": est_pass,
            "costs_pass": cost_pass,
            "constraints_pass": const_pass,
        },
        "reversal_trigger": (
            f"Reconsider allocation only if 36-month weight shift falls below 10 percentage points, "
            f"net return clears both {objective_return:.2%} and CPI+4% ({cpi_rate + 0.04:.2%}) under +50 bps cost stress, "
            f"and {corp['ticker']} DCF implied annual return turns positive with Buffett/Burry screens passing."
        ),
    }


def printed_evidence_text(
    bundle: dict[str, Any],
    *,
    client_horizon: int = 7,
    initial_investment: float = 100_000.0,
) -> str:
    """Format canonical printed numbers so the AI output guard checks against exact system outputs."""
    corp = bundle["corporate"]
    base = bundle["base_case"]
    c = base["portfolios"][2]
    lines = [
        f"Ticker: {corp.get('ticker')}",
        f"Client horizon: {client_horizon} years",
        f"Initial investment: ${initial_investment:,.0f}",
        f"Corporate gate: {corp.get('corporate_gate')}",
        f"WACC: {corp['wacc_detail']['wacc']:.2%}",
        f"Enterprise value: ${corp.get('enterprise_value', 0):,.1f}M",
        f"Excess cash in bridge: ${corp.get('excess_cash_in_bridge', 0):,.1f}M",
        f"Equity value: ${corp.get('equity_value', 0):,.1f}M",
        f"Intrinsic value per share: ${corp.get('value_per_share', 0):,.2f}",
        f"Market share price: ${corp.get('market_share_price', 0):,.2f}",
        f"Upside/Downside: {corp.get('upside_pct', 0):.2%}",
        f"DCF implied 5Y annual return: {corp.get('dcf_implied_annual_return', 0):.2%}",
        f"Downside price: ${corp.get('downside_per_share', 0):,.2f}",
        f"Downside loss: {corp.get('downside_loss_pct', 0):.2%}",
        f"Peer implied price: ${corp.get('peer_implied_price', 0):,.2f}",
        f"Portfolio as-of: {base['as_of_date']}",
        f"Observations: {base['observations']}",
        f"Objective return: {base['objective_return']:.2%}",
        f"CPI+4% hurdle: {base['cpi_plus_4_hurdle']:.2%}",
        f"Max loss limit: {base['max_loss_limit']:.2%}",
        f"Reserve minimum: {base['reserve_minimum']:.2%}",
        f"Portfolio action: {bundle['portfolio_action']}",
        f"System verdict: {bundle['system_verdict']}",
        "36-month window stop trigger: 10%",
        f"Intrinsic value is {'above' if corp.get('value_per_share', 0) >= corp.get('market_share_price', 0) else 'below'} market reference",
    ]
    if c["weights"]:
        lines.append(f"Constrained gross return: {c['gross_return']:.2%}")
        lines.append(f"Constrained cost drag: {c['cost_drag']:.2%}")
        lines.append(f"Constrained net return: {c['net_return']:.2%}")
        lines.append(f"Constrained volatility: {c['volatility']:.2%}")
        lines.append(f"Constrained worst 12m: {c['worst_12m_return']:.2%}")
        for asset, w in c["weights"].items():
            lines.append(f"Weight {asset}: {w:.0%}")
    if bundle["max_window_weight_shift"] is not None:
        lines.append(f"Window shift: {bundle['max_window_weight_shift']:.0%}")
    for key, s in bundle["stresses"].items():
        sc = s["portfolios"][2]
        lines.append(f"Stress {key} verdict: {sc['verdict']}")
        if sc["net_return"] is not None:
            lines.append(f"Stress {key} net return: {sc['net_return']:.2%}")
            lines.append(f"Stress {key} volatility: {sc['volatility']:.2%}")
    return "\n".join(lines)
