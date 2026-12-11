"""Portfolio & Valuation Copilot — Personalized AI Robo-Advisor & Research Workbench."""

from __future__ import annotations

import os
import pandas as pd
import streamlit as st

from src.ai_advisor import audit_ai_output, build_committee_prompt, call_genai_studio
from src.corporate import CorporateInputs, WaccComponents
from src.portfolio_engine import build_growth_series, derive_mandate_from_profile, robo_scorecard
from src.results import PRICES_PATH, printed_evidence_text, run_integrated_system


def fmt_pct(val: float | None) -> str:
    return "-" if val is None else f"{val:.2%}"


def fmt_usd_m(val: float | None) -> str:
    return "-" if val is None else f"${val:,.1f}M"


st.set_page_config(page_title="Portfolio & Valuation Copilot", layout="wide")
st.title("Portfolio & Valuation Copilot")
st.caption(
    "AI disclosure: I used OpenAI Codex, Gemini, and Purdue GenAI Studio to build and test this integrated robo-advisor, "
    "with deterministic Python checks guarding every number. The analysis and decision are mine; education, not investment advice."
)

with st.sidebar:
    st.header("1. Client Personalization Questionnaire")
    age = st.number_input("Age", min_value=18, max_value=95, value=35, step=1)
    goal = st.selectbox("Investment goal", ["Balanced Growth", "Wealth Growth", "Retirement", "Capital Preservation"])
    client_horizon = st.number_input("Investment horizon (years)", min_value=1, max_value=40, value=7, step=1)
    risk_profile = st.segmented_control("Risk profile", ["Conservative", "Moderate", "Growth"], default="Moderate") or "Moderate"
    emergency_fund = st.toggle("I have an emergency fund (3-6 months cash)", value=True)
    fall_reaction = st.selectbox("If markets fell 20%, I would...", ["Hold steady", "Sell investments", "Buy more"])
    initial_investment = st.number_input("Initial investment ($)", min_value=1000.0, value=100_000.0, step=5000.0, format="%.0f")
    monthly_contribution = st.number_input("Monthly contribution ($)", min_value=0.0, value=0.0, step=250.0, format="%.0f")

    derived = derive_mandate_from_profile(
        age=int(age),
        horizon=int(client_horizon),
        goal=goal,
        risk_profile=risk_profile,
        emergency_fund=emergency_fund,
        fall_reaction=fall_reaction,
    )
    st.caption(f"Derived rule: {derived['rule_summary']}")

    override_mandate = st.toggle("Customize mandate limits manually", value=False)
    if override_mandate:
        objective_return = st.number_input("Nominal return objective", min_value=0.0, max_value=0.25, value=float(derived["objective_return"]), step=0.005, format="%.3f")
        reserve_minimum = st.number_input("Minimum reserve weight (BIL + IEF)", min_value=0.0, max_value=0.80, value=float(derived["reserve_minimum"]), step=0.01, format="%.2f")
        max_loss_limit = st.number_input("Binding max 12-month loss limit", min_value=0.02, max_value=0.50, value=float(derived["max_loss_limit"]), step=0.01, format="%.2f")
        issuer_limit = st.number_input("Single-issuer weight cap", min_value=0.0, max_value=0.25, value=float(derived["issuer_limit"]), step=0.01, format="%.2f")
    else:
        objective_return = float(derived["objective_return"])
        reserve_minimum = float(derived["reserve_minimum"])
        max_loss_limit = float(derived["max_loss_limit"])
        issuer_limit = float(derived["issuer_limit"])

    cpi_rate = st.number_input("CPI inflation assumption (for CPI + 4%)", min_value=0.0, max_value=0.15, value=0.025, step=0.005, format="%.3f")
    rebalance_cost_bps = st.number_input("Rebalancing / trading cost (bps)", min_value=0.0, max_value=200.0, value=10.0, step=5.0)
    include_corporate_sleeve = st.toggle("Allow research-gated single-stock sleeve", value=True)

    st.divider()
    st.header("2. Corporate Research Sleeve")
    ticker = st.text_input("Candidate Stock Ticker", value="COST", max_chars=10).strip().upper() or "COST"
    base_revenue = st.number_input("Base revenue ($M)", min_value=1.0, value=303154.0, step=1000.0)
    starting_fcff = st.number_input("Starting owner earnings / FCFF ($M)", min_value=1.0, value=9382.0, step=100.0)
    growth_y1 = st.number_input("Year-1 FCFF growth", min_value=-0.50, max_value=0.50, value=0.070, step=0.005, format="%.3f")
    terminal_growth = st.number_input("Terminal growth", min_value=0.005, max_value=0.06, value=0.030, step=0.005, format="%.3f")
    risk_free_rate = st.number_input("Risk-free rate (10Y Treasury)", min_value=0.0, max_value=0.15, value=0.0425, step=0.0025, format="%.4f")
    beta = st.number_input("Equity beta", min_value=0.2, max_value=2.5, value=0.85, step=0.05, format="%.2f")
    erp = st.number_input("Equity risk premium", min_value=0.02, max_value=0.10, value=0.050, step=0.005, format="%.3f")
    operating_cash_pct = st.number_input("Operating cash policy (% rev)", min_value=0.0, max_value=0.20, value=0.020, step=0.005, format="%.3f")
    gross_cash = st.number_input("Gross cash & ST investments ($M)", min_value=0.0, value=12000.0, step=500.0)
    total_debt = st.number_input("Total debt ($M)", min_value=0.0, value=8000.0, step=500.0)
    diluted_shares = st.number_input("Diluted shares (M)", min_value=1.0, value=444.0, step=1.0)
    market_price = st.number_input("Market share price ($)", min_value=1.0, value=880.0, step=10.0)
    peer_ev_rev = st.number_input("Declared peer EV/Revenue multiple", min_value=0.1, max_value=10.0, value=1.25, step=0.05)

    use_live_edgar = st.toggle("Fetch live SEC EDGAR 10-K (requires User-Agent)", value=False)
    edgar_ua = st.text_input("SEC_USER_AGENT (session only)", value=os.environ.get("SEC_USER_AGENT", ""), placeholder="Name email@purdue.edu") if use_live_edgar else ""

