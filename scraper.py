"""
seek-hunter / scraper.py
No login needed - Seek search results are public.
"""

import asyncio
import hashlib
import json
import random
import sqlite3
from datetime import datetime
from pathlib import Path
from urllib.parse import urlencode

from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout

from config import (
    KEYWORD_GROUPS, LOCATIONS, DATE_POSTED_DAYS,
    MAX_PAGES_PER_KEYWORD, TITLE_BLACKLIST, COMPANY_BLACKLIST, DB_PATH,
)

OUTPUT_DIR = Path("output")


def init_db(db_path):
    conn = sqlite3.connect(db_path)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS jobs (
            id TEXT PRIMARY KEY, job_url TEXT UNIQUE, job_title TEXT,
            company TEXT, location TEXT, job_type TEXT, salary TEXT,
            posted_date TEXT, jd TEXT, keyword TEXT, scraped_at TEXT
        )
    """)
    conn.commit()
    return conn

def job_id(url):
    return hashlib.md5(url.encode()).hexdigest()[:16]

def save_job(conn, job):
    try:
        cur = conn.execute("""
            INSERT OR IGNORE INTO jobs
            (id,job_url,job_title,company,location,job_type,salary,posted_date,jd,keyword,scraped_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)
        """, (job_id(job["url"]), job["url"], job["title"], job["company"],
              job["location"], job["job_type"], job["salary"], job["posted_date"],
              job["jd"], job["keyword"], datetime.now().isoformat()))
        conn.commit()
        return cur.rowcount > 0
    except Exception as e:
        print(f"  [DB] {e}")
        return False

def build_search_url(keyword, location_cfg, page=1):
    # Real Seek NZ URL format: https://nz.seek.com/{keyword}-jobs/in-{location}?daterange=1
    where = location_cfg.get("seek_where", "")
    slug = keyword.lower().replace(" ", "-").replace(".", "").replace("+", "plus")
    params = {"daterange": str(DATE_POSTED_DAYS)}
    if location_cfg.get("work_type") == "remote":
        params["worktype"] = "remote"
    if page > 1:
        params["page"] = str(page)
    base = f"https://nz.seek.com/{slug}-jobs"
    if where:
        base += f"/in-{where}"
    return f"{base}?{urlencode(params)}"

async def human_delay(a=1.2, b=3.5):
    await asyncio.sleep(random.uniform(a, b))

async def scroll_page(page):
    for _ in range(random.randint(2, 4)):
        await page.evaluate("window.scrollBy(0, window.innerHeight * 0.6)")
        await asyncio.sleep(random.uniform(0.4, 1.0))

def is_blacklisted(title, company):
    t, c = title.lower(), company.lower()
    return any(w.lower() in t for w in TITLE_BLACKLIST) or \
           any(w.lower() in c for w in COMPANY_BLACKLIST)

async def extract_job_cards(page):
    jobs = []
    try:
        await page.wait_for_selector('[data-testid="job-card"]', timeout=15000)
    except PlaywrightTimeout:
        print("  [!] No job cards found")
        return jobs

    cards = await page.query_selector_all('[data-testid="job-card"]')
    print(f"  Found {len(cards)} cards")

    for card in cards:
        try:
            title_el = await card.query_selector('a[data-testid="job-title"]')
            if not title_el:
                title_el = await card.query_selector('h3 a, h2 a')
            if not title_el:
                continue
            title = (await title_el.inner_text()).strip()
            href  = await title_el.get_attribute("href")
            url   = f"https://www.seek.co.nz{href}" if href and href.startswith("/") else href

            async def t(sel):
                el = await card.query_selector(sel)
                return (await el.inner_text()).strip() if el else ""

            company  = await t('[data-testid="company-name"],[data-automation="jobCompany"]') or "Unknown"
            location = await t('[data-testid="job-location"],[data-automation="jobLocation"]')
            jtype    = await t('[data-testid="job-type"],[data-automation="jobWorkType"]')
            salary   = await t('[data-testid="job-salary"],[data-automation="jobSalary"]')
            posted   = await t('[data-testid="job-age"],time,[data-automation="jobAge"]')

            if is_blacklisted(title, company):
                print(f"  [skip] {title}")
                continue

            jobs.append({"title": title, "url": url, "company": company,
                         "location": location, "job_type": jtype, "salary": salary,
                         "posted_date": posted, "jd": "", "keyword": ""})
        except Exception as e:
            print(f"  [!] Card error: {e}")
    return jobs

async def fetch_jd(page, url):
    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=20000)
        await human_delay(1.0, 2.5)
        for sel in ['[data-testid="job-detail-overview"]',
                    '[data-automation="jobDescription"]',
                    '.job-description','#job-description']:
            el = await page.query_selector(sel)
            if el:
                return (await el.inner_text()).strip()
        main = await page.query_selector('main')
        if main:
            return (await main.inner_text()).strip()[:5000]
    except Exception as e:
        print(f"  [!] JD failed: {e}")
    return ""

async def scrape():
    OUTPUT_DIR.mkdir(exist_ok=True)
    conn = init_db(DB_PATH)
    new_jobs = []

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            headless=False,
            args=["--disable-blink-features=AutomationControlled"],
        )
        ctx = await browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        )
        await ctx.add_init_script(
            "Object.defineProperty(navigator,'webdriver',{get:()=>undefined});")

        page = await ctx.new_page()
        print("▶ Browser ready, starting search...\n")

        seen = set()

        for keyword in KEYWORD_GROUPS:
            for loc in LOCATIONS:
                print(f"\n{'─'*55}\n  '{keyword}'  →  {loc['label']}")

                for pnum in range(1, MAX_PAGES_PER_KEYWORD + 1):
                    url = build_search_url(keyword, loc, pnum)
                    print(f"\n  Page {pnum}: {url}")
                    try:
                        await page.goto(url, wait_until="domcontentloaded", timeout=25000)
                        await human_delay(1.0, 2.0)
                        await scroll_page(page)
                    except Exception as e:
                        print(f"  [!] Load failed: {e}"); break

                    cards = await extract_job_cards(page)
                    if not cards:
                        break

                    for job in cards:
                        if job["url"] in seen:
                            continue
                        seen.add(job["url"])
                        job["keyword"] = keyword
                        print(f"  → {job['title']} @ {job['company']}")
                        if save_job(conn, job):
                            new_jobs.append(job)

                    await page.go_back()
                    await human_delay(1.0, 2.0)

                await human_delay(1.5, 3.0)

        await browser.close()

    conn.close()

    if new_jobs:
        date_str = datetime.now().strftime("%Y-%m-%d")
        json_path = OUTPUT_DIR / f"jobs_{date_str}.json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump({"scraped_at": datetime.now().isoformat(),
                       "total": len(new_jobs), "jobs": new_jobs},
                      f, ensure_ascii=False, indent=2)
        print(f"\n✅ {len(new_jobs)} new jobs → {json_path}")
        print("   Upload this JSON to the Seek Hunter web app!")
    else:
        print("\n✅ No new jobs today (all already seen)")

    return new_jobs

if __name__ == "__main__":
    asyncio.run(scrape())