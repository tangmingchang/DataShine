from __future__ import annotations

import asyncio
import threading
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .crawler_core import (
    build_weibo_strategy,
    collect_weibo_posts_visible,
    extract_public_content,
    fetch_public_url,
    parse_weibo_posts_from_html,
    plan_visible_weibo_collection,
)


class PublicFetchRequest(BaseModel):
    url: str


class HtmlParseRequest(BaseModel):
    html: str
    base_url: str = "https://example.com/"


class WeiboHtmlRequest(BaseModel):
    html: str


class WeiboPlanRequest(BaseModel):
    target_url: str
    max_posts: int = Field(100, ge=1, le=10000)


app = FastAPI(title="DataShine Crawler Service", version="1.0.0")
_weibo_collect_lock = threading.Lock()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "crawler"}


@app.post("/api/v1/public/fetch")
def public_fetch(payload: PublicFetchRequest) -> dict[str, Any]:
    try:
        return fetch_public_url(payload.url)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/v1/public/parse-html")
def public_parse_html(payload: HtmlParseRequest) -> dict[str, Any]:
    return extract_public_content(payload.html, payload.base_url)


@app.get("/api/v1/weibo/strategy")
def weibo_strategy() -> dict[str, Any]:
    return build_weibo_strategy()


@app.post("/api/v1/weibo/plan")
def weibo_plan(payload: WeiboPlanRequest) -> dict[str, Any]:
    try:
        return plan_visible_weibo_collection(payload.target_url, payload.max_posts)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/v1/weibo/collect")
async def weibo_collect(payload: WeiboPlanRequest) -> dict[str, Any]:
    if not _weibo_collect_lock.acquire(blocking=False):
        raise HTTPException(status_code=409, detail="已有微博采集任务进行中，请稍后再试")
    try:
        return await asyncio.to_thread(collect_weibo_posts_visible, payload.target_url, payload.max_posts)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        _weibo_collect_lock.release()


@app.post("/api/v1/weibo/parse-html")
def weibo_parse_html(payload: WeiboHtmlRequest) -> dict[str, Any]:
    return {"posts": parse_weibo_posts_from_html(payload.html)}
