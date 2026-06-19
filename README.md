# 📝 SEO Blog Creation Tool

An AI-powered, fully automated pipeline that scrapes trending e-commerce products, researches SEO keywords, generates blog posts with Gemini AI, publishes them, and produces a PDF report — all for free.

---

## 🚀 Features

| Feature | Details |
|---|---|
| **Product Scraping** | Amazon Best Sellers & eBay Deals (with mock fallback) |
| **SEO Research** | Google Autocomplete + Google Trends (pytrends) |
| **AI Blog Generation** | Gemini 2.0 Flash (free tier) with template fallback |
| **Publishing** | WordPress XML-RPC · Medium API · Local Markdown |
| **Dashboard** | Streamlit multi-page UI |
| **API** | FastAPI REST backend |
| **Reporting** | Auto-generated PDF via ReportLab |
| **Storage** | SQLite database (zero-config) |
| **Deployment** | Docker-ready |

---

## 🗂️ Project Structure

```
seo-blog-tool/
├── app.py                 # FastAPI REST backend
├── dashboard.py           # Streamlit frontend
├── workflow.py            # End-to-end pipeline orchestrator
├── scraper.py             # Amazon & eBay product scraper
├── keyword_research.py    # Google Autocomplete + Trends keywords
├── blog_generator.py      # Gemini AI blog post generator
├── publisher.py           # WordPress / Medium / Markdown publisher
├── report_generator.py    # ReportLab PDF report generator
├── database.py            # SQLite database layer
├── requirements.txt       # Python dependencies
├── .env.example           # Environment variable template
├── Dockerfile             # Container configuration
├── blogs/                 # Generated Markdown blog files
├── reports/               # Generated PDF reports
└── data/                  # SQLite database file
```

---

## ⚙️ Installation

### 1. Clone / Download

```bash
git clone https://github.com/yourname/seo-blog-tool.git
cd seo-blog-tool
```

### 2. Create Virtual Environment

```bash
python -m venv venv
source venv/bin/activate        # Linux/Mac
venv\Scripts\activate           # Windows
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
playwright install chromium     # Optional: advanced scraping
```

### 4. Configure Environment Variables

```bash
cp .env.example .env
# Edit .env with your API keys (see below)
```

---

## 🔑 API Keys & Environment Variables

