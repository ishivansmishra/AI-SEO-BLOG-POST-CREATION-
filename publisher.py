"""
publisher.py - Publish generated blog posts to:
  1. WordPress (XML-RPC API)
  2. Medium (Integration Token API)
  3. Local Markdown export (always available, no credentials needed)
"""

import logging
import os
import re
import xmlrpc.client
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional

import requests

import database

logger = logging.getLogger(__name__)

BLOGS_DIR = Path("blogs")
BLOGS_DIR.mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# Markdown Export (always works — no credentials required)
# ---------------------------------------------------------------------------

def export_markdown(blog: Dict) -> str:
    """
    Export a blog post as a local Markdown (.md) file.
    Returns the file path.
    """
    safe_title = re.sub(r"[^\w\s-]", "", blog.get("title", "untitled"))
    safe_title = re.sub(r"\s+", "-", safe_title).lower()[:60]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = BLOGS_DIR / f"{timestamp}_{safe_title}.md"

    md_content = f"""---
title: "{blog.get('title', '')}"
meta_description: "{blog.get('meta_description', '')}"
date: {datetime.now().strftime('%Y-%m-%d')}
product: "{blog.get('product_name', '')}"
---

# {blog.get('title', '')}

> {blog.get('meta_description', '')}

{blog.get('content', '')}

---

**{blog.get('cta', '')}**
"""
    filename.write_text(md_content, encoding="utf-8")
    logger.info("Markdown exported: %s", filename)
    return str(filename)


# ---------------------------------------------------------------------------
# WordPress XML-RPC Publisher
# ---------------------------------------------------------------------------

def publish_wordpress(blog: Dict) -> Optional[str]:
    """
    Publish a blog post to WordPress via XML-RPC.
    Reads credentials from environment variables:
      WP_URL       - e.g. https://yoursite.wordpress.com
      WP_USERNAME  - WordPress username
      WP_PASSWORD  - WordPress application password
    Returns the published post URL or None on failure.
    """
    wp_url = os.getenv("WP_URL", "").rstrip("/")
    wp_user = os.getenv("WP_USERNAME", "")
    wp_pass = os.getenv("WP_PASSWORD", "")

    if not all([wp_url, wp_user, wp_pass]):
        logger.warning("WordPress credentials not configured (WP_URL, WP_USERNAME, WP_PASSWORD).")
        return None

    xmlrpc_url = f"{wp_url}/xmlrpc.php"

    try:
        server = xmlrpc.client.ServerProxy(xmlrpc_url)

        full_content = (
            f"{blog.get('content', '')}\n\n"
            f"<p><em>{blog.get('cta', '')}</em></p>"
        )

        post = {
            "post_title": blog.get("title", ""),
            "post_content": full_content,
            "post_status": "publish",
            "post_type": "post",
            "mt_excerpt": blog.get("meta_description", ""),
        }

        post_id = server.wp.newPost(0, wp_user, wp_pass, post)
        post_url = f"{wp_url}/?p={post_id}"
        logger.info("Published to WordPress: %s (post_id=%s)", post_url, post_id)
        return post_url

    except Exception as exc:
        logger.error("WordPress publish failed: %s", exc)
        return None


# ---------------------------------------------------------------------------
# Medium API Publisher
# ---------------------------------------------------------------------------

