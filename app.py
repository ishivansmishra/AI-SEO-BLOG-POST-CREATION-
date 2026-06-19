"""
app.py - FastAPI backend exposing REST endpoints for the SEO Blog Tool.
"""

import logging
import os
from datetime import datetime
from typing import List, Optional

from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

import database
from workflow import run_full_pipeline
from report_generator import generate_report

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s — %(message)s")
logger = logging.getLogger(__name__)

database.init_db()

app = FastAPI(
    title="SEO Blog Creation Tool",
    description="AI-powered SEO blog generation pipeline",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---- In-memory pipeline state ----
_pipeline_state = {"running": False, "summary": None, "progress": []}


# ---- Request / Response models ----

class PipelineRequest(BaseModel):
    max_products: int = 5
    platforms: List[str] = ["markdown"]
    use_mock_fallback: bool = True


class BlogPublishRequest(BaseModel):
    blog_id: int
    platforms: List[str] = ["markdown"]


# ---- Endpoints ----

@app.get("/")
def root():
    return {"message": "SEO Blog Tool API", "version": "1.0.0", "docs": "/docs"}


@app.get("/api/stats")
def get_stats():
    return database.get_stats()


@app.get("/api/products")
def list_products():
    return database.get_all_products()


@app.get("/api/keywords")
def list_keywords():
    return database.get_all_keywords()


@app.get("/api/blogs")
def list_blogs():
    return database.get_all_blogs()


@app.post("/api/pipeline/run")
def run_pipeline(req: PipelineRequest, background_tasks: BackgroundTasks):
    """Start the full pipeline in the background."""
    if _pipeline_state["running"]:
        raise HTTPException(status_code=409, detail="Pipeline already running")

    _pipeline_state["running"] = True
    _pipeline_state["summary"] = None
    _pipeline_state["progress"] = []

    def _run():
        try:
            def cb(step, pct):
                _pipeline_state["progress"].append({"step": step, "pct": pct, "ts": datetime.now().isoformat()})

            summary = run_full_pipeline(
                max_products=req.max_products,
                platforms=req.platforms,
                use_mock_fallback=req.use_mock_fallback,
                progress_callback=cb,
            )
            _pipeline_state["summary"] = summary
        finally:
            _pipeline_state["running"] = False

    background_tasks.add_task(_run)
    return {"status": "started", "message": "Pipeline running in background. Poll /api/pipeline/status"}


@app.get("/api/pipeline/status")
def pipeline_status():
    return {
        "running": _pipeline_state["running"],
        "progress": _pipeline_state["progress"],
        "summary": _pipeline_state["summary"],
    }


@app.post("/api/report/generate")
def create_report():
    """Generate a PDF report and return the file."""
    path = generate_report(_pipeline_state.get("summary") or {})
    if not path:
        raise HTTPException(status_code=500, detail="Report generation failed (check ReportLab install)")
    return {"path": path, "download_url": f"/api/report/download?path={path}"}


@app.get("/api/report/download")
def download_report(path: str):
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Report not found")
    return FileResponse(path, media_type="application/pdf", filename="seo_report.pdf")


@app.get("/api/blogs/{blog_id}/markdown")
def download_blog_markdown(blog_id: int):
    """Download a specific blog as Markdown."""
    blogs = database.get_all_blogs()
    blog = next((b for b in blogs if b["id"] == blog_id), None)
    if not blog:
        raise HTTPException(status_code=404, detail="Blog not found")
    from publisher import export_markdown
    path = export_markdown(blog)
    return FileResponse(path, media_type="text/markdown", filename=f"blog_{blog_id}.md")
