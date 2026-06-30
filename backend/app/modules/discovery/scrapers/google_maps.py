"""
Google Maps scraper using Playwright browser automation.

Design Decision: Playwright over requests/BS4
Google Maps is a JS-heavy SPA. All listing data is rendered client-side.
Static HTTP scraping is not viable. Playwright is the only correct choice.
"""
from __future__ import annotations

import asyncio
import re
import random
from typing import AsyncIterator

import structlog
from playwright.async_api import async_playwright, Browser, Page
from playwright.async_api import TimeoutError as PWTimeout

from .base import RawBusiness, ScraperFatalError

log: structlog.BoundLogger = structlog.get_logger(__name__)

# All selectors in one place for easy maintenance
SELECTORS = {
    "results_panel":  '[role="feed"]',
    "result_card":    '[role="feed"] > div[jsaction]',
    "business_name":  "h1.DUwDvf",
    "category_text":  "button.DkEaL",
    "address_text":   '[data-item-id="address"] .rogA2c',
    "phone_text":     '[data-item-id^="phone"] .rogA2c',
    "website_text":   '[data-item-id="authority"] .rogA2c',
    "rating_text":    'div.F7nice span[aria-hidden="true"]',
    "review_count":   'div.F7nice span[aria-label*="review"]',
    "hours_button":   '[data-item-id="oh"] .rogA2c',
    "place_id_url":   'meta[itemprop="url"]',
    "coords_in_url":  r"@(-?\d+\.\d+),(-?\d+\.\d+)",
}


def _extract_place_id(url: str) -> str:
    """Extract Google Place ID from Maps URL."""
    match = re.search(r"/place/[^/]+/(0x[a-f0-9]+:0x[a-f0-9]+)", url)
    return match.group(1) if match else ""


def _extract_coords(url: str) -> tuple[float | None, float | None]:
    """Extract lat/lng from Maps URL @lat,lng pattern."""
    match = re.search(r"@(-?\d+\.\d+),(-?\d+\.\d+)", url)
    if match:
        return float(match.group(1)), float(match.group(2))
    return None, None


