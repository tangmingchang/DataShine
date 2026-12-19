"""统计工作台：SPSS 风格的统计检验引擎。

支持检验：
- independent_t / paired_t：独立样本 / 配对样本 t 检验
- anova：单因素方差分析
- chi_square：卡方独立性检验（列联表）
- pearson / spearman：相关分析
- normality：正态性检验（Shapiro-Wilk / D'Agostino）
- linear_regression：多元线性回归（OLS）
- logistic_regression：二元逻辑回归（Logit）

所有结果统一返回：统计量、自由度、p 值、显著性星号、效应量、
95% 置信区间、样本量、明细键值与规则生成的中文结论。
非法选择 / 类型不符 / 样本不足抛 StatLabError（端点转 422）。
"""
from __future__ import annotations

import io
import math
from typing import Any

import pandas as pd
from scipy import stats

MAX_NORMALITY_SAMPLE = 5000


class StatLabError(ValueError):
    """面向用户的可读错误（端点转 422）。"""


# ---------------------------------------------------------------------------
# 基础工具
# ---------------------------------------------------------------------------

def _load_frame(csv_text: str) -> pd.DataFrame:
    if not csv_text or not str(csv_text).strip():
        raise StatLabError("CSV 内容为空，无法执行统计检验")
    try:
        frame = pd.read_csv(io.StringIO(str(csv_text)))
    except Exception as exc:
        raise StatLabError(f"CSV 解析失败：{exc}") from exc
    if frame.empty:
        raise StatLabError("CSV 没有可读的数据行")
    return frame


def _require_column(frame: pd.DataFrame, name: str, role: str) -> str:
    if not name or not str(name).strip():
        raise StatLabError(f"请选择{role}")
    key = str(name).strip()
    if key not in frame.columns:
        raise StatLabError(f"数据中不存在列「{key}」，请重新选择{role}")
    return key


def _numeric_series(frame: pd.DataFrame, name: str, role: str, min_n: int = 3) -> pd.Series:
    key = _require_column(frame, name, role)
    series = pd.to_numeric(frame[key], errors="coerce").dropna()
    if len(series) < min_n:
        raise StatLabError(f"列「{key}」的有效数值样本不足（至少需要 {min_n} 个）")
    return series


def _stars(p_value: float) -> str:
    if p_value < 0.001:
        return "***"
    if p_value < 0.01:
        return "**"
    if p_value < 0.05:
        return "*"
    return "ns"


def _fmt_p(p_value: float) -> str:
    return "<0.001" if p_value < 0.001 else f"{p_value:.3f}"


def _round(value: Any, digits: int = 4) -> Any:
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            return None
        return round(value, digits)
    if isinstance(value, (int, bool)) or value is None:
        return value
    return value


def _pearson_ci(r: float, n: int) -> list[float] | None:
    """相关系数的 95% 置信区间（Fisher z 变换）。"""
    if n <= 3 or abs(r) >= 1:
        return None
    z = math.atanh(r)
    se = 1.0 / math.sqrt(n - 3)
    return [round(math.tanh(z - 1.96 * se), 4), round(math.tanh(z + 1.96 * se), 4)]


def _cohen_d(mean_a: float, mean_b: float, sd_a: float, sd_b: float, n_a: int, n_b: int) -> float | None:
    """Cohen's d（合并标准差版）。"""
    pooled = math.sqrt(((n_a - 1) * sd_a**2 + (n_b - 1) * sd_b**2) / (n_a + n_b - 2))
    if pooled == 0:
        return None
    return (mean_a - mean_b) / pooled


def _effect_level(label: str, value: float | None) -> str:
    if value is None:
        return ""
    v = abs(value)
    if label in ("Cohen's d",):
        level = "较小" if v < 0.2 else ("中等" if v < 0.5 else ("较大" if v < 0.8 else "很大"))
    elif label in ("η²", "R²", "McFadden R²"):
        level = "较小" if v < 0.02 else ("中等" if v < 0.13 else "较大")
    elif label in ("Cramér's V",):
        level = "较小" if v < 0.1 else ("中等" if v < 0.3 else ("较大" if v < 0.5 else "很大"))
    else:
        return ""
    return f"（效应量{level}）"


# ---------------------------------------------------------------------------
# 各检验实现
# ---------------------------------------------------------------------------