corp_inputs = CorporateInputs(
    ticker=ticker,
    company_name=f"{ticker} Corporate Sleeve",
    base_revenue=float(base_revenue),
    starting_fcff=float(starting_fcff),
    growth_rates=(float(growth_y1), max(0.01, float(growth_y1) - 0.005), max(0.01, float(growth_y1) - 0.010), max(0.01, float(growth_y1) - 0.015), max(0.01, float(growth_y1) - 0.020)),
    terminal_growth=float(terminal_growth),
    gross_cash=float(gross_cash),
    operating_cash_pct_revenue=float(operating_cash_pct),
    total_debt=float(total_debt),
    diluted_shares=float(diluted_shares),
    market_share_price=float(market_price),
    peer_ev_to_revenue_multiple=float(peer_ev_rev),
    wacc_components=WaccComponents(risk_free_rate=float(risk_free_rate), beta=float(beta), equity_risk_premium=float(erp)),
)

bundle = run_integrated_system(
    corporate_inputs=corp_inputs,
    objective_return=float(objective_return),
    cpi_rate=float(cpi_rate),
    reserve_minimum=float(reserve_minimum),
    max_loss_limit=float(max_loss_limit),
    rebalance_cost_bps=float(rebalance_cost_bps),
    include_corporate_sleeve=include_corporate_sleeve,
    issuer_limit=float(issuer_limit),
    edgar_user_agent=edgar_ua,
    use_live_edgar=use_live_edgar,
)

corp = bundle["corporate"]
base = bundle["base_case"]
constrained = base["portfolios"][2]

col_a, col_b, col_c, col_d = st.columns(4)
col_a.metric("Part 1: Portfolio Action", bundle["portfolio_action"])
col_b.metric("Part 2: System Verdict", bundle["system_verdict"])
col_c.metric(f"{corp['ticker']} Corporate Gate", corp.get("corporate_gate", "FAIL") if corp.get("valid") else "FAIL")
col_d.metric("36m Window Shift (Stop >= 10%)", fmt_pct(bundle["max_window_weight_shift"]))

if bundle["portfolio_action"] == "REJECT ALLOCATION":
    st.error(bundle["decision_summary"])
else:
    st.success(bundle["decision_summary"])

st.caption(
    f"Profile: Age {age}, {goal}, {client_horizon}y horizon, {risk_profile} risk, ${initial_investment:,.0f} initial + ${monthly_contribution:,.0f}/mo | "
    f"Derived limits: Return >= {objective_return:.1%}, Reserve >= {reserve_minimum:.0%}, Max 12m loss <= {max_loss_limit:.0%}, Issuer cap <= {issuer_limit:.0%} | "
    f"Data as-of {base['as_of_date']} ({base['observations']} complete months)."
)