def publish_medium(blog: Dict) -> Optional[str]:
    """
    Publish a blog post to Medium using the Integration Token API.
    Reads credentials from environment variables:
      MEDIUM_TOKEN  - Medium Integration Token
    Returns the published post URL or None on failure.
    """
    medium_token = os.getenv("MEDIUM_TOKEN", "")
    if not medium_token:
        logger.warning("MEDIUM_TOKEN not configured.")
        return None

    try:
        # Get author user ID
        me_resp = requests.get(
            "https://api.medium.com/v1/me",
            headers={"Authorization": f"Bearer {medium_token}"},
            timeout=10,
        )
        me_resp.raise_for_status()
        user_id = me_resp.json()["data"]["id"]

        full_content = (
            f"# {blog.get('title', '')}\n\n"
            f"{blog.get('content', '')}\n\n"
            f"---\n\n"
            f"*{blog.get('cta', '')}*"
        )

        payload = {
            "title": blog.get("title", ""),
            "contentFormat": "markdown",
            "content": full_content,
            "tags": ["product-review", "seo", "shopping"],
            "publishStatus": "public",
        }

        post_resp = requests.post(
            f"https://api.medium.com/v1/users/{user_id}/posts",
            json=payload,
            headers={
                "Authorization": f"Bearer {medium_token}",
                "Content-Type": "application/json",
            },
            timeout=15,
        )
        post_resp.raise_for_status()
        url = post_resp.json()["data"]["url"]
        logger.info("Published to Medium: %s", url)
        return url

    except Exception as exc:
        logger.error("Medium publish failed: %s", exc)
        return None


# ---------------------------------------------------------------------------
# Unified publish function
# ---------------------------------------------------------------------------

def publish_blog(blog: Dict, platforms: list = None) -> Dict:
    """
    Publish a blog post to all configured platforms.
    Always exports Markdown locally.
    Returns dict of platform -> URL.
    """
    if platforms is None:
        platforms = ["markdown", "telegraph", "wordpress", "medium", "devto"]

    results: Dict[str, Optional[str]] = {}
    blog_id = blog.get("id")

    for platform in platforms:
        url = None
        try:
            if platform == "markdown":
                url = export_markdown(blog)
                results["markdown"] = url

            elif platform == "wordpress":
                url = publish_wordpress(blog)
                results["wordpress"] = url

            elif platform == "medium":
                url = publish_medium(blog)
                results["medium"] = url

            elif platform == "telegraph":
                url = publish_telegraph(blog)
                results["telegraph"] = url

            elif platform == "devto":
                url = publish_devto(blog)
                results["devto"] = url

        except Exception as exc:
            logger.error("Platform '%s' publish error: %s", platform, exc)
            results[platform] = None

        # Update DB with first successful external URL
        if url and platform != "markdown" and blog_id:
            database.update_blog_publish(blog_id, url, platform)

    # Always record markdown path in DB
    if blog_id and results.get("markdown"):
        database.update_blog_publish(blog_id, results["markdown"], "markdown")

    return results


def publish_all_blogs(blogs: list) -> list:
    """
    Publish a list of blogs to all configured platforms.
    Returns list of {blog_id, title, publish_results} dicts.
    """
    published = []
    for blog in blogs:
        results = publish_blog(blog)
        published.append({
            "blog_id": blog.get("id"),
            "title": blog.get("title", ""),
            "publish_results": results,
        })
        logger.info("Published blog '%s': %s", blog.get("title", ""), results)
    return published


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    test_blog = {
        "id": 1,
        "title": "Best Wireless Earbuds 2024 — Anker Soundcore Life P3 Review",
        "meta_description": "Looking for the best noise cancelling earbuds? Read our review of the Anker Soundcore Life P3.",
        "content": (
            "The Anker Soundcore Life P3 redefines what budget wireless earbuds can achieve. "
            "As one of the best noise cancelling earbuds available under $60, it packs ANC, "
            "transparency mode, and a stunning 35-hour total battery life into a sleek, "
            "ergonomic design.\n\nThese true wireless earbuds deliver crisp highs and punchy "
            "bass that music lovers will appreciate. The companion app lets you fine-tune the "
            "EQ and customize touch controls — a rare feature at this price point.\n\nWhether "
            "you're commuting, working from home, or hitting the gym, the Soundcore Life P3 "
            "adapts to your environment seamlessly. It's a no-brainer upgrade for anyone "
            "craving premium sound without the premium price tag."
        ),
        "cta": "Grab the Anker Soundcore Life P3 today — check the latest price on Amazon!",
        "product_name": "Anker Soundcore Life P3",
    }
    res = publish_blog(test_blog, platforms=["markdown"])
    print(res)