| Variable | Required | Where to Get |
|---|---|---|
| `GEMINI_API_KEY` | **Yes** (for AI blogs) | [Google AI Studio](https://aistudio.google.com/app/apikey) — Free |
| `WP_URL` | Optional | Your WordPress site URL |
| `WP_USERNAME` | Optional | WordPress username |
| `WP_PASSWORD` | Optional | WordPress Application Password |
| `MEDIUM_TOKEN` | Optional | [Medium Settings → Integration Tokens](https://medium.com/me/settings) |

> **Note:** Without `GEMINI_API_KEY`, the tool uses a high-quality template generator as fallback. All other publishing credentials are optional — Markdown export always works without any credentials.

### Getting your Gemini API Key (Free)

1. Go to [https://aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey)
2. Sign in with a Google account
3. Click **Create API Key**
4. Copy the key into your `.env` file as `GEMINI_API_KEY=...`

Free tier: **15 requests/minute · 1 million tokens/day** — more than enough for this tool.

---

## ▶️ Running the Application

### Option A: Streamlit Dashboard (Recommended)

```bash
streamlit run dashboard.py
```
Open [http://localhost:8501](http://localhost:8501)

### Option B: FastAPI Backend

```bash
uvicorn app:app --reload --port 8000
```
Open [http://localhost:8000/docs](http://localhost:8000/docs) for interactive API docs.

### Option C: Run Pipeline from Terminal

```bash
python workflow.py
```

### Option D: Run Individual Modules

```bash
python scraper.py          # Scrape products only
python keyword_research.py # Research keywords only
python blog_generator.py   # Generate a test blog
python report_generator.py # Generate PDF report
```

---

## 🐳 Docker Deployment

### Build & Run

```bash
# Build image
docker build -t seo-blog-tool .

# Run Streamlit dashboard
docker run -p 8501:8501 \
  -e GEMINI_API_KEY=your_key_here \
  -e WP_URL=https://yoursite.wordpress.com \
  -e WP_USERNAME=youruser \
  -e WP_PASSWORD=yourpassword \
  -e MEDIUM_TOKEN=your_medium_token \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/blogs:/app/blogs \
  -v $(pwd)/reports:/app/reports \
  seo-blog-tool

# Run FastAPI instead
docker run -p 8000:8000 \
  -e GEMINI_API_KEY=your_key_here \
  seo-blog-tool \
  uvicorn app:app --host 0.0.0.0 --port 8000
```

### Docker Compose (optional)

```yaml
version: "3.9"
services:
  dashboard:
    build: .
    ports: ["8501:8501"]
    environment:
      - GEMINI_API_KEY=${GEMINI_API_KEY}
      - WP_URL=${WP_URL}
      - WP_USERNAME=${WP_USERNAME}
      - WP_PASSWORD=${WP_PASSWORD}
      - MEDIUM_TOKEN=${MEDIUM_TOKEN}
    volumes:
      - ./data:/app/data
      - ./blogs:/app/blogs
      - ./reports:/app/reports

  api:
    build: .
    ports: ["8000:8000"]
    command: uvicorn app:app --host 0.0.0.0 --port 8000
    environment:
      - GEMINI_API_KEY=${GEMINI_API_KEY}
```

---

## 📰 Publishing Setup

### WordPress

1. Go to your WordPress site → **Settings → Writing** → enable XML-RPC
2. Create an Application Password: **Users → Profile → Application Passwords**
3. Set in `.env`:
   ```
   WP_URL=https://yoursite.wordpress.com
   WP_USERNAME=yourusername
   WP_PASSWORD=xxxx xxxx xxxx xxxx xxxx xxxx
   ```

### Medium

1. Go to [https://medium.com/me/settings](https://medium.com/me/settings)
2. Scroll to **Integration Tokens** → Generate a new token
3. Set in `.env`:
   ```
   MEDIUM_TOKEN=your_integration_token_here
   ```

### Markdown (No Setup Required)

Blog posts are automatically saved to the `blogs/` folder as `.md` files. These can be published to any static site generator (Hugo, Jekyll, Gatsby, etc.).

---

## 🗄️ Database Schema

```sql
-- Products scraped from e-commerce sites
CREATE TABLE products (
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

-- SEO keywords per product
CREATE TABLE keywords (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id          INTEGER REFERENCES products(id),
    primary_keyword     TEXT,
    secondary_keyword   TEXT,
    long_tail_keyword   TEXT,
    semantic_keyword    TEXT,
    created_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Generated and published blog posts
CREATE TABLE blogs (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id       INTEGER REFERENCES products(id),
    title            TEXT,
    meta_description TEXT,
    content          TEXT,
    cta              TEXT,
    publish_url      TEXT,
    platform         TEXT,
    published_at     TIMESTAMP,
    created_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Workflow run history
CREATE TABLE workflow_runs (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    status             TEXT,
    products_scraped   INTEGER DEFAULT 0,
    keywords_generated INTEGER DEFAULT 0,
    blogs_created      INTEGER DEFAULT 0,
    blogs_published    INTEGER DEFAULT 0,
    duration_seconds   REAL,
    started_at         TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ended_at           TIMESTAMP
);
```

---

## 🔌 REST API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Health check |
| GET | `/api/stats` | Pipeline statistics |
| GET | `/api/products` | List all scraped products |
| GET | `/api/keywords` | List all SEO keywords |
| GET | `/api/blogs` | List all generated blogs |
| POST | `/api/pipeline/run` | Start full pipeline (async) |
| GET | `/api/pipeline/status` | Check pipeline progress |
| POST | `/api/report/generate` | Generate PDF report |
| GET | `/api/report/download` | Download generated report |
| GET | `/api/blogs/{id}/markdown` | Download blog as Markdown |

---

## 📊 Pipeline Flow

```
┌─────────────────────────────────────────────────────────┐
│                   FULL PIPELINE                          │
│                                                          │
│  Step 1: Scrape Products                                 │
│  ├── Amazon Best Sellers (HTTP scraping)                 │
│  ├── eBay Trending Deals (HTTP scraping)                 │
│  └── Mock data fallback (if blocked by bot protection)   │
│                   ↓                                      │
│  Step 2: SEO Keyword Research                            │
│  ├── Google Autocomplete suggestions                     │
│  ├── Google Trends related queries (pytrends)            │
│  └── Rule-based fallback generator                       │
│                   ↓                                      │
│  Step 3: AI Blog Generation                              │
│  ├── Gemini 2.0 Flash (150-200 word SEO blogs)           │
│  └── Template fallback (no API key needed)               │
│                   ↓                                      │
│  Step 4: Publish                                         │
│  ├── WordPress (XML-RPC)                                 │
│  ├── Medium (Integration Token API)                      │
│  └── Markdown export (always runs)                       │
│                   ↓                                      │
│  Step 5: Report                                          │
│  └── PDF report via ReportLab                            │
└─────────────────────────────────────────────────────────┘
```

---

## 📸 Screenshots

> Run the Streamlit dashboard (`streamlit run dashboard.py`) to see:
> - 🏠 Dashboard with live metrics
> - 🛒 Products table with scrape button
> - 🔑 Keyword cards with 4 SEO keyword types
> - ✍️ Blog post viewer with content preview
> - 🚀 Publisher with platform configuration
> - 📊 Analytics with Plotly charts
> - ⚙️ One-click full pipeline runner

---

## 🛠️ Troubleshooting

**Amazon/eBay returns 403:** Normal — these sites block scrapers. The tool automatically falls back to realistic mock data. The pipeline still works end-to-end.

**pytrends not available:** Install via `pip install pytrends`. Google Autocomplete suggestions still work without it.

**Gemini API errors:** Check your key at [AI Studio](https://aistudio.google.com). Free tier has rate limits; the template fallback kicks in automatically.

**ReportLab not found:** `pip install reportlab`

---

## 📄 License

MIT License. Free to use, modify, and distribute.