def _test_independent_t(frame: pd.DataFrame, params: dict[str, Any]) -> dict[str, Any]:
    value_key = _require_column(frame, params.get("value", ""), "检验的数值列")
    group_key = _require_column(frame, params.get("group", ""), "分组列")

    groups = frame[[value_key, group_key]].dropna()
    value_num = pd.to_numeric(groups[value_key], errors="coerce")
    groups = groups.assign(**{value_key: value_num}).dropna()
    levels = groups[group_key].unique().tolist()
    if len(levels) < 2:
        raise StatLabError(f"分组列「{group_key}」不足两个水平，无法做独立样本 t 检验")

    level_a = str(params.get("group_a") or levels[0])
    level_b = str(params.get("group_b") or levels[1])
    for level in (level_a, level_b):
        if level not in levels:
            raise StatLabError(f"分组列「{group_key}」中不存在水平「{level}」")

    sample_a = groups.loc[groups[group_key] == level_a, value_key]
    sample_b = groups.loc[groups[group_key] == level_b, value_key]
    if len(sample_a) < 2 or len(sample_b) < 2:
        raise StatLabError("两组中至少一组的有效样本不足 2 个，无法检验")

    statistic, p_value = stats.ttest_ind(sample_a, sample_b, equal_var=False)  # Welch t
    df = float(len(sample_a) + len(sample_b) - 2)
    diff = float(sample_a.mean() - sample_b.mean())
    se = math.sqrt(sample_a.var(ddof=1) / len(sample_a) + sample_b.var(ddof=1) / len(sample_b))
    ci = [round(diff - 1.96 * se, 4), round(diff + 1.96 * se, 4)] if se > 0 else None
    effect = _cohen_d(sample_a.mean(), sample_b.mean(), sample_a.std(ddof=1), sample_b.std(ddof=1),
                     len(sample_a), len(sample_b))
    stars = _stars(p_value)
    verdict = "存在显著差异" if p_value < 0.05 else "未发现显著差异"
    effect_label = _effect_level("Cohen's d", effect)
    hint = (
        f"Welch 独立样本 t 检验：组「{level_a}」均值 {sample_a.mean():.3f}（n={len(sample_a)}），"
        f"组「{level_b}」均值 {sample_b.mean():.3f}（n={len(sample_b)}）。"
        f"t={statistic:.3f}，p={_fmt_p(p_value)}，{verdict}{effect_label}。"
    )
    return {
        "test": "independent_t", "test_label": "独立样本 t 检验（Welch）",
        "statistic": _round(float(statistic)), "statistic_label": "t",
        "df": _round(df), "p_value": _round(float(p_value)),
        "significance": stars, "significant": p_value < 0.05,
        "effect_size": _round(effect), "effect_label": "Cohen's d",
        "ci": ci, "n": int(len(sample_a) + len(sample_b)),
        "detail": {
            "组A": level_a, "组A均值": _round(float(sample_a.mean()), 3), "组A标准差": _round(float(sample_a.std(ddof=1)), 3), "组A样本量": int(len(sample_a)),
            "组B": level_b, "组B均值": _round(float(sample_b.mean()), 3), "组B标准差": _round(float(sample_b.std(ddof=1)), 3), "组B样本量": int(len(sample_b)),
            "均值差 (A-B)": _round(diff, 3), "均值差 95% CI": ci,
        },
        "conclusion_hint": hint,
    }


