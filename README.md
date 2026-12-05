<picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/banner-dark.svg"><img alt="Seek Hunter: every morning it searches seek.co.nz, keeps only developer and data roles, and sends you the new ones by email and as WeChat text." src="docs/readme/banner-light.svg" width="100%"></picture>

<p align="center">
  <img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-2563eb">
  <img alt="Runs on GitHub Actions" src="https://img.shields.io/badge/runs%20on-GitHub%20Actions-2563eb">
  <img alt="New Zealand job market" src="https://img.shields.io/badge/market-New%20Zealand-8b5cf6">
</p>

## 1 · What it is

**A small daily robot for people looking for a developer or data job in New Zealand: it checks Seek for you every morning and sends only the jobs you have not seen yet.**

Before: you open Seek every day, type the same searches, scroll past mechanical and civil engineering jobs, and lose track of what you already looked at. After: one email arrives each morning. Developer jobs and data jobs are in separate sections, Christchurch first, then the rest of New Zealand and remote. The same list is saved as plain text, ready to paste into a WeChat group.

<img alt="The daily email: a dark header 'NZ 职位更新', then Dev Jobs with a Christchurch section and an all-NZ section, then Data Jobs. Each job shows title, company, place and salary." src="docs/readme/shot-main.png" width="100%">

<sub>Real output of `notify.py`, run on made-up jobs in [`docs/demo/jobs_2026-12-05.json`](docs/demo/jobs_2026-12-05.json). Demo data: the companies and job numbers are not real. Full page: [`docs/demo/email-preview.html`](docs/demo/email-preview.html).</sub>

## 2 · Architecture

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/architecture-dark.svg"><img alt="Architecture: config.py and seek.co.nz feed the daily job (scraper.py, filter.py, notify.py), which produces an email and wechat_message.txt." src="docs/readme/architecture-light.svg" width="100%"></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/flow-dark.svg"><img alt="One morning: wake up, search, sift, only new, deliver." src="docs/readme/flow-light.svg" width="100%"></picture>

## 3 · Screenshots

| The email on a phone | The same list as WeChat text |
|---|---|
| <img alt="The daily email on a phone screen" src="docs/readme/shot-a.png" width="320"> | <pre>💼 NZ 职位更新 12/05<br><br>═══ 🧑‍💻 开发职位 Dev Jobs ═══<br><br>📍 Christchurch 本地 (2 个)<br>──────────────────────<br>1. Graduate Software Developer<br>   🏢 Example Software Ltd<br>   💰 $65,000 – $75,000<br>   🔗 nz.seek.com/job/00000001<br><br>2. Full Stack Developer (.NET / React)<br>   🏢 Demo Bank NZ<br>   🔗 nz.seek.com/job/00000002<br><br>🌏 全 NZ + Remote (3 个)<br>…</pre> |

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/stats-dark.svg"><img alt="Demo run: 11 jobs in, 10 after removing repeats, 5 dev and 2 data kept, 3 dropped. At most 36 search pages per run, 56 title words decide keep or drop, 0 repeats on the second run." src="docs/readme/stats-light.svg" width="100%"></picture>

## 4 · Install

**Try it in one minute, offline, with the demo jobs** (no browser, no email account):

```bash
git clone https://github.com/GabrielPower1969/flowgt-job-search.git
cd flowgt-job-search
pip install python-dotenv
mkdir -p output && cp docs/demo/jobs_2026-12-05.json output/
python3 filter.py
python3 notify.py          # prints the WeChat text; no email without GMAIL_* settings
```

<img alt="Terminal: filter.py loads 11 demo jobs, removes 1 repeat and 3 non-matching titles, keeps 7; notify.py skips email without settings, saves wechat_message.txt, and reports 5 dev and 2 data jobs" src="docs/readme/terminal.svg" width="100%">

Run `python3 notify.py` a second time and it reports 0 new jobs: `sent_jobs.db` remembers what was sent. Delete that file to start over. To also save the HTML email, run `python3 docs/demo/save_email_preview.py` instead of `notify.py`.

**Run it for real, every day, on GitHub:**

