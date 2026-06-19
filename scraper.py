"""
scraper.py - Scrape trending/best-selling products from eBay and Amazon.

Uses requests + BeautifulSoup with rotating user-agents and retry logic.
Falls back to curated mock data when the live scrape is blocked (rate-limits,
CAPTCHAs, etc.) so the rest of the pipeline always has something to work with.
"""

import logging
import random
import time
from typing import List, Dict, Optional

import requests
from bs4 import BeautifulSoup

import database

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.4 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64; rv:125.0) Gecko/20100101 Firefox/125.0",
]

HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
}


def _get(url: str, retries: int = 3, delay: float = 2.0) -> Optional[BeautifulSoup]:
    """GET a URL and return a BeautifulSoup object; None on failure."""
    for attempt in range(1, retries + 1):
        headers = {**HEADERS, "User-Agent": random.choice(USER_AGENTS)}
        try:
            resp = requests.get(url, headers=headers, timeout=15)
            if resp.status_code == 200:
                return BeautifulSoup(resp.text, "html.parser")
            logger.warning("HTTP %s for %s (attempt %d)", resp.status_code, url, attempt)
        except requests.RequestException as exc:
            logger.warning("Request error %s (attempt %d): %s", url, attempt, exc)
        time.sleep(delay * attempt + random.uniform(0, 1))
    return None


# ---------------------------------------------------------------------------
# Mock / fallback data  (used when live scraping is blocked)
# ---------------------------------------------------------------------------

MOCK_PRODUCTS: List[Dict] = [
    {
        "name": "Apple AirPods Pro (2nd Generation)",
        "price": "$189.00",
        "rating": "4.7",
        "reviews": "85,432",
        "url": "https://www.amazon.com/dp/B0BDHWDR12",
        "category": "Electronics",
        "source": "amazon_mock",
    },
    {
        "name": "Anker Soundcore Life P3 Noise Cancelling Earbuds",
        "price": "$55.99",
        "rating": "4.5",
        "reviews": "42,891",
        "url": "https://www.amazon.com/dp/B08B9XNV46",
        "category": "Electronics",
        "source": "amazon_mock",
    },
    {
        "name": "Samsung Galaxy Watch 6 Classic",
        "price": "$299.99",
        "rating": "4.4",
        "reviews": "18,762",
        "url": "https://www.amazon.com/dp/B0C6BYNBM5",
        "category": "Wearables",
        "source": "amazon_mock",
    },
    {
        "name": "Kindle Paperwhite (16 GB) – Now with a 6.8\" display",
        "price": "$139.99",
        "rating": "4.8",
        "reviews": "113,045",
        "url": "https://www.amazon.com/dp/B08KTZ8249",
        "category": "E-Readers",
        "source": "amazon_mock",
    },
    {
        "name": "Instant Pot Duo 7-in-1 Electric Pressure Cooker",
        "price": "$79.95",
        "rating": "4.7",
        "reviews": "204,561",
        "url": "https://www.amazon.com/dp/B00FLYWNYQ",
        "category": "Kitchen",
        "source": "amazon_mock",
    },
    {
        "name": "LEGO Technic Bugatti Bolide Set",
        "price": "$449.99",
        "rating": "4.9",
        "reviews": "9,234",
        "url": "https://www.amazon.com/dp/B09T688G39",
        "category": "Toys",
        "source": "amazon_mock",
    },
    {
        "name": "Fitbit Charge 6 Fitness Tracker",
        "price": "$119.95",
        "rating": "4.3",
        "reviews": "31,088",
        "url": "https://www.amazon.com/dp/B0CGJ1ZSNF",
        "category": "Wearables",
        "source": "amazon_mock",
    },
    {
        "name": "TP-Link Deco WiFi 6 Mesh System (3-Pack)",
        "price": "$129.99",
        "rating": "4.6",
        "reviews": "22,415",
        "url": "https://www.amazon.com/dp/B08H87NQQP",
        "category": "Networking",
        "source": "amazon_mock",
    },
]


# ---------------------------------------------------------------------------
# Amazon scraper
# ---------------------------------------------------------------------------

