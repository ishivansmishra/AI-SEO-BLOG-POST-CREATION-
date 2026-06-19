"""
keyword_research.py - Automated SEO keyword research using:
  - Google Autocomplete (free, no API key required)
  - pytrends Google Trends (free)
  - AI-based keyword clustering / generation fallback
"""

import logging
import time
import random
import json
import urllib.parse
from typing import Dict, List, Optional

import requests

import database

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Google Autocomplete
# ---------------------------------------------------------------------------

def get_google_autocomplete(query: str) -> List[str]:
    """
    Fetch Google search autocomplete suggestions for a query.
    Uses the public JSON endpoint — no API key required.
    """
    encoded = urllib.parse.quote_plus(query)
    url = f"https://suggestqueries.google.com/complete/search?client=firefox&q={encoded}"
    try:
        resp = requests.get(url, timeout=8, headers={"User-Agent": "Mozilla/5.0"})
        if resp.status_code == 200:
            data = resp.json()
            suggestions = data[1] if len(data) > 1 else []
            logger.debug("Autocomplete for '%s': %s", query, suggestions[:5])
            return suggestions[:10]
    except Exception as exc:
        logger.warning("Autocomplete failed for '%s': %s", query, exc)
    return []


# ---------------------------------------------------------------------------
# Google Trends (pytrends)
# ---------------------------------------------------------------------------

def get_trends_keywords(product_name: str) -> List[str]:
    """
    Use pytrends to get related queries for the product.
    Returns list of trending related keyword strings.
    """
    try:
        try:
            from pytrends.request import TrendReq
        except ImportError:
            logger.debug("pytrends not installed — skipping Google Trends step.")
            return []

        pytrend = TrendReq(hl="en-US", tz=360, timeout=(10, 25))
        # Shorten product name to ~4 words for better Trends results
        query = " ".join(product_name.split()[:4])
        pytrend.build_payload([query], timeframe="today 3-m", geo="", gprop="")

        related = pytrend.related_queries()
        keywords: List[str] = []
        if related and query in related:
            top_df = related[query].get("top")
            if top_df is not None and not top_df.empty:
                keywords = top_df["query"].tolist()[:8]
        logger.debug("Trends keywords for '%s': %s", query, keywords[:5])
        return keywords
    except Exception as exc:
        logger.warning("pytrends failed for '%s': %s", product_name, exc)
        return []


# ---------------------------------------------------------------------------
# Keyword clustering / selection logic
# ---------------------------------------------------------------------------

def _clean(kw: str) -> str:
    return kw.lower().strip()


def generate_keywords_for_product(product_name: str) -> Dict[str, str]:
    """
    Generate 4 SEO keywords for a product:
        primary, secondary, long_tail, semantic
    Strategy:
      1. Pull Google Autocomplete suggestions
      2. Pull Google Trends related queries
      3. Cluster & select the best candidates
      4. Fall back to rule-based generation if APIs return nothing
    """
    product_clean = product_name.strip()
    short_name = " ".join(product_clean.split()[:4])

    # --- Gather suggestions ---
    autocomplete = get_google_autocomplete(f"best {short_name}")
    time.sleep(random.uniform(0.5, 1.2))  # polite delay
    autocomplete += get_google_autocomplete(f"{short_name} review")
    trends = get_trends_keywords(product_clean)

    all_suggestions = list(dict.fromkeys(   # deduplicate preserving order
        [_clean(s) for s in autocomplete + trends if s and len(s) > 4]
    ))

    # --- Rule-based fallback generators ---
    def rule_primary() -> str:
        return f"best {short_name.lower()}"

    def rule_secondary() -> str:
        # Try to extract brand/type adjective
        words = product_clean.lower().split()
        if len(words) >= 2:
            return f"{words[-1]} {words[0]}"
        return f"{short_name.lower()} review"

    def rule_long_tail() -> str:
        return f"best {short_name.lower()} under 100 dollars"

    def rule_semantic() -> str:
        # Common semantic expansions by category keywords
        semantic_map = {
            "earbuds": "noise cancelling wireless earbuds",
            "headphone": "over ear headphones with microphone",
            "watch": "smartwatch with health tracking",
            "kindle": "best ebook reader 2024",
            "laptop": "lightweight laptop for students",
            "cooker": "best electric pressure cooker",
            "camera": "best mirrorless camera for beginners",
            "router": "best wifi router for home",
            "lego": "best lego sets for adults",
            "tracker": "fitness tracker with heart rate monitor",
        }
        for keyword, expansion in semantic_map.items():
            if keyword in product_clean.lower():
                return expansion
        return f"top rated {short_name.lower()}"

    # --- Select primary keyword ---
    primary = next(
        (s for s in all_suggestions if short_name.lower().split()[0] in s and "best" in s),
        None,
    ) or rule_primary()

    # --- Select secondary (different from primary) ---
    secondary = next(
        (s for s in all_suggestions if s != primary and short_name.lower().split()[0] in s),
        None,
    ) or rule_secondary()

    # --- Long-tail: prefer suggestions with "under", "cheap", "affordable", "for" ---
    long_tail = next(
        (s for s in all_suggestions
         if any(w in s for w in ("under", "cheap", "affordable", "budget", "for")) and s not in (primary, secondary)),
        None,
    ) or rule_long_tail()

    # --- Semantic: pick something conceptually related but different ---
    semantic = next(
        (s for s in all_suggestions
         if s not in (primary, secondary, long_tail)
         and any(w in s for w in ("wireless", "noise", "smart", "electric", "fast", "pro", "top"))),
        None,
    ) or rule_semantic()

    result = {
        "primary_keyword": primary,
        "secondary_keyword": secondary,
        "long_tail_keyword": long_tail,
        "semantic_keyword": semantic,
    }
    logger.info("Keywords for '%s': %s", product_name, result)
    return result


def research_keywords_for_all(products: List[Dict]) -> List[Dict]:
    """
    Run keyword research for every product and save to DB.
    Returns list of keyword records.
    """
    results = []
    for product in products:
        product_id = product.get("id")
        product_name = product.get("name", "")
        if not product_name:
            continue

        kw = generate_keywords_for_product(product_name)
        try:
            database.insert_keywords(
                product_id=product_id,
                primary_kw=kw["primary_keyword"],
                secondary_kw=kw["secondary_keyword"],
                long_tail_kw=kw["long_tail_keyword"],
                semantic_kw=kw["semantic_keyword"],
            )
        except Exception as exc:
            logger.error("DB insert keywords failed for product %s: %s", product_id, exc)

        results.append({"product_id": product_id, "product_name": product_name, **kw})
        time.sleep(random.uniform(1.0, 2.0))  # rate-limit friendly

    return results


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    import database as db
    db.init_db()
    products = db.get_all_products()
    if products:
        res = research_keywords_for_all(products[:3])
        for r in res:
            print(json.dumps(r, indent=2))
    else:
        print("No products in DB. Run scraper.py first.")
