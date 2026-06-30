"""
JustDial scraper using httpx + BeautifulSoup4.

Design Decision: httpx over Playwright for JustDial
JustDial renders listing pages server-side (HTML in initial response).
httpx is significantly faster than Playwright for static HTML pages and
introduces no browser process overhead.
"""
from __future__ import annotations

import asyncio
import random
import re
from typing import AsyncIterator

import httpx
import structlog
from bs4 import BeautifulSoup

from .base import RawBusiness, ScraperFatalError

log = structlog.get_logger(__name__)

JUSTDIAL_BASE = "https://www.justdial.com/{city}/{niche}/page-{page}/"

CITY_MAP: dict[str, str] = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "mumbai": "Mumbai",
    "delhi": "New-Delhi",
    "new delhi": "New-Delhi",
    "hyderabad": "Hyderabad",
    "pune": "Pune",
    "chennai": "Chennai",
    "kolkata": "Kolkata",
    "ahmedabad": "Ahmedabad",
    "jaipur": "Jaipur",
    "surat": "Surat",
    "lucknow": "Lucknow",
    "nagpur": "Nagpur",
    "indore": "Indore",
    "thane": "Thane",
    "bhopal": "Bhopal",
    "visakhapatnam": "Visakhapatnam",
    "pimpri": "Pimpri-Chinchwad",
    "patna": "Patna",
    "vadodara": "Vadodara",
    "ghaziabad": "Ghaziabad",
    "ludhiana": "Ludhiana",
    "agra": "Agra",
    "nashik": "Nashik",
    "faridabad": "Faridabad",
    "meerut": "Meerut",
    "rajkot": "Rajkot",
    "kalyan": "Kalyan",
    "vasai": "Vasai",
    "coimbatore": "Coimbatore",
    "madurai": "Madurai",
    "kochi": "Kochi",
    "chandigarh": "Chandigarh",
    "guwahati": "Guwahati",
    "solapur": "Solapur",
    "hubballi": "Hubballi",
    "tiruchirappalli": "Tiruchirappalli",
    "bareilly": "Bareilly",
    "aligarh": "Aligarh",
    "moradabad": "Moradabad",
    "gurgaon": "Gurgaon",
    "gurugram": "Gurgaon",
    "noida": "Noida",
}

NICHE_MAP: dict[str, str] = {
    "dental_clinic": "Dentists",
    "dentist": "Dentists",
    "restaurant": "Restaurants",
    "gym": "Gyms",
    "real_estate": "Real-Estate-Agents",
    "pharmacy": "Medical-Stores",
    "hospital": "Hospitals",
    "ca_firm": "Chartered-Accountants",
    "chartered_accountant": "Chartered-Accountants",
    "lawyer": "Lawyers",
    "interior_designer": "Interior-Designers",
    "school": "Schools",
    "hotel": "Hotels",
    "salon": "Beauty-Parlours",
    "beauty_parlour": "Beauty-Parlours",
    "plumber": "Plumbers",
    "electrician": "Electricians",
    "caterer": "Caterers",
    "event_manager": "Event-Managers",
    "graphic_designer": "Graphic-Designers",
    "it_company": "IT-Companies",
    "digital_marketing": "Digital-Marketing-Agencies",
    "travel_agent": "Travel-Agents",
    "car_dealer": "Car-Dealers",
    "insurance_agent": "Insurance-Agents",
    "tutor": "Tutors",
    "coaching_center": "Coaching-Centres",
    "clinic": "Clinics",
    "doctor": "Doctors",
    "eye_doctor": "Eye-Doctors",
    "physiotherapist": "Physiotherapists",
}

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-IN,en;q=0.9,hi;q=0.8",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
}

JD_SELECTORS = {
    "listing_container": "li.cntanr",
    "business_name": "span.lng_li",
    "category": "span.cat_nm span",
    "address": "p.jd-address",
    "phone_encoded": "p.contact-info span.callnow",
    "rating": "span.green-clr",
    "review_count": "span.reviewsCount",
    "listing_url": "a.resultbox_title_anchor",
    "listing_id": "li.cntanr",
}

JD_PHONE_API = "https://www.justdial.com/fetchphone"

PAGE_DELAY_MIN = 2.0
PAGE_DELAY_MAX = 6.0
REQUEST_TIMEOUT = 30
MAX_RETRIES = 3