def _test_paired_t(frame: pd.DataFrame, params: dict[str, Any]) -> dict[str, Any]:
    key_a = _require_column(frame, params.get("col_a", ""), "配对的第一列")
    key_b = _require_column(frame, params.get("col_b", ""), "配对的第二列")
    if key_a == key_b:
        raise StatLabError("配对 t 检验需要选择两个不同的数值列")

    paired = frame[[key_a, key_b]].apply(pd.to_numeric, errors="coerce").dropna()
    if len(paired) < 3:
        raise StatLabError(f"两列的有效配对样本不足（仅 {len(paired)} 对，至少需要 3 对）")

    diff = paired[key_a] - paired[key_b]
    statistic, p_value = stats.ttest_rel(paired[key_a], paired[key_b])
    se = float(diff.std(ddof=1) / math.sqrt(len(diff)))
    mean_diff = float(diff.mean())
    ci = [round(mean_diff - 1.96 * se, 4), round(mean_diff + 1.96 * se, 4)] if se > 0 else None
    effect = float(mean_diff / diff.std(ddof=1)) if diff.std(ddof=1) > 0 else None
    stars = _stars(p_value)
    verdict = "前后差异显著" if p_value < 0.05 else "未发现显著的前后差异"
    effect_label = _effect_level("Cohen's d", effect)
    hint = (
        f"配对样本 t 检验：共 {len(paired)} 对样本，「{key_a}」均值 {paired[key_a].mean():.3f}，"
        f"「{key_b}」均值 {paired[key_b].mean():.3f}，差值均值 {mean_diff:.3f}。"
        f"t={statistic:.3f}，p={_fmt_p(p_value)}，{verdict}{effect_label}。"
    )
    return {
        "test": "paired_t", "test_label": "配对样本 t 检验",
        "statistic": _round(float(statistic)), "statistic_label": "t",
        "df": _round(float(len(paired) - 1)), "p_value": _round(float(p_value)),
        "significance": stars, "significant": p_value < 0.05,
        "effect_size": _round(effect), "effect_label": "Cohen's d",
        "ci": ci, "n": int(len(paired)),
        "detail": {
            "列A": key_a, "列A均值": _round(float(paired[key_a].mean()), 3),
            "列B": key_b, "列B均值": _round(float(paired[key_b].mean()), 3),
            "差值均值": _round(mean_diff, 3), "差值 95% CI": ci, "配对数": int(len(paired)),
        },
        "conclusion_hint": hint,
    }


def _test_anova(frame: pd.DataFrame, params: dict[str, Any]) -> dict[str, Any]:
    value_key = _require_column(frame, params.get("value", ""), "检验的数值列")
    group_key = _require_column(frame, params.get("group", ""), "分组列")

    data = frame[[value_key, group_key]].dropna()
    data[value_key] = pd.to_numeric(data[value_key], errors="coerce")
    data = data.dropna()
    levels = sorted(data[group_key].astype(str).unique().tolist())
    if len(levels) < 2:
        raise StatLabError(f"分组列「{group_key}」不足两个水平，无法做方差分析")

    arrays, kept_levels = [], []
    for level in levels:
        seg = data.loc[data[group_key].astype(str) == level, value_key]
        if len(seg) >= 2:
            arrays.append(seg)
            kept_levels.append(level)
    if len(arrays) < 2:
        raise StatLabError("有效样本的分组不足 2 组（每组至少需要 2 个样本）")

    statistic, p_value = stats.f_oneway(*arrays)
    grand_mean = float(pd.concat(arrays).mean())
    ss_between = sum(len(a) * (float(a.mean()) - grand_mean) ** 2 for a in arrays)
    ss_total = float(sum(((pd.concat(arrays) - grand_mean) ** 2)))
    eta_sq = ss_between / ss_total if ss_total > 0 else None
    df_between = len(arrays) - 1
    df_within = int(sum(len(a) for a in arrays) - len(arrays))
    stars = _stars(p_value)
    verdict = "各组均值存在显著差异" if p_value < 0.05 else "未发现各组均值有显著差异"
    means = "；".join(f"「{lv}」{a.mean():.3f}" for lv, a in zip(kept_levels, arrays))
    hint = (
        f"单因素方差分析（{len(arrays)} 组，共 {sum(len(a) for a in arrays)} 个样本）：{means}。"
        f"F({df_between}, {df_within})={statistic:.3f}，p={_fmt_p(p_value)}，{verdict}{_effect_level('η²', eta_sq)}。"
    )
    return {
        "test": "anova", "test_label": "单因素方差分析",
        "statistic": _round(float(statistic)), "statistic_label": "F",
        "df": f"{df_between}, {df_within}", "p_value": _round(float(p_value)),
        "significance": stars, "significant": p_value < 0.05,
        "effect_size": _round(eta_sq), "effect_label": "η²",
        "ci": None, "n": int(sum(len(a) for a in arrays)),
        "detail": {
            "因子": group_key, "组数": len(arrays),
            "各组均值": {lv: _round(float(a.mean()), 3) for lv, a in zip(kept_levels, arrays)},
            "df 组间": df_between, "df 组内": df_within,
        },
        "conclusion_hint": hint,
    }


