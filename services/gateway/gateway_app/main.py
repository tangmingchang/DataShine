from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field


BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
ANALYSIS_URL = os.getenv("ANALYSIS_SERVICE_URL", "http://127.0.0.1:8101")
CRAWLER_URL = os.getenv("CRAWLER_SERVICE_URL", "http://127.0.0.1:8102")

app = FastAPI(title="DataShine Analyst Gateway", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class AnalysisRequest(BaseModel):
    csv_text: str
    dataset_name: str = "demo"


class PublicFetchRequest(BaseModel):
    url: str


class WeiboPlanRequest(BaseModel):
    target_url: str
    max_posts: int = Field(100, ge=1, le=10000)


class WeiboHtmlRequest(BaseModel):
    html: str


class SkillReportRequest(BaseModel):
    profile: dict[str, Any]
    question: str | None = None
    as_html: bool = False


async def _post_json(url: str, payload: dict[str, Any], timeout: float = 45) -> Any:
    async with httpx.AsyncClient(timeout=timeout, trust_env=False) as client:
        response = await client.post(url, json=payload)
    if response.status_code >= 400:
        raise HTTPException(status_code=response.status_code, detail=response.text)
    return response.json()


async def _get_json(url: str) -> Any:
    async with httpx.AsyncClient(timeout=30, trust_env=False) as client:
        response = await client.get(url)
    if response.status_code >= 400:
        raise HTTPException(status_code=response.status_code, detail=response.text)
    return response.json()


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
async def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "service": "gateway",
        "analysis": await _get_json(f"{ANALYSIS_URL}/health"),
        "crawler": await _get_json(f"{CRAWLER_URL}/health"),
    }


@app.get("/api/v1/catalog")
async def catalog() -> Any:
    return await _get_json(f"{ANALYSIS_URL}/api/v1/methods")


@app.post("/api/v1/analysis/run")
async def run_analysis(payload: AnalysisRequest) -> Any:
    return await _post_json(f"{ANALYSIS_URL}/api/v1/analysis/run", payload.model_dump())


@app.get("/api/v1/skill/status")
async def skill_status() -> Any:
    return await _get_json(f"{ANALYSIS_URL}/api/v1/skill/status")


@app.post("/api/v1/skill/report")
async def skill_report(payload: SkillReportRequest) -> Any:
    async with httpx.AsyncClient(timeout=180, trust_env=False) as client:
        response = await client.post(f"{ANALYSIS_URL}/api/v1/skill/report", json=payload.model_dump())
    if response.status_code >= 400:
        raise HTTPException(status_code=response.status_code, detail=response.text)
    content_type = response.headers.get("content-type", "")
    if "text/html" in content_type:
        from fastapi.responses import HTMLResponse

        return HTMLResponse(response.text)
    return response.json()


@app.post("/api/v1/public/fetch")
async def public_fetch(payload: PublicFetchRequest) -> Any:
    return await _post_json(f"{CRAWLER_URL}/api/v1/public/fetch", payload.model_dump())


@app.get("/api/v1/weibo/strategy")
async def weibo_strategy() -> Any:
    return await _get_json(f"{CRAWLER_URL}/api/v1/weibo/strategy")


@app.post("/api/v1/weibo/plan")
async def weibo_plan(payload: WeiboPlanRequest) -> Any:
    return await _post_json(f"{CRAWLER_URL}/api/v1/weibo/plan", payload.model_dump())


@app.post("/api/v1/weibo/collect")
async def weibo_collect(payload: WeiboPlanRequest) -> Any:
    # Headed QR login + large scroll collection can take a long time (up to 10000 posts).
    return await _post_json(
        f"{CRAWLER_URL}/api/v1/weibo/collect",
        payload.model_dump(),
        timeout=3600,
    )


@app.post("/api/v1/weibo/parse-html")
async def weibo_parse_html(payload: WeiboHtmlRequest) -> Any:
    return await _post_json(f"{CRAWLER_URL}/api/v1/weibo/parse-html", payload.model_dump())
