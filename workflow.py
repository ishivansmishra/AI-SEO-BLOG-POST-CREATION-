"""
workflow.py - End-to-end SEO Blog Creation Pipeline

Step 1: Scrape Products
Step 2: SEO Keyword Research
Step 3: Generate Blog Posts (Gemini AI)
Step 4: Publish Blogs (WordPress / Medium / Markdown)
Step 5: Save Results & Report
"""

import logging
import time
from datetime import datetime
from typing import Dict, List, Optional

import database
from scraper import scrape_all_products
from keyword_research import research_keywords_for_all, generate_keywords_for_product
from blog_generator import generate_blogs_for_all, generate_blog
from publisher import publish_all_blogs

logger = logging.getLogger(__name__)


def run_full_pipeline(
    max_products: int = 5,
    platforms: List[str] = None,
    use_mock_fallback: bool = True,
    progress_callback=None,
) -> Dict:
    """
    Execute the full SEO blog creation pipeline.

    Args:
        max_products:       Max products to process per source.
        platforms:          List of publish platforms ('markdown', 'wordpress', 'medium').
        use_mock_fallback:  Use mock data if live scraping fails.
        progress_callback:  Optional callable(step: str, pct: int) for UI progress updates.

    Returns:
        Summary dict with counts, timing, and results.
    """
    if platforms is None:
        platforms = ["markdown"]  # safe default — no credentials needed

    def _progress(step: str, pct: int):
        logger.info("[%d%%] %s", pct, step)
        if progress_callback:
            progress_callback(step, pct)

    start_time = time.time()
    summary = {
        "started_at": datetime.now().isoformat(),
        "products": [],
        "keywords": [],
        "blogs": [],
        "published": [],
        "errors": [],
        "stats": {},
    }

    database.init_db()

    # ------------------------------------------------------------------
    # Step 1: Scrape Products
    # ------------------------------------------------------------------
    _progress("Step 1/5 — Scraping products…", 0)
    try:
        products_raw = scrape_all_products(
            max_per_source=max_products,
            use_mock_fallback=use_mock_fallback,
        )
        # Reload from DB to get IDs
        products = database.get_all_products()[-len(products_raw):]
        summary["products"] = products
        _progress(f"✅ Scraped {len(products)} products", 20)
    except Exception as exc:
        logger.error("Scraping failed: %s", exc)
        summary["errors"].append(f"Scraping: {exc}")
        products = database.get_all_products()  # use whatever is in DB

    if not products:
        logger.error("No products available — aborting pipeline.")
        summary["stats"] = {"error": "No products found"}
        return summary

    # ------------------------------------------------------------------
    # Step 2: SEO Keyword Research
    # ------------------------------------------------------------------
    _progress("Step 2/5 — Researching SEO keywords…", 20)
    try:
        keyword_results = research_keywords_for_all(products)
        summary["keywords"] = keyword_results
        _progress(f"✅ Keywords generated for {len(keyword_results)} products", 40)
    except Exception as exc:
        logger.error("Keyword research failed: %s", exc)
        summary["errors"].append(f"Keywords: {exc}")
        # Fallback: generate keywords inline without saving
        keyword_results = []
        for p in products:
            kw = generate_keywords_for_product(p["name"])
            keyword_results.append({"product_id": p["id"], "product_name": p["name"], **kw})

    # ------------------------------------------------------------------
    # Step 3: Generate Blog Posts
    # ------------------------------------------------------------------
    _progress("Step 3/5 — Generating AI blog posts…", 40)
    try:
        # Merge product data with keywords
        products_with_kw = []
        kw_map = {k["product_id"]: k for k in keyword_results}
        for p in products:
            kw = kw_map.get(p["id"], {})
            if not kw:
                kw = generate_keywords_for_product(p["name"])
            products_with_kw.append({**p, **kw})

        blogs = generate_blogs_for_all(products_with_kw)
        summary["blogs"] = blogs
        _progress(f"✅ Generated {len(blogs)} blog posts", 60)
    except Exception as exc:
        logger.error("Blog generation failed: %s", exc)
        summary["errors"].append(f"Blog generation: {exc}")
        blogs = []

    # ------------------------------------------------------------------
    # Step 4: Publish Blogs
    # ------------------------------------------------------------------
    _progress("Step 4/5 — Publishing blogs…", 60)
    try:
        published = publish_all_blogs(blogs)
        summary["published"] = published
        _progress(f"✅ Published {len(published)} blogs", 80)
    except Exception as exc:
        logger.error("Publishing failed: %s", exc)
        summary["errors"].append(f"Publishing: {exc}")
        published = []

    # ------------------------------------------------------------------
    # Step 5: Finalize
    # ------------------------------------------------------------------
    _progress("Step 5/5 — Saving results…", 80)
    duration = time.time() - start_time
    summary["ended_at"] = datetime.now().isoformat()
    summary["duration_seconds"] = round(duration, 2)
    summary["stats"] = {
        "products_scraped": len(summary["products"]),
        "keywords_generated": len(summary["keywords"]),
        "blogs_created": len(summary["blogs"]),
        "blogs_published": len(summary["published"]),
        "duration_seconds": round(duration, 2),
    }
    _progress(f"🎉 Pipeline complete in {duration:.1f}s", 100)
    logger.info("Pipeline summary: %s", summary["stats"])
    return summary


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
    )

    def progress(step, pct):
        print(f"  [{pct:3d}%] {step}")

    result = run_full_pipeline(
        max_products=4,
        platforms=["markdown"],
        use_mock_fallback=True,
        progress_callback=progress,
    )

    print("\n=== PIPELINE SUMMARY ===")
    for k, v in result["stats"].items():
        print(f"  {k}: {v}")

    if result["errors"]:
        print("\nErrors:")
        for e in result["errors"]:
            print(f"  ⚠ {e}")