def _test_chi_square(frame: pd.DataFrame, params: dict[str, Any]) -> dict[str, Any]:
    row_key = _require_column(frame, params.get("row", ""), "行变量（类别列）")
    col_key = _require_column(frame, params.get("col", ""), "列变量（类别列）")
    if row_key == col_key:
        raise StatLabError("卡方检验需要选择两个不同的类别列")

    data = frame[[row_key, col_key]].dropna()
    contingency = pd.crosstab(data[row_key].astype(str), data[col_key].astype(str))
    if contingency.shape[0] < 2 or contingency.shape[1] < 2:
        raise StatLabError("列联表不足 2×2，请确认两个类别列各含至少两个水平")

    statistic, p_value, df, expected = stats.chi2_contingency(contingency)
    n = int(contingency.values.sum())
    min_dim = min(contingency.shape) - 1
    cramers_v = math.sqrt(float(statistic) / (n * min_dim)) if n > 0 and min_dim > 0 else None
    low_expected = int((expected < 5).sum())
    stars = _stars(p_value)
    verdict = "两变量存在显著关联" if p_value < 0.05 else "未发现两变量有显著关联"
    warning = f"注意：有 {low_expected} 个期望频数小于 5，结果应谨慎解读。" if low_expected > 0 else ""
    effect_label = _effect_level("Cramér's V", cramers_v)
    hint = (
        f"卡方独立性检验：「{row_key}」×「{col_key}」列联表 {contingency.shape[0]}×{contingency.shape[1]}（n={n}）。"
        f"χ²({int(df)})={statistic:.3f}，p={_fmt_p(p_value)}，{verdict}{effect_label}。{warning}"
    )
    table = None
    if contingency.shape[0] <= 10 and contingency.shape[1] <= 10:
        table = {"rows": contingency.index.tolist(), "cols": contingency.columns.tolist(),
                 "values": contingency.values.tolist()}
    return {
        "test": "chi_square", "test_label": "卡方独立性检验",
        "statistic": _round(float(statistic)), "statistic_label": "χ²",
        "df": _round(float(df), 0), "p_value": _round(float(p_value)),
        "significance": stars, "significant": p_value < 0.05,
        "effect_size": _round(cramers_v), "effect_label": "Cramér's V",
        "ci": None, "n": n,
        "detail": {
            "行变量": row_key, "列变量": col_key,
            "列联表规格": f"{contingency.shape[0]}×{contingency.shape[1]}",
            "期望频数<5 的单元格数": low_expected,
            "列联表": table,
        },
        "conclusion_hint": hint,
    }


def _correlation_common(kind: str, frame: pd.DataFrame, params: dict[str, Any]) -> dict[str, Any]:
    key_a = _require_column(frame, params.get("col_a", ""), "第一个数值列")
    key_b = _require_column(frame, params.get("col_b", ""), "第二个数值列")
    if key_a == key_b:
        raise StatLabError("相关分析需要选择两个不同的数值列")

    data = frame[[key_a, key_b]].apply(pd.to_numeric, errors="coerce").dropna()
    if len(data) < 3:
        raise StatLabError(f"两列的有效配对样本不足（仅 {len(data)} 个，至少需要 3 个）")

    if kind == "pearson":
        statistic, p_value = stats.pearsonr(data[key_a], data[key_b])
        label, cn = "Pearson", "Pearson 积差相关"
        strength = abs(statistic)
    else:
        statistic, p_value = stats.spearmanr(data[key_a], data[key_b])
        label, cn = "Spearman", "Spearman 秩相关"
        strength = abs(statistic)

    strength_word = "极弱" if strength < 0.2 else ("弱" if strength < 0.4 else ("中等" if strength < 0.6 else ("强" if strength < 0.8 else "极强")))
    direction = "正相关" if statistic > 0 else ("负相关" if statistic < 0 else "无相关")
    stars = _stars(p_value)
    verdict = "相关关系显著" if p_value < 0.05 else "相关关系不显著"
    hint = (
        f"{cn}分析：「{key_a}」与「{key_b}」（n={len(data)}）：r={statistic:.3f}，"
        f"p={_fmt_p(p_value)}，{verdict}，为{strength_word}的{direction}。"
    )
    return {
        "test": kind, "test_label": f"{cn}分析",
        "statistic": _round(float(statistic)), "statistic_label": "r" if kind == "pearson" else "ρ",
        "df": _round(float(len(data) - 2)), "p_value": _round(float(p_value)),
        "significance": stars, "significant": p_value < 0.05,
        "effect_size": _round(float(statistic)), "effect_label": "相关系数",
        "ci": _pearson_ci(float(statistic), len(data)), "n": int(len(data)),
        "detail": {
            "列A": key_a, "列B": key_b,
            "相关方向": direction, "相关强度": strength_word,
        },
        "conclusion_hint": hint,
    }


