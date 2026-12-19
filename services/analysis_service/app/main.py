from __future__ import annotations

import base64
import json
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, Response
from pydantic import BaseModel, Field

from .analysis_core import (
    ANALYSIS_METHOD_LIBRARY,
    VISUALIZATION_METHOD_LIBRARY,
    analyze_csv_dataset,
    recommend_visualizations,
)
from .chart_renderer import render_chart
from .llm_client import build_profile_digest, build_qa_messages, chat_complete, deepseek_status
from .qa_rules import answer_from_profile
from .report_skill import build_skill_report, render_report_html, skill_status
from .sql_lab import SqlLabError, run_sql_query
from .stats_lab import StatLabError, TEST_REGISTRY, run_stat_test

load_dotenv()  # reads .env from CWD / project root; env vars keep precedence


class AnalysisRequest(BaseModel):
    csv_text: str = Field(..., description="CSV 文本内容")
    dataset_name: str = Field("untitled", description="数据集名称")


class RecommendationRequest(BaseModel):
    profile: dict[str, Any]


class SkillReportRequest(BaseModel):
    profile: dict[str, Any]
    question: str | None = None
    as_html: bool = False
    charts: list[dict[str, Any]] | None = Field(
        None, description="可选图表 spec 列表（as_html 时由 matplotlib 渲染并内嵌）"
    )


class QaAskRequest(BaseModel):
    question: str = Field(..., min_length=1, description="用户问题")
    profile: dict[str, Any] = Field(default_factory=dict, description="当前数据集分析画像")
    history: list[dict[str, str]] | None = Field(None, description="最近对话（role/content）")


class LlmRecommendRequest(BaseModel):
    profile: dict[str, Any]
    recommendations: list[dict[str, Any]] | None = Field(
        None, description="可选：已有规则推荐结果；缺省时由服务端计算"
    )


class SqlQueryRequest(BaseModel):
    csv_text: str = Field(..., description="CSV 文本内容（表头行 + 数据行）")
    sql: str = Field(..., min_length=1, description="单条只读 SQL，表名固定为 data")
    max_rows: int = Field(500, ge=1, le=5000, description="返回行数上限")


class StatTestRequest(BaseModel):
    csv_text: str = Field(..., description="CSV 文本内容（表头行 + 数据行）")
    test: str = Field(..., description=f"检验类型：{'/'.join(TEST_REGISTRY)}")
    params: dict[str, Any] = Field(default_factory=dict, description="检验参数（列名 / 分组等）")


class ChartRenderRequest(BaseModel):
    type: str = Field(..., description="bar/hbar/line/scatter/histogram/pie/heatmap")
    title: str = ""
    subtitle: str | None = None
    data: dict[str, Any]
    style: dict[str, Any] | None = None
    format: str = "png"


app = FastAPI(title="DataShine Analysis Service", version="1.1.0")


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


@app.get("/api/v1/llm/status")
def get_llm_status() -> dict[str, Any]:
    return deepseek_status()


@app.post("/api/v1/qa/ask")
def qa_ask(payload: QaAskRequest) -> dict[str, Any]:
    """优先使用 DeepSeek，API 未返回答案时使用本地规则。"""
    question = payload.question.strip()
    if not question:
        raise HTTPException(status_code=422, detail="请输入问题")
    if not payload.profile:
        return {"answer": "请先载入数据并运行分析，再提问。", "engine": "rule", "model": "profile-rules"}
    rule_answer = answer_from_profile(question, payload.profile)
    messages = build_qa_messages(
        question, payload.profile, payload.history, rule_evidence=rule_answer
    )
    answer = chat_complete(messages, temperature=0.2, max_tokens=1200, timeout=45.0)
    if answer:
        return {
            "answer": answer,
            "engine": "deepseek",
            "model": deepseek_status()["model"],
        }
    return {
        "answer": rule_answer or (
            "DeepSeek 暂未返回答案，当前规则无法回答这个问题。"
            "请稍后重试，或先询问行列数、缺失值、重复行等已统计指标。"
        ),
        "engine": "rule",
        "model": "profile-rules",
    }


