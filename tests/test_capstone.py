"""Automated verification suite for the integrated capstone system."""

from __future__ import annotations

import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.ai_advisor import audit_ai_output  # noqa: E402
from src.corporate import CorporateInputs, WaccComponents, lab05_known_answer_dcf, run_corporate_valuation  # noqa: E402
from src.portfolio_engine import derive_mandate_from_profile, independent_two_asset_check, load_monthly_returns  # noqa: E402
from src.results import printed_evidence_text, run_integrated_system  # noqa: E402


class CapstoneTests(unittest.TestCase):
    def test_evidence_graph_has_required_columns_and_no_empty_cells(self):
        required_columns = {
            "claim_id",
            "decision_use",
            "component",
            "input_source",
            "as_of_date",
            "convention",
            "calculation_or_output",
            "validation_test",
            "test_result",
            "owner",
            "reversal_trigger",
        }

        with (ROOT / "docs" / "evidence-graph.csv").open(newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle)
            self.assertEqual(set(reader.fieldnames or []), required_columns)
            rows = list(reader)

        self.assertTrue(rows)
        for row_number, row in enumerate(rows, start=2):
            for column in required_columns:
                self.assertNotEqual(row[column].strip(), "", f"Empty {column} at CSV row {row_number}")

    def test_independent_lab05_dcf_known_answer(self):
        res = lab05_known_answer_dcf()
        self.assertTrue(res["passes_cent"])

    def test_independent_two_asset_analytic_check(self):
        res = independent_two_asset_check()
        self.assertTrue(res["passes"])

    def test_complete_months_only_and_partial_month_excluded(self):
        stats = load_monthly_returns(ROOT / "data" / "prices.csv", last_36_months=False)
        self.assertEqual(stats["as_of_date"], "2026-09-01")
        self.assertEqual(stats["observations"], 58)

    def test_loud_failure_when_terminal_growth_exceeds_wacc(self):
        bad = CorporateInputs(terminal_growth=0.12, wacc_components=WaccComponents(risk_free_rate=0.04, beta=1.0, equity_risk_premium=0.05))
        res = run_corporate_valuation(bad)
        self.assertFalse(res["valid"])
        self.assertTrue(any("Terminal growth" in msg for msg in res["failures"]))

    def test_cross_component_price_and_gate_propagation(self):
        # High market price -> negative DCF implied return -> 0% COST weight in optimizer
        base_bundle = run_integrated_system()
        self.assertEqual(base_bundle["corporate_weight_in_constrained"], 0.0)
        self.assertEqual(base_bundle["portfolio_action"], "REJECT ALLOCATION")

        # Contradiction test: even if COST trades at deep discount ($200/sh -> strong DCF return),
        # the 8% issuer limit still caps COST and 36m window / cost stresses govern system approval.
        cheap_inputs = CorporateInputs(market_share_price=200.0)
        cheap_bundle = run_integrated_system(corporate_inputs=cheap_inputs)
        self.assertEqual(cheap_bundle["corporate"]["corporate_gate"], "PASS")
        self.assertLessEqual(cheap_bundle["corporate_weight_in_constrained"], 0.08 + 1e-9)

    def test_ai_output_guard_catches_unprinted_number_and_contradiction(self):
        bundle = run_integrated_system()
        printed = printed_evidence_text(bundle)
        bad_ai = "We recommend allocating now because COST is worth $999.99 per share with -18% drawdown."
        audit = audit_ai_output(bad_ai, printed, bundle["portfolio_action"])
        self.assertFalse(audit["passes"])
        self.assertIn("$999.99", audit["unprinted_numbers"])
        self.assertTrue(audit["verdict_contradictions"])

    def test_robo_profile_personalization_tightens_mandate(self):
        mod = derive_mandate_from_profile(age=35, horizon=7, goal="Balanced Growth", risk_profile="Moderate", emergency_fund=True, fall_reaction="Hold steady")
        cons = derive_mandate_from_profile(age=65, horizon=2, goal="Capital Preservation", risk_profile="Conservative", emergency_fund=False, fall_reaction="Sell investments")
        self.assertGreater(cons["reserve_minimum"], mod["reserve_minimum"])
        self.assertLess(cons["max_loss_limit"], mod["max_loss_limit"])


if __name__ == "__main__":
    unittest.main()
