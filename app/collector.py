"""
Live real-time data collector for NEPSE listed equities.

Scrapes public market portals (Merolagani) for fundamental indicators
and computes derived valuation metrics on the fly.
No static files, no saved datasets — every query is a live HTTP request.
"""

import math
import re
from datetime import datetime, timezone
from typing import Any, Dict, Optional

import requests
from bs4 import BeautifulSoup
from pydantic import BaseModel, Field
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

MEROLAGANI_BASE = "https://merolagani.com/CompanyDetail.aspx?symbol={ticker}"


class CompanyMetrics(BaseModel):
    """Validated, typed snapshot of a NEPSE-listed company's fundamentals."""

    ticker: str
    name: str
    sector: str

    # Market Data
    market_price: float
    market_cap: float
    shares_outstanding: float
    high_52w: Optional[float] = None
    low_52w: Optional[float] = None
    avg_180_day: Optional[float] = None
    avg_120_day: Optional[float] = None
    year_yield: Optional[str] = None

    # Fundamental Indicators
    eps: float
    pe_ratio: float
    book_value: float
    pbv: float
    dividend_pct: Optional[float] = None
    bonus_pct: Optional[float] = None

    # Derived Valuations (computed on fetch)
    earnings_yield: float = Field(description="EPS / Market Price × 100")
    graham_number: Optional[float] = Field(
        default=None,
        description="√(22.5 × EPS × Book Value) — Benjamin Graham intrinsic value",
    )
    margin_of_safety_pct: Optional[float] = Field(
        default=None, description="(Graham Value − Price) / Price × 100"
    )

    fetched_at: str = Field(description="UTC timestamp of data fetch")
    data_source: str = "LIVE (Merolagani)"


class NepseScraper:
    """
    HTTP scraper for NEPSE company fundamentals via Merolagani's public company pages.

    Uses a persistent session with automatic retry on transient errors (5xx, 429).
    All derived metrics (Earnings Yield, Graham Number, Margin of Safety) are
    computed at fetch time from the raw scraped values.
    """

    HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
    }

    def __init__(self, timeout: int = 10, retries: int = 3):
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(self.HEADERS)
        self.session.mount("https://", self._make_adapter(retries))
        self.session.mount("http://", self._make_adapter(retries))

    @staticmethod
    def _make_adapter(retries: int) -> HTTPAdapter:
        strategy = Retry(
            total=retries,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET"],
            respect_retry_after_header=True,
        )
        return HTTPAdapter(max_retries=strategy)

    @staticmethod
    def _to_float(raw: str) -> Optional[float]:
        """Strip non-numeric characters and coerce to float. Returns None on failure."""
        clean = re.sub(r"[^\d.-]", "", raw or "")
        if not clean or clean in (".", "-", "-."):
            return None
        try:
            return float(clean)
        except ValueError:
            return None

    def _get_soup(self, url: str) -> BeautifulSoup:
        response = self.session.get(url, timeout=(5, self.timeout))
        response.raise_for_status()
        return BeautifulSoup(response.text, "html.parser")

    def _parse_table_fields(self, soup: BeautifulSoup) -> Dict[str, str]:
        """
        Extract all two-cell table rows into a flat key → value dict.

        Merolagani wraps cell text in \\r\\n and indent whitespace.
        Some cells also append fiscal-year context after a newline
        (e.g. EPS: "33.89\\n                   (FY:083-084, Q:1)").
        We normalise both key and value and keep only the first content line.
        """
        fields: Dict[str, str] = {}
        for row in soup.find_all("tr"):
            cells = row.find_all(["th", "td"])
            if len(cells) != 2:
                continue
            key = cells[0].get_text(strip=True)
            # Split on any newline, strip each line, take the first non-empty one
            raw_lines = [ln.strip() for ln in cells[1].get_text().splitlines()]
            val = next((ln for ln in raw_lines if ln), "")
            if key:
                fields[key] = val
        return fields

    def _parse_52w_range(self, raw: str) -> tuple[Optional[float], Optional[float]]:
        """Parse '581.00-485.00' into (high, low) floats."""
        if "-" not in raw:
            return None, None
        parts = raw.split("-", 1)
        return self._to_float(parts[0]), self._to_float(parts[1])

    def fetch(self, ticker: str) -> CompanyMetrics:
        """
        Fetch and return live fundamental metrics for a NEPSE ticker.

        Raises:
            ConnectionError: On network or HTTP failure.
            ValueError: If the ticker is not found on Merolagani.
        """
        ticker = ticker.upper().strip()
        url = MEROLAGANI_BASE.format(ticker=ticker)

        try:
            soup = self._get_soup(url)
        except requests.RequestException as exc:
            raise ConnectionError(
                f"Could not reach live market feed for '{ticker}': {exc}"
            ) from exc

        # Verify the company exists
        name_tag = soup.find(
            "span", {"id": "ctl00_ContentPlaceHolder1_CompanyDetail1_companyName"}
        )
        if not name_tag or not name_tag.get_text(strip=True):
            raise ValueError(
                f"Ticker '{ticker}' not found on NEPSE. Please verify the symbol."
            )

        raw_name = name_tag.get_text(strip=True)
        name = raw_name.split("(")[0].strip()

        fields = self._parse_table_fields(soup)

        # Core market fields
        market_price = self._to_float(fields.get("Market Price", "")) or 0.0
        eps = self._to_float(fields.get("EPS", "")) or 0.0
        pe_ratio = self._to_float(fields.get("P/E Ratio", "")) or 0.0
        book_value = self._to_float(fields.get("Book Value", "")) or 0.0
        pbv = self._to_float(fields.get("PBV", "")) or 0.0
        market_cap = self._to_float(fields.get("Market Capitalization", "")) or 0.0
        shares_outstanding = self._to_float(fields.get("Shares Outstanding", "")) or 0.0
        sector = fields.get("Sector", "General")
        year_yield = fields.get("1 Year Yield")

        high_52w, low_52w = self._parse_52w_range(fields.get("52 Weeks High - Low", ""))
        avg_180 = self._to_float(fields.get("180 Day Average", ""))
        avg_120 = self._to_float(fields.get("120 Day Average", ""))
        dividend_pct = self._to_float(fields.get("% Dividend", ""))
        bonus_pct = self._to_float(fields.get("% Bonus", ""))

        # Derived valuations
        earnings_yield = round(eps / market_price * 100, 2) if market_price > 0 else 0.0

        graham_number: Optional[float] = None
        margin_of_safety_pct: Optional[float] = None
        if eps > 0 and book_value > 0:
            graham_number = round(math.sqrt(22.5 * eps * book_value), 2)
            margin_of_safety_pct = round(
                (graham_number - market_price) / market_price * 100, 2
            )

        return CompanyMetrics(
            ticker=ticker,
            name=name,
            sector=sector,
            market_price=market_price,
            market_cap=market_cap,
            shares_outstanding=shares_outstanding,
            high_52w=high_52w,
            low_52w=low_52w,
            avg_180_day=avg_180,
            avg_120_day=avg_120,
            year_yield=year_yield,
            eps=eps,
            pe_ratio=pe_ratio,
            book_value=book_value,
            pbv=pbv,
            dividend_pct=dividend_pct,
            bonus_pct=bonus_pct,
            earnings_yield=earnings_yield,
            graham_number=graham_number,
            margin_of_safety_pct=margin_of_safety_pct,
            fetched_at=datetime.now(timezone.utc).isoformat(),
        )

    def close(self) -> None:
        self.session.close()
