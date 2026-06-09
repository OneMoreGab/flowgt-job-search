"""
seek-hunter / run.py
One command to run the full pipeline:
  1. Scrape Seek
  2. Score with Claude API
  3. Generate HTML report

Usage:
  python run.py              # Full pipeline
  python run.py --scrape     # Only scrape
  python run.py --score      # Only score unscored jobs
  python run.py --report     # Only regenerate report
"""

import argparse
import asyncio
import sys


def main():
    parser = argparse.ArgumentParser(description="Seek Hunter — AI job search pipeline")
    parser.add_argument("--scrape", action="store_true", help="Only run scraper")
    parser.add_argument("--score",  action="store_true", help="Only run matcher/scorer")
    parser.add_argument("--report", action="store_true", help="Only generate report")
    args = parser.parse_args()

    run_all = not any([args.scrape, args.score, args.report])

    if args.scrape or run_all:
        print("\n" + "="*60)
        print("  STEP 1: Scraping Seek...")
        print("="*60)
        from scraper import scrape
        asyncio.run(scrape())

    if args.score or run_all:
        print("\n" + "="*60)
        print("  STEP 2: Scoring with Claude API...")
        print("="*60)
        from matcher import run_matcher
        run_matcher()

    if args.report or run_all:
        print("\n" + "="*60)
        print("  STEP 3: Generating HTML report...")
        print("="*60)
        from report import run_report
        run_report()

    print("\n🎉 All done! Check output/report.html in your browser.")


if __name__ == "__main__":
    main()