tab1, tab2, tab3 = st.tabs(["1. Personalized Robo-Portfolio & Scorecard", "2. Corporate Research Gate", "3. GenAI Advisor Brief & Audit"])

with tab1:
    st.subheader(f"Personalized Dollar Allocation (${initial_investment:,.0f})")
    if constrained["weights"]:
        nonzero = [(k, v) for k, v in constrained["weights"].items() if v > 0 or k == corp["ticker"]]
        m_cols = st.columns(len(nonzero))
        for col, (asset, w) in zip(m_cols, nonzero):
            col.metric(asset, f"{w:.0%}", f"${initial_investment * w:,.0f}")
    else:
        st.warning("No 5% allocation satisfies every personalized constraint.")

    st.subheader("4-Dimension Robo-Advisor Scorecard")
    st.dataframe(robo_scorecard(constrained, bundle["max_window_weight_shift"], issuer_limit), hide_index=True, width="stretch")

    if constrained["weights"]:
        st.subheader(f"Historical Growth of USD {initial_investment:,.0f} (+{monthly_contribution:,.0f}/mo, Complete Months)")
        growth_df = pd.DataFrame(build_growth_series(PRICES_PATH, constrained["weights"], initial_investment, monthly_contribution))
        st.line_chart(growth_df, x="Date", y=["Personalized Portfolio ($)", "Benchmark 40/60 ($)"])

    st.subheader("Portfolio Comparison (Net of ETF TER + Rebalance Costs)")
    st.dataframe(
        [
            {
                "Portfolio": p["name"],
                "Gross Return": fmt_pct(p["gross_return"]),
                "Cost Drag": fmt_pct(p["cost_drag"]),
                "Net Return": fmt_pct(p["net_return"]),
                "Margin vs CPI+4%": fmt_pct(p["margin_over_cpi4"]),
                "Volatility": fmt_pct(p["volatility"]),
                "Worst 12m": fmt_pct(p["worst_12m_return"]),
                "Reserve %": fmt_pct(p["reserve_eligible_weight"]),
                "Verdict": p["verdict"],
                "Failed Rules": "; ".join(p["failed_rules"]) or "None",
            }
            for p in base["portfolios"]
        ],
        hide_index=True,
        width="stretch",
    )

    st.subheader("All Four Required Stress Tests")
    labels = {
        "window_36m": "1. Window stress (last 36 complete months)",
        "estimates_minus_150bps": "2. Return-estimate stress (-150 bps equity)",
        "costs_plus_50bps": "3. Implementation-cost stress (+50 bps)",
        "constraints_tightened": "4. Constraint stress (+5 pp reserve, -2 pp max loss)",
    }
    st.dataframe(
        [
            {
                "Stress Run": title,
                "Verdict": (sc := bundle["stresses"][key]["portfolios"][2])["verdict"],
                "Net Return": fmt_pct(sc["net_return"]),
                "Volatility": fmt_pct(sc["volatility"]),
                "Worst 12m": fmt_pct(sc["worst_12m_return"]),
                "Weights": ", ".join(f"{k} {v:.0%}" for k, v in sc["weights"].items() if v > 0) if sc["weights"] else "Infeasible",
            }
            for key, title in labels.items()
        ],
        hide_index=True,
        width="stretch",
    )

