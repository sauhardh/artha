"""
Data collection & financial ratio computation module.
Fetches live balance sheet, income statement, and valuation data using yfinance.
"""

from typing import Dict, Any
import yfinance as yf


def fetch_company_financials(ticker_symbol: str) -> Dict[str, Any]:
    """
    Fetches real-time financial data directly from public market disclosures via yfinance.
    """
    ticker = yf.Ticker(ticker_symbol)
    info = ticker.info

    return {
        "ticker": ticker_symbol.upper(),
        "name": info.get("shortName", ticker_symbol),
        "sector": info.get("sector", "N/A"),
        "industry": info.get("industry", "N/A"),
        "market_cap": info.get("marketCap"),
        "pe_ratio": info.get("trailingPE"),
        "forward_pe": info.get("forwardPE"),
        "debt_to_equity": info.get("debtToEquity"),
        "current_ratio": info.get("currentRatio"),
        "quick_ratio": info.get("quickRatio"),
        "operating_margin": info.get("operatingMargins"),
        "profit_margin": info.get("profitMargins"),
        "revenue_growth": info.get("revenueGrowth"),
        "free_cashflow": info.get("freeCashflow"),
        "summary": info.get("longBusinessSummary", ""),
    }


def calculate_health_score(metrics: Dict[str, Any]) -> Dict[str, Any]:
    """
    Computes a rule-based financial health score (0-100) based on liquidity,
    profitability, and leverage ratios.
    """
    score = 50  # Base neutral score
    reasons = []

    # 1. Profitability: Operating Margin
    op_margin = metrics.get("operating_margin")
    if op_margin is not None:
        if op_margin > 0.20:
            score += 15
            reasons.append("Strong operating margins (>20%).")
        elif op_margin > 0.10:
            score += 8
            reasons.append("Healthy operating margins (>10%).")
        elif op_margin < 0:
            score -= 15
            reasons.append("Negative operating margin (unprofitable operations).")

    # 2. Liquidity: Current Ratio
    curr_ratio = metrics.get("current_ratio")
    if curr_ratio is not None:
        if 1.2 <= curr_ratio <= 2.5:
            score += 15
            reasons.append(
                "Healthy liquidity ratio (Current Ratio between 1.2 and 2.5)."
            )
        elif curr_ratio < 1.0:
            score -= 15
            reasons.append(
                "Low liquidity (Current Ratio < 1.0); potential short-term liquidity risk."
            )

    # 3. Solvency: Debt-to-Equity
    debt_equity = metrics.get("debt_to_equity")
    if debt_equity is not None:
        if debt_equity < 50:
            score += 15
            reasons.append("Conservative leverage (Debt-to-Equity < 50%).")
        elif debt_equity > 150:
            score -= 15
            reasons.append("High leverage (Debt-to-Equity > 150%).")

    # 4. Valuation / Multiples
    pe = metrics.get("pe_ratio")
    if pe is not None and pe > 0:
        if pe < 25:
            score += 5
            reasons.append("Favorable P/E valuation relative to broader index.")

    final_score = max(0, min(100, score))
    return {
        "score": final_score,
        "rating": "Strong"
        if final_score >= 70
        else "Moderate"
        if final_score >= 45
        else "High Risk",
        "rationale": reasons,
    }