1. Fork this repository.
2. In your fork: *Settings → Secrets and variables → Actions*, add `GMAIL_USER` (the Gmail address that sends), `GMAIL_APP_PASSWORD` (a Gmail [app password](https://support.google.com/accounts/answer/185833), not your normal password) and `GMAIL_TO` (one or more addresses, comma-separated).
3. Edit [`config.py`](config.py): search phrases, places, how many days back, title words to skip.
4. The workflow in [`.github/workflows/daily.yml`](.github/workflows/daily.yml) runs every day at 20:00 UTC. Use *Actions → Daily Job Scraper → Run workflow* to try it now.

**Run it on your own computer:** `pip install playwright python-dotenv && playwright install chromium`, put the three `GMAIL_*` values in a `.env` file, then `python3 scraper.py && python3 filter.py && python3 notify.py`.

| You need | Version | Why |
|---|---|---|
| Python | 3.10+ | Runs the scripts (the workflow uses 3.11) |
| python-dotenv | 1.0+ | Reads the `GMAIL_*` settings from `.env` |
| Playwright + Chromium | 1.44+ | Only for `scraper.py`: a headless browser reads Seek's public result pages |
| A Gmail account with an app password | – | Only to send the email. Without it you still get the WeChat text |

Please read Seek's terms of use before you run the scraper, and keep it gentle: one run a day, with pauses between pages, as set up here.

## 5 · The architecture in plain words

Think of it as **a friend who reads the job ads for you every morning.** They search the same places each day, tear out only the ads that fit, cross off the ones they already showed you, and slide the rest under your door.

| Part | In plain words | Where in the code |
|---|---|---|
| The shopping list | What to search for, where, how many days back, and title words that mean “not for me” | [`config.py`](config.py) |
| The reader | Opens Seek's search pages in a hidden browser, writes down each job, and saves the new ones to `jobs.db` and a dated JSON file | [`scraper.py`](scraper.py) |
| The scissors | Removes repeats (the same job with different tracking links), drops titles like “mechanical” or “civil”, and labels each job **dev** or **data** | [`filter.py`](filter.py) |
| The memory | A tiny database of every job already sent, so you never see the same one twice | `sent_jobs.db`, made by [`notify.py`](notify.py) |
| The messenger | Splits jobs into Christchurch and all-NZ, writes the email and the WeChat text, sends the email through Gmail | [`notify.py`](notify.py) |
| The alarm clock | Runs the three scripts every morning on GitHub's computers | [`.github/workflows/daily.yml`](.github/workflows/daily.yml) |

**Follow one run:** at 20:00 UTC the **alarm clock** starts a fresh machine. The **reader** walks through up to 36 result pages (6 phrases × 3 places × 2 pages) and saves `output/jobs_YYYY-MM-DD.json`. The **scissors** cut that list down to dev and data roles. The **messenger** asks the **memory** which jobs are new, sends those in one email, saves the WeChat text, and adds them to the memory.

**Why it is built this way:** each step reads a file and writes a file, so you can run any step on its own and look at what it produced, as the demo above does. Keeping jobs in plain keyword lists (not an AI model) makes the daily run free, fast, and easy to change: if a job type is missing, add a word to `DEV_KEYWORDS` or `DATA_KEYWORDS` in `filter.py`.

<details><summary><b>Experimental: AI scoring and the browser app (not in the daily run)</b></summary>

The repository also holds an earlier, AI-based path. It is **not** used by the daily workflow, and as committed it does not run without fixes:

| File | What it was meant to do | Known problem |
|---|---|---|
| [`run.py`](run.py) | One command: scrape → score → report | Calls the two files below |
| [`matcher.py`](matcher.py) | Sends each job and your [`cv.md`](cv.md) to the Claude API (needs `ANTHROPIC_API_KEY`) and stores a 0–100 score, grade A–F, matched skills and gaps | The `jobs` table made by `scraper.py` has no `score` / `score_data` columns |
| [`report.py`](report.py) | Writes `output/report.html`, sorted by score, with APPLY / CONSIDER / SKIP | Imports `SCORE_THRESHOLD`, which is not in `config.py` |
| [`seek_hunter_app.html`](seek_hunter_app.html) | A single-page app: upload the jobs JSON, score in the browser | Calls the API without a key, so it only works inside an environment that adds one |

The scoring has five parts, 0–20 each: tech stack match, level fit, location fit, career progression, and opportunity quality. If you use this path, put your own profile in `cv.md` first.

</details>

<details><summary><b>File layout</b></summary>

```
job-hunter/
├── .github/workflows/daily.yml  ← the daily schedule
├── config.py                    ← what and where to search
├── scraper.py                   ← reads Seek, saves new jobs
├── filter.py                    ← keeps dev and data roles
├── notify.py                    ← email + WeChat text, new jobs only
├── test_scraper.py              ← opens one search page and checks the selectors
├── run.py · matcher.py · report.py · seek_hunter_app.html · cv.md   ← experimental AI path
├── docs/demo/                   ← demo jobs and the email they produce
└── output/                      ← created on first run (not in git)
```

</details>

---

<details><summary><b>中文速览</b></summary>

**一句话：** 每天早上自动去 Seek 搜开发和数据类职位，去重、去掉机械土木等无关岗位，只把没发过的新职位发到你邮箱，同时生成一份可以直接贴进微信群的文字版。

**怎么装：** 先离线试：`pip install python-dotenv`，把 `docs/demo/jobs_2026-12-05.json` 复制到 `output/`，依次运行 `python3 filter.py` 和 `python3 notify.py`。要每天自动跑：fork 仓库，在 GitHub Secrets 里填 `GMAIL_USER`、`GMAIL_APP_PASSWORD`、`GMAIL_TO`，GitHub Actions 每天 UTC 20:00（新西兰早上）运行。

**架构一句话：** 像一个每天替你翻招聘广告的朋友：`config.py` 是购物清单，`scraper.py` 读网页，`filter.py` 剪下合适的，`sent_jobs.db` 记住发过哪些，`notify.py` 发邮件和微信文字。`run.py` / `matcher.py` / `report.py` 那条 AI 打分的路线是实验性的，目前不能直接跑。

</details>

<sub>No licence file yet · Christchurch, New Zealand</sub>
