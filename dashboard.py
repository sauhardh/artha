"""
Artha — NEPSE Equity Research Dashboard.

Run with:
    uv run streamlit run dashboard.py
"""

import streamlit as st

from app.collector import NepseScraper
from app.valuation_engine import evaluate


st.set_page_config(
    page_title="Artha — NEPSE Research",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Sidebar — inputs

st.sidebar.title("Artha")
st.sidebar.caption("NEPSE Equity Research Agent")
st.sidebar.divider()

mode = st.sidebar.radio("Mode", ["Single Analysis", "Peer Comparison"])

if mode == "Single Analysis":
    ticker_input = (
        st.sidebar.text_input("Ticker", value="NABIL", max_chars=12).strip().upper()
    )
    run = st.sidebar.button("Run Analysis", use_container_width=True)
else:
    col1, col2 = st.sidebar.columns(2)
    ticker1 = col1.text_input("Ticker A", value="NABIL", max_chars=12).strip().upper()
    ticker2 = col2.text_input("Ticker B", value="EBL", max_chars=12).strip().upper()
    run = st.sidebar.button("Compare", use_container_width=True)

st.sidebar.divider()
st.sidebar.caption("Data sourced live from [Merolagani](https://merolagani.com). ")

# Helpers


def _fmt(value, prefix="", suffix="", decimals=2):
    if value is None:
        return "N/A"
    if prefix == "NPR":
        return f"NPR {value:,.{decimals}f}"
    return f"{prefix}{value:.{decimals}f}{suffix}"


def _fmt_mos(value):
    if value is None:
        return "N/A"
    sign = "+" if value > 0 else ""
    return f"{sign}{value:.1f}%"


def _score_color(score: int) -> str:
    if score >= 75:
        return "normal"
    elif score >= 50:
        return "off"
    else:
        return "inverse"


# Single analysis view


def render_single(ticker: str) -> None:
    scraper = NepseScraper()

    with st.spinner(f"Fetching live data for {ticker}..."):
        try:
            metrics = scraper.fetch(ticker)
        except (ConnectionError, ValueError) as exc:
            st.error(str(exc))
            return
        finally:
            scraper.close()

    result = evaluate(metrics)
    total_dist = (metrics.dividend_pct or 0.0) + (metrics.bonus_pct or 0.0)

    # Header
    st.title(metrics.name)
    st.caption(
        f"**{metrics.ticker}** · {metrics.sector} · "
        f"Data: {metrics.data_source} · As of: {metrics.fetched_at}"
    )
    st.divider()

    # Score row
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Health Score", f"{result.final_score} / 100")
    c2.metric("Rating", result.rating_tier)
    c3.metric("Recommendation", result.recommendation)
    c4.metric("Last Traded Price", f"NPR {metrics.market_price:,.2f}")
    st.divider()

    # Score breakdown + market data side by side
    left, right = st.columns(2)

    with left:
        st.subheader("Score Breakdown")
        for label, pts in result.breakdown.items():
            max_pts = int(label.split("/")[-1].rstrip(")"))
            st.markdown(f"**{label}**")
            st.progress(int(pts) / max_pts, text=f"{pts} / {max_pts}")

    with right:
        st.subheader("Fundamental Data")
        rows = {
            "EPS (Annualized)": f"NPR {metrics.eps:.2f}",
            "P/E Ratio": f"{metrics.pe_ratio:.2f}x",
            "Book Value (Net Worth)": f"NPR {metrics.book_value:.2f}",
            "Price-to-Book (PBV)": f"{metrics.pbv:.2f}x",
            "Earnings Yield": f"{metrics.earnings_yield:.2f}%",
            "Graham Intrinsic Value": _fmt(result.graham_fair_value, "NPR"),
            "Margin of Safety": _fmt_mos(result.margin_of_safety_pct),
            "Market Capitalisation": f"NPR {metrics.market_cap:,.0f}",
            "Total Distribution": f"{total_dist:.1f}%  (Div {metrics.dividend_pct or 0:.1f}% + Bonus {metrics.bonus_pct or 0:.1f}%)",
        }
        for indicator, value in rows.items():
            r1, r2 = st.columns([2, 1])
            r1.markdown(f"**{indicator}**")
            r2.markdown(value)

    st.divider()

    # Investment case
    left2, right2 = st.columns(2)

    with left2:
        st.subheader("Strengths")
        if result.strengths:
            for s in result.strengths:
                st.markdown(f"- {s}")
        else:
            st.caption("No material strengths identified at current price.")

    with right2:
        st.subheader("Risks")
        if result.risks:
            for r in result.risks:
                st.markdown(f"- {r}")
        else:
            st.caption("No material risks identified.")


# Peer comparison view


def render_comparison(ticker1: str, ticker2: str) -> None:
    scraper = NepseScraper()

    with st.spinner(f"Fetching {ticker1} and {ticker2}..."):
        try:
            m1 = scraper.fetch(ticker1)
            m2 = scraper.fetch(ticker2)
        except (ConnectionError, ValueError) as exc:
            st.error(str(exc))
            return
        finally:
            scraper.close()

    r1 = evaluate(m1)
    r2 = evaluate(m2)

    st.title(f"{m1.name}  vs  {m2.name}")
    st.caption(f"Live data · {m1.fetched_at}")
    st.divider()

    # Score cards
    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown(f"### {m1.ticker}")
        st.metric("Health Score", f"{r1.final_score} / 100")
        st.metric("Rating", r1.rating_tier)
        st.metric("Recommendation", r1.recommendation)

    with col_b:
        st.markdown(f"### {m2.ticker}")
        score_delta = r2.final_score - r1.final_score
        st.metric("Health Score", f"{r2.final_score} / 100", delta=score_delta)
        st.metric("Rating", r2.rating_tier)
        st.metric("Recommendation", r2.recommendation)

    st.divider()

    # Comparison table
    st.subheader("Side-by-Side Fundamentals")

    comparison_rows = [
        (
            "Last Traded Price",
            f"NPR {m1.market_price:,.2f}",
            f"NPR {m2.market_price:,.2f}",
        ),
        ("EPS (Annualized)", f"NPR {m1.eps:.2f}", f"NPR {m2.eps:.2f}"),
        ("P/E Ratio", f"{m1.pe_ratio:.2f}x", f"{m2.pe_ratio:.2f}x"),
        ("Book Value", f"NPR {m1.book_value:.2f}", f"NPR {m2.book_value:.2f}"),
        ("PBV", f"{m1.pbv:.2f}x", f"{m2.pbv:.2f}x"),
        ("Earnings Yield", f"{m1.earnings_yield:.2f}%", f"{m2.earnings_yield:.2f}%"),
        (
            "Graham Intrinsic Value",
            _fmt(r1.graham_fair_value, "NPR"),
            _fmt(r2.graham_fair_value, "NPR"),
        ),
        (
            "Margin of Safety",
            _fmt_mos(r1.margin_of_safety_pct),
            _fmt_mos(r2.margin_of_safety_pct),
        ),
        (
            "Market Capitalisation",
            f"NPR {m1.market_cap:,.0f}",
            f"NPR {m2.market_cap:,.0f}",
        ),
        (
            "Total Distribution",
            f"{(m1.dividend_pct or 0) + (m1.bonus_pct or 0):.1f}%",
            f"{(m2.dividend_pct or 0) + (m2.bonus_pct or 0):.1f}%",
        ),
    ]

    header, v1, v2 = st.columns([2, 1, 1])
    header.markdown(f"**Indicator**")
    v1.markdown(f"**{m1.ticker}**")
    v2.markdown(f"**{m2.ticker}**")
    st.divider()

    for label, val1, val2 in comparison_rows:
        c0, c1, c2 = st.columns([2, 1, 1])
        c0.markdown(label)
        c1.markdown(val1)
        c2.markdown(val2)

    st.divider()

    # Strengths & Risks per company
    left, right = st.columns(2)

    with left:
        st.subheader(f"{m1.ticker} — Investment Case")
        st.markdown("**Strengths**")
        for s in r1.strengths or ["None identified."]:
            st.markdown(f"- {s}")
        st.markdown("**Risks**")
        for r in r1.risks or ["No material risks identified."]:
            st.markdown(f"- {r}")

    with right:
        st.subheader(f"{m2.ticker} — Investment Case")
        st.markdown("**Strengths**")
        for s in r2.strengths or ["None identified."]:
            st.markdown(f"- {s}")
        st.markdown("**Risks**")
        for r in r2.risks or ["No material risks identified."]:
            st.markdown(f"- {r}")


# Entry point

if run:
    if mode == "Single Analysis":
        if not ticker_input:
            st.sidebar.error("Please enter a ticker.")
        else:
            render_single(ticker_input)
    else:
        if not ticker1 or not ticker2:
            st.sidebar.error("Please enter both tickers.")
        elif ticker1 == ticker2:
            st.sidebar.error("Tickers must be different.")
        else:
            render_comparison(ticker1, ticker2)
else:
    st.title("Artha — NEPSE Equity Research")
    st.markdown(
        "Select a mode in the sidebar, enter a ticker symbol, and click **Run Analysis**."
    )
    st.markdown(
        """
        **What this does:**
        - Fetches live fundamentals directly from public NEPSE market disclosures (no saved datasets)
        - Scores the company on Earnings Yield, P/E, PBV, and Shareholder Returns (0–100)
        - Computes Benjamin Graham intrinsic value and margin of safety
        - Supports head-to-head peer comparison

        **Example tickers:** `NABIL`, `EBL`, `SCB`, `NICA`, `GBIME`, `SICL`, `NLIC`, `CHCL`
        """
    )
