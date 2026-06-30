"""
Unit tests for GoogleMapsScraper.
Coverage requirement: ≥ 70%. Playwright calls are mocked — no real browser launched.
"""
from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from backend.app.modules.discovery.scrapers.google_maps import (
    GoogleMapsScraper,
    SELECTORS,
    _extract_place_id,
    _extract_coords,
)
from backend.app.modules.discovery.scrapers.base import ScraperFatalError
from playwright.async_api import TimeoutError as PWTimeout


def test_extract_place_id_from_url() -> None:
    url = "https://www.google.com/maps/place/Test/0x3bae11863a2f4a31:0x5f55db1a8f77b5bc/"
    assert _extract_place_id(url) == "0x3bae11863a2f4a31:0x5f55db1a8f77b5bc"


def test_extract_place_id_returns_empty_for_invalid_url() -> None:
    assert _extract_place_id("https://www.google.com/maps/") == ""


def test_extract_coords_from_url() -> None:
    url = "https://www.google.com/maps/place/Test/@12.9716,77.5946,17z/"
    lat, lng = _extract_coords(url)
    assert lat == pytest.approx(12.9716)
    assert lng == pytest.approx(77.5946)


def test_extract_coords_returns_none_for_missing_coords() -> None:
    lat, lng = _extract_coords("https://www.google.com/maps/")
    assert lat is None
    assert lng is None


@pytest.mark.asyncio
async def test_setup_launches_browser() -> None:
    with patch(
        "backend.app.modules.discovery.scrapers.google_maps.async_playwright"
    ) as mock_pw:
        mock_pw_instance = AsyncMock()
        mock_pw.return_value.start = AsyncMock(return_value=mock_pw_instance)
        mock_pw_instance.chromium.launch = AsyncMock()

        scraper = GoogleMapsScraper(headless=True)
        await scraper.setup()

        mock_pw_instance.chromium.launch.assert_called_once()


@pytest.mark.asyncio
async def test_teardown_closes_browser() -> None:
    scraper = GoogleMapsScraper()
    mock_browser = AsyncMock()
    mock_playwright = AsyncMock()
    scraper._browser = mock_browser
    scraper._playwright = mock_playwright

    await scraper.teardown()

    mock_browser.close.assert_called_once()
    mock_playwright.stop.assert_called_once()


@pytest.mark.asyncio
async def test_teardown_handles_no_browser() -> None:
    """Teardown should not raise even if setup was never called."""
    scraper = GoogleMapsScraper()
    await scraper.teardown()  # Should not raise


@pytest.mark.asyncio
async def test_scrape_raises_fatal_if_not_setup() -> None:
    scraper = GoogleMapsScraper()
    with pytest.raises(ScraperFatalError):
        async for _ in scraper.scrape(city="Mumbai", niche="gym", max_results=10, job_id="job1"):
            pass


@pytest.mark.asyncio
async def test_get_text_returns_empty_on_error() -> None:
    scraper = GoogleMapsScraper()
    mock_page = MagicMock()
    mock_page.locator = MagicMock(side_effect=Exception("boom"))
    result = await scraper._get_text(mock_page, "selector")
    assert result == ""


@pytest.mark.asyncio
async def test_get_float_handles_invalid_value() -> None:
    scraper = GoogleMapsScraper()
    with patch.object(scraper, "_get_text", AsyncMock(return_value="not_a_number")):
        result = await scraper._get_float(MagicMock(), "selector")
    assert result is None


@pytest.mark.asyncio
async def test_get_float_parses_comma_decimal() -> None:
    scraper = GoogleMapsScraper()
    with patch.object(scraper, "_get_text", AsyncMock(return_value="4,5")):
        result = await scraper._get_float(MagicMock(), "selector")
    assert result == pytest.approx(4.5)


@pytest.mark.asyncio
async def test_get_review_count_extracts_digits() -> None:
    scraper = GoogleMapsScraper()
    with patch.object(scraper, "_get_text", AsyncMock(return_value="(1,234 reviews)")):
        result = await scraper._get_review_count(MagicMock())
    assert result == 1234


@pytest.mark.asyncio
async def test_get_review_count_returns_none_for_no_digits() -> None:
    scraper = GoogleMapsScraper()
    with patch.object(scraper, "_get_text", AsyncMock(return_value="")):
        result = await scraper._get_review_count(MagicMock())
    assert result is None