@app.post("/api/v1/llm/recommend")
def llm_recommend(payload: LlmRecommendRequest) -> dict[str, Any]:
    """方法/图表推荐的 LLM 增强说明：给出排序评价与补充理由，失败降级为规则结果。"""
    recs = payload.recommendations
    if not recs:
        recs = recommend_visualizations(payload.profile)
    digest = build_profile_digest(payload.profile)
    prompt = (
        "你是数据分析可视化专家。以下是对当前数据集的规则引擎推荐图表列表，"
        "请用中文简要点评：1) 推荐排序是否合理，如何调整；2) 对前 3 个推荐各补充一句"
        "更具体的适用理由；3) 指出 1 个规则引擎可能遗漏、值得补充的图表角度。"
        "只依据给定数据摘要，禁止编造数字。不超过 300 字。\n\n"
        f"数据摘要 JSON：\n{json.dumps(digest, ensure_ascii=False)}\n\n"
        f"规则推荐列表 JSON：\n{json.dumps(recs[:8], ensure_ascii=False)}"
    )
    answer = chat_complete(
        [{"role": "user", "content": prompt}], temperature=0.2, max_tokens=800, timeout=60.0
    )
    if answer:
        return {"recommendations": recs, "llm_notes": answer, "engine": "deepseek",
                "model": deepseek_status()["model"]}
    return {"recommendations": recs, "llm_notes": None, "engine": "rule", "model": "local-pipeline"}


@app.post("/api/v1/render/chart")
def render_chart_endpoint(payload: ChartRenderRequest) -> Response:
    try:
        content, mime = render_chart(payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return Response(content=content, media_type=mime)


@app.post("/api/v1/skill/report")
def skill_report(payload: SkillReportRequest) -> Any:
    try:
        report = build_skill_report(payload.profile, payload.question)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if payload.as_html:
        chart_images: list[dict[str, str]] = []
        for spec in payload.charts or []:
            try:
                content, mime = render_chart(spec)
            except ValueError:
                continue
            data_uri = f"data:{mime};base64,{base64.b64encode(content).decode('ascii')}"
            chart_images.append({"title": str(spec.get("title") or ""), "data_uri": data_uri})
        return HTMLResponse(render_report_html(report, chart_images))
    return report


@app.post("/api/v1/sql/query")
def sql_query(payload: SqlQueryRequest) -> dict[str, Any]:
    """SQL 实验室：DuckDB 内存执行单条只读 SQL（表名固定为 data）。"""
    try:
        return run_sql_query(payload.csv_text, payload.sql, payload.max_rows)
    except SqlLabError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/v1/stat/run")
def stat_run(payload: StatTestRequest) -> dict[str, Any]:
    """统计工作台：执行统计检验并生成中文解读（DeepSeek 优先，失败降级规则结论）。"""
    try:
        result = run_stat_test(payload.csv_text, payload.test, payload.params)
    except StatLabError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    prompt = (
        "你是资深统计分析专家（SPSS 风格解读）。以下是一次统计检验的结果 JSON，"
        "请用中文为业务分析师解读：1) p 值与显著性意味着什么；2) 效应量的实际含义；"
        "3) 对决策的一句话建议。只依据给定结果，禁止编造数字，不超过 200 字。\n\n"
        + json.dumps(result, ensure_ascii=False)
    )
    answer = chat_complete(
        [{"role": "user", "content": prompt}], temperature=0.3, max_tokens=500, timeout=60.0
    )
    if answer:
        result["interpretation"] = answer
        result["engine"] = "deepseek"
        result["model"] = deepseek_status()["model"]
    else:
        result["interpretation"] = result["conclusion_hint"]
        result["engine"] = "rule"
        result["model"] = "local-pipeline"
    return result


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
