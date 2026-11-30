"""
LLM-based verdict synthesizer for NEPSE equity research.

Passes deterministic quantitative scores to an LLM to produce a fluent,
analyst-style investment verdict. Tries Groq first (fast, free-tier API),
then falls back to a local Ollama instance if Groq is unavailable.

Env vars (loaded from .env automatically):
    GROQ_API_KEY        — Groq API key (required for Groq)
    ARTHA_GROQ_MODEL    — Groq model name   (default: llama-3.3-70b-versatile)
    ARTHA_OLLAMA_MODEL  — Ollama model name (default: llama3.2)
    OLLAMA_HOST         — Ollama base URL   (default: http://localhost:11434)
    ARTHA_MAX_RETRIES   — Retry attempts per provider (default: 3)
"""

from __future__ import annotations

import logging
import os
import time
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from app.collector import CompanyMetrics
from app.valuation_engine import ScoringResult


# Load .env from the project root (two levels up from this file: app/ -> root)
# override=False so explicitly-set env vars still win.
_env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=_env_path, override=False)

log = logging.getLogger(__name__)

# Config — read after .env is loaded
GROQ_MODEL = os.getenv("ARTHA_GROQ_MODEL", "llama-3.3-70b-versatile")
OLLAMA_MODEL = os.getenv("ARTHA_OLLAMA_MODEL", "llama3.2")
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
MAX_RETRIES = int(os.getenv("ARTHA_MAX_RETRIES", "3"))
RETRY_DELAY = 1.5  # seconds between retries

NRB_RISK_FREE = 6.50  # Nepal Rastra Bank 91-day T-Bill reference rate


# Prompt builders


def _build_prompt(m: CompanyMetrics, r: ScoringResult) -> str:
    """Construct a structured data prompt for the LLM."""
    total_dist = (m.dividend_pct or 0.0) + (m.bonus_pct or 0.0)
    graham_str = f"NPR {r.graham_fair_value:,.2f}" if r.graham_fair_value else "N/A"
    mos_str = (
        f"{r.margin_of_safety_pct:+.1f}%  "
        f"({'BELOW' if (r.margin_of_safety_pct or 0) > 0 else 'ABOVE'} fair value)"
        if r.margin_of_safety_pct is not None
        else "N/A"
    )
    breakdown_lines = "  |  ".join(
        f"{label.split('(')[0].strip()}: {pts}" for label, pts in r.breakdown.items()
    )
    strengths_text = "; ".join(r.strengths) if r.strengths else "None identified"
    risks_text = "; ".join(r.risks) if r.risks else "None identified"

    return f"""\
You are a senior equity research analyst specialising in Nepal's capital market (NEPSE).
You have been given the quantitative output of a fundamental scoring model for a NEPSE-listed company.
Your job: write a concise, professional investment verdict (2-4 sentences) ending with a clear final call: BUY, ACCUMULATE, HOLD, REDUCE, or AVOID.
Base your verdict ONLY on the data provided. Do not speculate beyond the numbers. Do not add disclaimers or caveats — just the verdict.

--- QUANTITATIVE DATA ---
Company      : {m.name} ({m.ticker})
Sector       : {m.sector}
Market Price : NPR {m.market_price:,.2f}

Health Score : {r.final_score} / 100  ({r.rating_tier})
Score Detail : {breakdown_lines}

EPS (Ann.)   : NPR {m.eps:.2f}
P/E Ratio    : {m.pe_ratio:.2f}x
Book Value   : NPR {m.book_value:.2f}
PBV          : {m.pbv:.2f}x
Earnings Yld : {m.earnings_yield:.2f}%  (NRB Risk-Free: {NRB_RISK_FREE}%)
Graham Value : {graham_str}
Margin of Safety : {mos_str}
Distribution : {total_dist:.1f}%  (Div {m.dividend_pct or 0:.1f}% + Bonus {m.bonus_pct or 0:.1f}%)
52W High/Low : {f"NPR {m.high_52w:,.2f} / NPR {m.low_52w:,.2f}" if m.high_52w and m.low_52w else "N/A"}

Strengths    : {strengths_text}
Risks        : {risks_text}
--- END DATA ---

Investment Verdict:"""


def _build_comparison_prompt(
    m1: CompanyMetrics,
    r1: ScoringResult,
    m2: CompanyMetrics,
    r2: ScoringResult,
) -> str:
    """Construct a prompt comparing two companies and picking the better investment."""

    def _mos(r: ScoringResult) -> str:
        if r.margin_of_safety_pct is None:
            return "N/A"
        direction = "BELOW" if r.margin_of_safety_pct > 0 else "ABOVE"
        return f"{r.margin_of_safety_pct:+.1f}% ({direction} fair value)"

    return f"""\
You are a senior equity research analyst specialising in Nepal's capital market (NEPSE).
Two companies have been scored by a quantitative fundamental model. Based ONLY on the numbers below,
write 2-3 sentences comparing them and end with a clear verdict on WHICH is the better investment right now and why.
Final call must be one of: strongly prefer [TICKER], prefer [TICKER], roughly equal.

--- COMPANY A: {m1.ticker} ---
Health Score : {r1.final_score}/100  |  Rating: {r1.rating_tier}
Price: NPR {m1.market_price:,.2f}  |  EPS: {m1.eps:.2f}  |  P/E: {m1.pe_ratio:.2f}x
PBV: {m1.pbv:.2f}x  |  Earnings Yield: {m1.earnings_yield:.2f}%
Graham Value: {f"NPR {r1.graham_fair_value:,.2f}" if r1.graham_fair_value else "N/A"}  |  Margin of Safety: {_mos(r1)}
Distribution: {(m1.dividend_pct or 0) + (m1.bonus_pct or 0):.1f}%
Strengths: {"; ".join(r1.strengths) or "None"}
Risks: {"; ".join(r1.risks) or "None"}

--- COMPANY B: {m2.ticker} ---
Health Score : {r2.final_score}/100  |  Rating: {r2.rating_tier}
Price: NPR {m2.market_price:,.2f}  |  EPS: {m2.eps:.2f}  |  P/E: {m2.pe_ratio:.2f}x
PBV: {m2.pbv:.2f}x  |  Earnings Yield: {m2.earnings_yield:.2f}%
Graham Value: {f"NPR {r2.graham_fair_value:,.2f}" if r2.graham_fair_value else "N/A"}  |  Margin of Safety: {_mos(r2)}
Distribution: {(m2.dividend_pct or 0) + (m2.bonus_pct or 0):.1f}%
Strengths: {"; ".join(r2.strengths) or "None"}
Risks: {"; ".join(r2.risks) or "None"}
--- END DATA ---

Comparative Verdict:"""


