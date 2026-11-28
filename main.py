"""
Main execution script for Artha Financial Research Agent.
"""

import sys
from app.agent import FinancialResearchAgent


def main():
    ticker = sys.argv[1] if len(sys.argv) > 1 else "MSFT"
    print(f"Running Financial Research Agent for: {ticker}...\n")

    agent = FinancialResearchAgent()
    result = agent.analyze(ticker)

    print(result["memo"])


if __name__ == "__main__":
    main()
