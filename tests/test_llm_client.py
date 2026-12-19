"""Unit tests for the DeepSeek llm_client: graceful degradation is the contract."""

from __future__ import annotations

import json

import httpx
import pytest

from services.analysis_service.app import llm_client


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.delenv("DEEPSEEK_BASE_URL", raising=False)
    monkeypatch.delenv("DEEPANALYZE_BASE_URL", raising=False)
    monkeypatch.delenv("DEEPANALYZE_API_KEY", raising=False)
    monkeypatch.delenv("DEEPANALYZE_MODEL", raising=False)
    yield


def test_status_disabled_without_key():
    status = llm_client.deepseek_status()
    assert status["enabled"] is False
    assert status["api_key_configured"] is False
    assert status["engine"] == "rule-only"


def test_chat_complete_returns_none_without_key():
    assert llm_client.chat_complete([{"role": "user", "content": "hi"}]) is None


def test_chat_complete_returns_none_on_http_error(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-test")

    class _BadResponse:
        status_code = 500
        text = "server error"

        def json(self):
            return {}

    class _BadClient:
        def __init__(self, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def post(self, url, **kwargs):
            return _BadResponse()

    monkeypatch.setattr(httpx, "Client", _BadClient)
    assert llm_client.chat_complete([{"role": "user", "content": "hi"}]) is None
    assert llm_client.last_error() is not None


def test_chat_complete_returns_none_on_timeout(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-test")

    def _raise(*args, **kwargs):
        raise httpx.TimeoutException("timed out")

    class _TimeoutClient:
        def __init__(self, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        post = staticmethod(_raise)

    monkeypatch.setattr(httpx, "Client", _TimeoutClient)
    assert llm_client.chat_complete([{"role": "user", "content": "hi"}]) is None
    assert "timed out" in (llm_client.last_error() or "")


def test_chat_complete_parses_openai_style_response(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-test")

    class _GoodResponse:
        status_code = 200
        text = '{"ok": true}'

        def json(self):
            return {
                "choices": [
                    {"message": {"content": "  北京声量最高。 "}}
                ]
            }

    class _GoodClient:
        def __init__(self, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def post(self, url, **kwargs):
            return _GoodResponse()

    monkeypatch.setattr(httpx, "Client", _GoodClient)
    assert llm_client.chat_complete([{"role": "user", "content": "hi"}]) == "北京声量最高。"


def test_build_profile_digest_compacts_and_caps():
    profile = {
        "dataset_name": "demo",
        "shape": {"rows": 100, "columns": 3},
        "quality": {"missing_cells": 4, "duplicate_rows": 1},
        "numeric_summary": {
            f"n{i}": {"count": 100, "mean": i, "max": 10 * i} for i in range(8)
        },
        "categorical_summary": {
            "city": {"unique": 5, "top_values": [{"label": "北京", "count": 40}]}
        },
        "correlation": {"a": {"a": 1.0, "b": 0.9}, "b": {"a": 0.9, "b": 1.0}},
        "chart_series": {
            "locations": [{"label": "北京", "value": 40}],
            "time_series": [{"date": "11-01", "value": 1}, {"date": "11-02", "value": 9}],
            "source_rows": 100,
        },
    }
    digest = llm_client.build_profile_digest(profile)
    assert digest["rows"] == 100
    assert len(digest["numeric_summary"]) <= 5  # capped to token budget
    assert digest["top_correlations"][0]["value"] == pytest.approx(0.9)
    assert digest["time_series_peak"]["date"] == "11-02"
    # digest must be JSON-serializable (goes into prompts)
    json.dumps(digest, ensure_ascii=False)


def test_build_profile_digest_handles_dict_shaped_top_values():
    """Regression: analysis_core emits top_values as {label: count} dicts."""
    profile = {
        "shape": {"rows": 5, "columns": 2},
        "categorical_summary": {
            "city": {"unique": 3, "top_values": {"北京": 3, "上海": 2}},
        },
        "correlation": {"score": {"score": 1.0}},
        "chart_series": {
            "time_series": [{"date": "11-01", "value": "bad"}, {"date": "11-02", "value": 5}],
        },
    }
    digest = llm_client.build_profile_digest(profile)
    assert digest["categorical_summary"]["city"]["top_values"][0]["label"] == "北京"
    assert digest["time_series_peak"]["date"] == "11-02"  # non-numeric entries skipped
    json.dumps(digest, ensure_ascii=False)


def test_build_qa_messages_includes_system_history_and_digest():
    messages = llm_client.build_qa_messages(
        "哪个城市声量最高？",
        {"shape": {"rows": 10, "columns": 2}},
        history=[{"role": "user", "content": "数据有多少行？"}, {"role": "assistant", "content": "10 行"}],
    )
    assert messages[0]["role"] == "system"
    assert "禁止编造" in messages[0]["content"]
    assert any(m["role"] == "user" and "哪个城市声量最高" in m["content"] for m in messages)
    assert messages[-1]["role"] == "user"


def test_qa_digest_prioritizes_requested_fields_and_retains_missing_breakdown():
    profile = {
        "columns": [f"n{i}" for i in range(8)],
        "column_types": {f"n{i}": "numeric" for i in range(8)},
        "quality": {"missing_cells": 2, "missing_by_column": {"n7": 2}},
        "numeric_summary": {f"n{i}": {"mean": i} for i in range(8)},
    }
    digest = llm_client.build_profile_digest(profile, question="n7的均值和缺失情况是什么？")
    assert digest["column_types"]["n7"] == "numeric"
    assert digest["numeric_summary"]["n7"]["mean"] == 7
    assert digest["quality"]["missing_by_column"] == {"n7": 2}
