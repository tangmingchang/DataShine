"""Server-side matplotlib chart renderer for DataShine.

Renders chart specs into PNG/SVG bytes. Follows the INTERACTION ATLAS palette
(ink #0A0A0A, accent #D4F542) by default. Chinese-font aware (Agg backend).
"""

from __future__ import annotations

import io
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

INK = "#0A0A0A"
ACCENT = "#D4F542"
MUTED = "#8A8A8A"
LINE = "#E5E5E5"
PAPER = "#F7F5F0"
DEFAULT_PALETTE = ["#0A0A0A", "#3B82F6", "#00B074", "#D4F542", "#8A8A8A", "#2D84EE", "#FF4B4B", "#5F7A88"]

CHINESE_FONT_CANDIDATES = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "Source Han Sans SC",
    "PingFang SC",
    "WenQuanYi Micro Hei",
]

_font_configured = False


def _configure_font() -> None:
    global _font_configured
    if _font_configured:
        return
    available = {f.name for f in font_manager.fontManager.ttflist}
    for name in CHINESE_FONT_CANDIDATES:
        if name in available:
            matplotlib.rcParams["font.sans-serif"] = [name, "DejaVu Sans"]
            matplotlib.rcParams["axes.unicode_minus"] = False
            _font_configured = True
            return
    # English fallback — CJK glyphs may render as boxes; callers were warned in docs.
    matplotlib.rcParams["axes.unicode_minus"] = False
    _font_configured = True


def _clean(value: Any) -> list[Any]:
    return [v for v in (value or []) if v is not None]