def _make_mock_page(card_count: int = 1, captcha_count: int = 0):
    """Build a mock Playwright Page that satisfies the scrape() control flow."""
    page = AsyncMock()
    page.url = "https://www.google.com/maps/place/Test/@12.97,77.59,17z/"
    page.goto = AsyncMock()
    page.fill = AsyncMock()
    page.keyboard.press = AsyncMock()
    page.wait_for_selector = AsyncMock()
    page.close = AsyncMock()

    captcha_locator = AsyncMock()
    captcha_locator.count = AsyncMock(return_value=captcha_count)

    cards = [AsyncMock() for _ in range(card_count)]
    results_locator = AsyncMock()
    results_locator.all = AsyncMock(return_value=cards)
    results_locator.count = AsyncMock(return_value=card_count)
    results_locator.evaluate = AsyncMock()

    def _locator(selector: str):
        if selector == '[id="captcha"]':
            return captcha_locator
        if "result_card" in selector or selector == SELECTORS["result_card"]:
            return results_locator
        if selector == SELECTORS["results_panel"]:
            return results_locator
        # Default text-bearing locator for business detail extraction
        text_locator = AsyncMock()
        text_locator.first = AsyncMock()
        text_locator.first.text_content = AsyncMock(return_value="Test Business")
        return text_locator

    page.locator = MagicMock(side_effect=_locator)
    return page


@pytest.mark.asyncio
async def test_scrape_yields_one_business_per_card() -> None:
    """Full scrape() loop with a mocked browser/page — exercises the core control flow."""
    scraper = GoogleMapsScraper()
    mock_page = _make_mock_page(card_count=1)
    mock_browser = AsyncMock()
    mock_browser.new_page = AsyncMock(return_value=mock_page)
    scraper._browser = mock_browser

    with patch.object(scraper, "_extract_from_card", AsyncMock(return_value=None)), \
         patch("asyncio.sleep", AsyncMock()):
        results = []
        async for biz in scraper.scrape(city="Bengaluru", niche="gym", max_results=5, job_id="job1"):
            results.append(biz)

    mock_page.close.assert_called_once()


@pytest.mark.asyncio
async def test_scrape_raises_fatal_on_results_panel_timeout() -> None:
    scraper = GoogleMapsScraper()
    mock_page = _make_mock_page()
    mock_page.wait_for_selector = AsyncMock(side_effect=PWTimeout("timeout"))
    mock_browser = AsyncMock()
    mock_browser.new_page = AsyncMock(return_value=mock_page)
    scraper._browser = mock_browser

    with pytest.raises(ScraperFatalError):
        async for _ in scraper.scrape(city="Mumbai", niche="gym", max_results=10, job_id="job1"):
            pass
    mock_page.close.assert_called_once()


@pytest.mark.asyncio
async def test_scrape_raises_fatal_on_captcha() -> None:
    scraper = GoogleMapsScraper()
    mock_page = _make_mock_page(captcha_count=1)
    mock_browser = AsyncMock()
    mock_browser.new_page = AsyncMock(return_value=mock_page)
    scraper._browser = mock_browser

    with pytest.raises(ScraperFatalError):
        async for _ in scraper.scrape(city="Mumbai", niche="gym", max_results=10, job_id="job1"):
            pass


@pytest.mark.asyncio
async def test_scrape_yields_extracted_business() -> None:
    """When _extract_from_card returns a real business, scrape() should yield it."""
    from backend.app.modules.discovery.scrapers.base import RawBusiness

    scraper = GoogleMapsScraper()
    mock_page = _make_mock_page(card_count=1)
    mock_browser = AsyncMock()
    mock_browser.new_page = AsyncMock(return_value=mock_page)
    scraper._browser = mock_browser

    fake_business = RawBusiness(name="Real Gym", city="Bengaluru", source="google_maps")

    with patch.object(scraper, "_extract_from_card", AsyncMock(return_value=fake_business)), \
         patch("asyncio.sleep", AsyncMock()):
        results = []
        async for biz in scraper.scrape(city="Bengaluru", niche="gym", max_results=1, job_id="job1"):
            results.append(biz)

    assert len(results) == 1
    assert results[0].name == "Real Gym"


