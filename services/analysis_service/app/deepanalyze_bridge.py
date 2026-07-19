"""DeepAnalyze-inspired autonomous analysis pipeline for DataShine.

Full DeepAnalyze-8B needs GPU + vLLM. This module:
1. Always runs a local agentic-style pipeline (Understand → Prepare → Analyze → Visualize → Conclude)
2. Optionally calls an OpenAI-compatible DeepAnalyze endpoint when configured:
   DEEPANALYZE_BASE_URL / DEEPANALYZE_API_KEY / DEEPANALYZE_MODEL
"""

from __future__ import annotations

import json
import os
import re
from typing import Any

import httpx


POSITIVE_HINTS = ("好", "赞", "支持", "喜欢", "优秀", "靠谱", "推荐", "满意", "期待", "感谢")
NEGATIVE_HINTS = ("差", "坑", "骗", "怒", "骂", "垃圾", "投诉", "失望", "抵制", "恶心", "假")


def deepanalyze_status() -> dict[str, Any]:
    base = (os.getenv("DEEPANALYZE_BASE_URL") or "").rstrip("/")
    key = os.getenv("DEEPANALYZE_API_KEY") or ""
    model = os.getenv("DEEPANALYZE_MODEL") or "DeepAnalyze-8B"
    return {
        "engine": "deepanalyze-inspired",
        "source": "https://github.com/ruc-datalab/DeepAnalyze",
        "local_pipeline": True,
        "remote_enabled": bool(base),
        "base_url": base or None,
        "model": model if base else None,
        "api_key_configured": bool(key),
    }


def enrich_with_deepanalyze(profile: dict[str, Any], question: str | None, report: dict[str, Any]) -> dict[str, Any]:
    """Attach DeepAnalyze-style sections and expand findings on an existing report."""
    local = build_local_pipeline(profile, question or report.get("question") or "")
    report["deepanalyze"] = {
        "status": deepanalyze_status(),
        "pipeline": local["pipeline"],
        "narrative": local["narrative"],
        "sections": local["sections"],
    }

    # Merge extra findings without duplicating titles.
    existing_titles = {str(item.get("title")) for item in report.get("findings") or []}
    for item in local["extra_findings"]:
        if item["title"] not in existing_titles:
            report.setdefault("findings", []).append(item)
            existing_titles.add(item["title"])

    # Richer summary / next steps.
    if local["narrative"].get("executive_summary"):
        report["executive_summary"] = local["narrative"]["executive_summary"]
    report["data_gaps"] = list(dict.fromkeys((report.get("data_gaps") or []) + local["data_gaps"]))
    report["next_steps"] = list(dict.fromkeys((report.get("next_steps") or []) + local["next_steps"]))
    report["method_playbook"] = local["method_playbook"]
    report["quality_brief"] = local["quality_brief"]
    report["metric_brief"] = local["metric_brief"]
    report["segment_brief"] = local["segment_brief"]
    report["text_brief"] = local["text_brief"]
    report["viz_playbook"] = local["viz_playbook"]
    report["skill"] = "data-analysis-report-agent + deepanalyze-bridge"
    report["skill_identifier"] = "deepanalyze-inspired-local"

    remote = _try_remote_deepanalyze(profile, question or report.get("question") or "", local)
    if remote:
        report["deepanalyze"]["remote"] = remote
        if remote.get("answer"):
            report["executive_summary"] = (
                f"{report['executive_summary']}\n\n【DeepAnalyze 远程补充】{remote['answer'][:1200]}"
            )
            report["findings"].append(
                {
                    "title": "DeepAnalyze 远程洞察",
                    "content": remote["answer"][:2000],
                    "data_source": "DEEPANALYZE_BASE_URL chat completions",
                    "impact_pct": 0.0,
                }
            )

    return report