def _test_normality(frame: pd.DataFrame, params: dict[str, Any]) -> dict[str, Any]:
    key = params.get("col") or params.get("value") or ""
    series = _numeric_series(frame, key, "要检验正态性的数值列", min_n=3)
    n = len(series)
    use_shapiro = n <= MAX_NORMALITY_SAMPLE
    if use_shapiro:
        statistic, p_value = stats.shapiro(series)
        stat_label, method = "W", "Shapiro-Wilk"
    else:
        statistic, p_value = stats.normaltest(series)
        stat_label, method = "K²", "D'Agostino K²"
    stars = _stars(p_value)
    verdict = "不服从正态分布" if p_value < 0.05 else "不能拒绝正态分布假设"
    hint = (
        f"{method} 正态性检验（n={n}）：W={statistic:.3f}，p={_fmt_p(p_value)}，"
        f"在 α=0.05 水平下{verdict}。"
    )
    skew = float(series.skew())
    kurt = float(series.kurtosis())
    return {
        "test": "normality", "test_label": f"正态性检验（{method}）",
        "statistic": _round(float(statistic)), "statistic_label": stat_label,
        "df": None, "p_value": _round(float(p_value)),
        "significance": stars, "significant": p_value < 0.05,
        "effect_size": None, "effect_label": None,
        "ci": None, "n": int(n),
        "detail": {
            "检验列": series.name, "均值": _round(float(series.mean()), 3),
            "标准差": _round(float(series.std(ddof=1)), 3),
            "偏度": _round(skew, 3), "峰度": _round(kurt, 3),
            "方法": method,
        },
        "conclusion_hint": hint,
    }


def _predictor_list(params: dict[str, Any], role: str) -> list[str]:
    raw = params.get("x") or params.get("predictors")
    if isinstance(raw, str):
        raw = [raw]
    if not raw or not isinstance(raw, list):
        raise StatLabError(f"请选择{role}")
    return [str(item).strip() for item in raw if str(item).strip()]


def _design_matrix(frame: pd.DataFrame, x_keys: list[str]) -> pd.DataFrame:
    import statsmodels.api as sm

    parts = {}
    for key in x_keys:
        if key not in frame.columns:
            raise StatLabError(f"数据中不存在列「{key}」")
        parts[key] = pd.to_numeric(frame[key], errors="coerce")
    X = pd.DataFrame(parts)
    for key in x_keys:  # 保留均值填充缺失值
        X[key] = X[key].fillna(X[key].mean())
    return sm.add_constant(X, has_constant="add")


