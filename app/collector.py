import re
from datetime import datetime, timezone
from typing import Dict, Any, Optional
import requests
from bs4 import BeautifulSoup

from urllib3.util.retry import Retry
from requests.adapters import HTTPAdapter


class NepseLiveScrapper:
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

        retry_strategy = Retry(
            total=retries,
            connect=retries,
            read=retries,
            status=retries,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET"],
            respect_retry_after_header=True,
        )

        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("https://", adapter)
        self.session.mount("http://", adapter)

    @staticmethod
    def _clean_number(val_str: str) -> Optional[float]:
        if not val_str:
            return None

        # Remove commas, NPR currency prefixes, and converts to float
        clean = re.sub(r"[^\d.-]", "", val_str)

        if not clean or clean in (".", "-", "-."):
            return None

        try:
            return float(clean)
        except (ValueError, TypeError):
            return None

    def _get_soup(self, url: str) -> BeautifulSoup:
        response = self.session.get(url, timeout=(5, self.timeout))
        response.raise_for_status()

        return BeautifulSoup(response.text, "html.parser")

    def scrape_merolagani(self, ticker: str) -> Dict[str, Any]:
        url = f"https://merolagani.com/CompanyDetail.aspx?symbol={ticker.upper()}"

        soup = self._get_soup(url)

        data = {
            "ticker": ticker.upper(),
            "name": None,
            "market_price": None,
            "eps": None,
            "pe_ratio": None,
            "book_value": None,
            "52w_range": None,
            "market_cap_npr": None,
        }

        # Extract Company Name
        title_tag = soup.find(
            "span", {"id": "ctl00_ContentPlaceHolder1_CompanyDetail1_companyName"}
        )
        if title_tag:
            data["name"] = title_tag.get_text(strip=True)

        # Extract Market Price
        price_tag = soup.find(
            "span", {"id": "ctl00_ContentPlaceHolder1_CompanyDetail1_lblMarketPrice"}
        )
        if price_tag:
            data["market_price"] = self._clean_number(price_tag.get_text(strip=True))

        # Parse the fundamental indicators table
        table = soup.find("table", {"id": "accordion"}) or soup.find(
            "table", class_="table-striped"
        )
        if table:
            for row in table.find_all("tr"):
                th = row.find("th")
                td = row.find("td")

                if not th or not td:
                    continue

                key = th.text.strip().lower()
                val = td.text.strip()

                if "eps" in key:
                    data["eps"] = self._clean_number(val)
                elif "p/e ratio" in key:
                    data["pe_ratio"] = self._clean_number(val)
                elif "book value" in key:
                    data["book_value"] = self._clean_number(val)
                elif "52 weeks high - low" in key:
                    data["52w_range"] = val
                elif "market capitalization" in key:
                    data["market_cap_npr"] = self._clean_number(val)

        return data

    def scrape_sharesansar_quarterly(self, ticker: str) -> Dict[str, Optional[float]]:
        url = f"https://www.sharesansar.com/company/{ticker.lower()}"
        soup = self._get_soup(url)

        banking_data: Dict[str, Optional[float]] = {
            "npl_ratio": None,
            "car_ratio": None,
            "cd_ratio": None,
            "cost_of_funds": None,
            "base_rate": None,
        }

        # Scan for financial tables containing NPL, CD Ratio, Base Rate, CAR
        for table in soup.find_all("table"):
            for row in table.find_all("tr"):
                cols = [col.get_text(strip=True) for col in row.find_all(["td", "th"])]

                if len(cols) < 2:
                    continue

                label = cols[0].lower()
                value = cols[1]

                if "npl" in label or "non performing" in label:
                    banking_data["npl_ratio"] = self._clean_number(value)

                elif "capital adequacy" in label or label == "car":
                    banking_data["car_ratio"] = self._clean_number(value)

                elif "cd ratio" in label or "credit to deposit" in label:
                    banking_data["cd_ratio"] = self._clean_number(value)

                elif "cost of fund" in label:
                    banking_data["cost_of_funds"] = self._clean_number(value)

                elif "base rate" in label:
                    banking_data["base_rate"] = self._clean_number(value)

        return banking_data

    def fetch_bank_realtime(self, ticker: str) -> Dict[str, Any]:
        result = {
            "ticker": ticker.upper(),
            "market_data": {},
            "financial_data": {},
            "source_status": {},
            "fetched_at": datetime.now(timezone.utc).isoformat(),
        }

        # Fetch market information independently.
        try:
            result["market_data"] = self.scrape_merolagani(ticker)
            result["source_status"]["market"] = "success"

        except requests.RequestException as exc:
            result["source_status"]["market"] = "failed"
            result["source_status"]["market_error"] = str(exc)

        except Exception as exc:
            result["source_status"]["market"] = "failed"
            result["source_status"]["market_error"] = str(exc)

        # Fetch quarterly financial information independently.
        try:
            result["financial_data"] = self.scrape_sharesansar_quarterly(ticker)
            result["source_status"]["financial"] = "success"

        except requests.RequestException as exc:
            result["source_status"]["financial"] = "failed"
            result["source_status"]["financial_error"] = str(exc)

        except Exception as exc:
            result["source_status"]["financial"] = "failed"
            result["source_status"]["financial_error"] = str(exc)

        return result

    def close(self):
        self.session.close()