def build_local_pipeline(profile: dict[str, Any], question: str) -> dict[str, Any]:
    series = profile.get("chart_series") or {}
    rows = int(series.get("source_rows") or profile.get("shape", {}).get("rows") or 0)
    cols = int(profile.get("shape", {}).get("columns") or len(profile.get("columns") or []))
    posts = int(series.get("unique_posts") or 0)
    locations = series.get("locations") or []
    terms = series.get("top_terms") or profile.get("top_terms") or []
    timeline = series.get("time_series") or []
    gender = series.get("gender_share") or []
    quality = profile.get("quality") or {}
    numeric = profile.get("numeric_summary") or {}
    categorical = profile.get("categorical_summary") or {}
    corr = profile.get("correlation") or {}
    methods = profile.get("smart_recommendations") or []
    viz = profile.get("visualization_recommendations") or []
    keyword = series.get("keyword") or profile.get("dataset_name") or "当前数据集"

    top_loc = locations[0] if locations else None
    top_term = terms[0] if terms else None
    peak_day = max(timeline, key=lambda item: item.get("value", 0)) if timeline else None
    avg_daily = (sum(item.get("value", 0) for item in timeline) / len(timeline)) if timeline else 0
    loc_conc = _concentration([item.get("value", 0) for item in locations[:12]])
    polarity = _text_polarity_hint(terms)

    quality_brief = {
        "missing_cells": quality.get("missing_cells", 0),
        "duplicate_rows": quality.get("duplicate_rows", 0),
        "recommendations": quality.get("recommendations") or [],
        "completeness_hint": "高" if int(quality.get("missing_cells") or 0) < max(rows, 1) * 0.05 else "中低",
    }

    metric_brief = []
    for field, stats in list(numeric.items())[:8]:
        metric_brief.append(
            {
                "field": field,
                "mean": stats.get("mean"),
                "median": stats.get("median") or stats.get("50%"),
                "std": stats.get("std"),
                "min": stats.get("min"),
                "max": stats.get("max"),
            }
        )

    top_corr = _top_correlations(corr, limit=5)
    segment_brief = {
        "locations_top": locations[:8],
        "gender": gender,
        "location_concentration": loc_conc,
        "active_days": len(timeline),
        "peak_day": peak_day,
    }
    text_brief = {
        "top_terms": terms[:12],
        "polarity_hint": polarity,
        "focus": top_term["term"] if top_term else None,
    }
    method_playbook = [
        {
            "method": item.get("method") or item.get("name"),
            "reason": item.get("reason") or item.get("evidence") or item.get("question") or item.get("why") or "",
            "confidence": item.get("confidence") or item.get("priority"),
        }
        for item in methods[:8]
    ]
    viz_playbook = [
        {
            "chart": item.get("chart") or item.get("method") or item.get("id"),
            "reason": item.get("reason") or item.get("best_for") or "",
        }
        for item in viz[:8]
    ]

    loc_list = "、".join(f"{item['label']}({item['value']})" for item in locations[:5]) or "暂无"
    term_list = "、".join(item.get("term", "") for item in terms[:8] if item.get("term")) or "暂无"
    method_names = "、".join(str(item.get("method") or "") for item in method_playbook[:4] if item.get("method")) or "描述统计"

    executive = (
        f"【DeepAnalyze 风格全量分析】围绕「{keyword}」的全表共 {rows} 行、{cols} 列"
        + (f"，约 {posts} 条原帖线索" if posts else "")
        + "。"
        f"属地声量靠前：{loc_list}；属地集中度指数约 {loc_conc}；"
        + (f"热度峰值日 {peak_day['date']}（{peak_day['value']} 条，约为日均 {round(float(peak_day['value']) / avg_daily, 2) if avg_daily else 0} 倍）；" if peak_day else "")
        + f"文本焦点词包括 {term_list}；极性线索为「{polarity['label']}」。"
        f"建议优先采用：{method_names}。分析范围始终是全量样本聚合，而非单帖个案。"
    )
    if question:
        executive = f"针对问题「{question}」：{executive}"

    sections = [
        {
            "stage": "Understand",
            "title": "数据理解",
            "content": f"识别数据集「{keyword}」为全量表格：{rows}×{cols}。"
            f"角色字段含时间/类别/数值/文本等，后续分析均基于整表而非预览子集。",
        },
        {
            "stage": "Prepare",
            "title": "数据准备与质量",
            "content": (
                f"缺失单元格 {quality_brief['missing_cells']}，重复行 {quality_brief['duplicate_rows']}，"
                f"完整度观感 {quality_brief['completeness_hint']}。"
                + ("；".join(quality_brief["recommendations"][:3]) if quality_brief["recommendations"] else "质量建议暂无。")
            ),
        },
        {
            "stage": "Analyze",
            "title": "统计分析",
            "content": (
                f"类别分布 TOP 属地：{loc_list}；集中度 {loc_conc}；"
                f"活跃天数 {len(timeline)}；"
                + (f"峰值 {peak_day['date']}；" if peak_day else "")
                + (f"最强相关对：{top_corr[0]['pair']}={top_corr[0]['value']}；" if top_corr else "相关矩阵暂无显著对；")
                + f"文本极性线索 {polarity['label']}（正提示 {polarity['positive']} / 负提示 {polarity['negative']}）。"
            ),
        },
        {
            "stage": "Visualize",
            "title": "可视化编排",
            "content": "优先用全量聚合图：地域排行、时序面积、词频、相关热力。"
            + ("推荐：" + "、".join(str(item.get("chart")) for item in viz_playbook[:4]) if viz_playbook else ""),
        },
        {
            "stage": "Conclude",
            "title": "结论与行动",
            "content": executive,
        },
    ]

    extra_findings = [
        {
            "title": "全量分析边界",
            "content": f"本次报告基于全表 {rows} 行聚合证据，不针对单条帖子做个案推断。",
            "data_source": "chart_series.source_rows",
            "impact_pct": 100.0,
        }
    ]
    if loc_conc >= 0.25 and top_loc:
        extra_findings.append(
            {
                "title": "声量高度集中",
                "content": f"属地集中度约 {loc_conc}，TOP1「{top_loc['label']}」贡献显著，存在头部效应。",
                "data_source": "chart_series.locations concentration",
                "impact_pct": round(loc_conc * 100, 2),
            }
        )
    if top_corr:
        pair = top_corr[0]
        extra_findings.append(
            {
                "title": "指标相关结构",
                "content": f"全量数值相关中，{pair['pair']} 相关系数为 {pair['value']}。",
                "data_source": "correlation",
                "impact_pct": round(abs(float(pair["value"])) * 100, 2),
            }
        )
    if polarity["label"] != "中性偏平":
        extra_findings.append(
            {
                "title": "文本倾向线索",
                "content": (
                    f"基于高频词的粗粒度极性提示为「{polarity['label']}」"
                    f"（正向命中 {polarity['positive']}，负向命中 {polarity['negative']}），仅供假设生成。"
                ),
                "data_source": "top_terms polarity lexicon",
                "impact_pct": round(abs(polarity["score"]) * 100, 2),
            }
        )
    if metric_brief:
        first = metric_brief[0]
        extra_findings.append(
            {
                "title": "关键数值画像",
                "content": (
                    f"字段「{first['field']}」均值 {first['mean']}，"
                    f"最小 {first['min']}，最大 {first['max']}（全量统计）。"
                ),
                "data_source": "numeric_summary",
                "impact_pct": 0.0,
            }
        )
    if categorical:
        cat_name, cat_stats = next(iter(categorical.items()))
        top_vals = cat_stats.get("top_values") if isinstance(cat_stats, dict) else None
        if top_vals:
            extra_findings.append(
                {
                    "title": "类别字段结构",
                    "content": f"「{cat_name}」高频取值：{json.dumps(top_vals, ensure_ascii=False)[:180]}",
                    "data_source": "categorical_summary",
                    "impact_pct": 0.0,
                }
            )
    if method_playbook:
        extra_findings.append(
            {
                "title": "推荐分析方法",
                "content": "；".join(
                    f"{item['method']}" + (f"（{item['reason']}）" if item.get("reason") else "")
                    for item in method_playbook[:4]
                ),
                "data_source": "smart_recommendations",
                "impact_pct": 0.0,
            }
        )

    return {
        "pipeline": ["Understand", "Prepare", "Analyze", "Visualize", "Conclude"],
        "sections": sections,
        "narrative": {"executive_summary": executive},
        "extra_findings": extra_findings,
        "quality_brief": quality_brief,
        "metric_brief": metric_brief,
        "segment_brief": segment_brief,
        "text_brief": text_brief,
        "method_playbook": method_playbook,
        "viz_playbook": viz_playbook,
        "data_gaps": [
            "DeepAnalyze 本地桥接使用确定性统计与规则，不等同于 DeepAnalyze-8B 大模型推理。",
            "若已配置 DEEPANALYZE_BASE_URL，可叠加远程模型洞察；否则仅使用本地流水线。",
            "文本极性为词表启发式，不能替代专用情感模型。",
        ],
        "next_steps": [
            "在可视化工坊查看全量地域 / 时序 / 词频图复核证据。",
            "如需更强自动研究能力，部署 DeepAnalyze-8B（vLLM）并设置 DEEPANALYZE_BASE_URL。",
            "对全量文本可继续做主题聚类或情感模型细化。",
        ],
    }