def _test_linear_regression(frame: pd.DataFrame, params: dict[str, Any]) -> dict[str, Any]:
    import statsmodels.api as sm

    y_key = _require_column(frame, params.get("y", ""), "因变量（数值列）")
    x_keys = _predictor_list(params, "自变量（可多选）")
    if y_key in x_keys:
        raise StatLabError("因变量不能同时作为自变量")

    data = pd.DataFrame({
        "y": pd.to_numeric(frame[y_key], errors="coerce"),
    })
    for key in x_keys:
        data[key] = pd.to_numeric(frame[key], errors="coerce")
    data = data.dropna()
    if len(data) < len(x_keys) + 3:
        raise StatLabError(f"有效样本不足（{len(data)} 个），至少需要自变量个数 + 3")

    X = sm.add_constant(data[x_keys], has_constant="add")
    model = sm.OLS(data["y"], X).fit()
    f_p = float(model.f_pvalue) if model.f_pvalue is not None else float("nan")
    stars = _stars(f_p)
    verdict = "回归方程整体显著" if f_p < 0.05 else "回归方程整体不显著"
    sig_terms = [name for name, p in model.pvalues.items()
                 if name != "const" and float(p) < 0.05]
    term_note = f"显著自变量：{('、'.join(sig_terms))}" if sig_terms else "没有在 α=0.05 下显著的自变量"
    hint = (
        f"多元线性回归（n={len(data)}，自变量 {len(x_keys)} 个）："
        f"R²={model.rsquared:.3f}，调整 R²={model.rsquared_adj:.3f}，"
        f"F({int(model.df_model)}, {int(model.df_resid)})={model.fvalue:.3f}，p={_fmt_p(f_p)}，{verdict}。{term_note}。"
    )
    coefficients = []
    for name in model.params.index:
        idx = list(model.params.index).index(name)
        coefficients.append({
            "name": "截距" if name == "const" else str(name),
            "coef": _round(float(model.params.iloc[idx]), 4),
            "std_err": _round(float(model.bse.iloc[idx]), 4),
            "t": _round(float(model.tvalues.iloc[idx]), 3),
            "p": _round(float(model.pvalues.iloc[idx]), 4),
            "ci": [_round(float(model.conf_int().iloc[idx, 0]), 4), _round(float(model.conf_int().iloc[idx, 1]), 4)],
        })
    return {
        "test": "linear_regression", "test_label": "多元线性回归（OLS）",
        "statistic": _round(float(model.fvalue)), "statistic_label": "F",
        "df": f"{int(model.df_model)}, {int(model.df_resid)}", "p_value": _round(f_p),
        "significance": stars, "significant": f_p < 0.05,
        "effect_size": _round(float(model.rsquared)), "effect_label": "R²",
        "ci": None, "n": int(len(data)),
        "detail": {
            "因变量": y_key, "自变量": x_keys,
            "R²": _round(float(model.rsquared), 4), "调整 R²": _round(float(model.rsquared_adj), 4),
            "AIC": _round(float(model.aic), 3),
            "coefficients": coefficients,
        },
        "conclusion_hint": hint,
    }


def _test_logistic_regression(frame: pd.DataFrame, params: dict[str, Any]) -> dict[str, Any]:
    import statsmodels.api as sm
    from scipy.special import expit

    y_key = _require_column(frame, params.get("y", ""), "因变量（二分类列）")
    x_keys = _predictor_list(params, "自变量（可多选）")
    if y_key in x_keys:
        raise StatLabError("因变量不能同时作为自变量")

    y_raw = frame[y_key].dropna()
    levels = sorted(set(map(str, y_raw.unique().tolist())))
    if len(levels) != 2:
        raise StatLabError(f"因变量「{y_key}」必须是二分类（当前有 {len(levels)} 个取值：{'、'.join(levels[:5])}）")

    data = pd.DataFrame({"__y_raw__": frame[y_key]}, index=frame.index)
    for key in x_keys:
        if key not in frame.columns:
            raise StatLabError(f"数据中不存在列「{key}」")
        data[key] = pd.to_numeric(frame[key], errors="coerce")
    data = data.dropna()
    if len(data) < len(x_keys) + 3:
        raise StatLabError(f"有效样本不足（{len(data)} 个），至少需要自变量个数 + 3")

    negative, positive = levels[0], levels[1]
    y = (data["__y_raw__"].astype(str) == positive).astype(float)
    X = sm.add_constant(data[x_keys], has_constant="add")
    try:
        model = sm.Logit(y, X).fit(disp=False)
    except Exception as exc:
        raise StatLabError(f"逻辑回归拟合失败：{str(exc).splitlines()[0] if str(exc) else exc}") from exc

    ll_null = float(sm.Logit(y, X["const"].to_frame()).fit(disp=False).llf)
    pseudo_r2 = 1.0 - float(model.llf) / ll_null if ll_null != 0 else None
    lr_stat = 2 * (float(model.llf) - ll_null)
    p_value = float(stats.chi2.sf(lr_stat, len(x_keys)))
    stars = _stars(p_value)
    verdict = "回归方程整体显著" if p_value < 0.05 else "回归方程整体不显著"
    accuracy = float(((expit(model.predict(X)) >= 0.5) == (y == 1)).mean())
    hint = (
        f"二元逻辑回归（n={len(data)}，正类「{positive}」占比 {y.mean() * 100:.1f}%）："
        f"McFadden R²={pseudo_r2:.3f}，似然比 χ²({len(x_keys)})={lr_stat:.3f}，p={_fmt_p(p_value)}，"
        f"{verdict}；训练样本判对率 {accuracy * 100:.1f}%。"
    )
    coefficients = []
    conf = model.conf_int()
    for i, name in enumerate(model.params.index):
        coefficients.append({
            "name": "截距" if name == "const" else str(name),
            "coef": _round(float(model.params.iloc[i]), 4),
            "std_err": _round(float(model.bse.iloc[i]), 4),
            "z": _round(float(model.tvalues.iloc[i]), 3),
            "p": _round(float(model.pvalues.iloc[i]), 4),
            "odds_ratio": _round(float(math.exp(model.params.iloc[i])), 4),
            "ci": [_round(float(conf.iloc[i, 0]), 4), _round(float(conf.iloc[i, 1]), 4)],
        })
    return {
        "test": "logistic_regression", "test_label": "二元逻辑回归（Logit）",
        "statistic": _round(lr_stat), "statistic_label": "LR χ²",
        "df": _round(float(len(x_keys)), 0), "p_value": _round(p_value),
        "significance": stars, "significant": p_value < 0.05,
        "effect_size": _round(pseudo_r2), "effect_label": "McFadden R²",
        "ci": None, "n": int(len(data)),
        "detail": {
            "因变量": y_key, "正类": positive, "负类": negative,
            "正类占比": _round(float(y.mean()), 4), "判对率": _round(accuracy, 4),
            "coefficients": coefficients,
        },
        "conclusion_hint": hint,
    }


