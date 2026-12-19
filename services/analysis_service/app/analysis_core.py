from __future__ import annotations

import io
import math
import re
from collections import Counter
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd


_TEXT_STOP_WORDS = {
    "一个", "这个", "那个", "就是", "不是", "可以", "没有", "还是", "什么", "我们", "你们", "他们",
    "相关", "进行", "微博", "转发", "评论", "点赞",
    "真的", "非常", "觉得", "感觉", "比较", "有点", "已经", "现在", "时候", "因为", "所以",
    "但是", "而且", "如果", "然后", "这样", "那样", "这些", "那些", "自己", "知道", "应该",
    "可能", "其实", "只是", "不能", "不会", "这部", "那部", "一部", "也是", "还有", "以及",
}

# 网址/链接/DOM 片段不参与词频，否则 douban、com、www 这类词会挤掉真正的评论关键词。
_TEXT_NOISE = {
    "http", "https", "www", "com", "cn", "net", "org", "io", "co", "html", "htm", "php",
    "douban", "group", "topic", "detail", "subject", "spm_id", "spm", "href", "src",
}

_URL_PATTERN = re.compile(
    r"(?:https?://|www\.)\S+|\b[A-Za-z0-9-]+\.(?:com|cn|net|org|io|co)\b\S*",
    re.IGNORECASE,
)

try:  # jieba 是可选依赖，缺失时退化为正则切词
    import jieba

    jieba.setLogLevel(60)
    _HAS_JIEBA = True
except Exception:  # pragma: no cover
    _HAS_JIEBA = False

_CN_TOKEN = re.compile(r"[\u4e00-\u9fa5]+")
_EN_TOKEN = re.compile(r"[A-Za-z][A-Za-z0-9_]*")
_FALLBACK_TOKEN = re.compile(r"[\u4e00-\u9fa5]{2,8}|[A-Za-z][A-Za-z0-9_]{2,}")


def _text_tokens(value: str) -> list[str]:
    text = _URL_PATTERN.sub(" ", value)
    candidates = jieba.lcut(text) if _HAS_JIEBA else _FALLBACK_TOKEN.findall(text)
    tokens: list[str] = []
    for token in candidates:
        token = token.strip()
        lowered = token.lower()
        if not token or token.isdigit() or lowered in _TEXT_NOISE or token in _TEXT_STOP_WORDS:
            continue
        if _CN_TOKEN.fullmatch(token):
            if len(token) < 2:
                continue
        elif not _EN_TOKEN.fullmatch(token) or len(token) < 2:
            continue
        tokens.append(token)
    return tokens


def _text_keywords(frame: pd.DataFrame, roles: dict[str, list[str]]) -> list[dict[str, Any]]:
    """按字段输出评论/正文的分词词频，供数据问答直接引用。"""
    preferred = [col for col in ("comment_content", "content") if col in frame.columns]
    columns = preferred or [
        col for col in roles["text"] if col.lower() not in {"keyword", "title", "platform"}
    ][:1]
    output: list[dict[str, Any]] = []
    for column in columns[:2]:
        series = frame[column].dropna().astype(str)
        if column == "content" and "platform_post_id" in frame.columns:
            series = frame.drop_duplicates(subset=["platform_post_id"])[column].dropna().astype(str)
        counter: Counter[str] = Counter()
        for value in series:
            counter.update(_text_tokens(value))
        output.append(
            {
                "column": column,
                "documents": int(len(series)),
                "top_terms": [
                    {"term": term, "count": count} for term, count in counter.most_common(12)
                ],
                "samples": [value.strip()[:90] for value in series.head(3)],
            }
        )
    return output



@dataclass(frozen=True)
class DatasetProfile:
    frame: pd.DataFrame
    column_types: dict[str, str]


