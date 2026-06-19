"""
report_generator.py - Generate a PDF workflow report using ReportLab.
"""

import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List

logger = logging.getLogger(__name__)

REPORTS_DIR = Path("reports")
REPORTS_DIR.mkdir(exist_ok=True)


def generate_report(summary: Dict = None) -> str:
    """
    Generate a PDF report summarizing the pipeline run.
    Returns the path to the generated PDF.
    """
    try:
        from reportlab.lib import colors
        from reportlab.lib.enums import TA_CENTER, TA_LEFT
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.lib.units import cm
        from reportlab.platypus import (
            HRFlowable,
            Paragraph,
            SimpleDocTemplate,
            Spacer,
            Table,
            TableStyle,
        )
    except ImportError:
        logger.error("ReportLab not installed. Run: pip install reportlab")
        return ""

    import database

    if summary is None:
        summary = {}

    stats = summary.get("stats", {})
    products = summary.get("products", database.get_all_products())
    keywords = summary.get("keywords", database.get_all_keywords())
    blogs = summary.get("blogs", database.get_all_blogs())
    published = summary.get("published", [])

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    pdf_path = REPORTS_DIR / f"report_{timestamp}.pdf"

    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
    )

    styles = getSampleStyleSheet()
    story = []

    # ---- Styles ----
    h1 = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=22, spaceAfter=6, textColor=colors.HexColor("#1a73e8"))
    h2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=14, spaceAfter=4, textColor=colors.HexColor("#333333"))
    body = ParagraphStyle("Body", parent=styles["Normal"], fontSize=10, spaceAfter=4, leading=14)
    meta = ParagraphStyle("Meta", parent=styles["Normal"], fontSize=9, textColor=colors.grey)
    tag_style = ParagraphStyle("Tag", parent=styles["Normal"], fontSize=9, textColor=colors.HexColor("#1a73e8"))

    def hr():
        return HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#dddddd"), spaceAfter=8)

    def sp(h=8):
        return Spacer(1, h)

    # ---- Title Page ----
    story.append(sp(20))
    story.append(Paragraph("📊 SEO Blog Creation Tool", h1))
    story.append(Paragraph("Automated Pipeline Report", h2))
    story.append(sp(4))
    story.append(Paragraph(f"Generated: {datetime.now().strftime('%B %d, %Y at %H:%M')}", meta))
    story.append(hr())

    # ---- Executive Summary ----
    story.append(Paragraph("Executive Summary", h2))

    summary_data = [
        ["Metric", "Value"],
        ["Products Scraped", str(stats.get("products_scraped", len(products)))],
        ["Keywords Generated", str(stats.get("keywords_generated", len(keywords)))],
        ["Blog Posts Created", str(stats.get("blogs_created", len(blogs)))],
        ["Blog Posts Published", str(stats.get("blogs_published", len(published)))],
        ["Pipeline Duration", f"{stats.get('duration_seconds', 0):.1f} seconds"],
        ["Run Started", summary.get("started_at", "N/A")[:19].replace("T", " ")],
    ]

    t = Table(summary_data, colWidths=[8 * cm, 8 * cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a73e8")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 10),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#f8f9fa"), colors.white]),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#dee2e6")),
        ("PADDING", (0, 0), (-1, -1), 6),
        ("FONTNAME", (0, 1), (0, -1), "Helvetica-Bold"),
    ]))
    story.append(t)
    story.append(sp(12))

    # ---- Products Scraped ----
    story.append(hr())
    story.append(Paragraph("1. Products Scraped", h2))
    if products:
        prod_data = [["#", "Product Name", "Price", "Rating", "Source"]]
        for i, p in enumerate(products[:15], 1):
            name = (p.get("name") or "")[:45]
            prod_data.append([
                str(i),
                name,
                p.get("price", "N/A"),
                p.get("rating", "N/A"),
                p.get("source", "N/A"),
            ])
        pt = Table(prod_data, colWidths=[0.8*cm, 9*cm, 2.5*cm, 2*cm, 2.5*cm])
        pt.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#343a40")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#f8f9fa"), colors.white]),
            ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#dee2e6")),
            ("PADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(pt)
    else:
        story.append(Paragraph("No products scraped in this run.", body))
    story.append(sp(12))

    # ---- Keywords ----
    story.append(hr())
    story.append(Paragraph("2. SEO Keywords Generated", h2))
    if keywords:
        kw_data = [["Product", "Primary", "Secondary", "Long-tail"]]
        for kw in keywords[:12]:
            kw_data.append([
                (kw.get("product_name") or "")[:20],
                (kw.get("primary_keyword") or "")[:22],
                (kw.get("secondary_keyword") or "")[:22],
                (kw.get("long_tail_keyword") or "")[:25],
            ])
        kt = Table(kw_data, colWidths=[4*cm, 4.5*cm, 4.5*cm, 4.5*cm])
        kt.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#198754")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#f0fff4"), colors.white]),
            ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#dee2e6")),
            ("PADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(kt)
    else:
        story.append(Paragraph("No keywords generated in this run.", body))
    story.append(sp(12))

    # ---- Blogs ----
    story.append(hr())
    story.append(Paragraph("3. Generated Blog Posts", h2))
    blog_list = blogs if isinstance(blogs[0] if blogs else None, dict) else database.get_all_blogs()
    for i, b in enumerate(blog_list[:10], 1):
        story.append(Paragraph(f"{i}. {b.get('title', 'Untitled')}", ParagraphStyle(
            "BTitle", parent=styles["Normal"], fontSize=10, fontName="Helvetica-Bold", spaceAfter=2
        )))
        story.append(Paragraph(b.get("meta_description", "")[:120] + "…", meta))
        content_preview = (b.get("content") or "")[:180].replace("\n", " ") + "…"
        story.append(Paragraph(content_preview, body))
        if b.get("publish_url"):
            story.append(Paragraph(f"📎 Published at: {b['publish_url']}", tag_style))
        story.append(sp(6))

    # ---- Publishing Results ----
    story.append(hr())
    story.append(Paragraph("4. Publishing Results", h2))
    if published:
        for item in published:
            story.append(Paragraph(f"• {item.get('title', '')[:60]}", body))
            for platform, url in (item.get("publish_results") or {}).items():
                if url:
                    story.append(Paragraph(f"  └─ {platform}: {url}", tag_style))
    else:
        # Pull from DB
        db_blogs = database.get_all_blogs()
        pub_blogs = [b for b in db_blogs if b.get("publish_url")]
        if pub_blogs:
            for b in pub_blogs[:10]:
                story.append(Paragraph(f"• {b.get('title', '')[:60]}", body))
                story.append(Paragraph(f"  └─ {b.get('platform', 'N/A')}: {b.get('publish_url', '')}", tag_style))
        else:
            story.append(Paragraph("No blogs published externally (Markdown exports available in /blogs/).", body))

    # ---- Footer ----
    story.append(sp(20))
    story.append(hr())
    story.append(Paragraph(
        "SEO Blog Creation Tool — Automated Report  •  Powered by Gemini AI & Google Trends",
        ParagraphStyle("Footer", parent=styles["Normal"], fontSize=8, textColor=colors.grey, alignment=TA_CENTER),
    ))

    doc.build(story)
    logger.info("Report generated: %s", pdf_path)
    return str(pdf_path)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    import database as db
    db.init_db()
    path = generate_report()
    print(f"Report saved: {path}")