def _concentration(values: list[Any]) -> float:
    nums = [float(v or 0) for v in values]
    total = sum(nums)
    if total <= 0:
        return 0.0
    return round(sum((v / total) ** 2 for v in nums), 4)


def _top_correlations(corr: dict[str, Any], limit: int = 5) -> list[dict[str, Any]]:
    pairs: list[dict[str, Any]] = []
    keys = list(corr.keys())
    for i, left in enumerate(keys):
        row = corr.get(left) or {}
        if not isinstance(row, dict):
            continue
        for right, value in row.items():
            if right == left:
                continue
            if keys.index(right) <= i:
                continue
            try:
                score = float(value)
            except (TypeError, ValueError):
                continue
            pairs.append({"pair": f"{left} ↔ {right}", "value": round(score, 4), "abs": abs(score)})
    pairs.sort(key=lambda item: item["abs"], reverse=True)
    return [{"pair": item["pair"], "value": item["value"]} for item in pairs[:limit]]


def _text_polarity_hint(terms: list[dict[str, Any]]) -> dict[str, Any]:
    pos = 0
    neg = 0
    for item in terms:
        term = str(item.get("term") or "")
        count = int(item.get("count") or 1)
        if any(h in term for h in POSITIVE_HINTS):
            pos += count
        if any(h in term for h in NEGATIVE_HINTS):
            neg += count
    score = 0.0
    denom = pos + neg
    if denom:
        score = (pos - neg) / denom
    if score >= 0.25:
        label = "偏正面"
    elif score <= -0.25:
        label = "偏负面"
    else:
        label = "中性偏平"
    return {"positive": pos, "negative": neg, "score": round(score, 4), "label": label}