ANALYSIS_METHOD_LIBRARY: list[dict[str, str]] = [
    {"name": "描述性统计", "source": "datashine + pandas.describe", "use_case": "快速理解中心趋势、离散程度、缺失、重复、异常和字段分布。"},
    {"name": "相关性分析", "source": "pandas.DataFrame.corr", "use_case": "判断两个或多个数值指标之间是否同步变化。"},
    {"name": "假设检验", "source": "datashine + SciPy stats", "use_case": "把业务问题写成原假设/备择假设，检验差异是否显著。"},
    {"name": "方差分析", "source": "datashine + SciPy stats", "use_case": "比较多个地区、渠道、性别或用户组之间的均值差异。"},
    {"name": "回归分析", "source": "datashine + scikit-learn", "use_case": "解释点赞、评论、转发、收入等连续指标受哪些因素影响。"},
    {"name": "分类建模", "source": "scikit-learn supervised learning", "use_case": "预测高互动、正负面、是否转化、是否异常等离散标签。"},
    {"name": "聚类分析", "source": "datashine + scikit-learn clustering", "use_case": "将用户、帖子、城市或商品按相似模式自动分群。"},
    {"name": "主成分分析", "source": "datashine + scikit-learn PCA", "use_case": "多指标降维，构建综合热度、风险或价值评分。"},
    {"name": "文本特征分析", "source": "scikit-learn TF-IDF", "use_case": "从评论、标题、摘要等文本中抽取关键词、主题和文本向量。"},
    {"name": "时间序列分析", "source": "pandas time series", "use_case": "观察热度、访问量、转化等指标随时间变化。"},
    {"name": "异常检测", "source": "scikit-learn outlier detection", "use_case": "发现异常峰值、刷量嫌疑、极端互动帖子或异常用户行为。"},
    {"name": "非参数统计", "source": "datashine + SciPy stats", "use_case": "样本较小、分布偏态或不满足正态假设时做稳健推断。"},
    {"name": "卡方检验", "source": "datashine + SciPy chi2", "use_case": "检验分类变量关联，如属地与情感标签、渠道与转化是否独立。"},
    {"name": "置信区间估计", "source": "datashine + SciPy stats", "use_case": "为均值、比例等指标给出区间估计，量化抽样不确定性。"},
    {"name": "A/B 检验", "source": "datashine experiment design", "use_case": "比较两组内容、文案或投放策略的互动与转化差异是否显著。"},
    {"name": "情感分析", "source": "规则词典 + 文本打分", "use_case": "对评论、帖子做正负向与中性倾向判定，追踪舆情走势。"},
    {"name": "主题模型", "source": "LDA / NMF", "use_case": "从海量评论中自动发现议题簇，支撑议题拆解与内容运营。"},
    {"name": "关联规则挖掘", "source": "Apriori / FP-Growth", "use_case": "发现共现模式，如高频词组合、属性组合与高互动标签。"},
    {"name": "特征工程", "source": "pandas + scikit-learn", "use_case": "构造互动比、时段、文本长度等衍生变量，提升后续建模效果。"},
    {"name": "生存分析", "source": "lifelines / Kaplan-Meier", "use_case": "分析话题热度衰减、用户留存或内容生命周期曲线。"},
    {"name": "因果推断", "source": "匹配 / 双重差分", "use_case": "在观测数据中估计干预对互动或口碑的因果效应。"},
    {"name": "面板数据分析", "source": "statsmodels panel", "use_case": "同时利用截面与时间维度，解释多主体随时间变化的指标。"},
    {"name": "贝叶斯推断", "source": "PyMC / conjugate priors", "use_case": "小样本或先验信息可用时，更新转化率、好评率等后验分布。"},
    {"name": "网络分析", "source": "NetworkX graph metrics", "use_case": "分析转发链、用户提及关系与关键意见领袖节点。"},
]


# Chart taxonomy aligned with《Python 数据可视化之美》
# https://github.com/Easy-Shu/Beautiful-Visualization-with-Python
VISUALIZATION_METHOD_LIBRARY: list[dict[str, str]] = [
    {"chart": "分组柱状图", "family": "类别比较", "chapter": "第4章", "id": "grouped_bar", "best_for": "比较不同类别、渠道、地区、性别的汇总指标。"},
    {"chart": "条形排行图", "family": "类别比较", "chapter": "第4章", "id": "rank_bar", "best_for": "展示 TOP N 作者、地区、关键词、内容来源。"},
    {"chart": "棒棒糖图", "family": "类别比较", "chapter": "第4章", "id": "lollipop", "best_for": "用点线强调类别排序，减少视觉噪音。"},
    {"chart": "散点图", "family": "数据关系", "chapter": "第5章", "id": "scatter", "best_for": "观察两个数值字段的相关关系和离群点。"},
    {"chart": "气泡图", "family": "数据关系", "chapter": "第5章", "id": "bubble", "best_for": "在散点基础上加入第三个数值指标表达规模。"},
    {"chart": "直方图", "family": "数据分布", "chapter": "第6章", "id": "histogram", "best_for": "观察单个数值字段的分布形态、偏态和长尾。"},
    {"chart": "箱线图", "family": "数据分布", "chapter": "第6章", "id": "boxplot", "best_for": "比较分组内数值分布、中位数和异常点。"},
    {"chart": "折线图", "family": "时间序列", "chapter": "第7章", "id": "line", "best_for": "观察日期、小时、月份等时间字段上的趋势。"},
    {"chart": "面积图", "family": "时间序列", "chapter": "第7章", "id": "area", "best_for": "展示时间趋势中的总量变化和结构堆叠。"},
    {"chart": "环图", "family": "局部整体", "chapter": "第8章", "id": "donut", "best_for": "展示类别占比构成，如性别或属地结构。"},
    {"chart": "饼图", "family": "局部整体", "chapter": "第8章", "id": "pie", "best_for": "直观展示局部占整体的比例结构。"},
    {"chart": "雷达图", "family": "高维数据", "chapter": "第9章", "id": "radar", "best_for": "多指标均值轮廓对比，适合综合画像。"},
    {"chart": "相关性热力图", "family": "高维数据", "chapter": "第9章", "id": "heatmap", "best_for": "展示多个数值字段两两相关强度。"},
    {"chart": "地域分布图", "family": "地理空间", "chapter": "第10章", "id": "geo_rank", "best_for": "展示省份、城市、IP 属地的空间声量分布。"},
    {"chart": "词频排行图", "family": "文本分析", "chapter": "文本分析", "id": "word_rank", "best_for": "展示正文、评论等文本字段中的高频词和关键词。"},
    {"chart": "词云图", "family": "文本分析", "chapter": "文本分析", "id": "word_cloud", "best_for": "以词云方式呈现文本焦点与主题分布。"},
]


