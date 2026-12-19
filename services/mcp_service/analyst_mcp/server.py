from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP


ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from services.analysis_service.app.analysis_core import analyze_csv_dataset, recommend_visualizations
from services.analysis_service.app.report_skill import build_skill_report
from services.crawler_service.app.crawler_core import (
    build_weibo_strategy,
    extract_public_content,
    fetch_public_url,
    parse_weibo_posts_from_html,
    plan_visible_weibo_collection,
)


mcp = FastMCP("datashine-analyst-platform")


@mcp.tool()
def get_web_content(url: str) -> str:
    """获取公开网页正文（课程 MCP 实验标准工具名）。返回清洗后的文本摘要。"""
    try:
        result = fetch_public_url(url)
        text = str(result.get("text") or "")
        title = str(result.get("title") or "")
        payload = {
            "url": result.get("url"),
            "title": title,
            "description": result.get("description"),
            "word_count": result.get("word_count"),
            "text": text[:3000],
            "links": (result.get("links") or [])[:20],
        }
        return json.dumps(payload, ensure_ascii=False, indent=2)
    except Exception as exc:
        return f"Error: {exc}"


@mcp.tool()
def analyze_csv(csv_text: str, dataset_name: str = "dataset") -> str:
    """Analyze CSV text and return data quality, summary statistics, correlations and chart suggestions."""
    result = analyze_csv_dataset(csv_text)
    result["dataset_name"] = dataset_name
    return json.dumps(result, ensure_ascii=False, indent=2)


@mcp.tool()
def recommend_charts(profile_json: str) -> str:
    """Recommend visualization charts for a dataset profile JSON produced by analyze_csv."""
    profile: dict[str, Any] = json.loads(profile_json)
    return json.dumps(recommend_visualizations(profile), ensure_ascii=False, indent=2)


@mcp.tool()
def generate_analysis_report(profile_json: str, question: str = "当前数据的核心发现是什么？") -> str:
    """Generate a DeepAnalyze-style auditable analysis report from a dataset profile JSON."""
    profile: dict[str, Any] = json.loads(profile_json)
    report = build_skill_report(profile, question)
    return json.dumps(report, ensure_ascii=False, indent=2)


@mcp.tool()
def fetch_public_web_content(url: str) -> str:
    """Fetch and extract text, metadata and links from a publicly accessible web page."""
    return json.dumps(fetch_public_url(url), ensure_ascii=False, indent=2)


@mcp.tool()
def parse_public_html(html: str, base_url: str = "https://example.com/") -> str:
    """Extract text and links from provided HTML without making a network request."""
    return json.dumps(extract_public_content(html, base_url), ensure_ascii=False, indent=2)


@mcp.tool()
def weibo_authorized_collection_strategy() -> str:
    """Return the compliant Weibo QR-login collection strategy for the course project."""
    return json.dumps(build_weibo_strategy(), ensure_ascii=False, indent=2)


@mcp.tool()
def plan_weibo_collection(target_url: str, max_posts: int = 100) -> str:
    """Validate a Weibo URL and produce a user-authorized visible-browser collection plan."""
    return json.dumps(plan_visible_weibo_collection(target_url, max_posts), ensure_ascii=False, indent=2)


@mcp.tool()
def parse_weibo_html(html: str) -> str:
    """Parse Weibo posts from user-provided page HTML or embedded JSON captured from an authorized session."""
    return json.dumps({"posts": parse_weibo_posts_from_html(html)}, ensure_ascii=False, indent=2)


@mcp.tool()
def ask_data_question(profile_json: str, question: str) -> str:
    """Answer a natural-language question about a dataset profile.

    Uses DeepSeek (if DEEPSEEK_API_KEY is configured) and degrades to the local
    rule pipeline otherwise. Returns {answer, engine, model}.
    """
    from services.analysis_service.app.llm_client import build_qa_messages, chat_complete, deepseek_status

    profile: dict[str, Any] = json.loads(profile_json)
    messages = build_qa_messages(question, profile)
    answer = chat_complete(messages, temperature=0.3, max_tokens=1200, timeout=60.0)
    if answer:
        return json.dumps({"answer": answer, "engine": "deepseek", "model": deepseek_status()["model"]}, ensure_ascii=False, indent=2)
    from services.analysis_service.app.deepanalyze_bridge import build_local_pipeline

    local = build_local_pipeline(profile, question)
    return json.dumps(
        {"answer": local["narrative"]["executive_summary"], "engine": "rule", "model": "local-pipeline"},
        ensure_ascii=False,
        indent=2,
    )


@mcp.tool()
def render_chart(spec_json: str) -> str:
    """Render a chart spec (see /api/v1/render/chart schema) with matplotlib and save it as a file.

    Returns the absolute path of the rendered PNG/SVG file.
    """
    from services.analysis_service.app.chart_renderer import render_chart as _render

    spec: dict[str, Any] = json.loads(spec_json)
    content, mime = _render(spec)
    ext = "svg" if "svg" in mime else "png"
    out_dir = ROOT / "charts"
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = __import__("datetime").datetime.now().strftime("%Y%m%d-%H%M%S")
    safe_type = "".join(ch for ch in str(spec.get("type") or "chart") if ch.isalnum())
    path = out_dir / f"datashine-{safe_type}-{stamp}.{ext}"
    path.write_bytes(content)
    return json.dumps({"path": str(path), "mime": mime, "bytes": len(content)}, ensure_ascii=False, indent=2)


@mcp.tool()
def run_sql(csv_text: str, sql: str, max_rows: int = 500) -> str:
    """Run a single read-only DuckDB SQL query against the provided CSV text.

    The CSV is registered as in-memory table `data`. Only single-statement
    read-only queries are allowed (COPY/ATTACH/CREATE etc. are rejected).
    Returns {columns, rows, row_count, total_rows, truncated, elapsed_ms}.
    """
    from services.analysis_service.app.sql_lab import run_sql_query

    result = run_sql_query(csv_text, sql, max_rows)
    return json.dumps(result, ensure_ascii=False, indent=2)


@mcp.tool()
def run_stat_test(csv_text: str, test: str, params_json: str = "{}") -> str:
    """Run an SPSS-style statistical test on CSV text.

    Supported tests: independent_t / paired_t / anova / chi_square / pearson /
    spearman / normality / linear_regression / logistic_regression.
    params_json selects columns, e.g. {"value": "score", "group": "city"},
    {"col_a": "x", "col_b": "y"}, {"row": "gender", "col": "pref"},
    {"y": "target", "x": ["f1", "f2"]}. Returns statistic, df, p_value,
    significance stars, effect size, CI and a Chinese conclusion.
    """
    from services.analysis_service.app.stats_lab import StatLabError, run_stat_test

    try:
        params: dict[str, Any] = json.loads(params_json) if params_json else {}
        result = run_stat_test(csv_text, test, params)
    except StatLabError as exc:
        return json.dumps({"error": str(exc)}, ensure_ascii=False, indent=2)
    return json.dumps(result, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    mcp.run(transport="stdio")
