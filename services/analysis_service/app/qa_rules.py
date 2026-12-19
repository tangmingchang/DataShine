"""Answer unambiguous questions with statistics already present in the profile."""

from __future__ import annotations

import re
from typing import Any


_DATASET = r"(?:这(?:份|张|批)(?:数据|表)|(?:当前)?(?:数据集|数据|表格))?"
_COUNTER = r"(?:一共|总共|总计|共有|有|共)*"
_KEYWORD_RANK = (
    r"(?:(?:最高频|(?:出现)?频次最高|最常出现|出现次数最多)的?(?:关键词|词)|"
    r"(?:关键词|高频词|热词)(?:排行|排名)?)"
)
_TEXT_FIELDS = {
    "评论": ("comment_content", "comment_text", "comment", "评论内容", "评论正文", "评论"),
    "正文": ("content", "text", "body", "post_content", "post_text", "正文", "帖子正文"),
}


def _keyword_answer(question: str, profile: dict[str, Any]) -> str | None:
    match = re.fullmatch(
        rf"(?:帮我(?:看一下|统计|列出)?|列出|统计)?"
        rf"(?:(?P<field>[^，。？、和及与]+?)(?:字段|列)?(?:中的?|里面的?|里的?|的))?"
        rf"(?:(?:前|TOP)\s*(?P<limit>[1-9]\d?)\s*(?:个|名)?)?"
        rf"{_KEYWORD_RANK}(?:有哪些|是什么|是哪个)?",
        question,
        flags=re.IGNORECASE,
    )
    if not match:
        return None
    field = (match["field"] or "").strip(" 「」`“”")
    blocks = {
        block.get("column"): block.get("top_terms")
        for block in profile.get("text_keywords") or []
        if isinstance(block, dict) and isinstance(block.get("column"), str) and block.get("top_terms")
    }
    if field in blocks:
        fields = [field]
    elif field:
        aliases = _TEXT_FIELDS.get({"评论内容": "评论", "帖子正文": "正文"}.get(field, field), ())
        fields = [column for column in aliases if column in blocks]
    else:
        fields = list(blocks)
    if len(fields) != 1:
        if fields:
            return f"请指定要统计关键词的文本字段：{'、'.join(fields)}。"
        return f"当前画像没有{f'「{field}」的' if field else ''}字段词频，请确认字段并重新运行分析。"

    column = fields[0]
    terms = blocks[column]
    single = any(word in question for word in ("最高", "最常", "最多"))
    count = int(match["limit"]) if match["limit"] else (1 if single else 8)
    ranked = terms[:count]
    if count == 1:
        ranked = [item for item in terms if item["count"] == terms[0]["count"]]
    values = "、".join(f"「{item['term']}」{item['count']} 次" for item in ranked)
    return f"「{column}」字段的高频词：{values}。"


def answer_from_profile(question: str, profile: dict[str, Any]) -> str | None:
    question = question.strip().rstrip("?？。！! ")
    shape = profile.get("shape") or {}
    series = profile.get("chart_series") or {}
    quality = profile.get("quality") or {}
    rows = shape.get("rows", series.get("source_rows"))
    columns = shape.get("columns")

    if re.fullmatch(rf"{_DATASET}{_COUNTER}(?:多少|几)(?:行(?:数据|记录)?|条(?:数据|记录)?)", question):
        if rows is not None:
            return f"当前数据集共有 {rows} 行。"
    if re.fullmatch(rf"{_DATASET}{_COUNTER}(?:多少|几)(?:列|个?(?:字段|变量))", question):
        if columns is not None:
            return f"当前数据集共有 {columns} 列。"
    if re.fullmatch(r"(?:给我|生成)?(?:一份|一个)?数据(?:集)?(?:概览|概况)(?:是什么)?", question):
        if rows is not None and columns is not None:
            return f"当前数据集共有 {rows} 行、{columns} 列。"
    if re.fullmatch(rf"{_DATASET}{_COUNTER}(?:(?:多少|几)(?:条|行)?重复(?:行|记录|数据)|重复(?:行|记录|数据)(?:有)?(?:多少|几)(?:条|行)?)", question):
        if quality.get("duplicate_rows") is not None:
            return f"当前数据集共有 {quality['duplicate_rows']} 行重复记录。"
    if re.fullmatch(rf"{_DATASET}{_COUNTER}(?:多少(?:个)?缺失值|缺失值(?:一共|总共)?(?:有)?多少(?:个)?)", question):
        if quality.get("missing_cells") is not None:
            return f"当前数据集共有 {quality['missing_cells']} 个缺失单元格。"
    if re.fullmatch(
        r"(?:缺失值(?:主要)?(?:集中|分布|出现|在)(?:在)?(?:哪(?:些|个)(?:字段|列)|哪里)|"
        r"哪(?:些|个)(?:字段|列)(?:有缺失值|的?缺失值最多))", question
    ):
        missing = quality.get("missing_by_column")
        if missing:
            ranked = sorted(missing.items(), key=lambda pair: pair[1], reverse=True)
            if "最多" in question:
                ranked = [pair for pair in ranked if pair[1] == ranked[0][1]]
            values = "、".join(f"「{field}」{count} 个" for field, count in ranked)
            return f"按字段统计的缺失值：{values}。"
        if quality.get("missing_cells") == 0:
            return "当前数据集没有缺失值。"

    if re.fullmatch(r"哪(?:个|些)(?:属地|地区|城市|省份)(?:的)?(?:声量|记录数|数据量|出现次数)(?:最高|最多)", question):
        field = series.get("location_field")
        fields = (profile.get("column_roles") or {}).get("location")
        if fields is None:
            return None
        if field not in fields or not series.get("locations"):
            return "当前画像没有可用于排名的属地统计。请确认数据中含有属地字段。"
        locations = series["locations"]
        highest = max(item["value"] for item in locations)
        leaders = [f"「{item['label']}」" for item in locations if item["value"] == highest]
        if len(leaders) > 1:
            return f"按「{field}」字段的记录数统计，{'、'.join(leaders)}并列第一，各有 {highest} 条。"
        return f"按「{field}」字段的记录数统计，{leaders[0]}最多，共 {highest} 条。"

    return _keyword_answer(question, profile)