def scrape_amazon_bestsellers(category_url: str = "https://www.amazon.com/gp/bestsellers/electronics/",
                               max_products: int = 10) -> List[Dict]:
    """
    Scrape Amazon Best Sellers page.
    Returns list of product dicts.
    """
    logger.info("Scraping Amazon Best Sellers: %s", category_url)
    soup = _get(category_url)

    products: List[Dict] = []
    if not soup:
        logger.warning("Amazon scrape failed — using mock data.")
        return []

    # Amazon best-seller grid items
    items = soup.select("div.zg-grid-general-faceout, div[data-component-type='s-search-result']")
    if not items:
        items = soup.select("li.zg-item-immersion")

    for item in items[:max_products]:
        try:
            name_tag = (
                item.select_one("div._cDEzb_p13n-sc-css-line-clamp-3_g3dy1")
                or item.select_one("span.zg-bdg-text")
                or item.select_one("a.a-link-normal span")
                or item.select_one("div.a-section span")
            )
            name = name_tag.get_text(strip=True) if name_tag else None
            if not name or len(name) < 5:
                continue

            price_tag = item.select_one("span.p13n-sc-price, span.a-price span.a-offscreen")
            price = price_tag.get_text(strip=True) if price_tag else "N/A"

            rating_tag = item.select_one("span.a-icon-alt")
            rating = rating_tag.get_text(strip=True).split(" ")[0] if rating_tag else "N/A"

            reviews_tag = item.select_one("span.a-size-small")
            reviews = reviews_tag.get_text(strip=True) if reviews_tag else "N/A"

            link_tag = item.select_one("a.a-link-normal")
            url = ("https://www.amazon.com" + link_tag["href"]) if link_tag and link_tag.get("href") else category_url

            products.append({
                "name": name,
                "price": price,
                "rating": rating,
                "reviews": reviews,
                "url": url,
                "category": "Electronics",
                "source": "amazon",
            })
        except Exception as exc:
            logger.debug("Error parsing Amazon item: %s", exc)
            continue

    logger.info("Amazon: scraped %d products", len(products))
    return products


# ---------------------------------------------------------------------------
# eBay scraper
# ---------------------------------------------------------------------------

def scrape_ebay_trending(max_products: int = 10) -> List[Dict]:
    """
    Scrape eBay trending / most-watched deals.
    """
    url = "https://www.ebay.com/deals"
    logger.info("Scraping eBay Deals: %s", url)
    soup = _get(url)

    products: List[Dict] = []
    if not soup:
        logger.warning("eBay scrape failed — no data returned.")
        return []

    items = soup.select("div.dne-itemtile, div.item-tile, section.dne-itemtile")
    for item in items[:max_products]:
        try:
            name_tag = item.select_one("h3.dne-itemtile-title, span.item-title, h3")
            name = name_tag.get_text(strip=True) if name_tag else None
            if not name:
                continue

            price_tag = item.select_one("span.dne-itemtile-original-price, span.itemtile-price, span.bold")
            price = price_tag.get_text(strip=True) if price_tag else "N/A"

            rating_tag = item.select_one("span.ux-textspans--POSITIVE")
            rating = rating_tag.get_text(strip=True) if rating_tag else "N/A"

            link_tag = item.select_one("a")
            url_product = link_tag["href"] if link_tag and link_tag.get("href") else url

            products.append({
                "name": name,
                "price": price,
                "rating": rating,
                "reviews": "N/A",
                "url": url_product,
                "category": "General",
                "source": "ebay",
            })
        except Exception as exc:
            logger.debug("Error parsing eBay item: %s", exc)
            continue

    logger.info("eBay: scraped %d products", len(products))
    return products


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def scrape_all_products(max_per_source: int = 5, use_mock_fallback: bool = True) -> List[Dict]:
    """
    Scrape products from all sources and save to DB.
    Falls back to mock data if live scraping yields nothing.
    """
    products: List[Dict] = []
    products += scrape_amazon_bestsellers(max_products=max_per_source)
    time.sleep(1)
    products += scrape_ebay_trending(max_products=max_per_source)

    if not products and use_mock_fallback:
        logger.info("Live scraping returned 0 products — using mock product data.")
        products = MOCK_PRODUCTS[:max_per_source * 2]

    # Deduplicate by name
    seen: set = set()
    unique: List[Dict] = []
    for p in products:
        key = p["name"].lower()[:50]
        if key not in seen:
            seen.add(key)
            unique.append(p)

    # Persist to database
    for p in unique:
        try:
            database.insert_product(
                name=p["name"],
                price=p.get("price", "N/A"),
                rating=p.get("rating", "N/A"),
                reviews=p.get("reviews", "N/A"),
                url=p.get("url", ""),
                category=p.get("category", ""),
                source=p.get("source", ""),
            )
        except Exception as exc:
            logger.error("DB insert failed for %s: %s", p["name"], exc)

    logger.info("Total products saved: %d", len(unique))
    return unique


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    database.init_db()
    results = scrape_all_products(max_per_source=5)
    for r in results:
        print(r["name"], "|", r["price"])
