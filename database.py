"""
database.py - SQLite database setup and connection management
"""

import sqlite3
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

DB_PATH = Path("data/seo_blog.db")


def get_connection():
    """Get a database connection with row factory."""
    DB_PATH.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    """Initialize database schema."""
    conn = get_connection()
    try:
        cur = conn.cursor()

        cur.executescript("""
            CREATE TABLE IF NOT EXISTS products (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT NOT NULL,
                price       TEXT,
                rating      TEXT,
                reviews     TEXT,
                url         TEXT,
                category    TEXT,
                source      TEXT,
                scraped_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS keywords (
                id                  INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id          INTEGER REFERENCES products(id),
                primary_keyword     TEXT,
                secondary_keyword   TEXT,
                long_tail_keyword   TEXT,
                semantic_keyword    TEXT,
                created_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS blogs (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id      INTEGER REFERENCES products(id),
                title           TEXT,
                meta_description TEXT,
                content         TEXT,
                cta             TEXT,
                publish_url     TEXT,
                platform        TEXT,
                published_at    TIMESTAMP,
                created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS workflow_runs (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                status      TEXT,
                products_scraped INTEGER DEFAULT 0,
                keywords_generated INTEGER DEFAULT 0,
                blogs_created INTEGER DEFAULT 0,
                blogs_published INTEGER DEFAULT 0,
                duration_seconds REAL,
                started_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                ended_at    TIMESTAMP
            );
        """)
        conn.commit()
        logger.info("Database initialized at %s", DB_PATH)
    finally:
        conn.close()


def insert_product(name, price, rating, reviews, url, category="", source=""):
    """Insert a product and return its ID."""
    conn = get_connection()
    try:
        cur = conn.execute(
            "INSERT INTO products (name, price, rating, reviews, url, category, source) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (name, price, rating, reviews, url, category, source),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def insert_keywords(product_id, primary_kw, secondary_kw, long_tail_kw, semantic_kw):
    """Insert keywords for a product."""
    conn = get_connection()
    try:
        cur = conn.execute(
            "INSERT INTO keywords (product_id, primary_keyword, secondary_keyword, "
            "long_tail_keyword, semantic_keyword) VALUES (?, ?, ?, ?, ?)",
            (product_id, primary_kw, secondary_kw, long_tail_kw, semantic_kw),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def insert_blog(product_id, title, meta_description, content, cta):
    """Insert a generated blog post."""
    conn = get_connection()
    try:
        cur = conn.execute(
            "INSERT INTO blogs (product_id, title, meta_description, content, cta) "
            "VALUES (?, ?, ?, ?, ?)",
            (product_id, title, meta_description, content, cta),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def update_blog_publish(blog_id, publish_url, platform):
    """Update blog with publish URL and platform."""
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE blogs SET publish_url=?, platform=?, published_at=CURRENT_TIMESTAMP "
            "WHERE id=?",
            (publish_url, platform, blog_id),
        )
        conn.commit()
    finally:
        conn.close()


def get_all_products():
    conn = get_connection()
    try:
        return [dict(r) for r in conn.execute("SELECT * FROM products ORDER BY id DESC").fetchall()]
    finally:
        conn.close()


def get_all_keywords():
    conn = get_connection()
    try:
        return [dict(r) for r in conn.execute(
            "SELECT k.*, p.name as product_name FROM keywords k "
            "JOIN products p ON p.id=k.product_id ORDER BY k.id DESC"
        ).fetchall()]
    finally:
        conn.close()


def get_all_blogs():
    conn = get_connection()
    try:
        return [dict(r) for r in conn.execute(
            "SELECT b.*, p.name as product_name FROM blogs b "
            "JOIN products p ON p.id=b.product_id ORDER BY b.id DESC"
        ).fetchall()]
    finally:
        conn.close()


def get_stats():
    conn = get_connection()
    try:
        stats = {}
        stats["products"] = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        stats["keywords"] = conn.execute("SELECT COUNT(*) FROM keywords").fetchone()[0]
        stats["blogs"] = conn.execute("SELECT COUNT(*) FROM blogs").fetchone()[0]
        stats["published"] = conn.execute(
            "SELECT COUNT(*) FROM blogs WHERE publish_url IS NOT NULL"
        ).fetchone()[0]
        return stats
    finally:
        conn.close()
