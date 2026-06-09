"""
Quick test - scrape ONE search URL and show results
"""
import asyncio
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout

TEST_URL = "https://nz.seek.com/software-engineer-jobs/in-Christchurch-Canterbury?daterange=7"

async def test():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=False)
        ctx = await browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        )
        await ctx.add_init_script(
            "Object.defineProperty(navigator,'webdriver',{get:()=>undefined});")
        page = await ctx.new_page()

        print(f"Loading: {TEST_URL}")
        await page.goto(TEST_URL, wait_until="domcontentloaded", timeout=25000)
        await asyncio.sleep(3)

        # Try different selectors
        selectors = [
            '[data-testid="job-card"]',
            'article[data-card-type="JobCard"]',
            '[data-automation="normalJob"]',
            'article',
        ]

        for sel in selectors:
            cards = await page.query_selector_all(sel)
            print(f"  Selector '{sel}': {len(cards)} elements")

        # Print page title to confirm we're on the right page
        title = await page.title()
        print(f"\nPage title: {title}")

        # Take a screenshot
        await page.screenshot(path="output/test_screenshot.png")
        print("Screenshot saved to output/test_screenshot.png")

        await asyncio.sleep(2)
        await browser.close()

asyncio.run(test())