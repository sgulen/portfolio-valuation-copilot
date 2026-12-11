"""Load-bearing generative-AI committee brief generator with deterministic numeric & verdict guards."""

from __future__ import annotations

import os
import re
from decimal import Decimal, InvalidOperation
from typing import Any

import requests


NUMBER_RE = re.compile(r"(?<![A-Za-z0-9_])\$?[-+]?\d[\d,]*(?:\.\d+)?%?(?![A-Za-z0-9_])")


def normalize_number(token: str) -> str | None:
    """Normalize variants like $5,844 and 5844 for exact audit comparison."""
    text = token.strip().replace("$", "")
    is_pct = text.endswith("%")
    if is_pct:
        text = text[:-1]
    try:
        dec = Decimal(text.replace(",", ""))
    except InvalidOperation:
        return None
    norm = format(dec.normalize(), "f")
    if "." in norm:
        norm = norm.rstrip("0").rstrip(".")
    if norm in {"", "-0"}:
        norm = "0"
    return norm + ("%" if is_pct else "")


def audit_ai_output(ai_text: str, printed_text: str, expected_action: str) -> dict[str, Any]:
    """Flag unprinted numerals and action contradictions in AI-generated text."""
    allowed = {
        norm
        for tok in NUMBER_RE.findall(printed_text)
        if (norm := normalize_number(tok)) is not None
    }
    # Allow explicit small list indices / structural course labels ("1", "2", "3", "4", "5", "10", "12")
    structural_allowed = {"1", "2", "3", "4", "5", "10", "12", "36", "50", "58", "100%"}
    allowed_all = allowed | structural_allowed

    unprinted: list[str] = []
    for tok in NUMBER_RE.findall(ai_text):
        norm = normalize_number(tok)
        if norm is not None and norm not in allowed_all and tok not in unprinted:
            unprinted.append(tok)

    contradictions: list[str] = []
    lower = ai_text.lower()
    if "REJECT" in expected_action.upper():
        for phrase in ("recommend allocating now", "approve immediate allocation", "initiate a buy"):
            if phrase in lower:
                contradictions.append(f"Contradicts '{expected_action}' via phrase: '{phrase}'")

    return {
        "passes": (not unprinted) and (not contradictions),
        "unprinted_numbers": unprinted,
        "verdict_contradictions": contradictions,
    }


def build_committee_prompt(printed_text: str, qualitative_filing_note: str) -> str:
    """Create the exact prompt sent to Purdue GenAI Studio (or manual protocol)."""
    note = qualitative_filing_note.strip() or (
        "No custom 10-K footnote pasted; assess membership-fee renewal risk, "
        "warehouse margin compression, and ETF liquidity/window instability qualitatively."
    )
    return (
        "You are a skeptical buy-side investment-committee analyst. "
        "Use ONLY the numbers printed in the Verified System Evidence block below. "
        "Do NOT invent any new numbers, prices, ratios, or percentages. "
        "Synthesize how the corporate valuation/10-K screen (Project 1) and the Meridian portfolio/mandate "
        "stress checks (Project 2) interact, evaluate the qualitative 10-K/mandate risk note, "
        "and produce:\n"
        "1. Two-part summary (Portfolio Action + System Approval Verdict) consistent with the printed verdicts.\n"
        "2. Corporate vs. Portfolio tension (explain any divergence between business quality, valuation, and portfolio risk).\n"
        "3. Qualitative risk synthesis based on the pasted note.\n"
        "4. Three skeptical committee questions and explicit reversal triggers.\n\n"
        f"VERIFIED SYSTEM EVIDENCE:\n{printed_text}\n\n"
        f"QUALITATIVE FILING / MANDATE NOTE:\n{note}\n"
    )


def call_genai_studio(
    prompt: str,
    *,
    api_key: str | None = None,
    base_url: str | None = None,
    model: str | None = None,
    timeout: int = 30,
) -> tuple[str | None, str | None]:
    """Call an OpenAI-compatible GenAI endpoint (Purdue GenAI Studio default). Returns (text, error)."""
    key = (api_key or os.environ.get("GENAI_API_KEY", "")).strip()
    url_root = (base_url or os.environ.get("GENAI_BASE_URL", "https://genai.rcac.purdue.edu/api")).strip().rstrip("/")
    chosen_model = (model or os.environ.get("GENAI_MODEL", "llama3.1:latest")).strip()
    if not key:
        return None, "No GENAI_API_KEY provided. Use the Manual AI Protocol tab or set GENAI_API_KEY locally."

    endpoint = f"{url_root}/chat/completions"
    try:
        resp = requests.post(
            endpoint,
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={
                "model": chosen_model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.2,
            },
            timeout=timeout,
        )
        resp.raise_for_status()
        payload = resp.json()
        content = payload["choices"][0]["message"]["content"]
        return content, None
    except (requests.RequestException, KeyError, IndexError, TypeError, ValueError) as exc:
        return None, f"GenAI API call failed ({exc}). Use the documented Manual AI Protocol fallback."