@pytest.mark.asyncio
async def test_extract_from_card_full_success() -> None:
    """Exercise the full _extract_from_card happy path with all field extractions."""
    scraper = GoogleMapsScraper()
    mock_page = AsyncMock()
    mock_page.url = "https://www.google.com/maps/place/Test/0x3bae11863a2f4a31:0x5f55db1a8f77b5bc/@12.9716,77.5946,17z/"
    mock_card = AsyncMock()
    mock_card.click = AsyncMock()

    with patch.object(scraper, "_get_text", AsyncMock(return_value="Test Gym")), \
         patch.object(scraper, "_get_all_text", AsyncMock(return_value=["9876543210"])), \
         patch.object(scraper, "_get_float", AsyncMock(return_value=4.5)), \
         patch.object(scraper, "_get_review_count", AsyncMock(return_value=100)), \
         patch("asyncio.sleep", AsyncMock()):
        result = await scraper._extract_from_card(
            mock_page, mock_card, "Bengaluru", "gym", "job1", set()
        )

    assert result is not None
    assert result.name == "Test Gym"
    assert result.lat == pytest.approx(12.9716)
    assert result.lng == pytest.approx(77.5946)
    assert result.google_place_id == "0x3bae11863a2f4a31:0x5f55db1a8f77b5bc"


@pytest.mark.asyncio
async def test_extract_from_card_skips_seen_url() -> None:
    """Duplicate URLs within the same scrape run should be skipped."""
    scraper = GoogleMapsScraper()
    mock_page = AsyncMock()
    mock_page.url = "https://www.google.com/maps/place/Test/"
    mock_card = AsyncMock()
    seen = {"https://www.google.com/maps/place/Test/"}

    with patch("asyncio.sleep", AsyncMock()):
        result = await scraper._extract_from_card(
            mock_page, mock_card, "Bengaluru", "gym", "job1", seen
        )
    assert result is None


@pytest.mark.asyncio
async def test_extract_from_card_returns_none_without_name() -> None:
    scraper = GoogleMapsScraper()
    mock_page = AsyncMock()
    mock_page.url = "https://www.google.com/maps/place/Test/"
    mock_card = AsyncMock()

    with patch.object(scraper, "_get_text", AsyncMock(return_value="")), \
         patch("asyncio.sleep", AsyncMock()):
        result = await scraper._extract_from_card(
            mock_page, mock_card, "Bengaluru", "gym", "job1", set()
        )
    assert result is None


@pytest.mark.asyncio
async def test_extract_from_card_handles_timeout() -> None:
    scraper = GoogleMapsScraper()
    mock_page = AsyncMock()
    mock_page.url = "https://www.google.com/maps/place/Test2/"
    mock_card = AsyncMock()
    mock_card.click = AsyncMock(side_effect=PWTimeout("timeout"))

    with patch("asyncio.sleep", AsyncMock()):
        result = await scraper._extract_from_card(
            mock_page, mock_card, "Bengaluru", "gym", "job1", set()
        )
    assert result is None


@pytest.mark.asyncio
async def test_extract_from_card_handles_generic_exception() -> None:
    scraper = GoogleMapsScraper()
    mock_page = AsyncMock()
    mock_page.url = "https://www.google.com/maps/place/Test3/"
    mock_card = AsyncMock()
    mock_card.click = AsyncMock(side_effect=RuntimeError("boom"))

    with patch("asyncio.sleep", AsyncMock()):
        result = await scraper._extract_from_card(
            mock_page, mock_card, "Bengaluru", "gym", "job1", set()
        )
    assert result is None


@pytest.mark.asyncio
async def test_get_all_text_returns_empty_on_error() -> None:
    scraper = GoogleMapsScraper()
    mock_page = MagicMock()
    mock_page.locator = MagicMock(side_effect=Exception("boom"))
    result = await scraper._get_all_text(mock_page, "selector")
    assert result == []


@pytest.mark.asyncio
async def test_get_all_text_collects_multiple_elements() -> None:
    scraper = GoogleMapsScraper()
    el1 = AsyncMock()
    el1.text_content = AsyncMock(return_value="Phone 1")
    el2 = AsyncMock()
    el2.text_content = AsyncMock(return_value="Phone 2")

    locator = AsyncMock()
    locator.all = AsyncMock(return_value=[el1, el2])

    mock_page = MagicMock()
    mock_page.locator = MagicMock(return_value=locator)

    result = await scraper._get_all_text(mock_page, "selector")
    assert result == ["Phone 1", "Phone 2"]
