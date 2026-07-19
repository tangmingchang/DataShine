from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from .analysis_core import (
    ANALYSIS_METHOD_LIBRARY,
    VISUALIZATION_METHOD_LIBRARY,
    analyze_csv_dataset,
    recommend_visualizations,
)
from .report_skill import build_skill_report, render_report_html, skill_status


class AnalysisRequest(BaseModel):
    csv_text: str = Field(..., description="CSV 文本内容")
    dataset_name: str = Field("untitled", description="数据集名称")


class RecommendationRequest(BaseModel):
    profile: dict[str, Any]


class SkillReportRequest(BaseModel):
    profile: dict[str, Any]
    question: str | None = None
    as_html: bool = False


app = FastAPI(title="DataShine Analysis Service", version="1.0.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "analysis"}


@app.get("/api/v1/methods")
def methods() -> dict[str, list[dict[str, str]]]:
    return {
        "analysis_methods": ANALYSIS_METHOD_LIBRARY,
        "visualization_methods": VISUALIZATION_METHOD_LIBRARY,
    }


@app.get("/api/v1/skill/status")
def get_skill_status() -> dict[str, Any]:
    return skill_status()


@app.post("/api/v1/skill/report")
def skill_report(payload: SkillReportRequest) -> Any:
    try:
        report = build_skill_report(payload.profile, payload.question)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if payload.as_html:
        return HTMLResponse(render_report_html(report))
    return report


@app.post("/api/v1/analysis/run")
def run_analysis(payload: AnalysisRequest) -> dict[str, Any]:
    try:
        result = analyze_csv_dataset(payload.csv_text)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    result["dataset_name"] = payload.dataset_name
    return result


@app.post("/api/v1/visualizations/recommend")
def recommend(payload: RecommendationRequest) -> dict[str, list[dict[str, str]]]:
    return {"recommendations": recommend_visualizations(payload.profile)}