def _to_float(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _apply_style(ax: Any, style: dict[str, Any], *, grid: bool = True) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(LINE)
    ax.spines["bottom"].set_color(LINE)
    ax.tick_params(colors=MUTED, labelsize=10)
    if grid:
        ax.grid(axis="y", color=LINE, linewidth=0.8, alpha=0.7)
        ax.set_axisbelow(True)


def render_chart(spec: dict[str, Any]) -> tuple[bytes, str]:
    """Render a chart spec to (bytes, mime_type). Raises ValueError on bad spec."""
    _configure_font()
    ctype = str(spec.get("type") or "").lower()
    data = spec.get("data") or {}
    style = spec.get("style") or {}
    fmt = str(spec.get("format") or "png").lower()
    if fmt not in ("png", "svg"):
        raise ValueError(f"unsupported format: {fmt}")
    figsize = tuple(style.get("figsize") or (10, 5.5))
    dpi = int(style.get("dpi") or 150)
    palette = style.get("palette") or DEFAULT_PALETTE
    background = style.get("background") or "paper"
    value_labels = bool(style.get("value_labels"))
    fig_face = PAPER if background == "paper" else "#FFFFFF"

    fig, ax = plt.subplots(figsize=figsize, dpi=dpi)
    fig.patch.set_facecolor(fig_face)
    ax.set_facecolor("#FFFFFF")
    title = str(spec.get("title") or "")
    if title:
        ax.set_title(title, fontsize=16, fontweight="bold", color=INK, pad=16, loc="left")
    subtitle = spec.get("subtitle")
    if subtitle:
        fig.text(0.08, 0.955, str(subtitle), fontsize=10, color=MUTED)

    try:
        if ctype in ("bar", "hbar"):
            categories = [str(c) for c in _clean(data.get("categories"))]
            values = [ _to_float(v) or 0 for v in _clean(data.get("values")) ]
            if not categories or len(categories) != len(values):
                raise ValueError("bar/hbar requires parallel categories[] and values[]")
            colors = [ACCENT if i == 0 else palette[i % len(palette)] for i in range(len(values))]
            if ctype == "bar":
                bars = ax.bar(categories, values, color=colors, width=0.62)
                if value_labels:
                    ax.bar_label(bars, fontsize=9, color=INK, padding=3)
                _apply_style(ax, style)
            else:
                bars = ax.barh(categories[::-1], values[::-1], color=colors[::-1], height=0.62)
                if value_labels:
                    ax.bar_label(bars, fontsize=9, color=INK, padding=3)
                _apply_style(ax, style, grid=False)
                ax.grid(axis="x", color=LINE, linewidth=0.8, alpha=0.7)
                ax.set_axisbelow(True)
        elif ctype == "line":
            categories = [str(c) for c in _clean(data.get("categories"))]
            values = [ _to_float(v) or 0 for v in _clean(data.get("values")) ]
            if not categories or len(categories) != len(values):
                raise ValueError("line requires parallel categories[] and values[]")
            ax.plot(categories, values, color=INK, linewidth=2.2, marker="o", markersize=5,
                    markerfacecolor=ACCENT, markeredgecolor=INK, zorder=3)
            ax.fill_between(categories, values, color=ACCENT, alpha=0.35, zorder=2)
            _apply_style(ax, style)
        elif ctype == "scatter":
            xs = [ _to_float(v) for v in _clean(data.get("x")) ]
            ys = [ _to_float(v) for v in _clean(data.get("y")) ]
            if not xs or len(xs) != len(ys):
                raise ValueError("scatter requires parallel numeric x[] and y[]")
            ax.scatter(xs, ys, color=INK, s=42, edgecolors=ACCENT, linewidths=1.4, zorder=3)
            _apply_style(ax, style, grid=False)
            ax.grid(color=LINE, linewidth=0.8, alpha=0.7)
            ax.set_axisbelow(True)
        elif ctype == "histogram":
            values = [ _to_float(v) for v in _clean(data.get("values")) ]
            if not values:
                raise ValueError("histogram requires numeric values[]")
            ax.hist(values, bins=min(30, max(8, len(values) // 4)), color=INK, edgecolor="#FFFFFF")
            _apply_style(ax, style)
        elif ctype == "pie":
            categories = [str(c) for c in _clean(data.get("categories"))]
            values = [ _to_float(v) or 0 for v in _clean(data.get("values")) ]
            if not categories or len(categories) != len(values):
                raise ValueError("pie requires parallel categories[] and values[]")
            colors = [palette[i % len(palette)] for i in range(len(values))]
            ax.pie(values, labels=categories, colors=colors, startangle=90,
                   wedgeprops={"edgecolor": "#FFFFFF", "linewidth": 1.5},
                   textprops={"fontsize": 10, "color": INK})
            ax.set_facecolor(fig_face)
        elif ctype == "heatmap":
            matrix = data.get("matrix") or []
            labels = [str(l) for l in _clean(data.get("labels"))]
            if not matrix or not all(isinstance(row, (list, tuple)) for row in matrix):
                raise ValueError("heatmap requires matrix: number[][] (square) and labels[]")
            n = len(matrix)
            if labels and len(labels) != n:
                raise ValueError("heatmap labels length must match matrix size")
            ax.imshow(matrix, cmap="YlGnBu", aspect="auto")
            tick_labels = labels if labels else [str(i) for i in range(n)]
            ax.set_xticks(range(n), tick_labels, rotation=30, ha="right")
            ax.set_yticks(range(n), tick_labels)
            if value_labels:
                for i in range(n):
                    for j in range(n):
                        try:
                            ax.text(j, i, f"{matrix[i][j]:.2f}", ha="center", va="center",
                                    fontsize=8, color=INK)
                        except (TypeError, ValueError):
                            pass
            ax.set_facecolor("#FFFFFF")
        else:
            raise ValueError(
                f"unsupported chart type: {ctype!r} (expected bar/hbar/line/scatter/histogram/pie/heatmap)"
            )

        buf = io.BytesIO()
        if fmt == "png":
            fig.savefig(buf, format="png", facecolor=fig_face, bbox_inches="tight")
            mime = "image/png"
        else:
            fig.savefig(buf, format="svg", facecolor=fig_face, bbox_inches="tight")
            mime = "image/svg+xml"
        return buf.getvalue(), mime
    finally:
        plt.close(fig)
