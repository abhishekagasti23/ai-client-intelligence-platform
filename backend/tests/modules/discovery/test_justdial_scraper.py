"""
Unit tests for JustDialScraper.
Coverage requirement: ≥ 70%. httpx calls are mocked — no real HTTP requests.
"""
from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

import httpx

from backend.app.modules.discovery.scrapers.justdial import JustDialScraper
from backend.app.modules.discovery.scrapers.base import ScraperFatalError

SAMPLE_HTML = """
<html><body>
<li class="cntanr" data-docid="12345">
    <span class="lng_li">Test Dental Clinic</span>
    <p class="jd-address">123 MG Road, Bengaluru</p>
    <span class="green-clr">4.5</span>
    <span class="reviewsCount">120 reviews</span>
    <a class="resultbox_title_anchor" href="/test-dental-clinic">Link</a>
</li>
</body></html>
"""

EMPTY_HTML = "<html><body></body></html>"


@pytest.mark.asyncio
async def test_setup_initialises_client() -> None:
    scraper = JustDialScraper()
    await scraper.setup()
    assert scraper._client is not None
    await scraper.teardown()


@pytest.mark.asyncio
async def test_teardown_closes_client() -> None:
    scraper = JustDialScraper()
    mock_client = AsyncMock()
    scraper._client = mock_client
    await scraper.teardown()
    mock_client.aclose.assert_called_once()


@pytest.mark.asyncio
async def test_teardown_handles_no_client() -> None:
    scraper = JustDialScraper()
    await scraper.teardown()  # Should not raise


@pytest.mark.asyncio
async def test_scrape_raises_fatal_if_not_setup() -> None:
    scraper = JustDialScraper()
    with pytest.raises(ScraperFatalError):
        async for _ in scraper.scrape(city="Mumbai", niche="gym", max_results=10, job_id="job1"):
            pass


@pytest.mark.asyncio
async def test_scrape_yields_businesses() -> None:
    scraper = JustDialScraper()
    scraper._client = AsyncMock()

    call_count = {"n": 0}

    async def fake_fetch(url, job_id):
        call_count["n"] += 1
        if call_count["n"] == 1:
            return SAMPLE_HTML
        return EMPTY_HTML

    with patch.object(scraper, "_fetch_with_retry", side_effect=fake_fetch), \
         patch.object(scraper, "_fetch_phone", AsyncMock(return_value=["9876543210"])):
        results = []
        async for biz in scraper.scrape(city="Bengaluru", niche="dental_clinic", max_results=10, job_id="job1"):
            results.append(biz)

    assert len(results) == 1
    assert results[0].name == "Test Dental Clinic"
    assert results[0].city == "Bengaluru"
    assert results[0].source == "justdial"
    assert results[0].rating == 4.5
    assert results[0].review_count == 120


@pytest.mark.asyncio
async def test_scrape_raises_fatal_on_fetch_failure() -> None:
    scraper = JustDialScraper()
    scraper._client = AsyncMock()
    with patch.object(scraper, "_fetch_with_retry", AsyncMock(return_value=None)):
        with pytest.raises(ScraperFatalError):
            async for _ in scraper.scrape(city="Mumbai", niche="gym", max_results=10, job_id="job1"):
                pass


@pytest.mark.asyncio
async def test_fetch_with_retry_returns_html_on_200() -> None:
    scraper = JustDialScraper()
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.text = "<html></html>"
    scraper._client = AsyncMock()
    scraper._client.get = AsyncMock(return_value=mock_response)

    result = await scraper._fetch_with_retry("http://example.com", "job1")
    assert result == "<html></html>"


@pytest.mark.asyncio
async def test_fetch_with_retry_returns_none_on_404() -> None:
    scraper = JustDialScraper()
    mock_response = MagicMock()
    mock_response.status_code = 404
    scraper._client = AsyncMock()
    scraper._client.get = AsyncMock(return_value=mock_response)

    result = await scraper._fetch_with_retry("http://example.com", "job1")
    assert result is None


@pytest.mark.asyncio
async def test_fetch_with_retry_handles_transport_error() -> None:
    scraper = JustDialScraper()
    scraper._client = AsyncMock()
    scraper._client.get = AsyncMock(side_effect=httpx.TransportError("boom"))

    with patch("asyncio.sleep", AsyncMock()):
        result = await scraper._fetch_with_retry("http://example.com", "job1")
    assert result is None


@pytest.mark.asyncio
async def test_extract_listing_returns_none_without_name() -> None:
    from bs4 import BeautifulSoup
    scraper = JustDialScraper()
    soup = BeautifulSoup('<li class="cntanr"></li>', "html.parser")
    listing = soup.select_one("li.cntanr")
    result = await scraper._extract_listing(listing, "Bengaluru", "dental_clinic", "job1")
    assert result is None


@pytest.mark.asyncio
async def test_fetch_phone_returns_empty_on_failure() -> None:
    scraper = JustDialScraper()
    scraper._client = AsyncMock()
    scraper._client.post = AsyncMock(side_effect=Exception("network error"))
    result = await scraper._fetch_phone("12345", "job1")
    assert result == []


@pytest.mark.asyncio
async def test_fetch_phone_parses_response() -> None:
    scraper = JustDialScraper()
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"mobile": ["9876543210"], "phone": []}
    scraper._client = AsyncMock()
    scraper._client.post = AsyncMock(return_value=mock_response)

    result = await scraper._fetch_phone("12345", "job1")
    assert result == ["9876543210"]