SOCIAL_TEXT_COLUMNS = {"content", "comment_content", "text", "title", "正文", "评论", "评论内容", "帖子内容"}
SOCIAL_METRIC_HINTS = ("like", "liked", "comment", "share", "repost", "attitude", "count", "点赞", "评论", "转发", "分享")
LOCATION_HINTS = ("location", "province", "city", "ip", "地区", "省", "市", "属地")
GENDER_HINTS = ("gender", "sex", "性别")
TIME_HINTS = ("time", "date", "created", "crawl", "时间", "日期")


def read_csv_text(csv_text: str) -> pd.DataFrame:
    if not csv_text or not csv_text.strip():
        raise ValueError("csv_text 不能为空")
    frame = pd.read_csv(io.StringIO(csv_text.strip()))
    if frame.empty:
        raise ValueError("CSV 至少需要包含一行数据")
    return frame


def _infer_column_types(frame: pd.DataFrame) -> dict[str, str]:
    result: dict[str, str] = {}
    for column in frame.columns:
        series = frame[column]
        lowered = str(column).lower()
        if _is_url_column(lowered):
            result[column] = "url"
            continue
        if _is_identifier_column(lowered):
            result[column] = "identifier"
            continue
        if pd.api.types.is_numeric_dtype(series):
            if any(hint in lowered for hint in TIME_HINTS) and _looks_like_epoch(series):
                result[column] = "datetime"
            else:
                result[column] = "numeric"
            continue
        non_null = series.dropna().astype(str)
        if non_null.empty:
            result[column] = "text"
            continue
        if non_null.str.startswith(("http://", "https://")).mean() >= 0.65:
            result[column] = "url"
            continue
        if any(hint in lowered for hint in TIME_HINTS) or non_null.str.contains(
            r"\d{2,4}[-/]\d{1,2}[-/]\d{1,2}", regex=True
        ).mean() >= 0.75:
            parsed = pd.to_datetime(non_null, errors="coerce")
            if parsed.notna().mean() >= 0.75:
                result[column] = "datetime"
                continue
        unique_ratio = non_null.nunique() / max(len(non_null), 1)
        avg_len = non_null.map(len).mean()
        if avg_len >= 18 or column in SOCIAL_TEXT_COLUMNS:
            result[column] = "text"
        elif unique_ratio <= 0.5 or non_null.nunique() <= max(20, int(len(non_null) * 0.5)):
            result[column] = "categorical"
        else:
            result[column] = "text"
    return result


def _is_identifier_column(lowered: str) -> bool:
    return lowered == "id" or lowered.endswith("_id") or lowered in {
        "platform_post_id",
        "author_id",
        "comment_id",
        "reply_comment_id",
        "comment_user_id",
        "mid",
        "uid",
    }


def _is_url_column(lowered: str) -> bool:
    return "url" in lowered or "link" in lowered or "avatar" in lowered


def _looks_like_epoch(series: pd.Series) -> bool:
    values = pd.to_numeric(series, errors="coerce").dropna()
    if values.empty:
        return False
    median = values.median()
    return 946684800 <= median <= 4102444800


def _numeric_summary(frame: pd.DataFrame) -> dict[str, dict[str, float | int | None]]:
    numeric = _analytic_numeric_frame(frame)
    summary: dict[str, dict[str, float | int | None]] = {}
    for column in numeric.columns:
        series = numeric[column].dropna()
        if series.empty:
            summary[column] = {"count": 0, "mean": None, "std": None, "min": None, "median": None, "max": None}
            continue
        summary[column] = {
            "count": int(series.count()),
            "mean": round(float(series.mean()), 4),
            "std": round(float(series.std(ddof=1)), 4) if len(series) > 1 else 0.0,
            "min": round(float(series.min()), 4),
            "median": round(float(series.median()), 4),
            "max": round(float(series.max()), 4),
        }
    return summary


def _categorical_summary(frame: pd.DataFrame, column_types: dict[str, str]) -> dict[str, dict[str, Any]]:
    output: dict[str, dict[str, Any]] = {}
    for column, kind in column_types.items():
        if kind not in {"categorical", "text"}:
            continue
        values = frame[column].dropna().astype(str)
        output[column] = {
            "unique": int(values.nunique()),
            "top_values": values.value_counts().head(8).to_dict(),
        }
    return output