class GoogleMapsScraper:
    """
    Scrapes business listings from Google Maps using Playwright async API.

    Uses a single persistent browser context per job.
    All timing delays use random jitter to reduce detection risk.

    Implements AbstractScraper via structural typing (no explicit inheritance).
    """

    BASE_URL = "https://www.google.com/maps"
    SCROLL_PAUSE_MIN = 1.5
    SCROLL_PAUSE_MAX = 3.5
    CLICK_PAUSE_MIN = 2.0
    CLICK_PAUSE_MAX = 5.0
    MAX_SCROLLS = 25

    def __init__(self, headless: bool = True) -> None:
        self._headless = headless
        self._playwright = None
        self._browser: Browser | None = None

    async def setup(self) -> None:
        """Launch Playwright browser. Called once per job."""
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(
            headless=self._headless,
            args=["--disable-blink-features=AutomationControlled"],
        )
        log.info("google_maps_browser_launched", headless=self._headless)

    async def teardown(self) -> None:
        """Close browser. Called once after scrape() completes or fails."""
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()
        log.info("google_maps_browser_closed")

    async def scrape(
        self,
        city: str,
        niche: str,
        max_results: int,
        job_id: str,
    ) -> AsyncIterator[RawBusiness]:
        """
        Core scraping loop. Yields RawBusiness for each listing found.
        Never raises for individual record failures.
        Raises ScraperFatalError if the page is blocked or captcha detected.
        """
        if not self._browser:
            raise ScraperFatalError("google_maps", "Browser not initialised — call setup() first", job_id)

        page = await self._browser.new_page(
            viewport={"width": 1366, "height": 768}
        )
        try:
            await page.goto(self.BASE_URL, wait_until="networkidle", timeout=30_000)
            search_query = f"{niche} in {city}, India"
            await page.fill("#searchboxinput", search_query)
            await page.keyboard.press("Enter")

            try:
                await page.wait_for_selector(SELECTORS["results_panel"], timeout=15_000)
            except PWTimeout:
                raise ScraperFatalError("google_maps", "Results panel did not appear", job_id)

            # Check for captcha / block
            if await page.locator('[id="captcha"]').count() > 0:
                raise ScraperFatalError("google_maps", "CAPTCHA detected", job_id)

            yielded = 0
            scroll_attempts = 0
            seen_urls: set[str] = set()

            while yielded < max_results and scroll_attempts < self.MAX_SCROLLS:
                cards = await page.locator(SELECTORS["result_card"]).all()

                for card in cards[yielded:]:
                    if yielded >= max_results:
                        break
                    business = await self._extract_from_card(page, card, city, niche, job_id, seen_urls)
                    if business:
                        yield business
                        yielded += 1

                # Scroll the results panel
                await page.locator(SELECTORS["results_panel"]).evaluate(
                    "el => el.scrollTop += el.offsetHeight"
                )
                await asyncio.sleep(random.uniform(self.SCROLL_PAUSE_MIN, self.SCROLL_PAUSE_MAX))
                scroll_attempts += 1

                # Check if new cards were loaded
                new_cards = await page.locator(SELECTORS["result_card"]).count()
                if new_cards <= yielded and scroll_attempts > 3:
                    log.info("google_maps_no_more_results", job_id=job_id, yielded=yielded)
                    break

            log.info(
                "google_maps_scrape_complete",
                job_id=job_id,
                city=city,
                niche=niche,
                yielded=yielded,
            )
        finally:
            await page.close()

    async def _extract_from_card(
        self,
        page: Page,
        card,
        city: str,
        niche: str,
        job_id: str,
        seen_urls: set[str],
    ) -> RawBusiness | None:
        """Click into a listing and extract all available fields."""
        try:
            await card.click()
            await asyncio.sleep(random.uniform(self.CLICK_PAUSE_MIN, self.CLICK_PAUSE_MAX))

            current_url = page.url

            # Skip duplicates within the same scrape run
            if current_url in seen_urls:
                return None
            seen_urls.add(current_url)

            place_id = _extract_place_id(current_url)
            lat, lng = _extract_coords(current_url)

            name = await self._get_text(page, SELECTORS["business_name"])
            if not name:
                return None

            return RawBusiness(
                name=name.strip(),
                city=city,
                source="google_maps",
                category=niche,
                address=await self._get_text(page, SELECTORS["address_text"]),
                phone_raw=await self._get_all_text(page, SELECTORS["phone_text"]),
                website=await self._get_text(page, SELECTORS["website_text"]),
                rating=await self._get_float(page, SELECTORS["rating_text"]),
                review_count=await self._get_review_count(page),
                lat=lat,
                lng=lng,
                google_place_id=place_id,
                source_url=current_url,
            )
        except PWTimeout:
            log.warning("google_maps_card_timeout", job_id=job_id)
            return None
        except ScraperFatalError:
            raise
        except Exception as exc:
            log.warning("google_maps_card_error", job_id=job_id, error=str(exc))
            return None

    async def _get_text(self, page: Page, selector: str) -> str:
        try:
            el = page.locator(selector).first
            return (await el.text_content(timeout=3_000) or "").strip()
        except Exception:
            return ""

    async def _get_all_text(self, page: Page, selector: str) -> list[str]:
        try:
            els = await page.locator(selector).all()
            results = []
            for el in els:
                text = (await el.text_content(timeout=3_000) or "").strip()
                if text:
                    results.append(text)
            return results
        except Exception:
            return []

    async def _get_float(self, page: Page, selector: str) -> float | None:
        text = await self._get_text(page, selector)
        try:
            return float(text.replace(",", "."))
        except ValueError:
            return None

    async def _get_review_count(self, page: Page) -> int | None:
        text = await self._get_text(page, SELECTORS["review_count"])
        digits = re.sub(r"[^\d]", "", text)
        return int(digits) if digits else None
