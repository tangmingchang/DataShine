from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.gzip import GZipMiddleware
from starlette.types import Scope


BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
ANALYSIS_URL = os.getenv("ANALYSIS_SERVICE_URL", "http://127.0.0.1:8101")
CRAWLER_URL = os.getenv("CRAWLER_SERVICE_URL", "http://127.0.0.1:8102")


class CachedStaticFiles(StaticFiles):
    """静态资源缓存策略：论文 PDF 内容不变，可长期缓存；其余静态文件短缓存。"""

    async def get_response(self, path: str, scope: Scope) -> Response:
        response = await super().get_response(path, scope)
        if response.status_code < 400:
            is_paper = "papers" in Path(path).parts
            response.headers.setdefault(
                "Cache-Control",
                "public, max-age=31536000, immutable" if is_paper else "public, max-age=3600",
            )
        return response


app = FastAPI(title="DataShine Analyst Gateway", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1024)
app.mount("/static", CachedStaticFiles(directory=STATIC_DIR), name="static")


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
    charts: list[dict[str, Any]] | None = None


class QaAskRequest(BaseModel):
    question: str = Field(..., min_length=1)
    profile: dict[str, Any] = Field(default_factory=dict)
    history: list[dict[str, str]] | None = None


class LlmRecommendRequest(BaseModel):
    profile: dict[str, Any]
    recommendations: list[dict[str, Any]] | None = None


class SqlQueryRequest(BaseModel):
    csv_text: str
    sql: str = Field(..., min_length=1)
    max_rows: int = Field(500, ge=1, le=5000)


class StatTestRequest(BaseModel):
    csv_text: str
    test: str = Field(..., min_length=1)
    params: dict[str, Any] = Field(default_factory=dict)


class ChartRenderRequest(BaseModel):
    type: str
    title: str = ""
    subtitle: str | None = None
    data: dict[str, Any]
    style: dict[str, Any] | None = None
    format: str = "png"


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


@app.get("/literature")
def literature() -> FileResponse:
    """数据科学智能体文献阅读页（PDF 存放于 static/papers）。"""
    return FileResponse(STATIC_DIR / "literature.html")


@app.get("/live")
def live() -> FileResponse:
    """路演交互演示页：可触摸的数据视觉（纯前端 Canvas）。"""
    return FileResponse(STATIC_DIR / "live.html")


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


@app.get("/api/v1/llm/status")
async def llm_status() -> Any:
    return await _get_json(f"{ANALYSIS_URL}/api/v1/llm/status")


@app.post("/api/v1/qa/ask")
async def qa_ask(payload: QaAskRequest) -> Any:
    # LLM generation may take a while; generous timeout.
    return await _post_json(
        f"{ANALYSIS_URL}/api/v1/qa/ask", payload.model_dump(), timeout=90
    )


@app.post("/api/v1/llm/recommend")
async def llm_recommend(payload: LlmRecommendRequest) -> Any:
    return await _post_json(
        f"{ANALYSIS_URL}/api/v1/llm/recommend", payload.model_dump(), timeout=90
    )


@app.post("/api/v1/render/chart")
async def render_chart(payload: ChartRenderRequest) -> Response:
    """Raw binary proxy — must forward bytes, not JSON-decode them."""
    async with httpx.AsyncClient(timeout=90, trust_env=False) as client:
        response = await client.post(
            f"{ANALYSIS_URL}/api/v1/render/chart", json=payload.model_dump()
        )
    if response.status_code >= 400:
        raise HTTPException(status_code=response.status_code, detail=response.text)
    media_type = response.headers.get("content-type", "image/png")
    return Response(content=response.content, media_type=media_type)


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


@app.post("/api/v1/sql/query")
async def sql_query(payload: SqlQueryRequest) -> Any:
    # DuckDB 大 CSV + 复杂聚合可能稍慢，放宽超时
    return await _post_json(
        f"{ANALYSIS_URL}/api/v1/sql/query", payload.model_dump(), timeout=60
    )


@app.post("/api/v1/stat/run")
async def stat_run(payload: StatTestRequest) -> Any:
    # 统计检验本身很快，但 DeepSeek 解读可能耗时，放宽超时
    return await _post_json(
        f"{ANALYSIS_URL}/api/v1/stat/run", payload.model_dump(), timeout=90
    )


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
