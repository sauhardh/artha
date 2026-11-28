"""
Financial Health & Investment Research Agent module.
Coordinates data gathering, financial ratio calculation, and investment memo generation.
"""

from typing import Dict, Any, List
from app.data_fetcher import fetch_company_financials, calculate_health_score


class FinancialResearchAgent:
    """
    Autonomous agent for analyzing public equities and generating structured investment memos.
    """

    def __init__(self, name: str = "Artha Financial Analyst"):
        self.name = name

    def analyze(self, ticker: str) -> Dict[str, Any]:
        """
        Runs the full analysis pipeline for a target ticker symbol.
        """
        financials = fetch_company_financials(ticker)
        health = calculate_health_score(financials)

        # Formulate pros and cons based on computed metrics
        pros: List[str] = []
        cons: List[str] = []

        if financials.get("revenue_growth") and financials["revenue_growth"] > 0.10:
            pros.append(
                f"Strong double-digit revenue growth ({financials['revenue_growth'] * 100:.1f}% YoY)."
            )
        if financials.get("profit_margin") and financials["profit_margin"] > 0.15:
            pros.append(
                f"High net profit margin ({financials['profit_margin'] * 100:.1f}%)."
            )
        if financials.get("free_cashflow") and financials["free_cashflow"] > 0:
            pros.append(
                f"Positive free cash flow generation (${financials['free_cashflow']:,})."
            )

        if financials.get("pe_ratio") and financials["pe_ratio"] > 40:
            cons.append(
                f"Premium valuation with P/E ratio at {financials['pe_ratio']:.1f}x."
            )
        if financials.get("debt_to_equity") and financials["debt_to_equity"] > 100:
            cons.append(
                f"Elevated debt-to-equity ratio of {financials['debt_to_equity']:.1f}%."
            )
        if financials.get("current_ratio") and financials["current_ratio"] < 1.0:
            cons.append("Working capital vulnerability with Current Ratio below 1.0.")

        memo = self._generate_memo(financials, health, pros, cons)

        return {
            "financials": financials,
            "health": health,
            "pros": pros,
            "cons": cons,
            "memo": memo,
        }

    def _generate_memo(
        self,
        fin: Dict[str, Any],
        health: Dict[str, Any],
        pros: List[str],
        cons: List[str],
    ) -> str:
        """
        Generates a 1-page markdown investment memo.
        """
        pe_str = f"{fin['pe_ratio']:.1f}" if fin.get("pe_ratio") else "N/A"
        fwd_pe_str = f"{fin['forward_pe']:.1f}" if fin.get("forward_pe") else "N/A"
        op_margin_str = (
            f"{fin['operating_margin'] * 100:.1f}%"
            if fin.get("operating_margin")
            else "N/A"
        )
        de_str = f"{fin['debt_to_equity']:.1f}%" if fin.get("debt_to_equity") else "N/A"
        cr_str = f"{fin['current_ratio']:.2f}" if fin.get("current_ratio") else "N/A"

        memo = f"""# Executive Investment Memo: {fin["name"]} ({fin["ticker"]})
**Sector:** {fin["sector"]} | **Industry:** {fin["industry"]}

---

### 1. Financial Health Score: {health["score"]}/100 ({health["rating"]})
**Key Factors:**
"""
        for r in health["rationale"]:
            memo += f"- {r}\n"

        memo += f"""
### 2. Core Metrics Snapshot
| Metric | Value |
| :--- | :--- |
| **Trailing P/E** | {pe_str} |
| **Forward P/E** | {fwd_pe_str} |
| **Operating Margin** | {op_margin_str} |
| **Debt / Equity** | {de_str} |
| **Current Ratio** | {cr_str} |

### 3. Investment Strengths (Pros)
"""
        if pros:
            for p in pros:
                memo += f"- ✅ {p}\n"
        else:
            memo += "- Stable market position with conservative profile.\n"

        memo += "\n### 4. Risk Factors (Cons)\n"
        if cons:
            for c in cons:
                memo += f"- ⚠️ {c}\n"
        else:
            memo += "- No immediate red flags identified in core solvency metrics.\n"

        memo += "\n*Generated automatically by Artha Financial Health Agent.*"
        return memo