# ---------------------------------------------------------------------------
# 对外入口
# ---------------------------------------------------------------------------

TEST_REGISTRY: dict[str, dict[str, Any]] = {
    "independent_t": {"label": "独立样本 t 检验", "handler": _test_independent_t,
                       "params": ["value", "group", "group_a", "group_b"]},
    "paired_t": {"label": "配对样本 t 检验", "handler": _test_paired_t,
                  "params": ["col_a", "col_b"]},
    "anova": {"label": "单因素方差分析", "handler": _test_anova,
               "params": ["value", "group"]},
    "chi_square": {"label": "卡方独立性检验", "handler": _test_chi_square,
                    "params": ["row", "col"]},
    "pearson": {"label": "Pearson 相关", "handler": lambda f, p: _correlation_common("pearson", f, p),
                 "params": ["col_a", "col_b"]},
    "spearman": {"label": "Spearman 相关", "handler": lambda f, p: _correlation_common("spearman", f, p),
                  "params": ["col_a", "col_b"]},
    "normality": {"label": "正态性检验", "handler": _test_normality, "params": ["col"]},
    "linear_regression": {"label": "多元线性回归", "handler": _test_linear_regression,
                            "params": ["y", "x"]},
    "logistic_regression": {"label": "二元逻辑回归", "handler": _test_logistic_regression,
                              "params": ["y", "x"]},
}


def _sanitize(value: Any) -> Any:
    """递归把 numpy 标量转为原生 Python 类型（JSON 可序列化）。"""
    if isinstance(value, dict):
        return {str(k): _sanitize(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_sanitize(v) for v in value]
    if isinstance(value, (bool, int, float, str)) or value is None:
        return value
    if hasattr(value, "item"):  # numpy 标量
        try:
            return _sanitize(value.item())
        except Exception:
            pass
    return value


def run_stat_test(csv_text: str, test: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    """对 CSV 文本执行统计检验，返回统一的 SPSS 风格结果结构。"""
    if not test or str(test) not in TEST_REGISTRY:
        allowed = "、".join(TEST_REGISTRY)
        raise StatLabError(f"不支持的检验类型「{test}」。可用类型：{allowed}")

    frame = _load_frame(csv_text)
    handler = TEST_REGISTRY[test]["handler"]
    try:
        result = handler(frame, dict(params or {}))
    except StatLabError:
        raise
    except Exception as exc:  # noqa: BLE001 — 统一转为可读错误
        message = str(exc).splitlines()[0] if str(exc) else repr(exc)
        raise StatLabError(f"统计检验执行失败：{message}") from exc
    return _sanitize(result)
