from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from .deepanalyze_bridge import deepanalyze_status, enrich_with_deepanalyze


SKILL_ROOT = (
    Path(__file__).resolve().parents[3]
    / "skills"
    / "data-analysis-report-agent-bzwh321"
    / "data-analysis-report-agent"
)
CASE_ID = "weibo-nongfu-fukushima"


def skill_status() -> dict[str, Any]:
    installed = SKILL_ROOT.exists() and (SKILL_ROOT / "SKILL.md").exists()
    case_dir = SKILL_ROOT / "cases" / CASE_ID
    return {
        "installed": installed,
        "identifier": "data-analysis-report-agent-bzwh321",
        "skill_name": "data-analysis-report-agent",
        "skill_path": str(SKILL_ROOT) if installed else None,
        "case_id": CASE_ID,
        "case_ready": case_dir.exists(),
        "source": "redskill + deepanalyze-bridge",
        "deepanalyze": deepanalyze_status(),
    }


def _pct(part: float, whole: float) -> float:
    if whole <= 0:
        return 0.0
    return round(part / whole * 100, 2)


def build_skill_report(profile: dict[str, Any], question: str | None = None) -> dict[str, Any]:
    """Build a skill-contract report from the analyzed profile (deterministic)."""
    series = profile.get("chart_series") or {}
    rows = int(series.get("source_rows") or profile.get("shape", {}).get("rows") or 0)
    posts = int(series.get("unique_posts") or 0)
    locations = series.get("locations") or []
    terms = series.get("top_terms") or profile.get("top_terms") or []
    timeline = series.get("time_series") or []
    gender = series.get("gender_share") or []
    keyword = series.get("keyword") or profile.get("dataset_name") or CASE_ID
    corr = profile.get("correlation") or {}

    top_loc = locations[0] if locations else None
    top_term = terms[0] if terms else None
    peak_day = max(timeline, key=lambda item: item.get("value", 0)) if timeline else None
    avg_daily = (sum(item.get("value", 0) for item in timeline) / len(timeline)) if timeline else 0
    like_comment_corr = None
    if "liked_count" in corr and "comment_count" in corr.get("liked_count", {}):
        like_comment_corr = corr["liked_count"]["comment_count"]

    findings: list[dict[str, Any]] = [
        {
            "title": "样本覆盖",
            "content": f"当前案例共 {rows} 条评论样本、约 {posts} 条原帖线索，关键词为「{keyword}」。",
            "data_source": "chart_series.source_rows / chart_series.unique_posts",
            "impact_pct": 100.0,
        }
    ]

    if top_loc:
        share = _pct(float(top_loc["value"]), float(rows))
        findings.append(
            {
                "title": "属地声量集中",
                "content": (
                    f"评论属地 TOP1 为「{top_loc['label']}」，贡献 {top_loc['value']} 条"
                    f"（约占全量评论 {share}%）。"
                ),
                "data_source": "chart_series.locations[0]",
                "impact_pct": share,
            }
        )

    if gender:
        gender_text = "、".join(f"{item['label']}{item['value']}条" for item in gender[:3])
        male = next((item for item in gender if item.get("label") == "男"), None)
        findings.append(
            {
                "title": "评论群体结构",
                "content": f"性别结构为 {gender_text}。",
                "data_source": "chart_series.gender_share",
                "impact_pct": _pct(float(male["value"]), float(rows)) if male else 0.0,
            }
        )

    if peak_day:
        spike_ratio = round(float(peak_day["value"]) / avg_daily, 2) if avg_daily else 0
        findings.append(
            {
                "title": "评论热度峰值",
                "content": (
                    f"按日聚合后，峰值出现在 {peak_day['date']}，当日 {peak_day['value']} 条评论"
                    f"（约为日均 {spike_ratio} 倍）。"
                ),
                "data_source": "chart_series.time_series",
                "impact_pct": _pct(float(peak_day["value"]), float(rows)),
            }
        )

    if like_comment_corr is not None:
        findings.append(
            {
                "title": "互动指标联动",
                "content": f"原帖去重后，点赞与评论相关系数为 {like_comment_corr}。",
                "data_source": "correlation.liked_count.comment_count",
                "impact_pct": round(abs(float(like_comment_corr)) * 100, 2),
            }
        )

    if top_term:
        findings.append(
            {
                "title": "文本讨论焦点",
                "content": f"全量评论文本高频词 TOP1 为「{top_term['term']}」（{top_term['count']} 次）。",
                "data_source": "chart_series.top_terms[0]",
                "impact_pct": _pct(float(top_term["count"]), float(max(rows, 1))),
            }
        )

    loc_list = "、".join(f"{item['label']}({item['value']})" for item in locations[:5]) or "暂无"
    term_list = "、".join(item["term"] for item in terms[:6]) or "暂无"
    summary = (
        f"围绕「{keyword}」的微博样本共 {rows} 条评论、约 {posts} 条原帖。"
        f"属地声量靠前为 {loc_list}；"
        + (f"热度峰值日为 {peak_day['date']}（{peak_day['value']} 条）；" if peak_day else "")
        + (f"点赞-评论相关为 {like_comment_corr}；" if like_comment_corr is not None else "")
        + f"文本焦点词包括 {term_list}。"
    )

    report = {
        "skill": "data-analysis-report-agent",
        "skill_identifier": "data-analysis-report-agent-bzwh321",
        "case_id": CASE_ID,
        "question": question
        or "当前数据的核心分布、关键指标与主要发现是什么？",
        "executive_summary": summary,
        "findings": findings,
        "analysis_material_pack": {
            "material_goal": "为可视化工坊与后续报告复用提供全量证据。",
            "diagnosis_frame": {
                "target_metric": "comment_volume",
                "movement_claim": f"样本内评论量为 {rows}，原帖约 {posts} 条。",
                "time_window": f"{timeline[0]['date']} ~ {timeline[-1]['date']}" if len(timeline) >= 2 else "unknown",
                "judgement": "样本呈现属地集中与阶段性热度峰值特征。",
            },
            "driver_tree": [
                {
                    "id": "driver_location",
                    "driver": "属地集中",
                    "rank": 1,
                    "claim": f"TOP 属地贡献主要评论声量：{loc_list}",
                    "contribution": {
                        "value": _pct(float(top_loc["value"]), float(rows)) if top_loc else 0.0,
                        "unit": "percentage_points",
                    },
                    "evidence_refs": ["chart_series.locations"],
                    "context_inheritance": {
                        "inherits_from": "diagnosis_frame",
                        "metric": "comment_volume",
                        "time_window": "full_sample",
                        "parent_claim_ref": "diagnosis_frame.movement_claim",
                        "analysis_scope": "仅解释属地结构，不独立解释全部舆情成因。",
                    },
                    "subdrivers": [
                        {
                            "id": "subdriver_top_location",
                            "parent_driver_id": "driver_location",
                            "hypothesis": "少数属地贡献了不成比例的评论量",
                            "claim_scope": "within_parent_driver",
                            "linkage_type": "segment",
                            "inheritance_statement": "该子驱动仅解释属地集中现象。",
                            "support_status": "supported",
                            "evidence_refs": ["chart_series.locations[0]"],
                            "possible_analysis": "对比原帖属地与评论属地差异",
                            "chart_candidates": ["geo_rank", "grouped_bar"],
                        },
                        {
                            "id": "subdriver_gender_mix",
                            "parent_driver_id": "driver_location",
                            "hypothesis": "属地内评论群体存在性别结构差异",
                            "claim_scope": "within_parent_driver",
                            "linkage_type": "segment",
                            "inheritance_statement": "该子驱动仅解释属地内群体结构。",
                            "support_status": "supported" if gender else "needs_data",
                            "evidence_refs": ["chart_series.gender_share"],
                            "possible_analysis": "按属地交叉性别做分组柱状图",
                            "chart_candidates": ["grouped_bar", "donut"],
                        },
                    ],
                    "chart_candidates": ["geo_rank", "donut"],
                },
                {
                    "id": "driver_tempo",
                    "driver": "时序热度",
                    "rank": 2,
                    "claim": f"评论热度在 {peak_day['date'] if peak_day else '若干日期'} 出现峰值",
                    "contribution": {
                        "value": _pct(float(peak_day["value"]), float(rows)) if peak_day else 0.0,
                        "unit": "percentage_points",
                    },
                    "evidence_refs": ["chart_series.time_series"],
                    "context_inheritance": {
                        "inherits_from": "diagnosis_frame",
                        "metric": "comment_volume",
                        "time_window": "daily",
                        "parent_claim_ref": "diagnosis_frame.movement_claim",
                        "analysis_scope": "仅解释时间分布，不推断外部事件因果。",
                    },
                    "subdrivers": [
                        {
                            "id": "subdriver_peak_day",
                            "parent_driver_id": "driver_tempo",
                            "hypothesis": "峰值日显著高于日均",
                            "claim_scope": "within_parent_driver",
                            "linkage_type": "temporal",
                            "inheritance_statement": "该子驱动仅解释时序峰值。",
                            "support_status": "supported" if peak_day else "needs_data",
                            "evidence_refs": ["chart_series.time_series"],
                            "possible_analysis": "叠加原帖发布时间做传播节点分析",
                            "chart_candidates": ["line", "area"],
                        },
                        {
                            "id": "subdriver_duration",
                            "parent_driver_id": "driver_tempo",
                            "hypothesis": "讨论在多日内持续，而非单日噪音",
                            "claim_scope": "within_parent_driver",
                            "linkage_type": "temporal",
                            "inheritance_statement": "该子驱动仅解释讨论持续区间。",
                            "support_status": "supported" if len(timeline) >= 2 else "needs_data",
                            "evidence_refs": ["chart_series.time_series"],
                            "possible_analysis": "计算活跃天数与衰减曲线",
                            "chart_candidates": ["area", "line"],
                        },
                    ],
                    "chart_candidates": ["line", "area"],
                },
            ],
            "chart_inventory": [
                {"chart_id": "geo_rank", "title": "地域声量", "source_ref": "chart_series.locations"},
                {"chart_id": "area", "title": "评论热度时序", "source_ref": "chart_series.time_series"},
                {"chart_id": "heatmap", "title": "互动相关", "source_ref": "correlation"},
                {"chart_id": "word_rank", "title": "词频排行", "source_ref": "chart_series.top_terms"},
            ],
            "react_context_projection": {
                "context_id": CASE_ID,
                "provider": "AnalysisMaterialContext",
                "inheritance_index": {
                    "subdriver_top_location": {
                        "parent_driver_id": "driver_location",
                        "parent_claim": f"TOP 属地贡献主要评论声量：{loc_list}",
                        "parent_contribution": {
                            "value": _pct(float(top_loc["value"]), float(rows)) if top_loc else 0.0,
                            "unit": "percentage_points",
                        },
                        "parent_analysis_scope": "仅解释属地结构，不独立解释全部舆情成因。",
                        "inherited_metric": "comment_volume",
                        "inherited_time_window": "full_sample",
                        "claim_scope": "within_parent_driver",
                        "linkage_type": "segment",
                        "inheritance_statement": "该子驱动仅解释属地集中现象。",
                    },
                    "subdriver_gender_mix": {
                        "parent_driver_id": "driver_location",
                        "parent_claim": f"TOP 属地贡献主要评论声量：{loc_list}",
                        "parent_contribution": {
                            "value": _pct(float(top_loc["value"]), float(rows)) if top_loc else 0.0,
                            "unit": "percentage_points",
                        },
                        "parent_analysis_scope": "仅解释属地结构，不独立解释全部舆情成因。",
                        "inherited_metric": "comment_volume",
                        "inherited_time_window": "full_sample",
                        "claim_scope": "within_parent_driver",
                        "linkage_type": "segment",
                        "inheritance_statement": "该子驱动仅解释属地内群体结构。",
                    },
                    "subdriver_peak_day": {
                        "parent_driver_id": "driver_tempo",
                        "parent_claim": f"评论热度在 {peak_day['date'] if peak_day else '若干日期'} 出现峰值",
                        "parent_contribution": {
                            "value": _pct(float(peak_day["value"]), float(rows)) if peak_day else 0.0,
                            "unit": "percentage_points",
                        },
                        "parent_analysis_scope": "仅解释时间分布，不推断外部事件因果。",
                        "inherited_metric": "comment_volume",
                        "inherited_time_window": "daily",
                        "claim_scope": "within_parent_driver",
                        "linkage_type": "temporal",
                        "inheritance_statement": "该子驱动仅解释时序峰值。",
                    },
                    "subdriver_duration": {
                        "parent_driver_id": "driver_tempo",
                        "parent_claim": f"评论热度在 {peak_day['date'] if peak_day else '若干日期'} 出现峰值",
                        "parent_contribution": {
                            "value": _pct(float(peak_day["value"]), float(rows)) if peak_day else 0.0,
                            "unit": "percentage_points",
                        },
                        "parent_analysis_scope": "仅解释时间分布，不推断外部事件因果。",
                        "inherited_metric": "comment_volume",
                        "inherited_time_window": "daily",
                        "claim_scope": "within_parent_driver",
                        "linkage_type": "temporal",
                        "inheritance_statement": "该子驱动仅解释讨论持续区间。",
                    },
                },
                "display_rules": [
                    "Render parent claim, parent contribution, and parent analysis scope on every subdriver card."
                ],
            },
            "ppt_usage_notes": [
                "优先使用 geo_rank / area / word_rank 三页讲述样本结构、热度与焦点词。"
            ],
        },
        "data_gaps": [
            "当前结论基于已接入样本，不宜外推至总体。",
            "未接入外部权威数据源，事实层面需另行核验。",
            "文本分析基于简单词频，未做情感极性与主题模型。",
        ],
        "chart_instructions": [
            {
                "chart_type": "geo_rank",
                "title": "评论属地声量排行",
                "source_ref": "chart_series.locations",
                " Enc": "comment_ip_location",
                "y": "count",
            },
            {
                "chart_type": "area",
                "title": "评论热度时序",
                "source_ref": "chart_series.time_series",
                "x": "date",
                "y": "value",
            },
            {
                "chart_type": "word_rank",
                "title": "讨论关键词排行",
                "source_ref": "chart_series.top_terms",
                "x": "term",
                "y": "count",
            },
        ],
        "next_steps": [
            "在可视化工坊切换到地域分布图、面积图与词频排行图复核证据。",
            "如需主题聚类，可继续对 comment_content 做 TF-IDF / LDA。",
            "若要生成 PPT，可将本报告作为 analysis_material_pack 交给报告编排技能。",
        ],
        "skill_refs": {
            "skill_md": str(SKILL_ROOT / "SKILL.md"),
            "case_yaml": str(SKILL_ROOT / "cases" / CASE_ID / "case.yaml"),
            "semantic_layer": str(SKILL_ROOT / "cases" / CASE_ID / "semantic_layer.yaml"),
        },
    }

    report = enrich_with_deepanalyze(profile, question, report)
    validation = _validate_report(report)
    report["validation"] = validation
    return report


