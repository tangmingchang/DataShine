"""Unit tests for the matplotlib chart renderer."""

from __future__ import annotations

import pytest

from services.analysis_service.app.chart_renderer import render_chart


def _png(content: bytes) -> bool:
    return content[:8] == b"\x89PNG\r\n\x1a\n"


def test_bar_chart_with_chinese_title_renders_png():
    content, mime = render_chart(
        {
            "type": "bar",
            "title": "属地声量排行",
            "subtitle": "全量聚合",
            "data": {"categories": ["北京", "上海", "广东"], "values": [120, 98, 76]},
            "style": {"value_labels": True},
        }
    )
    assert mime == "image/png"
    assert _png(content)


def test_hbar_line_scatter_histogram_pie_all_render():
    specs = [
        {"type": "hbar", "data": {"categories": ["a", "b"], "values": [1, 2]}},
        {"type": "line", "data": {"categories": ["1", "2", "3"], "values": [4, 5, 6]}},
        {"type": "scatter", "data": {"x": [1, 2, 3], "y": [2, 4, 6]}},
        {"type": "histogram", "data": {"values": [1, 1, 2, 3, 3, 3, 7]}},
        {"type": "pie", "data": {"categories": ["x", "y"], "values": [3, 7]}},
    ]
    for spec in specs:
        content, mime = render_chart(spec)
        assert mime == "image/png", spec["type"]
        assert _png(content), spec["type"]


def test_heatmap_with_value_labels():
    content, mime = render_chart(
        {
            "type": "heatmap",
            "title": "相关矩阵",
            "data": {"matrix": [[1.0, 0.42], [0.42, 1.0]], "labels": ["评论数", "转发数"]},
            "style": {"value_labels": True},
        }
    )
    assert mime == "image/png"
    assert _png(content)


def test_svg_format():
    content, mime = render_chart(
        {"type": "bar", "data": {"categories": ["a"], "values": [1]}, "format": "svg"}
    )
    assert mime == "image/svg+xml"
    assert b"svg" in content.lower()


def test_unsupported_type_raises_valueerror():
    with pytest.raises(ValueError, match="unsupported chart type"):
        render_chart({"type": "wordcloud", "data": {}})


def test_mismatched_bar_payload_raises_valueerror():
    with pytest.raises(ValueError, match="parallel"):
        render_chart({"type": "bar", "data": {"categories": ["a", "b"], "values": [1]}})


def test_paper_background_style():
    content, mime = render_chart(
        {
            "type": "bar",
            "data": {"categories": ["a"], "values": [1]},
            "style": {"background": "paper", "palette": ["#0A0A0A", "#D4F542"], "dpi": 100},
        }
    )
    assert _png(content)
