# Artha-NEPSE (अर्थ) 📈
### Autonomous Real-Time Equity & Financial Research Agent for NEPSE

An automated, real-time equity research agent specializing in Nepal's capital markets (**NEPSE**), covering **Commercial Banking (Finance)** and **Life / Non-Life Insurance**.

Built for the **Cognify System Pvt. Ltd.** Finance / Insurance internship assessment.

---

## 🎯 The Problem
Retail investors and equity research analysts in Nepal face major bottlenecks:
1. **Scattered Public Information:** Tracking live market price quotations, earnings per share (EPS), price-to-book ratios (PBV), and dividend distributions across banking and insurance sectors requires manually scanning dozens of web pages.
2. **Lack of Intrinsic Valuation Discipline:** Retail market participants often trade purely on price speculation rather than fundamental intrinsic valuation (e.g., Benjamin Graham's Fair Value and Earnings Yield compared to risk-free treasury rates in Nepal).

**Artha** solves this by autonomously querying live public market feeds, performing quantitative balance sheet and valuation audits, and generating institutional-grade investment research memos on the fly.

---

## 📊 Data Engineering: 100% Live Real-Time Web Extraction (Zero Kaggle / Zero Saved Files)
In strict compliance with the assignment instructions:
- **No Kaggle or ready-made CSV datasets are used.**
- **No static or pre-saved datasets:** Every query triggers an actual live HTTP GET request directly to public Nepal market data portals (`merolagani.com`) via `NepseLiveScraper`.
- **Live HTML Parsing:** Extracts real-time stock quotations, annualized EPS, P/E multiples, Net Worth / Book Value, Market Capitalization, 52-week High/Low, and latest corporate dividend/bonus actions.
- **Computed On-The-Fly Metrics:**
  - **Earnings Yield (%):** Evaluates earnings power relative to Nepal Rastra Bank (NRB) treasury bill and fixed deposit benchmarks (6.50%).
  - **Benjamin Graham Intrinsic Value:** $\sqrt{22.5 \times \text{EPS} \times \text{Book Value}}$.
  - **Margin of Safety (%):** Measures the discount or premium of the current market price relative to intrinsic fair value.

---

## 🤖 The AI Agent Architecture
The `NepseResearchAgent` operates as a multi-tool autonomous analyst:
1. **Live Scraping Tool (`NepseLiveScraper`):** Connects to live public market feeds and parses DOM tables.
2. **Fundamental Valuation & Health Scoring Engine (`evaluate_nepse_fundamentals`):** Computes an explainable 0–100 health score across:
   - Earnings Power & Yield (30 pts)
   - Valuation Multiple P/E (25 pts)
   - Balance Sheet Backing & PBV (25 pts)
   - Shareholder Return Track Record (20 pts)
3. **Peer Benchmark Tool:** Compares competing companies in Banking (e.g., `NABIL` vs `NICA`) or Insurance (e.g., `SICL` vs `NLIC`) head-to-head.
4. **Memo Synthesizer:** Compiles a structured 1-page investment memo with bull and bear cases.

---

## 🚀 Quickstart & Execution

### 1. Environment Setup
Install dependencies and sync the virtual environment using [uv](https://docs.astral.sh/uv/):
```bash
git clone https://github.com/your-username/artha.git
cd artha
uv sync
```

### 2. Run the Agent (Live Analysis)
Analyze any NEPSE listed company across Banking, Insurance, or Hydropower:
```bash
# Commercial Banks (Finance)
uv run main.py NABIL
uv run main.py EBL

# Insurance (Life & Non-Life)
uv run main.py SICL
uv run main.py NLIC
```

### 3. Run Live Peer Comparisons
Compare two competing companies side-by-side in real-time:
```bash
# Banking Rivalry
uv run main.py --compare NABIL NICA

# Insurance Rivalry
uv run main.py --compare SICL NLIC
```

---

## 📁 Project Structure
```text
artha/
├── app/
│   ├── __init__.py
│   ├── data_fetcher.py        # 100% Live real-time HTTP scraper & Pydantic schema
│   ├── valuation_engine.py    # Graham fair value, Earnings Yield & 0-100 scoring
│   └── agent.py               # Research agent & memo synthesis engine
├── main.py                    # Interactive CLI with peer comparison
├── pyproject.toml             # uv configuration & dependencies
└── README.md                  # Detailed documentation & data methodology
```
