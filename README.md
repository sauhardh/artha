# Artha: Financial Health & Equity Research Agent 📈

An automated financial research and equity analysis agent designed to evaluate company fundamentals, calculate core financial health metrics, and generate executive investment memos.

Built as part of the Finance / Insurance domain internship assessment for **Cognify System Pvt. Ltd.**

---

## 🎯 Problem Statement
Retail investors and equity research analysts often spend hours sifting through balance sheets, calculating financial ratios across competitors, and identifying hidden solvency or liquidity risks. **Artha** automates this workflow by gathering live company disclosures, computing solvency/profitability metrics, and producing a 1-page structured investment memo with risk assessment.

---

## 📊 How the Data is Built (No Kaggle / Ready-Made Datasets)
In compliance with the project guidelines:
- **Direct Public Market Data**: Financial disclosures, balance sheets, income statements, and cash flows are collected live via official public sources through the `yfinance` API.
- **Rule-Based Metric Engine**: Computes vital ratios on the fly, including:
  - **Profitability:** Operating Margin, Net Profit Margin, Revenue Growth (YoY).
  - **Liquidity & Solvency:** Current Ratio, Debt-to-Equity Ratio.
  - **Valuation:** Trailing P/E, Forward P/E.
- **Explainable Health Scoring Algorithm**: Synthesizes ratios into an overall score (0–100) and assigns an explicit risk rating (`Strong`, `Moderate`, or `High Risk`) with clear rationale.

---

## 🤖 The AI Agent Component
The `FinancialResearchAgent` automates the equity research pipeline:
1. **Data Ingestion:** Retrieves live company financials based on ticker symbol.
2. **Analysis & Calculation:** Runs liquidity, solvency, and profitability audits.
3. **Synthesis & Memo Generation:** Produces a structured 1-page investment memo outlining pros, cons, and health scores.

---

## 🚀 Quickstart

### 1. Installation & Environment Setup
Using [uv](https://docs.astral.sh/uv/):
```bash
# Clone the repository
git clone https://github.com/your-username/artha.git
cd artha

# Install dependencies and sync virtual environment
uv sync
```

### 2. Run the Analysis
Run the agent using `uv run` for any public company ticker (default: `MSFT`):
```bash
uv run main.py MSFT
```
Or test other companies:
```bash
uv run main.py AAPL
uv run main.py V
```

---

## 📁 Project Structure
```text
artha/
├── app/
│   ├── __init__.py
│   ├── data_fetcher.py   # Live financial data ingestion & scoring engine
│   └── agent.py          # Financial research agent & memo synthesizer
├── main.py               # CLI entrypoint
├── pyproject.toml        # Project configuration & dependencies (uv)
└── README.md             # Project documentation & data explanation
```