def _try_remote_deepanalyze(profile: dict[str, Any], question: str, local: dict[str, Any]) -> dict[str, Any] | None:
    status = deepanalyze_status()
    if not status["remote_enabled"]:
        return None
    base = status["base_url"]
    model = status["model"] or "DeepAnalyze-8B"
    key = os.getenv("DEEPANALYZE_API_KEY") or "EMPTY"
    series = profile.get("chart_series") or {}
    compact = {
        "question": question,
        "rows": series.get("source_rows") or profile.get("shape", {}).get("rows"),
        "columns": profile.get("columns"),
        "locations": (series.get("locations") or [])[:10],
        "top_terms": (series.get("top_terms") or [])[:12],
        "time_series_peak": local.get("segment_brief", {}).get("peak_day"),
        "numeric_summary_keys": list((profile.get("numeric_summary") or {}).keys())[:10],
        "local_summary": local.get("narrative", {}).get("executive_summary"),
    }
    prompt = (
        "你是 DeepAnalyze 数据分析智能体。请基于给定全量聚合摘要，用中文给出简洁分析结论、"
        "3 条关键发现与 2 条下一步建议。不要编造未给出的数字。\n\n"
        f"数据摘要 JSON：\n{json.dumps(compact, ensure_ascii=False)}"
    )
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "You are DeepAnalyze, an autonomous data science agent."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
        "max_tokens": 1200,
    }
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    url = f"{base}/v1/chat/completions"
    try:
        with httpx.Client(timeout=90.0, trust_env=False) as client:
            response = client.post(url, headers=headers, json=payload)
        if response.status_code >= 400:
            return {"ok": False, "error": response.text[:500]}
        data = response.json()
        answer = (
            (((data.get("choices") or [{}])[0].get("message") or {}).get("content"))
            or data.get("answer")
            or ""
        )
        answer = re.sub(r"\s+", " ", str(answer)).strip()
        return {"ok": True, "answer": answer, "model": model, "endpoint": url}
    except Exception as exc:  # pragma: no cover - network defensive
        return {"ok": False, "error": str(exc)}
