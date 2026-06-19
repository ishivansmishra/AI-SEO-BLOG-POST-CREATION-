"""
dashboard.py - Streamlit multi-page dashboard for the SEO Blog Creation Tool.
Run with:  streamlit run dashboard.py
"""

import json
import os
import time
from datetime import datetime
from pathlib import Path

import streamlit as st
import database as database_module

# ---- Page config ----
st.set_page_config(
    page_title="SEO Blog Tool",
    page_icon="📝",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---- CSS ----
st.markdown("""
<style>
.metric-card {
    background: linear-gradient(135deg, #1a73e8, #0d47a1);
    border-radius: 12px;
    padding: 20px;
    color: white;
    text-align: center;
    margin-bottom: 10px;
}
.metric-number { font-size: 2.5rem; font-weight: 700; }
.metric-label  { font-size: 0.9rem; opacity: 0.85; }
.blog-card {
    background: #f8f9fa;
    border-left: 4px solid #1a73e8;
    border-radius: 8px;
    padding: 16px;
    margin-bottom: 12px;
}
.kw-pill {
    display: inline-block;
    background: #e8f0fe;
    color: #1a73e8;
    border-radius: 20px;
    padding: 2px 10px;
    font-size: 0.8rem;
    margin: 2px;
}
</style>
""", unsafe_allow_html=True)

# ---- Lazy imports ----
def _db():
    import database
    database.init_db()
    return database


# ---- Sidebar navigation ----
st.sidebar.image("https://img.icons8.com/fluency/96/blog.png", width=60)
st.sidebar.title("SEO Blog Tool")
st.sidebar.markdown("---")
page = st.sidebar.radio(
    "Navigate",
    ["🏠 Dashboard", "🛒 Products", "🔑 Keywords", "✍️ Blogs", "🚀 Publish", "📊 Analytics", "⚙️ Run Pipeline"],
)
st.sidebar.markdown("---")
st.sidebar.caption("Powered by Gemini AI + Google Trends")

db = _db()

# ============================================================
# 🏠 DASHBOARD
# ============================================================
if page == "🏠 Dashboard":
    st.title("📊 SEO Blog Creation Tool")
    st.caption(f"Live dashboard  ·  {datetime.now().strftime('%B %d, %Y %H:%M')}")

    stats = db.get_stats()

    c1, c2, c3, c4 = st.columns(4)
    for col, label, value, icon in [
        (c1, "Products Scraped",  stats["products"],  "🛒"),
        (c2, "Keywords Found",    stats["keywords"],  "🔑"),
        (c3, "Blogs Created",     stats["blogs"],     "✍️"),
        (c4, "Published",         stats["published"], "🚀"),
    ]:
        with col:
            st.markdown(f"""
            <div class="metric-card">
                <div style="font-size:2rem">{icon}</div>
                <div class="metric-number">{value}</div>
                <div class="metric-label">{label}</div>
            </div>""", unsafe_allow_html=True)

    st.markdown("---")

    col_left, col_right = st.columns(2)

    with col_left:
        st.subheader("📦 Recent Products")
        products = db.get_all_products()[:5]
        if products:
            for p in products:
                st.markdown(f"**{p['name'][:50]}**  \n"
                            f"💰 {p.get('price','N/A')} · ⭐ {p.get('rating','N/A')} · 📝 {p.get('reviews','N/A')} reviews")
                st.caption(p.get("source", ""))
                st.divider()
        else:
            st.info("No products yet. Run the pipeline to get started.")

    with col_right:
        st.subheader("✍️ Recent Blogs")
        blogs = db.get_all_blogs()[:5]
        if blogs:
            for b in blogs:
                with st.expander(b.get("title", "Untitled")[:60]):
                    st.caption(b.get("meta_description", ""))
                    st.write(b.get("content", "")[:300] + "…")
                    if b.get("publish_url"):
                        st.success(f"Published: {b['publish_url']}")
        else:
            st.info("No blogs yet. Run the pipeline to generate content.")

# ============================================================
# 🛒 PRODUCTS
# ============================================================
elif page == "🛒 Products":
    st.title("🛒 Scraped Products")

    col1, col2 = st.columns([1, 4])
    with col1:
        if st.button("🔄 Scrape Now", type="primary", use_container_width=True):
            with st.spinner("Scraping products…"):
                from scraper import scrape_all_products
                prods = scrape_all_products(max_per_source=5, use_mock_fallback=True)
                st.success(f"✅ Scraped {len(prods)} products!")
                time.sleep(0.5)
                st.rerun()

    products = db.get_all_products()
    if products:
        import pandas as pd
        df = pd.DataFrame(products)[["id", "name", "price", "rating", "reviews", "category", "source"]]
        st.dataframe(df, use_container_width=True, height=400)
        st.caption(f"Total: {len(products)} products")
    else:
        st.info("No products found. Click 'Scrape Now' to fetch trending products.")

# ============================================================
# 🔑 KEYWORDS
# ============================================================
elif page == "🔑 Keywords":
    st.title("🔑 SEO Keywords")

    col1, col2 = st.columns([1, 4])
    with col1:
        if st.button("🔍 Research Keywords", type="primary", use_container_width=True):
            products = db.get_all_products()
            if not products:
                st.warning("No products found. Scrape products first.")
            else:
                with st.spinner("Researching keywords…"):
                    from keyword_research import research_keywords_for_all
                    results = research_keywords_for_all(products)
                    st.success(f"✅ Generated keywords for {len(results)} products!")
                    st.rerun()

    keywords = db.get_all_keywords()
    if keywords:
        for kw in keywords:
            with st.container():
                st.markdown(f"**{kw.get('product_name', 'Unknown')}**")
                cols = st.columns(4)
                pills = [
                    ("Primary", kw.get("primary_keyword", "")),
                    ("Secondary", kw.get("secondary_keyword", "")),
                    ("Long-tail", kw.get("long_tail_keyword", "")),
                    ("Semantic", kw.get("semantic_keyword", "")),
                ]
                for col, (label, val) in zip(cols, pills):
                    with col:
                        st.markdown(f"<small>{label}</small>  \n`{val}`", unsafe_allow_html=True)
                st.divider()
    else:
        st.info("No keywords yet. Run keyword research above.")

# ============================================================
# ✍️ BLOGS
# ============================================================
elif page == "✍️ Blogs":
    st.title("✍️ Generated Blog Posts")

    if st.button("✨ Generate Blogs (AI)", type="primary"):
        products = db.get_all_products()
        if not products:
            st.warning("No products found. Scrape products first.")
        else:
            from keyword_research import generate_keywords_for_product
            from blog_generator import generate_blog, generate_blogs_for_all

            products_with_kw = []
            kw_rows = db.get_all_keywords()
            kw_map = {k["product_id"]: k for k in kw_rows}
            for p in products:
                kw = kw_map.get(p["id"]) or generate_keywords_for_product(p["name"])
                products_with_kw.append({**p, **kw})

            progress_bar = st.progress(0)
            status = st.empty()
            blogs = []
            for i, item in enumerate(products_with_kw, 1):
                status.write(f"Generating blog for: {item['name'][:50]}…")
                product = {"id": item["id"], "name": item["name"], "price": item.get("price", "N/A")}
                keywords = {
                    "primary_keyword": item.get("primary_keyword", ""),
                    "secondary_keyword": item.get("secondary_keyword", ""),
                    "long_tail_keyword": item.get("long_tail_keyword", ""),
                    "semantic_keyword": item.get("semantic_keyword", ""),
                }
                blog = generate_blog(product, keywords)
                blog_id = database_module.insert_blog(
                    product_id=product["id"],
                    title=blog["title"],
                    meta_description=blog["meta_description"],
                    content=blog["content"],
                    cta=blog["cta"],
                )
                blog["id"] = blog_id
                blog["product_name"] = product["name"]
                blogs.append(blog)
                progress_bar.progress(i / len(products_with_kw))

            status.success(f"✅ Generated {len(blogs)} blog posts!")

    # lazy import for inline usage
    import database as database_module

    all_blogs = database_module.get_all_blogs()
    if all_blogs:
        for b in all_blogs:
            with st.expander(f"📝 {b.get('title', 'Untitled')[:70]}"):
                st.markdown(f"**Meta Description:** {b.get('meta_description','')}")
                st.markdown("---")
                st.write(b.get("content", ""))
                st.markdown(f"> **CTA:** {b.get('cta', '')}")
                if b.get("publish_url"):
                    st.success(f"🔗 Published: [{b['publish_url']}]({b['publish_url']})")
                else:
                    st.warning("Not published yet")
    else:
        st.info("No blogs generated yet.")

# ============================================================
# 🚀 PUBLISH
# ============================================================
elif page == "🚀 Publish":
    st.title("🚀 Publish Blog Posts")

    st.markdown("### Platform Configuration")

    st.markdown("### ⚡ Free Platforms (No Credentials Needed)")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**📄 Markdown Export**")
        st.success("✅ Always available — no setup needed")
    with col2:
        st.markdown("**✈️ Telegraph (telegra.ph)**")
        st.success("✅ Zero signup, zero API key — works instantly!")
        use_telegraph = st.checkbox("Publish to Telegraph", value=True)

    st.markdown("### 🔑 Platforms Requiring API Key")
    col3, col4, col5 = st.columns(3)
    with col3:
        st.markdown("**🟣 Dev.to**")
        st.caption("Free key at dev.to/settings/extensions")
        devto_key = st.text_input("DEVTO_API_KEY", type="password", value=os.getenv("DEVTO_API_KEY", ""))
    with col4:
        st.markdown("**📰 WordPress**")
        wp_url = st.text_input("WP_URL", value=os.getenv("WP_URL", ""), placeholder="https://yoursite.wordpress.com")
        wp_user = st.text_input("WP_USERNAME", value=os.getenv("WP_USERNAME", ""))
        wp_pass = st.text_input("WP_PASSWORD", type="password")
    with col5:
        st.markdown("**📗 Medium**")
        medium_token = st.text_input("MEDIUM_TOKEN", type="password", value=os.getenv("MEDIUM_TOKEN", ""))

    platforms = ["markdown"]
    if use_telegraph:
        platforms.append("telegraph")
    if devto_key:
        platforms.append("devto")
        os.environ["DEVTO_API_KEY"] = devto_key
    if wp_url and wp_user and wp_pass:
        platforms.append("wordpress")
        os.environ["WP_URL"] = wp_url
        os.environ["WP_USERNAME"] = wp_user
        os.environ["WP_PASSWORD"] = wp_pass
    if medium_token:
        platforms.append("medium")
        os.environ["MEDIUM_TOKEN"] = medium_token

    st.markdown(f"**Active platforms:** {', '.join(platforms)}")

    if st.button("🚀 Publish All Blogs", type="primary"):
        import database as db2
        from publisher import publish_all_blogs
        blogs = db2.get_all_blogs()
        unpublished = [b for b in blogs if not b.get("publish_url")]
        if not unpublished:
            st.warning("All blogs already published or no blogs found.")
        else:
            with st.spinner(f"Publishing {len(unpublished)} blogs…"):
                results = publish_all_blogs(unpublished)
                st.success(f"✅ Published {len(results)} blogs!")
                for r in results:
                    for platform, url in (r.get("publish_results") or {}).items():
                        if url:
                            st.write(f"• [{r['title'][:50]}]({url}) → {platform}")

# ============================================================
# 📊 ANALYTICS
# ============================================================
elif page == "📊 Analytics":
    st.title("📊 Analytics")
    try:
        import pandas as pd
        import plotly.express as px

        stats = db.get_stats()

        st.subheader("Pipeline Overview")
        df_stats = pd.DataFrame([
            {"Stage": "Products", "Count": stats["products"]},
            {"Stage": "Keywords", "Count": stats["keywords"]},
            {"Stage": "Blogs Created", "Count": stats["blogs"]},
            {"Stage": "Published", "Count": stats["published"]},
        ])
        fig = px.bar(
            df_stats, x="Stage", y="Count",
            color="Stage",
            color_discrete_sequence=["#1a73e8", "#34a853", "#fbbc04", "#ea4335"],
            title="SEO Blog Tool Pipeline Stats",
        )
        st.plotly_chart(fig, use_container_width=True)

        products = db.get_all_products()
        if products:
            st.subheader("Products by Source")
            df_prod = pd.DataFrame(products)
            if "source" in df_prod.columns:
                source_counts = df_prod["source"].value_counts().reset_index()
                source_counts.columns = ["Source", "Count"]
                fig2 = px.pie(source_counts, values="Count", names="Source", title="Products by Source")
                st.plotly_chart(fig2, use_container_width=True)

    except ImportError:
        st.info("Install plotly for charts: `pip install plotly`")
        st.json(db.get_stats())

# ============================================================
# ⚙️ RUN PIPELINE
# ============================================================
elif page == "⚙️ Run Pipeline":
    st.title("⚙️ Run Full Pipeline")
    st.markdown("Execute the complete SEO blog creation workflow in one click.")

    with st.form("pipeline_form"):
        max_products = st.slider("Max products per source", 1, 20, 5)
        platforms = st.multiselect("Publish to", ["markdown","Telegraph","DEV", "wordpress", "medium"], default=["markdown"])
        use_mock = st.checkbox("Use mock data if scraping fails", value=True)
        submitted = st.form_submit_button("🚀 Run Full Pipeline", type="primary")

    if submitted:
        from workflow import run_full_pipeline
        from report_generator import generate_report

        progress_bar = st.progress(0)
        status_area = st.empty()

        def cb(step, pct):
            progress_bar.progress(pct / 100)
            status_area.info(step)

        with st.spinner("Running pipeline…"):
            summary = run_full_pipeline(
                max_products=max_products,
                platforms=platforms or ["markdown"],
                use_mock_fallback=use_mock,
                progress_callback=cb,
            )

        progress_bar.progress(1.0)
        status_area.success("🎉 Pipeline complete!")

        stats = summary.get("stats", {})
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Products", stats.get("products_scraped", 0))
        c2.metric("Keywords", stats.get("keywords_generated", 0))
        c3.metric("Blogs", stats.get("blogs_created", 0))
        c4.metric("Published", stats.get("blogs_published", 0))
        st.info(f"⏱ Duration: {stats.get('duration_seconds', 0):.1f}s")

        if st.button("📊 Generate PDF Report"):
            with st.spinner("Generating report…"):
                report_path = generate_report(summary)
            if report_path and Path(report_path).exists():
                with open(report_path, "rb") as f:
                    st.download_button("⬇️ Download Report", f, file_name="seo_report.pdf", mime="application/pdf")
