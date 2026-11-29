"""
NEPSE equity research agent.

Coordinates live data collection, fundamental scoring, and
structured report generation into a single analysis pipeline.
"""

from typing import Any, Dict, Optional

from app.collector import CompanyMetrics, NepseScraper
from app.valuation_engine import ScoringResult, evaluate


class ResearchAgent:
    """
    Fetches live NEPSE fundamentals, scores them, and returns a
    structured investment report.
    """

    def __init__(self, scraper: Optional[NepseScraper] = None):
        self.scraper = scraper or NepseScraper()

    def analyze(self, ticker: str) -> Dict[str, Any]:
        """Run the full analysis pipeline for a given NEPSE ticker."""
        metrics = self.scraper.fetch(ticker)
        result = evaluate(metrics)
        report = _build_report(metrics, result)

        return {
            "metrics": metrics.model_dump(),
            "evaluation": result,
            "report_markdown": report,
        }


def _fmt(
    value: Optional[float], prefix: str = "", suffix: str = "", decimals: int = 2
) -> str:
    """Format an optional float for display; returns 'N/A' if None."""
    if value is None:
        return "N/A"
    formatted = f"{value:.{decimals}f}"
    if prefix == "NPR ":
        # Thousands separator for currency values
        formatted = f"{value:,.{decimals}f}"
    return f"{prefix}{formatted}{suffix}"


def _fmt_mos(value: Optional[float]) -> str:
    """Format margin of safety with explicit sign."""
    if value is None:
        return "N/A"
    sign = "+" if value > 0 else ""
    return f"{sign}{value:.1f}%"


def _build_report(m: CompanyMetrics, r: ScoringResult) -> str:
    total_distribution = (m.dividend_pct or 0.0) + (m.bonus_pct or 0.0)

    breakdown_lines = "\n".join(
        f"- **{label}:** {pts} / {label.split('/')[-1].rstrip(')')}"
        for label, pts in r.breakdown.items()
    )

    strengths_lines = (
        "\n".join(f"- {s}" for s in r.strengths)
        or "- No material strengths identified at current price."
    )
    risks_lines = (
        "\n".join(f"- {risk}" for risk in r.risks) or "- No material risks identified."
    )

    return f"""\
    # Equity Research Report: {m.name} ({m.ticker})

    **Sector:** {m.sector}
    **Data Source:** {m.data_source}
    **Report Generated:** {m.fetched_at}

    ---

    ## Fundamental Health Score: {r.final_score} / 100

    **Rating:** {r.rating_tier}
    **Recommendation:** {r.recommendation}

    ### Score Breakdown
    {breakdown_lines}

    ---

    ## Market & Fundamental Data

    | Indicator | Value | Description |
    | :--- | ---: | :--- |
    | Last Traded Price | NPR {m.market_price:,.2f} | Current market quotation |
    | EPS (Annualized) | NPR {m.eps:.2f} | Earnings per share |
    | P/E Ratio | {m.pe_ratio:.2f}x | Price-to-Earnings multiple |
    | Book Value (Net Worth) | NPR {m.book_value:.2f} | Net assets per share |
    | Price-to-Book (PBV) | {m.pbv:.2f}x | Premium over book equity |
    | Earnings Yield | {m.earnings_yield:.2f}% | Inverse P/E; compare to NRB T-Bill rate |
    | Graham Intrinsic Value | {_fmt(r.graham_fair_value, "NPR ")} | sqrt(22.5 x EPS x Book Value) |
    | Margin of Safety | {_fmt_mos(r.margin_of_safety_pct)} | (Graham Value - LTP) / LTP |
    | Market Capitalisation | NPR {m.market_cap:,.0f} | |
    | Total Distribution | {total_distribution:.1f}% | Dividend {m.dividend_pct or 0:.1f}% + Bonus {m.bonus_pct or 0:.1f}% |

    ---

    ## Investment Case

    ### Strengths
    {strengths_lines}

    ### Risks
    {risks_lines}

    ---

    *Artha-NEPSE Research Agent — data sourced live from public market disclosures.*
    """