# ---------------------------------------------------------------------------
# Telegraph Publisher (telegra.ph) — Zero signup, zero credentials needed
# ---------------------------------------------------------------------------

def publish_telegraph(blog: Dict) -> Optional[str]:
    """
    Publish a blog post to Telegraph (telegra.ph).
    No account, no API key, no signup required.
    Returns the public Telegraph URL.
    """
    try:
        # Step 1: Create an anonymous Telegraph account (one-time per session)
        account_resp = requests.post(
            "https://api.telegra.ph/createAccount",
            json={
                "short_name": "SEOBlogTool",
                "author_name": "SEO Blog Tool",
                "author_url": "https://telegra.ph",
            },
            timeout=10,
        )
        account_data = account_resp.json()
        if not account_data.get("ok"):
            logger.error("Telegraph createAccount failed: %s", account_data)
            return None

        access_token = account_data["result"]["access_token"]

        # Step 2: Build content as Telegraph nodes
        content_text = blog.get("content", "")
        cta_text = blog.get("cta", "")
        meta = blog.get("meta_description", "")

        # Telegraph content is a list of Node objects
        nodes = []

        # Meta as italic intro
        if meta:
            nodes.append({"tag": "p", "children": [{"tag": "em", "children": [meta]}]})

        # Body paragraphs
        for para in content_text.split("\n\n"):
            para = para.strip()
            if para:
                # Handle **bold** markdown → strip for simplicity
                para = para.replace("**", "")
                nodes.append({"tag": "p", "children": [para]})

        # CTA as bold
        if cta_text:
            nodes.append({"tag": "p", "children": [
                {"tag": "strong", "children": [cta_text.replace("👉", "").strip()]}
            ]})

        # Step 3: Create the page
        title = blog.get("title", "SEO Blog Post")[:256]
        page_resp = requests.post(
            "https://api.telegra.ph/createPage",
            json={
                "access_token": access_token,
                "title": title,
                "author_name": "SEO Blog Tool",
                "content": nodes,
                "return_content": False,
            },
            timeout=10,
        )
        page_data = page_resp.json()
        if not page_data.get("ok"):
            logger.error("Telegraph createPage failed: %s", page_data)
            return None

        url = page_data["result"]["url"]
        logger.info("Published to Telegraph: %s", url)
        return url

    except Exception as exc:
        logger.error("Telegraph publish failed: %s", exc)
        return None


# ---------------------------------------------------------------------------
# Dev.to Publisher — Free API key from dev.to/settings/extensions
# ---------------------------------------------------------------------------

def publish_devto(blog: Dict) -> Optional[str]:
    """
    Publish a blog post to Dev.to.
    Requires DEVTO_API_KEY environment variable.
    Get free key at: https://dev.to/settings/extensions
    Returns the published post URL or None on failure.
    """
    devto_key = os.getenv("DEVTO_API_KEY", "")
    if not devto_key:
        logger.warning("DEVTO_API_KEY not configured. Get it free at https://dev.to/settings/extensions")
        return None

    try:
        content = blog.get("content", "")
        cta = blog.get("cta", "")
        meta = blog.get("meta_description", "")

        # Build full markdown body
        body = f"> {meta}\n\n{content}\n\n---\n\n**{cta}**"

        payload = {
            "article": {
                "title": blog.get("title", "SEO Blog Post"),
                "body_markdown": body,
                "published": True,
                "tags": ["productivity", "beginners", "review"],
                "description": meta[:155],
            }
        }

        resp = requests.post(
            "https://dev.to/api/articles",
            json=payload,
            headers={
                "api-key": devto_key,
                "Content-Type": "application/json",
            },
            timeout=15,
        )
        resp.raise_for_status()
        url = resp.json().get("url", "")
        logger.info("Published to Dev.to: %s", url)
        return url

    except Exception as exc:
        logger.error("Dev.to publish failed: %s", exc)
        return None
