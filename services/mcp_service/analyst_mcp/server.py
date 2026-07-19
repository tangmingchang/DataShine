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


if __name__ == "__main__":
    mcp.run(transport="stdio")