def _correlation(frame: pd.DataFrame) -> dict[str, dict[str, float | None]]:
    numeric = _analytic_numeric_frame(frame)
    if numeric.shape[1] < 2:
        return {}
    corr = numeric.corr(numeric_only=True).replace({np.nan: None})
    return {
        row: {col: (round(float(value), 4) if value is not None and not pd.isna(value) else None) for col, value in values.items()}
        for row, values in corr.to_dict(orient="index").items()
    }


def _post_id_column(frame: pd.DataFrame) -> str | None:
    for column in frame.columns:
        lowered = column.lower()
        if lowered in {"platform_post_id", "post_id", "mid", "id", "微博id", "帖子id"}:
            return column
    return None


def _category_rank_series(frame: pd.DataFrame, roles: dict[str, list[str]], limit: int = 12) -> tuple[str | None, list[dict[str, Any]]]:
    """Build a TOP-N categorical rank series for bar charts when geo fields are absent."""
    preferred = [
        "comment_ip_location",
        "ip_location",
        "author_name",
        "source_type",
        "page_title",
        "platform",
        "keyword",
    ]
    candidates: list[str] = []
    for column in preferred:
        if column in frame.columns:
            candidates.append(column)
    for column in roles.get("location", []) + roles.get("category", []):
        if column in frame.columns and column not in candidates:
            candidates.append(column)

    skip = {"id", "url", "source_url", "content", "text", "comment_content"}
    for column in candidates:
        if column.lower() in skip:
            continue
        series = frame[column].dropna().astype(str).str.strip()
        series = series[series != ""]
        if series.empty:
            continue
        counts = series.value_counts().head(limit)
        if counts.empty:
            continue
        return column, [{"label": str(label)[:24], "value": int(value)} for label, value in counts.items()]
    return None, []


def _analytic_numeric_frame(frame: pd.DataFrame) -> pd.DataFrame:
    """Build numeric frame for stats/correlation.

    Weibo comment CSVs repeat post-level metrics on every comment row.
    Aggregate those to unique posts so correlation uses the full case correctly.
    """
    numeric = frame.select_dtypes(include=[np.number])
    keep = [
        column
        for column in numeric.columns
        if not _is_identifier_column(column.lower())
        and not any(hint in column.lower() for hint in TIME_HINTS)
        and numeric[column].notna().mean() >= 0.2
    ]
    if not keep:
        return numeric.iloc[:, 0:0]

    post_id_col = _post_id_column(frame)
    if not post_id_col:
        return numeric[keep]

    post_level = [
        column
        for column in keep
        if re.search(r"^(liked_count|comment_count|share_count|repost_count)$", column, re.I)
        or (
            re.search(r"点赞|转发", column)
            and "comment" not in column.lower()
            and "评论" not in column
        )
    ]
    comment_level = [column for column in keep if column not in post_level]
    aggregations: dict[str, str] = {column: "first" for column in post_level}
    aggregations.update({column: "mean" for column in comment_level})
    if not aggregations:
        return numeric[keep]
    grouped = frame.groupby(post_id_col, dropna=False).agg(aggregations)
    return grouped[keep] if all(column in grouped.columns for column in keep) else grouped


def _quality_report(frame: pd.DataFrame) -> dict[str, Any]:
    duplicates = int(frame.duplicated().sum())
    missing = {column: int(count) for column, count in frame.isna().sum().items() if int(count) > 0}
    return {
        "missing_cells": int(frame.isna().sum().sum()),
        "missing_by_column": missing,
        "duplicate_rows": duplicates,
        "recommendations": _quality_recommendations(missing, duplicates),
    }


def _quality_recommendations(missing: dict[str, int], duplicates: int) -> list[str]:
    recs: list[str] = []
    if missing:
        recs.append("存在缺失值，建模前应按字段含义选择删除、插补或单独编码。")
    if duplicates:
        recs.append("存在重复行，指标统计和建模前建议先去重。")
    if not recs:
        recs.append("当前样例未发现缺失值和重复行，可进入探索分析。")
    return recs


def _column_roles(frame: pd.DataFrame, column_types: dict[str, str]) -> dict[str, list[str]]:
    roles = {"time": [], "metric": [], "category": [], "text": [], "location": [], "gender": [], "id": [], "url": []}
    for column, kind in column_types.items():
        lowered = column.lower()
        if kind == "datetime":
            roles["time"].append(column)
        if kind == "numeric" and not _is_identifier_column(lowered) and frame[column].notna().mean() >= 0.2:
            roles["metric"].append(column)
        if kind == "categorical":
            roles["category"].append(column)
        if kind == "text":
            roles["text"].append(column)
        if any(hint in lowered for hint in LOCATION_HINTS):
            roles["location"].append(column)
        if any(hint in lowered for hint in GENDER_HINTS):
            roles["gender"].append(column)
        if _is_identifier_column(lowered):
            roles["id"].append(column)
        if _is_url_column(lowered) or kind == "url":
            roles["url"].append(column)
    return roles