class JustDialScraper:
    """
    Scrapes business listings from JustDial using httpx + BeautifulSoup4.

    Implements AbstractScraper via structural typing (no explicit inheritance).
    Phone numbers on JustDial are obfuscated — fetched via AJAX endpoint.
    """

    def __init__(self) -> None:
        self._client: httpx.AsyncClient | None = None

    async def setup(self) -> None:
        """Initialise HTTP client. Called once per job."""
        self._client = httpx.AsyncClient(
            headers=HEADERS,
            timeout=REQUEST_TIMEOUT,
            follow_redirects=True,
        )

    async def teardown(self) -> None:
        """Close HTTP client. Called once after scrape() completes or fails."""
        if self._client:
            await self._client.aclose()

    async def scrape(
        self,
        city: str,
        niche: str,
        max_results: int,
        job_id: str,
    ) -> AsyncIterator[RawBusiness]:
        """
        Main scraping loop. Paginates through JustDial listing pages.
        Yields RawBusiness for each listing. Never raises for individual failures.
        """
        if not self._client:
            raise ScraperFatalError("justdial", "HTTP client not initialised — call setup() first", job_id)

        city_slug = CITY_MAP.get(city.lower(), city.title().replace(" ", "-"))
        niche_slug = NICHE_MAP.get(niche.lower(), niche.title().replace("_", "-"))
        page_num = 1
        yielded = 0

        while yielded < max_results:
            url = JUSTDIAL_BASE.format(
                city=city_slug, niche=niche_slug, page=page_num
            )
            log.info("justdial_fetching_page", url=url, job_id=job_id)

            html = await self._fetch_with_retry(url, job_id)
            if html is None:
                raise ScraperFatalError("justdial", f"Failed to fetch page {page_num}", job_id)

            soup = BeautifulSoup(html, "html.parser")
            listings = soup.select(JD_SELECTORS["listing_container"])

            if not listings:
                log.info("justdial_no_more_listings", page=page_num, job_id=job_id)
                break

            for listing in listings:
                if yielded >= max_results:
                    break
                business = await self._extract_listing(listing, city, niche, job_id)
                if business:
                    yield business
                    yielded += 1

            if len(listings) < 10:
                break  # Last page (partial)

            page_num += 1
            await asyncio.sleep(random.uniform(PAGE_DELAY_MIN, PAGE_DELAY_MAX))

        log.info(
            "justdial_scrape_complete",
            job_id=job_id,
            city=city,
            niche=niche,
            yielded=yielded,
        )

    async def _fetch_with_retry(self, url: str, job_id: str) -> str | None:
        """HTTP GET with exponential backoff. Returns HTML or None on failure."""
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                response = await self._client.get(url)
                if response.status_code == 200:
                    return response.text
                if response.status_code == 429:
                    wait = 2 ** attempt * random.uniform(1.5, 3.0)
                    log.warning(
                        "justdial_rate_limited",
                        attempt=attempt,
                        wait=round(wait, 1),
                        job_id=job_id,
                    )
                    await asyncio.sleep(wait)
                elif response.status_code in (403, 404):
                    log.warning(
                        "justdial_http_error",
                        status=response.status_code,
                        url=url,
                        job_id=job_id,
                    )
                    return None
                else:
                    log.warning(
                        "justdial_http_error",
                        status=response.status_code,
                        url=url,
                        job_id=job_id,
                    )
                    if attempt == MAX_RETRIES:
                        return None
            except httpx.TransportError as exc:
                log.warning(
                    "justdial_transport_error",
                    attempt=attempt,
                    error=str(exc),
                    job_id=job_id,
                )
                if attempt == MAX_RETRIES:
                    return None
                await asyncio.sleep(2 ** attempt)
        return None

    async def _extract_listing(
        self,
        listing,
        city: str,
        niche: str,
        job_id: str,
    ) -> RawBusiness | None:
        """Parse a single listing soup element into RawBusiness."""
        try:
            name_el = listing.select_one(JD_SELECTORS["business_name"])
            if not name_el:
                return None
            name = name_el.get_text(strip=True)
            if not name:
                return None

            address_el = listing.select_one(JD_SELECTORS["address"])
            address = address_el.get_text(strip=True) if address_el else ""

            rating_el = listing.select_one(JD_SELECTORS["rating"])
            rating_raw = rating_el.get_text(strip=True) if rating_el else ""
            try:
                rating = float(rating_raw)
            except ValueError:
                rating = None

            review_el = listing.select_one(JD_SELECTORS["review_count"])
            review_raw = review_el.get_text(strip=True) if review_el else ""
            review_digits = re.sub(r"[^\d]", "", review_raw)
            review_count = int(review_digits) if review_digits else None

            listing_id = listing.get("data-docid", "")
            phone_raw = await self._fetch_phone(listing_id, job_id) if listing_id else []

            anchor = listing.select_one(JD_SELECTORS["listing_url"])
            source_url = (
                f"https://www.justdial.com{anchor['href']}"
                if anchor and anchor.get("href")
                else ""
            )

            return RawBusiness(
                name=name,
                city=city,
                source="justdial",
                category=niche,
                address=address,
                phone_raw=phone_raw,
                rating=rating,
                review_count=review_count,
                source_url=source_url,
                source_listing_id=listing_id,
            )
        except Exception as exc:
            log.warning(
                "justdial_listing_parse_error",
                error=str(exc),
                job_id=job_id,
            )
            return None

    async def _fetch_phone(self, listing_id: str, job_id: str) -> list[str]:
        """
        Calls JustDial AJAX endpoint to get the real (unobfuscated) phone number.
        Returns empty list on failure — phone is optional.
        """
        try:
            response = await self._client.post(
                JD_PHONE_API,
                data={"docid": listing_id},
                timeout=10,
            )
            if response.status_code == 200:
                data = response.json()
                phones = data.get("mobile", []) + data.get("phone", [])
                return [str(p) for p in phones if p]
        except Exception as exc:
            log.debug(
                "justdial_phone_fetch_failed",
                listing_id=listing_id,
                error=str(exc),
                job_id=job_id,
            )
        return []