# LLMAnalyst


class LLMAnalyst:
    """
    Wraps Groq and Ollama to generate LLM-based investment verdicts.

    Priority:
      1. Groq  — if GROQ_API_KEY is present (loaded from .env or shell env)
      2. Ollama — local fallback, requires `ollama serve` to be running

    Each provider is retried up to MAX_RETRIES times with a short delay
    before giving up and moving to the next provider. If both fail after
    all retries, methods return None so the rest of the app continues.
    """

    def __init__(
        self,
        groq_model: str = GROQ_MODEL,
        ollama_model: str = OLLAMA_MODEL,
        ollama_host: str = OLLAMA_HOST,
        max_retries: int = MAX_RETRIES,
    ) -> None:
        self._groq_model = groq_model
        self._ollama_model = ollama_model
        self._ollama_host = ollama_host
        self._max_retries = max_retries
        self._groq_client = self._init_groq()
        self.last_provider: Optional[str] = None

    # Initialisation

    @staticmethod
    def _init_groq():
        """Return a Groq client if GROQ_API_KEY is available, else None."""
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            log.info("GROQ_API_KEY not found — Groq will not be used.")
            return None
        try:
            from groq import Groq

            client = Groq(api_key=api_key)
            log.info("Groq client initialised (model: %s).", GROQ_MODEL)
            return client
        except Exception as exc:
            log.warning("Failed to initialise Groq client: %s", exc)
            return None

    # Provider calls (single attempt, no retry here)

    def _call_groq_once(self, prompt: str) -> Optional[str]:
        """Single Groq API attempt. Returns text or raises on failure."""
        if self._groq_client is None:
            return None
        response = self._groq_client.chat.completions.create(
            model=self._groq_model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=300,
        )
        text = response.choices[0].message.content.strip()
        return text if text else None

    def _call_ollama_once(self, prompt: str) -> Optional[str]:
        """Single Ollama attempt. Returns text or raises on failure."""
        import ollama

        client = ollama.Client(host=self._ollama_host)
        response = client.chat(
            model=self._ollama_model,
            messages=[{"role": "user", "content": prompt}],
            options={"temperature": 0.3, "num_predict": 300},
        )
        text = response["message"]["content"].strip()
        return text if text else None

    # Retry wrapper

    def _with_retry(self, fn, label: str) -> Optional[str]:
        """
        Call fn() up to self._max_retries times.
        Returns the first successful non-empty result, or None if all fail.
        """
        for attempt in range(1, self._max_retries + 1):
            try:
                result = fn()
                if result:
                    if attempt > 1:
                        log.info("%s succeeded on attempt %d.", label, attempt)
                    return result
                log.warning("%s returned empty response on attempt %d.", label, attempt)
            except Exception as exc:
                log.warning(
                    "%s attempt %d/%d failed: %s",
                    label,
                    attempt,
                    self._max_retries,
                    exc,
                )
            if attempt < self._max_retries:
                time.sleep(RETRY_DELAY)
        log.error("%s failed after %d attempts.", label, self._max_retries)
        return None

    # Orchestration: Groq first, Ollama fallback

    def _generate(self, prompt: str) -> Optional[str]:
        """
        Try Groq (with retries). If Groq is unavailable or exhausts retries,
        fall back to Ollama (with retries). Returns None only if both fail.
        """
        # --- Groq ---
        if self._groq_client is not None:
            result = self._with_retry(
                lambda: self._call_groq_once(prompt),
                label=f"Groq ({self._groq_model})",
            )
            if result:
                self.last_provider = f"Groq — {self._groq_model}"
                return result
            log.warning("Groq exhausted retries — falling back to Ollama.")

        # --- Ollama fallback ---
        result = self._with_retry(
            lambda: self._call_ollama_once(prompt),
            label=f"Ollama ({self._ollama_model})",
        )
        if result:
            self.last_provider = f"Ollama (local) — {self._ollama_model}"
            return result
        self.last_provider = None
        return None

    # Public API

    def verdict(self, metrics: CompanyMetrics, score: ScoringResult) -> Optional[str]:
        """Generate a single-company investment verdict."""
        return self._generate(_build_prompt(metrics, score))

    def compare_verdict(
        self,
        m1: CompanyMetrics,
        r1: ScoringResult,
        m2: CompanyMetrics,
        r2: ScoringResult,
    ) -> Optional[str]:
        """Generate a head-to-head comparison verdict picking the better stock."""
        return self._generate(_build_comparison_prompt(m1, r1, m2, r2))