def _dataset_domain(frame: pd.DataFrame, roles: dict[str, list[str]]) -> str:
    columns = {column.lower() for column in frame.columns}
    social_hits = columns.intersection({"platform_post_id", "comment_content", "author_name", "ip_location", "keyword", "platform"})
    if len(social_hits) >= 2 or ("content" in columns and roles["metric"] and roles["text"]):
        return "social_media"
    if roles["time"] and roles["metric"]:
        return "time_series_business"
    if roles["text"]:
        return "text_dataset"
    return "general_tabular"


def _top_terms(frame: pd.DataFrame, roles: dict[str, list[str]]) -> list[dict[str, Any]]:
    skip_columns = {"keyword", "title", "platform"}
    preferred = [col for col in ("comment_content", "content") if col in frame.columns]
    text_columns = preferred or [col for col in roles["text"] if col.lower() not in skip_columns][:3]
    counter: Counter[str] = Counter()
    for column in text_columns:
        series = frame[column].dropna().astype(str)
        if column == "content" and "platform_post_id" in frame.columns:
            series = frame.drop_duplicates(subset=["platform_post_id"])[column].dropna().astype(str)
        # Use the full text column (no head truncate) so charts reflect the whole case file.
        for value in series:
            counter.update(_text_tokens(value))
    return [{"term": term, "count": count} for term, count in counter.most_common(16)]


def _safe_records(frame: pd.DataFrame, limit: int = 40) -> list[dict[str, Any]]:
    output = []
    for row in frame.head(limit).replace({np.nan: None}).to_dict(orient="records"):
        output.append({key: _json_safe(value) for key, value in row.items()})
    return output


def _pick_location_column(frame: pd.DataFrame, roles: dict[str, list[str]]) -> str | None:
    preferred = ["comment_ip_location", "ip_location"]
    for column in preferred:
        if column in frame.columns:
            return column
    for column in roles.get("location", []):
        if column in frame.columns:
            return column
    return None


def _pick_time_column(frame: pd.DataFrame, roles: dict[str, list[str]]) -> str | None:
    preferred = [
        "comment_create_time",
        "create_time_comment",
        "create_time",
        "create_time_post",
        "created_at",
        "crawled_at",
    ]
    for column in preferred:
        if column in frame.columns:
            return column
    for column in roles.get("time", []):
        if column in frame.columns:
            return column
    return None


