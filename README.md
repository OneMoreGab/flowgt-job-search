# 🎯 Seek Hunter

AI-powered job search pipeline for seek.co.nz — scrapes, scores, and ranks jobs against your skillset so you only spend time on the ones worth applying to.

## How It Works

```
python run.py
     │
     ├── 1. scraper.py  → Playwright searches Seek with your keyword groups
     │                    Extracts job listings + full JDs → saves to jobs.db
     │
     ├── 2. matcher.py  → Sends each JD + your cv.md to Claude API
     │                    Returns score 0-100, grade A-F, matched/missing skills
     │
     └── 3. report.py   → Generates output/report.html
                          Open in browser — sorted by score, colour-coded
```

## Setup

```bash
# 1. Clone and install
pip install -r requirements.txt
playwright install chromium

# 2. Configure environment
cp .env.example .env
# Edit .env → add your ANTHROPIC_API_KEY and CHROME_PROFILE_PATH

# 3. Update your profile
# Edit cv.md with your actual skills, experience, and preferences

# 4. Tweak search config (optional)
# Edit config.py → keywords, locations, blacklists

# 5. Run
python run.py
```

## Usage

```bash
python run.py              # Full pipeline (scrape → score → report)
python run.py --scrape     # Only scrape new jobs
python run.py --score      # Only score unscored jobs (saves API cost)
python run.py --report     # Only regenerate the HTML report
```

## Output

Opens `output/report.html` in your browser:

- Jobs sorted by match score (0–100)
- Grade A–F with colour coding
- Matched skills (green pills) vs gaps (red pills)
- Recommendation: **APPLY** / **CONSIDER** / **SKIP**
- Breakdown of 5 scoring dimensions

## Daily Use

Run `python run.py` each morning. The scraper only saves new jobs (deduplicates by URL), and the scorer only processes unscored jobs — so repeat runs are fast and cheap.

## Config

Edit `config.py` to change:
- `KEYWORD_GROUPS` — what to search for
- `LOCATIONS` — Christchurch / Remote NZ
- `DATE_POSTED_DAYS` — how fresh the jobs should be (1 = today only)
- `TITLE_BLACKLIST` — words in job titles to skip
- `SCORE_THRESHOLD` — minimum score to show in report (default 60)

## File Structure

```
seek-hunter/
├── run.py          ← Start here
├── scraper.py      ← Playwright scraper
├── matcher.py      ← Claude API scorer
├── report.py       ← HTML report generator
├── config.py       ← All search settings
├── cv.md           ← Your profile (edit this!)
├── requirements.txt
├── .env.example
├── jobs.db         ← SQLite database (auto-created)
└── output/
    └── report.html ← Open this in browser
```
