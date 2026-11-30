# Artha-NEPSE (अर्थ) 📈

### Autonomous Real-Time Equity & Financial Research Agent for NEPSE

**Artha (अर्थ)** is an autonomous, hybrid quantitative + LLM-powered equity research agent specializing in Nepal's capital markets (**NEPSE**), covering **Commercial Banking (Finance)**, **Insurance (Life & Non-Life)**, and listed equities.

The agent pairs **deterministic valuation formulas** (Benjamin Graham Fair Value, NRB risk-free rate spread, and 0–100 fundamental health scoring) with an **autonomous LLM synthesis layer** (Groq cloud models with local Ollama fallback) to deliver institutional-grade equity analysis memos and conclusive investment verdicts.

Built for the **Cognify System Pvt. Ltd.** Finance / Insurance assessment.

---

## 🎯 The Problem

Retail investors and equity research analysts in Nepal face two critical challenges:

1. **Scattered Public Information:** Tracking live stock quotations, annualized earnings per share (EPS), price-to-book ratios (PBV), and dividend track records across banking and insurance sectors requires manually scanning fragmented disclosures.
2. **Lack of Intrinsic Valuation Discipline:** Retail market participants often trade purely on momentum rather than fundamental intrinsic valuation (e.g., Benjamin Graham's Intrinsic Value and Earnings Yield compared to Nepal Rastra Bank treasury benchmarks).

**Artha** solves this by autonomously querying live public market feeds, performing mathematical valuation audits, and using an LLM analyst to synthesize clear, actionable investment verdicts (**BUY**, **ACCUMULATE**, **HOLD**, **REDUCE**, or **AVOID**).

---

## 📊 Data Engineering: 100% Live Real-Time Web Extraction

In strict compliance with realistic financial research requirements:

- **No Kaggle or pre-saved CSV datasets:** Every query triggers an on-the-fly live HTTP request directly to public Nepal market data portals (`merolagani.com`) via `NepseScraper`.
- **Live HTML Parsing:** Extracts real-time stock quotations, annualized EPS, P/E multiples, Net Worth / Book Value, Market Capitalization, 52-week High/Low, and corporate dividend/bonus announcements.
- **Computed Quantitative Metrics:**
  - **Earnings Yield (%):** Evaluates earnings power relative to Nepal Rastra Bank (NRB) treasury bill and fixed deposit benchmarks (6.50%).
  - **Benjamin Graham Intrinsic Value:** $\sqrt{22.5 \times \text{EPS} \times \text{Book Value}}$.
  - **Margin of Safety (%):** Measures the discount or premium of the current market price relative to intrinsic fair value.
  - **Health Scoring Engine (0–100):** Weighted audit across Earnings Yield (30 pts), P/E Multiple (25 pts), Asset Backing (25 pts), and Shareholder Distributions (20 pts).

---

## 🤖 Hybrid Architecture: Deterministic Numbers + LLM Verdict

```
                     ┌───────────────────────┐
                     │ Live NEPSE Scraper    │
                     │ (merolagani.com)      │
                     └──────────┬────────────┘
                                │
                                ▼
                     ┌───────────────────────┐
                     │ Valuation & Health    │
                     │ Engine (0-100 Score)  │
                     └──────────┬────────────┘
                                │
                                ▼
                     ┌───────────────────────┐
                     │      LLM Analyst      │
                     │  (Prompt Synthesis)   │
                     └──────────┬────────────┘
                                │
               ┌────────────────┴────────────────┐
               ▼                                 ▼
    ┌──────────────────────┐          ┌──────────────────────┐
    │   Groq Cloud (Fast)  │          │  Ollama Local Model  │
    │   (Primary Provider) │          │  (Offline Fallback)  │
    └──────────────────────┘          └──────────────────────┘
               │                                 │
               └────────────────┬────────────────┘
                                │ (Automatic Retry & Fallback)
                                ▼
                     ┌───────────────────────┐
                     │  Final Output Memo &  │
                     │   Investment Verdict  │
                     └───────────────────────┘
```

1. **Deterministic Layer:** No LLM hallucination on financial numbers. Ratios, Graham intrinsic values, and scores are strictly calculated via Python.
2. **LLM Verdict Layer:** Passes all verified indicators to an LLM to generate an analyst-grade final investment thesis.
3. **Groq Primary + Ollama Fallback:** Prefers ultra-fast cloud inference on Groq, and automatically falls back to local Ollama if offline or unconfigured.
4. **Resilience & Retry:** Built-in retry mechanism with backoff handles transient network or rate-limit errors.

---

## ⚙️ Environment Configuration

Copy the example environment file and configure your keys:

```bash
cp .env.example .env
```

### `.env.example`

```env
# Groq API Configuration (Preferred - Fast Cloud Inference)
# Obtain your free API key at: https://console.groq.com
GROQ_API_KEY=your_groq_api_key_here
ARTHA_GROQ_MODEL=qwen/qwen3.8-27b

# Ollama Configuration (Fallback - Local Inference)
# Requires Ollama running: ollama serve
ARTHA_OLLAMA_MODEL=qwen2.5:7b
OLLAMA_HOST=http://localhost:11434

# Execution Retries
ARTHA_MAX_RETRIES=3
```

> **Note:** If `GROQ_API_KEY` is omitted, Artha automatically uses your local Ollama setup. If both are unavailable, Artha still outputs complete quantitative reports with a notice.

---

## 🚀 How to Run

### 1. Prerequisites & Installation

Ensure you have [uv](https://docs.astral.sh/uv/) installed (or Python $\ge$ 3.11):

```bash
git clone <Link>
cd artha
uv sync
```

### 2. Web Dashboard (Streamlit)

Launch the interactive graphical research dashboard:

```bash
uv run streamlit run dashboard.py
```

Open your browser at `http://localhost:8501`. Features include:

- **Single Company Deep Dive:** Interactive health scores, metrics table, Graham valuation, strengths/risks, and the AI Analyst Verdict.
- **Peer Comparison:** Side-by-side benchmark with a head-to-head comparative LLM verdict selecting the superior investment.

### 3. Command-Line Interface (CLI)

You can also run terminal queries directly:

```bash
# Analyze a single listed company
uv run main.py NABIL
uv run main.py EBL
uv run main.py SICL

# Compare two competitors head-to-head
uv run main.py --compare NABIL EBL
uv run main.py --compare SICL NLIC
```

---

## 📁 Project Structure

```text
artha/
├── app/
│   ├── __init__.py
│   ├── collector.py           # 100% Live real-time scraper & Pydantic models (CompanyMetrics)
│   ├── valuation_engine.py    # Graham fair value, Earnings Yield & 0-100 scoring engine
│   ├── llm_analyst.py         # LLM synthesizer (Groq first, Ollama fallback, retry logic)
│   └── agent.py               # ResearchAgent coordinator unifying scraper, scoring, & LLM
├── pictures/                  # UI walkthrough and demo screenshots
│   ├── artha1.png             # Dashboard initial view
│   ├── artha2.png             # Single stock header & health score
│   ├── artha3.png             # Score breakdown & fundamental indicators
│   ├── artha4.png             # Strengths & risks audit
│   ├── atha5.png              # Peer comparison header & scores
│   ├── artha6.png             # AI analyst single verdict
│   └── artha7.png             # AI analyst head-to-head verdict
├── dashboard.py               # Streamlit interactive equity research dashboard
├── main.py                    # Terminal CLI for single and peer comparisons
├── .env.example               # Template configuration for Groq and Ollama
├── pyproject.toml             # uv dependencies and environment specification
└── README.md                  # System architecture, methodology, and documentation
```

## 📸 Screenshots & Product Walkthrough

### 1. Dashboard Overview & Interactive Navigation

Select any listed company or choose comparison mode directly from the research sidebar.

![Dashboard Overview](pictures/artha1.png)

---

### 2. Single Equity Fundamental Audit

Calculates live fundamental health scores, rating tiers, risk categorization, and real-time market prices.

![Single Equity Fundamental Audit](pictures/artha2.png)

---

### 3. Quantitative Score Breakdown & Graham Valuation

Weighted evaluation across earnings yield, P/E multiples, PBV, and shareholder payout distributions alongside Benjamin Graham's intrinsic fair value calculation and margin of safety.

![Quantitative Score Breakdown](pictures/artha3.png)

---

### 4. Explainable Strengths & Risk Auditing

Identifies explainable material investment strengths and balance sheet risks based on live ratios.

![Strengths and Risks Audit](pictures/artha4.png)

---

### 5. AI Analyst Final Verdict (LLM Layer)

The LLM analyst reviews the deterministic metrics and generates a concise institutional verdict (**BUY / ACCUMULATE / HOLD / AVOID**) powered by Groq cloud models (or local Ollama).

![AI Analyst Final Verdict](pictures/artha6.png)

---

### 6. Head-to-Head Peer Comparison & Verdict

Compares competing financial institutions side-by-side with delta scoring and an AI comparative verdict picking the superior investment.

![Peer Comparison Overview](pictures/atha5.png)

![Head-to-Head Comparative Verdict](pictures/artha7.png)

---