def _chart_series(frame: pd.DataFrame, roles: dict[str, list[str]], top_terms: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate chart payloads from the full dataframe (not preview rows)."""
    source_rows = int(frame.shape[0])
    location_col = _pick_location_column(frame, roles)
    locations: list[dict[str, Any]] = []
    if location_col:
        counts = frame[location_col].dropna().astype(str).value_counts().head(12)
        locations = [{"label": str(label), "value": int(value)} for label, value in counts.items()]

    # Crawl/public CSVs often lack geo fields — fall back to author / source_type ranks
    # so default bar charts still render after collection.
    if not locations:
        fallback_field, fallback_items = _category_rank_series(frame, roles)
        if fallback_items:
            location_col = fallback_field
            locations = fallback_items

    post_id_col = _post_id_column(frame)
    like_col = next(
        (
            col
            for col in roles.get("metric", [])
            if re.search(r"^(liked_count|attitudes_count|点赞)", col, re.I)
            or re.search(r"liked|attitude|点赞", col, re.I)
        ),
        None,
    )
    comment_col = next(
        (
            col
            for col in roles.get("metric", [])
            if re.search(r"comments_count|comment_count|评论数|评论量", col, re.I)
            or (re.search(r"comment", col, re.I) and "like" not in col.lower() and "sub_" not in col.lower())
        ),
        None,
    )
    share_col = next((col for col in roles.get("metric", []) if re.search(r"share|repost|转发", col, re.I)), None)

    engagement: list[dict[str, Any]] = []
    if post_id_col and like_col:
        subset_cols = [post_id_col, like_col]
        if comment_col:
            subset_cols.append(comment_col)
        if share_col:
            subset_cols.append(share_col)
        text_col = next((col for col in ("content", "text", "comment_content") if col in frame.columns), None)
        if text_col:
            subset_cols.append(text_col)
        posts = frame[subset_cols].drop_duplicates(subset=[post_id_col])
        for _, row in posts.iterrows():
            content_value = row[text_col] if text_col else None
            engagement.append(
                {
                    "post_id": _json_safe(row[post_id_col]),
                    "liked": _json_safe(row[like_col]) if like_col else None,
                    "comments": _json_safe(row[comment_col]) if comment_col else None,
                    "shares": _json_safe(row[share_col]) if share_col else None,
                    "title": str(content_value)[:36] if content_value is not None and pd.notna(content_value) else str(row[post_id_col]),
                }
            )
    elif like_col and comment_col:
        # No post id — still build scatter points from rows for crawl tables.
        for index, row in frame.head(200).iterrows():
            engagement.append(
                {
                    "post_id": str(index),
                    "liked": _json_safe(row.get(like_col)),
                    "comments": _json_safe(row.get(comment_col)),
                    "shares": _json_safe(row.get(share_col)) if share_col else None,
                    "title": str(row.get("content") or row.get("text") or index)[:36],
                }
            )

    time_col = _pick_time_column(frame, roles)
    time_series: list[dict[str, Any]] = []
    if time_col:
        parsed = pd.to_datetime(frame[time_col], errors="coerce")
        if parsed.notna().any():
            daily = parsed.dt.floor("D").value_counts().sort_index()
            time_series = [
                {"date": stamp.strftime("%Y-%m-%d"), "value": int(value)}
                for stamp, value in daily.items()
                if pd.notna(stamp)
            ]

    # Metric means: post-level metrics on unique posts; comment metrics on all rows.
    metric_means: dict[str, float] = {}
    analysis_numeric = _analytic_numeric_frame(frame)
    for col in analysis_numeric.columns[:6]:
        series = pd.to_numeric(analysis_numeric[col], errors="coerce").dropna()
        if not series.empty:
            metric_means[col] = round(float(series.mean()), 2)

    hist_col = "comment_like_count" if "comment_like_count" in frame.columns else like_col
    if not hist_col and analysis_numeric.shape[1]:
        hist_col = str(analysis_numeric.columns[0])
    histogram: dict[str, Any] = {"field": hist_col, "bins": []}
    if hist_col and hist_col in frame.columns:
        values = pd.to_numeric(frame[hist_col], errors="coerce").dropna()
        if not values.empty:
            counts, edges = np.histogram(values, bins=min(12, max(5, int(values.nunique() ** 0.5) + 3)))
            histogram["bins"] = [
                {
                    "label": f"{int(edges[i])}-{int(edges[i + 1])}",
                    "value": int(counts[i]),
                    "mid": float((edges[i] + edges[i + 1]) / 2),
                }
                for i in range(len(counts))
            ]

    boxplot_groups: list[dict[str, Any]] = []
    value_col = "comment_like_count" if "comment_like_count" in frame.columns else like_col
    if location_col and value_col and value_col in frame.columns:
        top_locs = [item["label"] for item in locations[:6]]
        for label in top_locs:
            subset = pd.to_numeric(frame.loc[frame[location_col].astype(str) == label, value_col], errors="coerce").dropna()
            if len(subset) < 3:
                continue
            q1, q2, q3 = subset.quantile([0.25, 0.5, 0.75]).tolist()
            iqr = q3 - q1
            boxplot_groups.append(
                {
                    "label": label,
                    "min": float(subset.min()),
                    "q1": float(q1),
                    "median": float(q2),
                    "q3": float(q3),
                    "max": float(min(subset.max(), q3 + 1.5 * iqr)),
                    "count": int(len(subset)),
                }
            )

    gender_col = next((col for col in ("gender_comment", "author_gender") if col in frame.columns), None)
    gender_share: list[dict[str, Any]] = []
    if gender_col:
        mapping = {"m": "男", "f": "女", "male": "男", "female": "女"}
        counts = frame[gender_col].dropna().astype(str).str.lower().value_counts()
        gender_share = [{"label": mapping.get(str(key), str(key)), "value": int(value)} for key, value in counts.items()]

    grouped_bars: list[dict[str, Any]] = []
    if gender_col and location_col:
        top_locs = [item["label"] for item in locations[:5]]
        subset = frame[frame[location_col].astype(str).isin(top_locs)].copy()
        subset["_gender"] = subset[gender_col].astype(str).str.lower().map({"m": "男", "f": "女"}).fillna("其他")
        pivot = subset.groupby([location_col, "_gender"]).size().unstack(fill_value=0)
        for loc in top_locs:
            if loc not in pivot.index:
                continue
            grouped_bars.append(
                {
                    "label": loc,
                    "男": int(pivot.loc[loc].get("男", 0)),
                    "女": int(pivot.loc[loc].get("女", 0)),
                }
            )

    return {
        "scope": "full",
        "source_rows": source_rows,
        "location_field": location_col,
        "locations": locations,
        "time_series": time_series,
        "engagement_posts": engagement,
        "top_terms": top_terms[:12],
        "metric_means": metric_means,
        "histogram": histogram,
        "boxplot_groups": boxplot_groups,
        "gender_share": gender_share,
        "grouped_bars": grouped_bars,
        "chart_catalog": VISUALIZATION_METHOD_LIBRARY,
        "unique_posts": int(frame[post_id_col].nunique()) if post_id_col else source_rows,
        "keyword": str(frame["keyword"].dropna().astype(str).mode().iloc[0])
        if "keyword" in frame.columns and not frame["keyword"].dropna().empty
        else None,
        "available_charts": _available_chart_ids(
            locations=locations,
            time_series=time_series,
            engagement=engagement,
            top_terms=top_terms,
            metric_means=metric_means,
            histogram=histogram,
            boxplot_groups=boxplot_groups,
            gender_share=gender_share,
            grouped_bars=grouped_bars,
            corr_ready=analysis_numeric.shape[1] >= 2,
        ),
    }


def _available_chart_ids(
    *,
    locations: list[dict[str, Any]],
    time_series: list[dict[str, Any]],
    engagement: list[dict[str, Any]],
    top_terms: list[dict[str, Any]],
    metric_means: dict[str, float],
    histogram: dict[str, Any],
    boxplot_groups: list[dict[str, Any]],
    gender_share: list[dict[str, Any]],
    grouped_bars: list[dict[str, Any]],
    corr_ready: bool,
) -> list[str]:
    available: list[str] = []
    if locations:
        available.extend(["rank_bar", "geo_rank", "lollipop", "pie"])
    if gender_share:
        available.append("donut")
    elif locations:
        available.append("donut")
    if grouped_bars:
        available.append("grouped_bar")
    if top_terms:
        available.extend(["word_rank", "word_cloud"])
    if len(time_series) >= 2:
        available.extend(["line", "area"])
    if len(engagement) >= 2:
        available.extend(["scatter", "bubble"])
    if histogram.get("bins"):
        available.append("histogram")
    if boxplot_groups:
        available.append("boxplot")
    if len(metric_means) >= 3:
        available.append("radar")
    if corr_ready:
        available.append("heatmap")
    # de-dupe keep order
    seen = set()
    ordered = []
    for item in available:
        if item not in seen:
            seen.add(item)
            ordered.append(item)
    return ordered


def _json_safe(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        if math.isnan(float(value)):
            return None
        return float(value)
    return value


def recommend_analysis_methods(profile: dict[str, Any]) -> list[dict[str, Any]]:
    roles = profile.get("column_roles", {})
    domain = profile.get("dataset_domain")
    numeric = roles.get("metric", [])
    text_cols = roles.get("text", [])
    time_cols = roles.get("time", [])
    categories = roles.get("category", [])
    locations = roles.get("location", [])
    genders = roles.get("gender", [])
    recommendations: list[dict[str, Any]] = []

    def add(priority: str, method: str, question: str, evidence: str, steps: list[str]) -> None:
        recommendations.append(
            {
                "priority": priority,
                "method": method,
                "question": question,
                "evidence": evidence,
                "steps": steps,
            }
        )

    if domain == "social_media" and text_cols:
        add(
            "A",
            "文本内容分析",
            "文本中的主题、关键词与高频表达集中在哪里？",
            f"检测到文本字段：{', '.join(text_cols[:3])}；适合先做分词、词频、TF-IDF 和主题聚合。",
            ["合并文本字段", "清洗链接、表情和停用词", "计算词频与 TF-IDF", "输出高频词与代表样本"],
        )
    if time_cols and numeric:
        add(
            "A",
            "时序趋势分析",
            "关键指标在时间维度上如何变化？峰值与拐点出现在何时？",
            f"检测到时间字段 {time_cols[0]} 和数值指标 {', '.join(numeric[:3])}。",
            ["按小时/天聚合指标", "计算峰值与环比变化", "标记异常峰值", "结合样本内容解释关键节点"],
        )
    if numeric and len(numeric) >= 2:
        add(
            "A",
            "多指标关联分析",
            "各数值指标之间是否存在协同关系？哪个指标更能代表整体活跃度？",
            f"检测到多个数值指标：{', '.join(numeric[:6])}；可做相关性、回归和综合评分。",
            ["计算 Pearson/Spearman 相关", "构造 heat_score", "用回归解释评论或转发", "识别高杠杆异常帖子"],
        )
    if locations:
        add(
            "B",
            "地域分布分析",
            "讨论主要来自哪些省市？地域分布是否集中？",
            f"检测到地域字段：{', '.join(locations[:2])}。",
            ["统计 IP 属地 TOP N", "按地区聚合互动量", "比较原帖地区与评论地区", "用地图或排行图展示"],
        )
    if genders and numeric:
        add(
            "B",
            "群体差异检验",
            "不同性别或用户组的互动行为是否有显著差异？",
            f"检测到分组字段 {', '.join(genders[:2])} 和数值互动指标。",
            ["检查各组样本量", "偏态时优先非参数检验", "样本充足时做 t 检验/方差分析", "报告效应大小而不只报告 p 值"],
        )
    if len(categories) >= 2:
        add(
            "B",
            "列联与结构分析",
            "类别字段之间是否存在关联，比如地区、性别、平台、关键词是否相互集中？",
            f"检测到多个类别字段：{', '.join(categories[:5])}。",
            ["构建交叉表", "计算占比和卡方检验", "找出过度集中组合", "用堆叠柱状图或桑基图展示"],
        )
    if len(numeric) >= 4:
        add(
            "C",
            "PCA 综合评分",
            "多个互动指标能否压缩成一个综合热度或风险评分？",
            f"数值字段达到 {len(numeric)} 个，可考虑降维。",
            ["标准化数值指标", "做 PCA", "解释主成分载荷", "生成综合分并排序"],
        )
    if text_cols and len(profile.get("preview", [])) >= 3:
        add(
            "C",
            "文本聚类",
            "评论能否自动分成质疑、支持、调侃、求证等主题簇？",
            f"检测到文本字段：{', '.join(text_cols[:2])}。",
            ["TF-IDF 向量化", "KMeans/层次聚类", "抽取每簇关键词", "人工命名主题"],
        )
    if not recommendations:
        add(
            "A",
            "探索性数据分析",
            "先回答数据规模、字段类型、缺失重复和基础分布是什么。",
            "当前字段结构不足以推断更具体业务场景。",
            ["做字段画像", "清洗缺失和重复", "查看数值分布", "选择业务目标字段后再建模"],
        )
    return recommendations


def recommend_visualizations(profile: dict[str, Any]) -> list[dict[str, str]]:
    roles = profile.get("column_roles") or {"time": [], "metric": [], "category": [], "text": [], "location": [], "gender": []}
    numeric_cols = roles.get("metric", [])
    categorical_cols = roles.get("category", [])
    datetime_cols = roles.get("time", [])
    text_cols = roles.get("text", [])
    location_cols = roles.get("location", [])
    recommendations: list[dict[str, str]] = []

    if datetime_cols and numeric_cols:
        recommendations.append(
            {
                "chart": "折线图",
                "priority": "high",
                "fields": f"{datetime_cols[0]} + {numeric_cols[0]}",
                "reason": "存在时间字段和数值字段，适合展示趋势、周期和异常峰值。",
            }
        )
    if categorical_cols and numeric_cols:
        recommendations.append(
            {
                "chart": "分组柱状图",
                "priority": "high",
                "fields": f"{categorical_cols[0]} + {numeric_cols[0]}",
                "reason": "存在类别字段和数值字段，适合做渠道、城市、性别或主题对比。",
            }
        )
        recommendations.append(
            {
                "chart": "箱线图",
                "priority": "medium",
                "fields": f"{categorical_cols[0]} + {numeric_cols[0]}",
                "reason": "可比较不同分组的分布、离散程度和异常点。",
            }
        )
    if len(numeric_cols) >= 2:
        recommendations.append(
            {
                "chart": "散点图",
                "priority": "high",
                "fields": f"{numeric_cols[0]} + {numeric_cols[1]}",
                "reason": "两个以上数值字段适合探索相关性、离群点和线性趋势。",
            }
        )
        recommendations.append(
            {
                "chart": "相关性热力图",
                "priority": "high",
                "fields": ", ".join(numeric_cols[:8]),
                "reason": "多个数值字段可形成相关矩阵，用于初筛建模变量。",
            }
        )
    if numeric_cols:
        recommendations.append(
            {
                "chart": "直方图",
                "priority": "medium",
                "fields": numeric_cols[0],
                "reason": "单数值字段适合先看分布形态、偏态和长尾。",
            }
        )
    if text_cols:
        recommendations.append(
            {
                "chart": "词频排行图",
                "priority": "high",
                "fields": ", ".join(text_cols[:2]),
                "reason": "文本字段适合先用高频词和关键词找出讨论焦点。",
            }
        )
    if location_cols:
        recommendations.append(
            {
                "chart": "地域分布图",
                "priority": "high",
                "fields": location_cols[0],
                "reason": "地域字段适合查看来源分布与城市/省份集中度。",
            }
        )
    if datetime_cols and len(numeric_cols) >= 2:
        recommendations.append(
            {
                "chart": "面积图",
                "priority": "medium",
                "fields": f"{datetime_cols[0]} + 多指标",
                "reason": "适合展示总量趋势及结构变化。",
            }
        )
    return recommendations or [
        {
            "chart": "数据表",
            "priority": "medium",
            "fields": "全部字段",
            "reason": "字段类型不足以自动推荐统计图，先以数据表做质量检查。",
        }
    ]


def analyze_csv_dataset(csv_text: str) -> dict[str, Any]:
    frame = read_csv_text(csv_text)
    column_types = _infer_column_types(frame)
    roles = _column_roles(frame, column_types)
    domain = _dataset_domain(frame, roles)
    top_terms = _top_terms(frame, roles)
    profile = {
        "shape": {"rows": int(frame.shape[0]), "columns": int(frame.shape[1])},
        "columns": list(frame.columns),
        "column_types": column_types,
        "column_roles": roles,
        "dataset_domain": domain,
        "preview": _safe_records(frame),
        "numeric_summary": _numeric_summary(frame),
        "categorical_summary": _categorical_summary(frame, column_types),
        "correlation": _correlation(frame),
        "top_terms": top_terms,
        "text_keywords": _text_keywords(frame, roles),
        "chart_series": _chart_series(frame, roles, top_terms),
        "quality": _quality_report(frame),
        "analysis_methods": ANALYSIS_METHOD_LIBRARY,
        "visualization_methods": VISUALIZATION_METHOD_LIBRARY,
    }
    profile["smart_recommendations"] = recommend_analysis_methods(profile)
    profile["visualization_recommendations"] = recommend_visualizations(profile)
    return profile
