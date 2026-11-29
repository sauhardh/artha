"""
Financial health scoring engine for NEPSE equities.

Evaluates company fundamentals across four axes and returns
an explainable 0-100 score with identified strengths and risks.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional

from app.collector import CompanyMetrics

# Nepal Rastra Bank 91-day T-Bill / fixed deposit reference rate.
# Equities whose earnings yield exceeds this are generating returns
# above the risk-free alternative available to Nepali investors.
NRB_RISK_FREE_YIELD: float = 6.50

# Score weights — must sum to 100.
WEIGHT_EARNINGS_YIELD: int = 30
WEIGHT_PE_RATIO: int = 25
WEIGHT_PBV: int = 25
WEIGHT_SHAREHOLDER_RETURN: int = 20

# P/E thresholds calibrated to NEPSE commercial banking sector.
PE_VALUE_CEILING: float = 18.0
PE_FAIR_CEILING: float = 28.0
PE_ELEVATED_CEILING: float = 50.0

# PBV thresholds.
PBV_VALUE_CEILING: float = 1.8
PBV_FAIR_CEILING: float = 2.8

# Combined dividend + bonus threshold for a "strong" return record.
TOTAL_RETURN_STRONG: float = 10.0


@dataclass
class ScoringResult:
    """Structured output of the fundamental scoring engine."""

    final_score: int
    rating_tier: str
    recommendation: str
    breakdown: Dict[str, float]
    strengths: List[str]
    risks: List[str]
    graham_fair_value: Optional[float]
    margin_of_safety_pct: Optional[float]


def _score_earnings_yield(
    m: CompanyMetrics, strengths: List[str], risks: List[str]
) -> float:
    ey = m.earnings_yield
    if ey >= NRB_RISK_FREE_YIELD:
        strengths.append(
            f"Earnings yield of {ey}% exceeds the NRB risk-free benchmark ({NRB_RISK_FREE_YIELD}%)."
        )
        return float(WEIGHT_EARNINGS_YIELD)
    elif ey >= 4.0:
        strengths.append(
            f"Earnings yield of {ey}% — below the risk-free hurdle but adequate."
        )
        return 18.0 + ((ey - 4.0) / 2.5) * 12.0
    elif ey > 0:
        risks.append(
            f"Earnings yield of {ey}% trails NRB fixed-deposit rates ({NRB_RISK_FREE_YIELD}%)."
        )
        return (ey / 4.0) * 18.0
    else:
        risks.append(
            "Zero or negative earnings yield — company not generating positive EPS."
        )
        return 0.0


def _score_pe_ratio(m: CompanyMetrics, strengths: List[str], risks: List[str]) -> float:
    pe = m.pe_ratio
    if 0 < pe <= PE_VALUE_CEILING:
        strengths.append(
            f"P/E of {pe}x is below the NEPSE commercial bank average — value territory."
        )
        return float(WEIGHT_PE_RATIO)
    elif pe <= PE_FAIR_CEILING:
        strengths.append(f"P/E of {pe}x is within a fair-value range for NEPSE.")
        return 16.0
    elif pe <= PE_ELEVATED_CEILING:
        risks.append(f"P/E of {pe}x indicates elevated valuation relative to earnings.")
        return 8.0
    else:
        risks.append(
            f"P/E of {pe}x is speculative — price is significantly detached from earnings."
        )
        return 0.0


def _score_pbv(m: CompanyMetrics, strengths: List[str], risks: List[str]) -> float:
    pbv = m.pbv
    if 0 < pbv <= PBV_VALUE_CEILING:
        strengths.append(
            f"PBV of {pbv}x — price is well supported by net asset value (Book Value: NPR {m.book_value})."
        )
        return float(WEIGHT_PBV)
    elif pbv <= PBV_FAIR_CEILING:
        strengths.append(f"PBV of {pbv}x — moderate premium over book equity.")
        return 16.0
    else:
        risks.append(
            f"PBV of {pbv}x — market price represents a substantial premium over net worth."
        )
        return 6.0


def _score_shareholder_return(
    m: CompanyMetrics, strengths: List[str], risks: List[str]
) -> float:
    total = (m.dividend_pct or 0.0) + (m.bonus_pct or 0.0)
    if total >= TOTAL_RETURN_STRONG:
        strengths.append(
            f"Combined shareholder distribution of {total:.1f}% "
            f"(dividend {m.dividend_pct or 0}%, bonus {m.bonus_pct or 0}%)."
        )
        return float(WEIGHT_SHAREHOLDER_RETURN)
    elif total > 0:
        strengths.append(
            f"Shareholder distribution of {total:.1f}% — moderate payout track record."
        )
        return 12.0
    else:
        risks.append("No recent dividend or bonus distribution recorded.")
        return 4.0


def _derive_tier(score: int) -> tuple[str, str]:
    if score >= 75:
        return "Prime / Low Risk", "Buy / Accumulate"
    elif score >= 50:
        return "Fair / Moderate Risk", "Hold / Selective Buy"
    else:
        return "Elevated Risk", "Underweight / Avoid"


def evaluate(metrics: CompanyMetrics) -> ScoringResult:
    """
    Score a company across four fundamental axes.

    Axes and weights:
        Earnings yield vs NRB risk-free rate   30 pts
        Valuation multiple (P/E)               25 pts
        Balance sheet backing (PBV)            25 pts
        Shareholder return track record        20 pts
    """
    strengths: List[str] = []
    risks: List[str] = []

    ey_pts = _score_earnings_yield(metrics, strengths, risks)
    pe_pts = _score_pe_ratio(metrics, strengths, risks)
    pb_pts = _score_pbv(metrics, strengths, risks)
    sh_pts = _score_shareholder_return(metrics, strengths, risks)

    raw_score = ey_pts + pe_pts + pb_pts + sh_pts
    final_score = int(round(max(0.0, min(100.0, raw_score))))
    tier, recommendation = _derive_tier(final_score)

    return ScoringResult(
        final_score=final_score,
        rating_tier=tier,
        recommendation=recommendation,
        breakdown={
            f"Earnings Yield  (/{WEIGHT_EARNINGS_YIELD})": round(ey_pts, 1),
            f"P/E Multiple    (/{WEIGHT_PE_RATIO})": round(pe_pts, 1),
            f"Asset Backing   (/{WEIGHT_PBV})": round(pb_pts, 1),
            f"Distributions   (/{WEIGHT_SHAREHOLDER_RETURN})": round(sh_pts, 1),
        },
        strengths=strengths,
        risks=risks,
        graham_fair_value=metrics.graham_number,
        margin_of_safety_pct=metrics.margin_of_safety_pct,
    )
