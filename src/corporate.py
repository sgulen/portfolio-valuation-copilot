"""Corporate finance engine: 10-K screens, sourced WACC, operating-cash bridge, and FCFF DCF."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from math import isfinite
from typing import Any

from src.edgar_facts import EdgarError, analyze_company_facts


# Verified 10-K summary retained from Project 2 Lab 19 & memos/cost_buffett_memo.md (2026-11-07 SEC run).
# Non-10-K DCF parameters (market price, WACC components, growth path, peer multiple) are analyst assumptions.
COST_VERIFIED_SNAPSHOT: dict[str, Any] = {
    "ticker": "COST",
    "company": "COSTCO WHOLESALE CORP (Verified 2026-11-07 SEC 10-K Snapshot)",
    "as_of_date": "2026-11-07",
    "source_note": "Retained from Project 2 Lab 19 & cost_buffett_memo.md (SEC EDGAR 10-K); DCF bridge/market inputs are analyst assumptions.",
    "fy2022_revenue_m": 226954.0,
    "fy2026_revenue_m": 303154.0,
    "fy2022_owner_earnings_m": 3501.0,
    "fy2026_owner_earnings_m": 9382.0,
    "roe_min_pct": 25.1,
    "current_ratio_series": [1.02, 1.07, 0.97, 1.03, 1.06],
    "latest_current_ratio": 1.06,
    "latest_liabilities_to_equity": 1.49,
    "panel_checks": {
        "Buffett": {
            "ROE at least 15% every year": "pass",
            "Owner earnings positive every year": "pass",
            "Owner earnings grew from first to last year": "pass",
        },
        "Graham": {
            "Current ratio of 2 or more, latest year": "fail",
            "Net income positive every year": "pass",
            "Net income grew from first to last year": "pass",
        },
        "Burry": {
            "Operating cash flow at least net income every year": "pass",
            "Liabilities no more than twice equity, latest year": "pass",
        },
    },
}


@dataclass(frozen=True)
class WaccComponents:
    """Dated, component-built WACC inputs (decimals)."""

    risk_free_rate: float = 0.0425       # 10Y Treasury reference rate (e.g., FRED DGS10)
    beta: float = 0.85                   # Analyst equity beta assumption
    equity_risk_premium: float = 0.0500  # Implied/historical ERP assumption
    pretax_cost_of_debt: float = 0.0525  # Risk-free + IG credit spread assumption
    tax_rate: float = 0.25               # Effective corporate tax rate assumption
    debt_weight: float = 0.05            # Market debt / total capital weight assumption
    source_date: str = "2026-09-01"

    def calculate(self) -> dict[str, float]:
        if not 0.0 <= self.debt_weight <= 1.0:
            raise ValueError("debt_weight must be between 0 and 1.")
        if not 0.0 <= self.tax_rate <= 0.60:
            raise ValueError("tax_rate must be between 0% and 60%.")
        cost_of_equity = self.risk_free_rate + self.beta * self.equity_risk_premium
        after_tax_debt = self.pretax_cost_of_debt * (1.0 - self.tax_rate)
        wacc = (1.0 - self.debt_weight) * cost_of_equity + self.debt_weight * after_tax_debt
        return {
            "cost_of_equity": cost_of_equity,
            "after_tax_cost_of_debt": after_tax_debt,
            "wacc": wacc,
        }


@dataclass(frozen=True)
class CorporateInputs:
    """Generic corporate-valuation inputs (USD millions except per-share and rates)."""

    ticker: str = "COST"
    company_name: str = "Costco Wholesale Corp."
    as_of_date: str = "2026-09-01"
    # Anchor cash flow & revenue (COST FY2026 10-K verified: revenue $303,154M, owner earnings $9,382M)
    base_revenue: float = 303154.0
    starting_fcff: float = 9382.0
    growth_rates: tuple[float, float, float, float, float] = (0.07, 0.065, 0.06, 0.055, 0.05)
    terminal_growth: float = 0.030
    # Operating-cash policy: retain operating_cash_pct * base_revenue as required working liquidity;
    # only excess cash above that floor is added in the EV-to-equity bridge.
    gross_cash: float = 12000.0
    operating_cash_pct_revenue: float = 0.020
    total_debt: float = 8000.0
    diluted_shares: float = 444.0
    # Market & peer comparison (analyst-supplied reference inputs; clearly labeled as assumptions)
    market_share_price: float = 880.0
    peer_ev_to_revenue_multiple: float = 1.25
    peer_policy_note: str = "Wholesale/Big-Box Retail peer median EV/Revenue multiple (declared before valuation)."
    wacc_components: WaccComponents = WaccComponents()


def validate_corporate_inputs(inputs: CorporateInputs, wacc_value: float) -> list[str]:
    """Return explicit validation failures; never fail silently."""
    failures: list[str] = []
    if len(inputs.growth_rates) != 5:
        failures.append("Exactly 5 explicit annual FCFF growth rates are required.")
    if any(g <= -1.0 for g in inputs.growth_rates):
        failures.append("Annual growth rates must be greater than -100%.")
    if inputs.starting_fcff <= 0:
        failures.append("Starting FCFF must be positive for this DCF specification.")
    if inputs.base_revenue <= 0:
        failures.append("Base revenue must be positive.")
    if wacc_value <= 0:
        failures.append("Calculated WACC must be positive.")
    if inputs.terminal_growth >= wacc_value:
        failures.append(
            f"Terminal growth ({inputs.terminal_growth:.2%}) must be strictly below WACC ({wacc_value:.2%})."
        )
    if inputs.diluted_shares <= 0:
        failures.append("Diluted shares must be positive.")
    if inputs.market_share_price <= 0:
        failures.append("Market share price must be positive.")
    if not 0.0 <= inputs.operating_cash_pct_revenue <= 0.25:
        failures.append("Operating cash policy must be between 0% and 25% of revenue.")
    return failures


def run_corporate_valuation(
    inputs: CorporateInputs,
    edgar_user_agent: str = "",
    use_live_edgar: bool = False,
) -> dict[str, Any]:
    """Run corporate 10-K screen + component WACC + operating-cash bridge + FCFF DCF + reverse DCF."""
    wacc_detail = inputs.wacc_components.calculate()
    wacc = wacc_detail["wacc"]
    failures = validate_corporate_inputs(inputs, wacc)
    if failures:
        return {"valid": False, "failures": failures, "wacc_detail": wacc_detail}

    fcff_path: list[float] = []
    current_fcff = inputs.starting_fcff
    for g in inputs.growth_rates:
        current_fcff *= 1.0 + g
        fcff_path.append(current_fcff)

    pv_explicit = sum(cf / ((1.0 + wacc) ** yr) for yr, cf in enumerate(fcff_path, start=1))
    terminal_value = fcff_path[-1] * (1.0 + inputs.terminal_growth) / (wacc - inputs.terminal_growth)
    pv_terminal = terminal_value / ((1.0 + wacc) ** 5)
    enterprise_value = pv_explicit + pv_terminal

    required_operating_cash = inputs.base_revenue * inputs.operating_cash_pct_revenue
    excess_cash = max(0.0, inputs.gross_cash - required_operating_cash)
    equity_value = enterprise_value + excess_cash - inputs.total_debt
    value_per_share = equity_value / inputs.diluted_shares
    upside_pct = value_per_share / inputs.market_share_price - 1.0

    # Annualized implied 5-year valuation convergence return (feeds Portfolio Engine)
    if value_per_share > 0:
        dcf_implied_annual_return = (value_per_share / inputs.market_share_price) ** (1.0 / 5.0) - 1.0
    else:
        dcf_implied_annual_return = -0.50

    # Downside scenario: -200 bps growth, +100 bps risk-free/WACC, -50 bps terminal growth
    downside_wacc = wacc + 0.01
    downside_tg = max(0.005, inputs.terminal_growth - 0.005)
    ds_fcff: list[float] = []
    ds_curr = inputs.starting_fcff
    for g in inputs.growth_rates:
        ds_curr *= 1.0 + (g - 0.02)
        ds_fcff.append(ds_curr)
    ds_pv_exp = sum(cf / ((1.0 + downside_wacc) ** yr) for yr, cf in enumerate(ds_fcff, start=1))
    ds_tv = ds_fcff[-1] * (1.0 + downside_tg) / (downside_wacc - downside_tg)
    ds_ev = ds_pv_exp + ds_tv / ((1.0 + downside_wacc) ** 5)
    ds_eq = ds_ev + excess_cash - inputs.total_debt
    downside_per_share = ds_eq / inputs.diluted_shares
    downside_loss_pct = min(0.0, downside_per_share / inputs.market_share_price - 1.0)

    # Reverse DCF: uniform growth shift matching market_share_price
    target_equity = inputs.market_share_price * inputs.diluted_shares
    low, high = -0.25, 1.00
    for _ in range(80):
        mid = (low + high) / 2.0
        test_curr = inputs.starting_fcff
        test_fcff = []
        for g in inputs.growth_rates:
            test_curr *= 1.0 + g + mid
            test_fcff.append(test_curr)
        t_pv = sum(cf / ((1.0 + wacc) ** yr) for yr, cf in enumerate(test_fcff, start=1))
        t_tv = test_fcff[-1] * (1.0 + inputs.terminal_growth) / (wacc - inputs.terminal_growth)
        t_eq = t_pv + t_tv / ((1.0 + wacc) ** 5) + excess_cash - inputs.total_debt
        if t_eq < target_equity:
            low = mid
        else:
            high = mid
    implied_growth_shift = (low + high) / 2.0

    # Peer multiple cross-check
    implied_ev_to_revenue = enterprise_value / inputs.base_revenue
    peer_implied_ev = inputs.base_revenue * inputs.peer_ev_to_revenue_multiple
    peer_implied_equity = peer_implied_ev + excess_cash - inputs.total_debt
    peer_implied_price = peer_implied_equity / inputs.diluted_shares

    # 10-K screen resolution (live EDGAR if requested, else verified COST snapshot or unavailable)
    screen_source = "No SEC EDGAR fetch requested"
    panel_checks: dict[str, dict[str, str]] | None = None
    edgar_error: str | None = None
    if use_live_edgar and edgar_user_agent.strip():
        try:
            edgar_data = analyze_company_facts(inputs.ticker, edgar_user_agent.strip())
            panel_checks = edgar_data["panel_checks"]
            screen_source = f"Live SEC EDGAR 10-K Company Facts ({edgar_data['company']})"
        except EdgarError as exc:
            edgar_error = str(exc)
    if panel_checks is None and inputs.ticker.strip().upper() == "COST":
        panel_checks = COST_VERIFIED_SNAPSHOT["panel_checks"]
        screen_source = COST_VERIFIED_SNAPSHOT["source_note"]

    buffett_pass = bool(panel_checks and all(v == "pass" for v in panel_checks["Buffett"].values()))
    burry_pass = bool(panel_checks and all(v == "pass" for v in panel_checks["Burry"].values()))

    # Corporate gate verdict
    if value_per_share <= 0 or not isfinite(value_per_share):
        corporate_gate = "FAIL"
    elif (not buffett_pass or not burry_pass) and panel_checks is not None:
        corporate_gate = "FAIL"
    elif upside_pct >= 0.05 and buffett_pass and burry_pass:
        corporate_gate = "PASS"
    else:
        corporate_gate = "WATCH"

    return {
        "valid": True,
        "ticker": inputs.ticker.strip().upper(),
        "company_name": inputs.company_name,
        "as_of_date": inputs.as_of_date,
        "wacc_detail": wacc_detail,
        "wacc_components": asdict(inputs.wacc_components),
        "fcff_path": fcff_path,
        "pv_explicit_fcff": pv_explicit,
        "terminal_value": terminal_value,
        "pv_terminal": pv_terminal,
        "terminal_value_share": pv_terminal / enterprise_value,
        "enterprise_value": enterprise_value,
        "gross_cash": inputs.gross_cash,
        "required_operating_cash": required_operating_cash,
        "excess_cash_in_bridge": excess_cash,
        "total_debt": inputs.total_debt,
        "equity_value": equity_value,
        "diluted_shares": inputs.diluted_shares,
        "value_per_share": value_per_share,
        "market_share_price": inputs.market_share_price,
        "upside_pct": upside_pct,
        "dcf_implied_annual_return": dcf_implied_annual_return,
        "downside_per_share": downside_per_share,
        "downside_loss_pct": downside_loss_pct,
        "reverse_dcf_growth_shift": implied_growth_shift,
        "implied_ev_to_revenue": implied_ev_to_revenue,
        "peer_ev_to_revenue_multiple": inputs.peer_ev_to_revenue_multiple,
        "peer_implied_price": peer_implied_price,
        "peer_policy_note": inputs.peer_policy_note,
        "screen_source": screen_source,
        "panel_checks": panel_checks,
        "edgar_error": edgar_error,
        "corporate_gate": corporate_gate,
    }


def lab05_known_answer_dcf() -> dict[str, Any]:
    """Independent Lab 05 DCF benchmark ($27.4974/share), separate from any live ticker."""
    inputs = CorporateInputs(
        ticker="LAB05",
        company_name="Lab 05 Course Benchmark",
        base_revenue=1000.0,
        starting_fcff=100.0,
        growth_rates=(0.08, 0.06, 0.05, 0.04, 0.03),
        terminal_growth=0.03,
        gross_cash=50.0,
        operating_cash_pct_revenue=0.0,
        total_debt=300.0,
        diluted_shares=50.0,
        market_share_price=30.0,
        wacc_components=WaccComponents(
            risk_free_rate=0.04,
            beta=1.2,
            equity_risk_premium=0.05,
            pretax_cost_of_debt=0.05,
            tax_rate=0.20,
            debt_weight=0.0,
        ),
    )
    res = run_corporate_valuation(inputs)
    return {
        "value_per_share": res["value_per_share"],
        "expected": 27.49737,
        "passes_cent": abs(res["value_per_share"] - 27.49737) <= 0.01,
    }
