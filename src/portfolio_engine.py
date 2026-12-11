"""Portfolio optimization, mandate compliance, loss-limit check, and four-stress engine."""

from __future__ import annotations

import csv
import math
import statistics
from pathlib import Path
from typing import Any


RESERVE_ELIGIBLE = {"BIL", "IEF"}
DEFAULT_ETF_TER_BPS = {"BIL": 14.0, "IEF": 15.0, "LQD": 14.0, "ACWI": 32.0}
DEFAULT_REBALANCE_COST_BPS = 10.0


def load_monthly_returns(csv_path: str | Path, last_36_months: bool = False) -> dict[str, Any]:
    """Load complete-month prices and compute monthly return series."""
    with open(csv_path, "r", newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    if not rows or "date" not in rows[0]:
        raise ValueError("prices.csv must include a date column.")

    # Enforce complete-month discipline: exclude mid-month partial rows (day != 1)
    complete_rows = [r for r in rows if r["date"].strip().endswith("-01")]
    if len(complete_rows) < 3:
        raise ValueError("Need at least 3 complete monthly price rows.")

    tickers = [col for col in complete_rows[0] if col != "date"]
    dates = [row["date"].strip() for row in complete_rows]
    prices = {ticker: [float(row[ticker]) for row in complete_rows] for ticker in tickers}
    if any(p <= 0 for series in prices.values() for p in series):
        raise ValueError("All prices must be positive.")

    monthly_returns = {
        ticker: [series[i] / series[i - 1] - 1.0 for i in range(1, len(series))]
        for ticker in tickers
        for series in [prices[ticker]]
    }
    return_dates = dates[1:]
    if last_36_months:
        monthly_returns = {ticker: series[-36:] for ticker, series in monthly_returns.items()}
        return_dates = return_dates[-36:]

    observations = len(return_dates)
    expected_returns = {t: statistics.fmean(s) * 12.0 for t, s in monthly_returns.items()}
    volatilities = {t: statistics.stdev(s) * math.sqrt(12.0) for t, s in monthly_returns.items()}

    correlations: dict[str, dict[str, float]] = {}
    for left in tickers:
        correlations[left] = {}
        mean_l = statistics.fmean(monthly_returns[left])
        sd_l = statistics.stdev(monthly_returns[left])
        for right in tickers:
            if left == right:
                correlations[left][right] = 1.0
                continue
            mean_r = statistics.fmean(monthly_returns[right])
            sd_r = statistics.stdev(monthly_returns[right])
            cov = sum((a - mean_l) * (b - mean_r) for a, b in zip(monthly_returns[left], monthly_returns[right])) / (
                observations - 1
            )
            correlations[left][right] = cov / (sd_l * sd_r) if sd_l and sd_r else 0.0

    return {
        "tickers": tickers,
        "dates": return_dates,
        "as_of_date": dates[-1],
        "observations": observations,
        "monthly_returns": monthly_returns,
        "expected_returns": expected_returns,
        "volatilities": volatilities,
        "correlations": correlations,
    }


def portfolio_worst_12_months(
    weights: dict[str, float],
    monthly_returns: dict[str, list[float]],
    corporate_ticker: str | None = None,
    corporate_downside_loss: float = 0.0,
) -> float:
    """Compute worst rolling 12-month historical return, blended with corporate downside shock."""
    etf_tickers = [t for t in monthly_returns if t in weights]
    n_obs = len(monthly_returns[etf_tickers[0]])
    etf_monthly = [sum(weights.get(t, 0.0) * monthly_returns[t][i] for t in etf_tickers) for i in range(n_obs)]
    if n_obs < 12:
        worst_etf = sum(etf_monthly)
    else:
        rolling = []
        for end in range(11, n_obs):
            comp = 1.0
            for idx in range(end - 11, end + 1):
                comp *= 1.0 + etf_monthly[idx]
            rolling.append(comp - 1.0)
        worst_etf = min(rolling)
    corp_weight = weights.get(corporate_ticker, 0.0) if corporate_ticker else 0.0
    # Conservative stress blend: ETF worst-12-month loss + single-issuer fundamental downside contribution
    return worst_etf + corp_weight * corporate_downside_loss


def evaluate_portfolio(
    name: str,
    weights: dict[str, float],
    expected_returns: dict[str, float],
    covariance: dict[str, dict[str, float]],
    monthly_returns: dict[str, list[float]],
    *,
    objective_return: float,
    cpi_plus_4_hurdle: float,
    reserve_minimum: float,
    max_loss_limit: float,
    rebalance_cost_bps: float,
    corporate_ticker: str | None = None,
    corporate_gate: str | None = None,
    corporate_downside_loss: float = 0.0,
    issuer_limit: float = 0.08,
) -> dict[str, Any]:
    """Evaluate one portfolio against return, CPI+4% net-of-cost, reserve, issuer, and loss rules."""
    names = list(weights.keys())
    gross_return = sum(weights[a] * expected_returns[a] for a in names)
    variance = sum(weights[a] * covariance[a][b] * weights[b] for a in names for b in names)
    volatility = math.sqrt(max(0.0, variance))

    # Weighted ETF TER + explicit rebalancing/trading cost
    weighted_ter_bps = sum(weights[a] * DEFAULT_ETF_TER_BPS.get(a, 0.0) for a in names)
    total_cost = (weighted_ter_bps + rebalance_cost_bps) / 10_000.0
    net_return = gross_return - total_cost

    reserve_weight = sum(weights.get(a, 0.0) for a in RESERVE_ELIGIBLE)
    corp_weight = weights.get(corporate_ticker, 0.0) if corporate_ticker else 0.0
    worst_12m = portfolio_worst_12_months(weights, monthly_returns, corporate_ticker, corporate_downside_loss)

    checks = [
        {
            "rule": "Weights sum to 100%",
            "value": sum(weights.values()),
            "threshold": 1.0,
            "status": "PASS" if abs(sum(weights.values()) - 1.0) <= 1e-9 else "FAIL",
        },
        {
            "rule": "Long-only weights",
            "value": min(weights.values()),
            "threshold": 0.0,
            "status": "PASS" if min(weights.values()) >= -1e-9 else "FAIL",
        },
        {
            "rule": "Net return meets nominal objective",
            "value": net_return,
            "threshold": objective_return,
            "status": "PASS" if net_return + 1e-12 >= objective_return else "FAIL",
        },
        {
            "rule": "Net return meets CPI + 4% mandate hurdle",
            "value": net_return,
            "threshold": cpi_plus_4_hurdle,
            "status": "PASS" if net_return + 1e-12 >= cpi_plus_4_hurdle else "FAIL",
        },
        {
            "rule": "Reserve-eligible weight meets minimum",
            "value": reserve_weight,
            "threshold": reserve_minimum,
            "status": "PASS" if reserve_weight + 1e-12 >= reserve_minimum else "FAIL",
        },
        {
            "rule": "Worst 12-month loss within binding max-loss limit",
            "value": abs(min(0.0, worst_12m)),
            "threshold": max_loss_limit,
            "status": "PASS" if abs(min(0.0, worst_12m)) <= max_loss_limit + 1e-12 else "FAIL",
        },
    ]

    if corporate_ticker:
        issuer_ok = corp_weight <= issuer_limit + 1e-12
        gate_ok = (corp_weight <= 1e-9) or (corporate_gate != "FAIL")
        checks.append(
            {
                "rule": f"Single-issuer limit ({corporate_ticker} <= {issuer_limit:.0%})",
                "value": corp_weight,
                "threshold": issuer_limit,
                "status": "PASS" if (issuer_ok and gate_ok) else "FAIL",
            }
        )

    failed_rules = [c["rule"] for c in checks if c["status"] == "FAIL"]
    return {
        "name": name,
        "weights": weights,
        "gross_return": gross_return,
        "cost_drag": total_cost,
        "net_return": net_return,
        "margin_over_objective": net_return - objective_return,
        "margin_over_cpi4": net_return - cpi_plus_4_hurdle,
        "volatility": volatility,
        "reserve_eligible_weight": reserve_weight,
        "worst_12m_return": worst_12m,
        "checks": checks,
        "verdict": "PASS" if not failed_rules else "FAIL",
        "failed_rules": failed_rules,
    }


def optimize_constrained_portfolio(
    expected_returns: dict[str, float],
    covariance: dict[str, dict[str, float]],
    monthly_returns: dict[str, list[float]],
    *,
    objective_return: float,
    cpi_plus_4_hurdle: float,
    reserve_minimum: float,
    max_loss_limit: float,
    rebalance_cost_bps: float,
    corporate_ticker: str | None = None,
    corporate_gate: str | None = None,
    corporate_downside_loss: float = 0.0,
    issuer_limit: float = 0.08,
    step: float = 0.05,
) -> dict[str, Any] | None:
    """Grid-search long-only 5% mixes for lowest volatility meeting all net-of-cost & loss constraints."""
    names = list(expected_returns.keys())
    total_steps = round(1.0 / step)
    best: dict[str, Any] | None = None

    def search(pos: int, remaining: int, units: list[int]) -> None:
        nonlocal best
        if pos == len(names) - 1:
            candidate_units = units + [remaining]
            weights = {n: u * step for n, u in zip(names, candidate_units)}
            if corporate_ticker and weights.get(corporate_ticker, 0.0) > issuer_limit + 1e-12:
                return
            if corporate_ticker and corporate_gate == "FAIL" and weights.get(corporate_ticker, 0.0) > 1e-12:
                return
            evaluated = evaluate_portfolio(
                "Constrained lowest-volatility portfolio",
                weights,
                expected_returns,
                covariance,
                monthly_returns,
                objective_return=objective_return,
                cpi_plus_4_hurdle=cpi_plus_4_hurdle,
                reserve_minimum=reserve_minimum,
                max_loss_limit=max_loss_limit,
                rebalance_cost_bps=rebalance_cost_bps,
                corporate_ticker=corporate_ticker,
                corporate_gate=corporate_gate,
                corporate_downside_loss=corporate_downside_loss,
                issuer_limit=issuer_limit,
            )
            if evaluated["verdict"] == "PASS":
                if best is None or evaluated["volatility"] < best["volatility"] - 1e-12:
                    best = evaluated
            return

        max_u = remaining
        if corporate_ticker and names[pos] == corporate_ticker:
            if corporate_gate == "FAIL":
                max_u = 0
            else:
                max_u = min(remaining, int(round(issuer_limit / step)))
        for u in range(max_u + 1):
            search(pos + 1, remaining - u, units + [u])

    search(0, total_steps, [])
    return best


def build_covariance_with_optional_stock(
    base_stats: dict[str, Any],
    corporate_ticker: str | None = None,
    corporate_vol: float = 0.22,
    corr_to_acwi: float = 0.60,
) -> dict[str, dict[str, float]]:
    """Build annualized covariance matrix across ETFs and optional single-stock sleeve."""
    vols = dict(base_stats["volatilities"])
    corrs = {k: dict(v) for k, v in base_stats["correlations"].items()}
    if corporate_ticker:
        vols[corporate_ticker] = corporate_vol
        corrs[corporate_ticker] = {}
        for asset in base_stats["tickers"]:
            c = corr_to_acwi if asset == "ACWI" else 0.05 if asset in {"IEF", "LQD"} else 0.0
            corrs[asset][corporate_ticker] = c
            corrs[corporate_ticker][asset] = c
        corrs[corporate_ticker][corporate_ticker] = 1.0

    names = list(vols.keys())
    return {a: {b: corrs[a][b] * vols[a] * vols[b] for b in names} for a in names}


def run_portfolio_scenario(
    csv_path: str | Path,
    *,
    last_36_months: bool = False,
    objective_return: float = 0.065,
    cpi_rate: float = 0.025,
    reserve_minimum: float = 0.03,
    max_loss_limit: float = 0.15,
    rebalance_cost_bps: float = DEFAULT_REBALANCE_COST_BPS,
    equity_return_haircut: float = 0.0,
    corporate_result: dict[str, Any] | None = None,
    include_corporate_sleeve: bool = True,
    issuer_limit: float = 0.08,
) -> dict[str, Any]:
    """Run one complete portfolio + mandate scenario."""
    stats = load_monthly_returns(csv_path, last_36_months=last_36_months)
    expected = dict(stats["expected_returns"])
    if equity_return_haircut:
        expected["ACWI"] = expected["ACWI"] + equity_return_haircut

    corp_ticker = None
    corp_gate = None
    corp_downside = 0.0
    if include_corporate_sleeve and corporate_result and corporate_result.get("valid"):
        corp_ticker = corporate_result["ticker"]
        corp_gate = corporate_result["corporate_gate"]
        corp_downside = corporate_result["downside_loss_pct"]
        expected[corp_ticker] = corporate_result["dcf_implied_annual_return"] + equity_return_haircut

    covariance = build_covariance_with_optional_stock(stats, corporate_ticker=corp_ticker)
    cpi_plus_4 = cpi_rate + 0.04
    names = list(expected.keys())

    eq_weights = {n: 1.0 / len(names) for n in names}
    bench_weights = {n: 0.0 for n in names}
    bench_weights["LQD"] = 0.40
    bench_weights["ACWI"] = 0.60

    portfolios = [
        evaluate_portfolio(
            "Equal weight",
            eq_weights,
            expected,
            covariance,
            stats["monthly_returns"],
            objective_return=objective_return,
            cpi_plus_4_hurdle=cpi_plus_4,
            reserve_minimum=reserve_minimum,
            max_loss_limit=max_loss_limit,
            rebalance_cost_bps=rebalance_cost_bps,
            corporate_ticker=corp_ticker,
            corporate_gate=corp_gate,
            corporate_downside_loss=corp_downside,
            issuer_limit=issuer_limit,
        ),
        evaluate_portfolio(
            "Benchmark (40% LQD / 60% ACWI)",
            bench_weights,
            expected,
            covariance,
            stats["monthly_returns"],
            objective_return=objective_return,
            cpi_plus_4_hurdle=cpi_plus_4,
            reserve_minimum=reserve_minimum,
            max_loss_limit=max_loss_limit,
            rebalance_cost_bps=rebalance_cost_bps,
            corporate_ticker=corp_ticker,
            corporate_gate=corp_gate,
            corporate_downside_loss=corp_downside,
            issuer_limit=issuer_limit,
        ),
    ]

    constrained = optimize_constrained_portfolio(
        expected,
        covariance,
        stats["monthly_returns"],
        objective_return=objective_return,
        cpi_plus_4_hurdle=cpi_plus_4,
        reserve_minimum=reserve_minimum,
        max_loss_limit=max_loss_limit,
        rebalance_cost_bps=rebalance_cost_bps,
        corporate_ticker=corp_ticker,
        corporate_gate=corp_gate,
        corporate_downside_loss=corp_downside,
        issuer_limit=issuer_limit,
    )
    if constrained is None:
        portfolios.append(
            {
                "name": "Constrained lowest-volatility portfolio",
                "weights": {},
                "gross_return": None,
                "cost_drag": None,
                "net_return": None,
                "margin_over_objective": None,
                "margin_over_cpi4": None,
                "volatility": None,
                "reserve_eligible_weight": None,
                "worst_12m_return": None,
                "checks": [],
                "verdict": "FAIL",
                "failed_rules": ["No 5% mix satisfies all net-of-cost, reserve, and loss constraints."],
            }
        )
    else:
        portfolios.append(constrained)

    return {
        "as_of_date": stats["as_of_date"],
        "observations": stats["observations"],
        "window": "Last 36 monthly returns" if last_36_months else f"All {stats['observations']} complete monthly returns",
        "objective_return": objective_return,
        "cpi_rate": cpi_rate,
        "cpi_plus_4_hurdle": cpi_plus_4,
        "reserve_minimum": reserve_minimum,
        "max_loss_limit": max_loss_limit,
        "rebalance_cost_bps": rebalance_cost_bps,
        "equity_return_haircut": equity_return_haircut,
        "expected_returns": expected,
        "volatilities": {k: math.sqrt(covariance[k][k]) for k in expected},
        "portfolios": portfolios,
    }


def independent_two_asset_check() -> dict[str, Any]:
    """Independent analytic 2-asset variance/return verification (separate from prices.csv)."""
    # Asset A: E[r]=4%, vol=10%; Asset B: E[r]=8%, vol=20%; corr=0.0; weights=50%/50%
    # Hand math: E[r] = 0.5*0.04 + 0.5*0.08 = 0.06 (6.00%)
    # Var = (0.5*0.10)^2 + (0.5*0.20)^2 = 0.0025 + 0.01 = 0.0125 -> Vol = sqrt(0.0125) = 0.11180339887...
    cov = {"A": {"A": 0.01, "B": 0.0}, "B": {"A": 0.0, "B": 0.04}}
    weights = {"A": 0.5, "B": 0.5}
    exp = {"A": 0.04, "B": 0.08}
    ret = sum(weights[k] * exp[k] for k in weights)
    vol = math.sqrt(sum(weights[a] * cov[a][b] * weights[b] for a in weights for b in weights))
    return {
        "computed_return": ret,
        "expected_return": 0.06,
        "computed_volatility": vol,
        "expected_volatility": math.sqrt(0.0125),
        "passes": abs(ret - 0.06) < 1e-12 and abs(vol - math.sqrt(0.0125)) < 1e-12,
    }


def derive_mandate_from_profile(
    *,
    age: int,
    horizon: int,
    goal: str,
    risk_profile: str,
    emergency_fund: bool,
    fall_reaction: str,
) -> dict[str, Any]:
    """Translate robo-advisor questionnaire answers into testable Meridian mandate parameters."""
    base_map = {
        "Conservative": {"obj": 0.055, "res": 0.15, "loss": 0.10, "cap": 0.05},
        "Moderate": {"obj": 0.065, "res": 0.03, "loss": 0.15, "cap": 0.08},
        "Growth": {"obj": 0.075, "res": 0.03, "loss": 0.25, "cap": 0.08},
    }
    cfg = dict(base_map.get(risk_profile, base_map["Moderate"]))
    notes = [f"{risk_profile} profile"]

    if not emergency_fund or horizon <= 3:
        cfg["res"] = max(cfg["res"], 0.20)
        cfg["loss"] = min(cfg["loss"], 0.10)
        notes.append("20% reserve floor (no emergency fund or <=3y horizon)")
    if fall_reaction == "Sell investments":
        cfg["loss"] = min(cfg["loss"], 0.10)
        cfg["cap"] = min(cfg["cap"], 0.05)
        notes.append("tightened 10% max loss (would sell in downturn)")
    elif fall_reaction == "Buy more" and risk_profile != "Conservative" and horizon >= 7:
        cfg["loss"] = max(cfg["loss"], 0.20)
        notes.append("expanded loss tolerance (would buy on dip)")
    if age >= 60:
        cfg["res"] = max(cfg["res"], 0.10)
        notes.append("10%+ reserve floor (age >= 60)")
    if goal == "Capital Preservation":
        cfg["obj"] = min(cfg["obj"], 0.055)
        cfg["loss"] = min(cfg["loss"], 0.10)
        notes.append("capital preservation target")

    return {
        "objective_return": cfg["obj"],
        "reserve_minimum": cfg["res"],
        "max_loss_limit": cfg["loss"],
        "issuer_limit": cfg["cap"],
        "rule_summary": "; ".join(notes),
    }


def build_growth_series(
    csv_path: str | Path,
    constrained_weights: dict[str, float],
    initial_investment: float = 100_000.0,
    monthly_contribution: float = 0.0,
) -> list[dict[str, Any]]:
    """Simulate dollar growth over the 58 complete months for Benchmark vs Personalized Mix."""
    stats = load_monthly_returns(csv_path, last_36_months=False)
    etf_returns = stats["monthly_returns"]
    dates = stats["dates"]
    p_val = float(initial_investment)
    b_val = float(initial_investment)
    rows = [{"Date": "2021-11-01", "Personalized Portfolio ($)": p_val, "Benchmark 40/60 ($)": b_val}]
    for i, d in enumerate(dates):
        p_ret = sum(constrained_weights.get(t, 0.0) * etf_returns[t][i] for t in etf_returns)
        b_ret = 0.40 * etf_returns["LQD"][i] + 0.60 * etf_returns["ACWI"][i]
        p_val = (p_val + monthly_contribution) * (1.0 + p_ret)
        b_val = (b_val + monthly_contribution) * (1.0 + b_ret)
        rows.append({"Date": d, "Personalized Portfolio ($)": round(p_val, 2), "Benchmark 40/60 ($)": round(b_val, 2)})
    return rows


def robo_scorecard(constrained: dict[str, Any], max_window_shift: float | None, issuer_limit: float) -> list[dict[str, str]]:
    """4-dimension robo-advisor audit modeled on matvix90/ai-robo-advisor."""
    if not constrained.get("weights"):
        return [
            {"Dimension": "1. Fees & Trading Cost", "Status": "FAIL", "Detail": "No feasible portfolio"},
            {"Dimension": "2. Diversification & Issuer Cap", "Status": "FAIL", "Detail": "No feasible portfolio"},
            {"Dimension": "3. Client Alignment (Loss & Reserve)", "Status": "FAIL", "Detail": "No feasible portfolio"},
            {"Dimension": "4. Performance & Window Stability", "Status": "FAIL", "Detail": "No feasible portfolio"},
        ]
    cost_ok = constrained["cost_drag"] <= 0.0050
    max_single = max(constrained["weights"].values())
    div_ok = max_single <= 0.85 and all(
        w <= issuer_limit + 1e-9 for k, w in constrained["weights"].items() if k not in {"BIL", "IEF", "LQD", "ACWI"}
    )
    align_ok = all(
        c["status"] == "PASS"
        for c in constrained["checks"]
        if "loss" in c["rule"].lower() or "reserve" in c["rule"].lower()
    )
    stab_ok = (max_window_shift is not None and max_window_shift < 0.10) and constrained["margin_over_cpi4"] >= 0
    return [
        {"Dimension": "1. Fees & Trading Cost", "Status": "PASS" if cost_ok else "FAIL", "Detail": f"{constrained['cost_drag']:.2%} total drag (<= 0.50% limit)"},
        {"Dimension": "2. Diversification & Issuer Cap", "Status": "PASS" if div_ok else "FAIL", "Detail": f"Max sleeve {max_single:.0%}; single-stock <= {issuer_limit:.0%}"},
        {"Dimension": "3. Client Alignment (Loss & Reserve)", "Status": "PASS" if align_ok else "FAIL", "Detail": f"Worst 12m {constrained['worst_12m_return']:.2%}; Reserve {constrained['reserve_eligible_weight']:.0%}"},
        {"Dimension": "4. Performance & Window Stability", "Status": "PASS" if stab_ok else "FAIL", "Detail": f"Net {constrained['net_return']:.2%}; 36m shift {max_window_shift:.0%} (stop >= 10%)"},
    ]