with tab2:
    if not corp["valid"]:
        st.error("Corporate validation failed loudly:")
        for f in corp["failures"]:
            st.write(f"- {f}")
    else:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("DCF Value / Share", f"${corp['value_per_share']:,.2f}", f"{corp['upside_pct']:.1%} vs. ${corp['market_share_price']:,.0f}")
        c2.metric("Implied 5Y Annual Return", fmt_pct(corp["dcf_implied_annual_return"]))
        c3.metric("Downside Case / Share", f"${corp['downside_per_share']:,.2f}", fmt_pct(corp["downside_loss_pct"]))
        c4.metric("Component WACC", fmt_pct(corp["wacc_detail"]["wacc"]))

        st.subheader("Bridge, Operating-Cash Policy & Peer Check")
        st.dataframe(
            [
                {"Item": "Enterprise Value (DCF)", "Value": fmt_usd_m(corp["enterprise_value"])},
                {"Item": "Gross Cash & ST Investments", "Value": fmt_usd_m(corp["gross_cash"])},
                {"Item": f"Less Required Operating Cash ({operating_cash_pct:.1%} rev)", "Value": fmt_usd_m(corp["required_operating_cash"])},
                {"Item": "Excess Cash Added to Bridge", "Value": fmt_usd_m(corp["excess_cash_in_bridge"])},
                {"Item": "Less Total Debt", "Value": fmt_usd_m(corp["total_debt"])},
                {"Item": "Equity Value", "Value": fmt_usd_m(corp["equity_value"])},
                {"Item": "Terminal Value Share of EV", "Value": fmt_pct(corp["terminal_value_share"])},
                {"Item": "Reverse-DCF Uniform Growth Shift", "Value": fmt_pct(corp["reverse_dcf_growth_shift"])},
                {"Item": "DCF Implied EV/Revenue vs Declared Peer Multiple", "Value": f"{corp['implied_ev_to_revenue']:.2f}x vs {corp['peer_ev_to_revenue_multiple']:.2f}x (${corp['peer_implied_price']:,.2f}/sh)"},
            ],
            hide_index=True,
            width="stretch",
        )
        st.caption(f"10-K Screen Source: {corp['screen_source']}")
        if corp["edgar_error"]:
            st.warning(f"Live EDGAR notice: {corp['edgar_error']}")
        if corp["panel_checks"]:
            st.dataframe(
                [{"Investor": inv, "Check": label, "Result": status} for inv, checks in corp["panel_checks"].items() for label, status in checks.items()],
                hide_index=True,
                width="stretch",
            )

with tab3:
    st.subheader("Load-Bearing Qualitative Synthesis & Output Guard")
    printed_text = printed_evidence_text(bundle, client_horizon=int(client_horizon), initial_investment=initial_investment)
    qual_note = st.text_area(
        "Qualitative 10-K / Client Mandate Note (what code cannot quantify)",
        value=f"Client ({age}y, {goal}, {client_horizon}y horizon) considers {corp['ticker']}. Membership renewal supports resilient cash flow, yet valuation sits above DCF base case and the 36-month estimation window shifts weights beyond the 10% stop trigger.",
        height=90,
    )
    prompt = build_committee_prompt(printed_text, qual_note)
    with st.expander("Exact prompt sent to AI (for reproducibility & Manual Protocol)"):
        st.code(prompt)

    api_key = st.text_input("Purdue GenAI Studio / OpenAI Key (optional, session only)", type="password", value=os.environ.get("GENAI_API_KEY", ""))
    base_url = st.text_input("API Base URL", value=os.environ.get("GENAI_BASE_URL", "https://genai.rcac.purdue.edu/api"))
    model_name = st.text_input("Model", value=os.environ.get("GENAI_MODEL", "llama3.1:latest"))
    if st.button("Generate Brief via GenAI API"):
        text, err = call_genai_studio(prompt, api_key=api_key, base_url=base_url, model=model_name)
        if err:
            st.warning(err)
        else:
            st.session_state["ai_brief"] = text

    value_relation = "above" if corp.get("value_per_share", 0) >= corp.get("market_share_price", 0) else "below"
    stress_sentence = (
        f"Meanwhile, the core ETF mix shifts by {bundle['max_window_weight_shift']:.0%} under the 36-month window stress, exceeding the 10% stop trigger."
        if bundle["max_window_weight_shift"] is not None
        else "The 36-month window stop trigger is 10%."
    )
    default_brief = (
        f"**Action: {bundle['portfolio_action']} | System Verdict: {bundle['system_verdict']}.**\n\n"
        f"For this {client_horizon}-year {risk_profile.lower()} client profile (initial investment ${initial_investment:,.0f}), "
        f"{corp.get('ticker', 'COST')} passes the Buffett and Burry 10-K screens, yet its DCF base value of "
        f"${corp.get('value_per_share', 0):,.2f} sits {value_relation} the ${corp.get('market_share_price', 0):,.2f} "
        f"market reference (implied 5Y annual return {corp.get('dcf_implied_annual_return', 0):.2%}), so the optimizer allocates 0% to {corp.get('ticker', 'COST')}. "
        f"{stress_sentence}"
    )
    brief_text = st.text_area("AI / Committee Brief (editable to test guard)", value=st.session_state.get("ai_brief", default_brief), height=200)
    audit = audit_ai_output(brief_text, printed_text, bundle["portfolio_action"])
    if audit["passes"]:
        st.success("Output Guard PASSED: Every numeral in the brief matches verified system output and respects the committee verdict.")
    else:
        if audit["unprinted_numbers"]:
            st.error(f"Unprinted / unverified numbers flagged: {', '.join(audit['unprinted_numbers'])}")
        for c_err in audit["verdict_contradictions"]:
            st.error(c_err)
