"""
blog_generator.py - Generate SEO-optimized blog posts using Gemini API.
Falls back to a template-based generator when no API key is configured.
"""

import json
import logging
import os
import time
from typing import Dict, Optional

import requests

import database

logger = logging.getLogger(__name__)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = "gemini-2.0-flash"
GEMINI_URL = (
    f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
)


# ---------------------------------------------------------------------------
# Gemini call
# ---------------------------------------------------------------------------

def _call_gemini(prompt: str, retries: int = 3) -> Optional[str]:
    """Call Gemini API and return the text response."""
    if not GEMINI_API_KEY:
        logger.warning("GEMINI_API_KEY not set — skipping Gemini call.")
        return None

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.7, "maxOutputTokens": 1024},
    }
    headers = {"Content-Type": "application/json"}

    for attempt in range(1, retries + 1):
        try:
            resp = requests.post(
                f"{GEMINI_URL}?key={GEMINI_API_KEY}",
                json=payload,
                headers=headers,
                timeout=30,
            )
            if resp.status_code == 200:
                data = resp.json()
                return data["candidates"][0]["content"]["parts"][0]["text"]
            logger.warning("Gemini HTTP %s (attempt %d): %s", resp.status_code, attempt, resp.text[:200])
        except Exception as exc:
            logger.warning("Gemini request error (attempt %d): %s", attempt, exc)
        time.sleep(2 ** attempt)
    return None


# ---------------------------------------------------------------------------
# Prompt builder
# ---------------------------------------------------------------------------

BLOG_PROMPT = """
You are an expert SEO content writer. Write a 150-200 word SEO-optimized blog article about the product below.

Product: {product_name}
Price: {price}

SEO Keywords to include naturally (do NOT stuff them):
- Primary: {primary_keyword}
- Secondary: {secondary_keyword}
- Long-tail: {long_tail_keyword}
- Semantic: {semantic_keyword}

Requirements:
1. Compelling title with the primary keyword
2. 150-200 word blog body — human-sounding, engaging, not robotic
3. Naturally include ALL 4 keywords at least once
4. Include a short Call-To-Action at the end
5. Write a 140-160 character meta description

Respond ONLY with valid JSON matching this schema (no markdown fences):
{{
  "title": "...",
  "meta_description": "...",
  "content": "...",
  "cta": "..."
}}
"""


# ---------------------------------------------------------------------------
# Template fallback
# ---------------------------------------------------------------------------

def _template_blog(product_name: str, price: str, keywords: Dict) -> Dict:
    """
    Rule-based blog template used when Gemini is unavailable.
    Still produces sensible, keyword-rich copy.
    """
    pk = keywords["primary_keyword"]
    sk = keywords["secondary_keyword"]
    lt = keywords["long_tail_keyword"]
    sem = keywords["semantic_keyword"]

    title = f"Top Pick: {pk.title()} — {product_name} Reviewed"
    meta = (
        f"Looking for the {pk}? Our review of {product_name} covers performance, "
        f"value, and why it's a must-buy. Read now."
    )[:158]

    content = (
        f"If you've been searching for the {pk}, look no further than the **{product_name}**. "
        f"Priced at {price}, this {sk} delivers impressive performance that rivals products "
        f"costing far more.\n\n"
        f"Whether you need the {lt} or simply want a reliable {sem}, this product checks "
        f"every box. Its sleek design, intuitive controls, and excellent build quality make "
        f"it a standout choice in 2024.\n\n"
        f"Users consistently praise its battery life, comfort, and seamless connectivity. "
        f"It's the kind of product that just works — right out of the box. Independent "
        f"reviewers have rated it among the top options in its category for good reason.\n\n"
        f"For anyone seeking a premium experience without breaking the bank, the "
        f"{product_name} is an easy recommendation."
    )

    cta = (
        f"Ready to upgrade? 👉 Grab the {product_name} today and experience the difference. "
        f"Click the link to check the latest price and availability."
    )

    return {
        "title": title,
        "meta_description": meta,
        "content": content,
        "cta": cta,
    }


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate_blog(product: Dict, keywords: Dict) -> Dict:
    """
    Generate a blog post for a product.
    Tries Gemini first; falls back to template generator.
    Returns blog dict with title, meta_description, content, cta.
    """
    product_name = product.get("name", "Unknown Product")
    price = product.get("price", "N/A")

    prompt = BLOG_PROMPT.format(
        product_name=product_name,
        price=price,
        primary_keyword=keywords.get("primary_keyword", ""),
        secondary_keyword=keywords.get("secondary_keyword", ""),
        long_tail_keyword=keywords.get("long_tail_keyword", ""),
        semantic_keyword=keywords.get("semantic_keyword", ""),
    )

    gemini_text = _call_gemini(prompt)
    if gemini_text:
        try:
            # Strip accidental markdown code fences
            cleaned = gemini_text.strip().strip("```json").strip("```").strip()
            blog = json.loads(cleaned)
            # Validate required fields
            for field in ("title", "meta_description", "content", "cta"):
                if field not in blog:
                    raise ValueError(f"Missing field: {field}")
            logger.info("Gemini blog generated for '%s'", product_name)
            return blog
        except (json.JSONDecodeError, ValueError) as exc:
            logger.warning("Failed to parse Gemini response: %s — using template fallback.", exc)

    logger.info("Using template blog for '%s'", product_name)
    return _template_blog(product_name, price, keywords)


def generate_blogs_for_all(products_with_keywords: list) -> list:
    """
    Generate and save blog posts for all product+keyword pairs.
    products_with_keywords: list of dicts with product fields + keyword fields.
    """
    blogs = []
    for item in products_with_keywords:
        product = {
            "id": item.get("product_id") or item.get("id"),
            "name": item.get("name") or item.get("product_name"),
            "price": item.get("price", "N/A"),
        }
        keywords = {
            "primary_keyword": item.get("primary_keyword", ""),
            "secondary_keyword": item.get("secondary_keyword", ""),
            "long_tail_keyword": item.get("long_tail_keyword", ""),
            "semantic_keyword": item.get("semantic_keyword", ""),
        }

        try:
            blog = generate_blog(product, keywords)
            blog_id = database.insert_blog(
                product_id=product["id"],
                title=blog["title"],
                meta_description=blog["meta_description"],
                content=blog["content"],
                cta=blog["cta"],
            )
            blog["id"] = blog_id
            blog["product_id"] = product["id"]
            blog["product_name"] = product["name"]
            blogs.append(blog)
            logger.info("Blog saved (id=%s) for product '%s'", blog_id, product["name"])
        except Exception as exc:
            logger.error("Blog generation failed for '%s': %s", product.get("name"), exc)

        time.sleep(1)  # avoid rate-limiting Gemini free tier

    return blogs


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    import database as db
    db.init_db()

    # Quick test with a single product + keyword set
    test_product = {
        "id": 1,
        "name": "Anker Soundcore Life P3 Noise Cancelling Earbuds",
        "price": "$55.99",
    }
    test_keywords = {
        "primary_keyword": "best noise cancelling earbuds",
        "secondary_keyword": "wireless bluetooth earbuds",
        "long_tail_keyword": "best noise cancelling earbuds under 60 dollars",
        "semantic_keyword": "true wireless earbuds with anc",
    }
    result = generate_blog(test_product, test_keywords)
    print(json.dumps(result, indent=2))