def _validate_report(report: dict[str, Any]) -> dict[str, Any]:
    harness = SKILL_ROOT / "harness"
    if not harness.exists():
        return {"ok": False, "errors": ["skill harness not found"], "warnings": []}
    sys.path.insert(0, str(SKILL_ROOT))
    try:
        from harness.output_validator import validate_final_output

        ok, messages = validate_final_output(report)
        errors = [msg for msg in messages if not str(msg).startswith("WARNING")]
        warnings = [msg for msg in messages if str(msg).startswith("WARNING")]
        return {"ok": bool(ok), "errors": errors, "warnings": warnings}
    except Exception as exc:  # pragma: no cover - defensive
        return {"ok": False, "errors": [str(exc)], "warnings": []}
    finally:
        if str(SKILL_ROOT) in sys.path:
            sys.path.remove(str(SKILL_ROOT))


def render_report_html(report: dict[str, Any], chart_images: list[dict[str, str]] | None = None) -> str:
    findings = "".join(
        f"<article class='finding'><h3>{item['title']}</h3><p>{item['content']}</p>"
        f"<small>来源：{item.get('data_source', '')}</small></article>"
        for item in report.get("findings", [])
    )
    charts_markup = ""
    for item in chart_images or []:
        uri = str(item.get("data_uri") or "")
        if uri:
            charts_markup += (
                f"<figure class='chart-fig'><figcaption>{item.get('title', '')}</figcaption>"
                f"<img src='{uri}' alt='{item.get('title', 'chart')}'/></figure>"
            )
    gaps = "".join(f"<li>{item}</li>" for item in report.get("data_gaps", []))
    steps = "".join(f"<li>{item}</li>" for item in report.get("next_steps", []))
    deep = report.get("deepanalyze") or {}
    sections = "".join(
        f"<article class='finding'><h3>{item.get('stage')} · {item.get('title')}</h3>"
        f"<p>{item.get('content')}</p></article>"
        for item in (deep.get("sections") or [])
    )
    methods = "".join(
        f"<li><strong>{item.get('method')}</strong> — {item.get('reason') or ''}</li>"
        for item in (report.get("method_playbook") or [])
    )
    metrics = "".join(
        f"<li>{item.get('field')}: mean={item.get('mean')}, min={item.get('min')}, max={item.get('max')}</li>"
        for item in (report.get("metric_brief") or [])[:8]
    )
    validation = report.get("validation") or {}
    status = "通过" if validation.get("ok") else "未通过"
    da_badge = "DeepAnalyze 风格流水线"
    if (deep.get("status") or {}).get("remote_enabled"):
        da_badge += " · 远程 API 已配置"
    engine_badge = "LLM 洞察 · DeepSeek" if report.get("llm_engine") == "deepseek" else "规则引擎 · 本地流水线"
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>数据分析报告</title>
<style>
body{{font-family:"Noto Sans SC",sans-serif;margin:0;background:#f4f6f8;color:#152033;}}
main{{max-width:920px;margin:32px auto;padding:28px;background:#fff;border-radius:16px;box-shadow:0 8px 24px rgba(0,0,0,.06);}}
h1{{font-size:28px;margin:0 0 8px}} h2{{font-size:20px;margin:28px 0 12px}}
.badge{{display:inline-block;padding:4px 10px;border-radius:999px;background:#d9f3f0;color:#067a71;font-weight:800;font-size:12px;margin-right:8px}}
.badge.llm{{background:#d4f542;color:#0a0a0a}}
.summary{{font-size:16px;line-height:1.7;background:#f0faf8;padding:16px;border-radius:12px;white-space:pre-wrap}}
.finding{{border:1px solid #e4e8ee;border-radius:12px;padding:14px;margin:10px 0}}
.finding h3{{margin:0 0 8px;font-size:17px}} .finding small{{color:#667085}}
.chart-fig{{margin:14px 0;padding:12px;border:1px solid #e4e8ee;border-radius:12px;background:#fff}}
.chart-fig figcaption{{font-weight:700;font-size:14px;margin-bottom:8px}}
.chart-fig img{{max-width:100%;height:auto;border-radius:8px}}
</style></head><body><main>
<span class="badge">RedSkill · data-analysis-report-agent</span>
<span class="badge">{da_badge}</span>
<span class="badge llm">{engine_badge}</span>
<h1>可审查数据分析报告</h1>
<p>案例：{report.get('case_id')} · 校验：{status}</p>
<p><small>灵感与可选远程引擎来自 <a href="https://github.com/ruc-datalab/DeepAnalyze">ruc-datalab/DeepAnalyze</a>；图表与结论基于全量聚合。</small></p>
<h2>问题</h2><p>{report.get('question')}</p>
<h2>执行摘要</h2><div class="summary">{report.get('executive_summary')}</div>
{f"<h2>报告配图（Python/matplotlib）</h2>{charts_markup}" if charts_markup else ""}
<h2>DeepAnalyze 流水线</h2>{sections or "<p>暂无</p>"}
<h2>主要发现</h2>{findings}
<h2>数值画像</h2><ul>{metrics or "<li>暂无</li>"}</ul>
<h2>方法建议</h2><ul>{methods or "<li>暂无</li>"}</ul>
<h2>数据边界</h2><ul>{gaps}</ul>
<h2>下一步</h2><ul>{steps}</ul>
</main></body></html>"""
