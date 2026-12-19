import pytest
from fastapi.testclient import TestClient

from services.analysis_service.app.main import app as analysis_app
from services.crawler_service.app.main import app as crawler_app
from services.mcp_service.analyst_mcp import server as mcp_server


def test_analysis_service_health_and_run_endpoint():
    client = TestClient(analysis_app)
    assert client.get("/health").json()["status"] == "ok"

    response = client.post(
        "/api/v1/analysis/run",
        json={"csv_text": "x,y\n1,2\n2,4\n3,6\n", "dataset_name": "demo"},
    )

    assert response.status_code == 200
    assert response.json()["shape"]["rows"] == 3


def test_crawler_service_weibo_strategy_endpoint():
    client = TestClient(crawler_app)

    response = client.get("/api/v1/weibo/strategy")

    assert response.status_code == 200
    assert response.json()["login_mode"] == "visible_qr_login"


def test_mcp_server_registers_tools():
    assert mcp_server.mcp.name == "datashine-analyst-platform"
    assert callable(mcp_server.analyze_csv)
    assert callable(mcp_server.plan_weibo_collection)
    assert callable(mcp_server.ask_data_question)
    assert callable(mcp_server.render_chart)
    assert callable(mcp_server.run_sql)
    assert callable(mcp_server.run_stat_test)


def test_analysis_render_chart_endpoint_returns_png_bytes():
    client = TestClient(analysis_app)
    response = client.post(
        "/api/v1/render/chart",
        json={
            "type": "bar",
            "title": "声量排行",
            "data": {"categories": ["北京", "上海"], "values": [5, 8]},
        },
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("image/png")
    assert response.content[:4] == b"\x89PNG"


def test_analysis_render_chart_endpoint_rejects_bad_spec():
    client = TestClient(analysis_app)
    response = client.post(
        "/api/v1/render/chart",
        json={"type": "nope", "data": {}},
    )
    assert response.status_code == 422


def test_analysis_llm_status_endpoint_shape():
    client = TestClient(analysis_app)
    data = client.get("/api/v1/llm/status").json()
    assert {"enabled", "engine", "model", "api_key_configured", "base_url"} <= set(data)


def test_analysis_qa_ask_degrades_to_rule_engine(monkeypatch):
    # Force the rule-engine path regardless of local .env configuration.
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.delenv("DEEPANALYZE_API_KEY", raising=False)
    client = TestClient(analysis_app)
    response = client.post(
        "/api/v1/qa/ask",
        json={"question": "这批数据能够证明因果关系吗？", "profile": {"shape": {"rows": 3, "columns": 2}}},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["engine"] == "rule"
    assert "DeepSeek 暂未返回答案" in data["answer"]
    assert "3 行" not in data["answer"]


@pytest.mark.parametrize(("question", "expected"), [
    ("这份数据有多少行？", "3 行"),
    ("缺失值集中在哪些字段？", "「备注」2 个"),
    ("哪个属地声量最高？", "没有可用于排名的属地统计"),
    ("正文中最常出现的词是什么？", "「研究」3 次"),
    ("评论里最高频的关键词是什么？", "没有「评论」的字段词频"),
])
def test_analysis_qa_falls_back_to_matching_profile_statistics(monkeypatch, question, expected):
    def unavailable_model(messages, **kwargs):
        assert question in messages[-1]["content"]
        assert '"rule_evidence"' in messages[-1]["content"]
        assert expected in messages[-1]["content"]
        return None

    monkeypatch.setattr("services.analysis_service.app.main.chat_complete", unavailable_model)
    profile = {
        "shape": {"rows": 3, "columns": 4},
        "quality": {"missing_cells": 2, "missing_by_column": {"备注": 2}},
        "column_roles": {"location": []},
        "chart_series": {"location_field": "作者", "locations": [{"label": "王五", "value": 3}]},
        "text_keywords": [{"column": "content", "top_terms": [{"term": "研究", "count": 3}]}],
    }
    response = TestClient(analysis_app).post("/api/v1/qa/ask", json={"question": question, "profile": profile})
    assert response.status_code == 200
    assert response.json()["engine"] == "rule"
    assert expected in response.json()["answer"]


def test_analysis_qa_prefers_deepseek_even_when_rule_can_answer(monkeypatch):
    def model_answer(messages, **kwargs):
        assert '"rule_evidence": "当前数据集共有 3 行。"' in messages[-1]["content"]
        return "这份数据一共有 3 行记录。"

    monkeypatch.setattr("services.analysis_service.app.main.chat_complete", model_answer)
    response = TestClient(analysis_app).post(
        "/api/v1/qa/ask", json={"question": "这份数据有多少行？", "profile": {"shape": {"rows": 3}}}
    )
    assert response.status_code == 200
    assert response.json()["engine"] == "deepseek"
    assert response.json()["answer"] == "这份数据一共有 3 行记录。"


def test_analysis_qa_keeps_multi_part_question_for_deepseek(monkeypatch):
    question = "正文中最常出现的词是什么？它和评论有何不同？"

    def model_answer(messages, **kwargs):
        assert question in messages[-1]["content"]
        return "示例回答"

    monkeypatch.setattr("services.analysis_service.app.main.chat_complete", model_answer)
    profile = {"text_keywords": [{"column": "content", "top_terms": [{"term": "研究", "count": 3}]}]}
    response = TestClient(analysis_app).post("/api/v1/qa/ask", json={"question": question, "profile": profile})
    assert response.status_code == 200
    assert response.json()["engine"] == "deepseek"


def test_analysis_llm_recommend_degrades_to_rule(monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.delenv("DEEPANALYZE_API_KEY", raising=False)
    client = TestClient(analysis_app)
    response = client.post(
        "/api/v1/llm/recommend",
        json={"profile": {"shape": {"rows": 3, "columns": 2}}, "recommendations": []},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["engine"] == "rule"
    assert isinstance(data["recommendations"], list)


def test_analysis_report_as_html_embeds_chart(monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.delenv("DEEPANALYZE_API_KEY", raising=False)
    client = TestClient(analysis_app)
    response = client.post(
        "/api/v1/skill/report",
        json={
            "profile": {"shape": {"rows": 3, "columns": 2}},
            "question": "概览",
            "as_html": True,
            "charts": [
                {
                    "type": "bar",
                    "title": "嵌入图",
                    "data": {"categories": ["a"], "values": [1]},
                }
            ],
        },
    )
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "data:image/png;base64," in response.text
    assert "规则引擎" in response.text


def test_gateway_registers_v2_proxy_routes():
    from services.gateway.gateway_app.main import app as gateway_app

    paths = {route.path for route in gateway_app.routes}
    assert "/api/v1/qa/ask" in paths
    assert "/api/v1/llm/recommend" in paths
    assert "/api/v1/llm/status" in paths
    assert "/api/v1/render/chart" in paths
    assert "/api/v1/sql/query" in paths
    assert "/api/v1/stat/run" in paths


def test_analysis_sql_query_endpoint_runs_group_by():
    client = TestClient(analysis_app)
    response = client.post(
        "/api/v1/sql/query",
        json={
            "csv_text": "城市,数值\n北京,5\n上海,8\n北京,3\n",
            "sql": "SELECT 城市, count(*) AS n, avg(数值) AS mean_v FROM data GROUP BY 城市 ORDER BY n DESC",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["columns"] == ["城市", "n", "mean_v"]
    assert data["rows"][0] == ["北京", 2, 4.0]
    assert data["elapsed_ms"] >= 0
    assert data["table_name"] == "data"


def test_analysis_sql_query_endpoint_rejects_dangerous_sql():
    client = TestClient(analysis_app)
    for sql in (
        "SELECT 1; DROP TABLE data",
        "COPY data TO 'out.csv'",
        "ATTACH 'other.db'",
        "CREATE TABLE t2 AS SELECT * FROM data",
    ):
        response = client.post(
            "/api/v1/sql/query",
            json={"csv_text": "a\n1\n", "sql": sql},
        )
        assert response.status_code == 422, sql


def test_analysis_sql_query_endpoint_truncates_rows():
    client = TestClient(analysis_app)
    response = client.post(
        "/api/v1/sql/query",
        json={
            "csv_text": "a\n1\n2\n3\n4\n",
            "sql": "SELECT * FROM data",
            "max_rows": 2,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["row_count"] == 2
    assert data["total_rows"] == 4
    assert data["truncated"] is True


def test_analysis_stat_run_ttest_endpoint():
    client = TestClient(analysis_app)
    response = client.post(
        "/api/v1/stat/run",
        json={
            "csv_text": "城市,得分\n北京,78\n北京,82\n北京,80\n上海,88\n上海,92\n上海,90\n",
            "test": "independent_t",
            "params": {"value": "得分", "group": "城市"},
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["test"] == "independent_t"
    assert data["statistic_label"] == "t"
    assert isinstance(data["p_value"], float)
    assert data["significance"] in ("***", "**", "*", "ns")
    assert data["effect_label"] == "Cohen's d"
    assert data["n"] == 6
    assert data["engine"] in ("deepseek", "rule")
    assert data["interpretation"]


def test_analysis_stat_run_chi_square_endpoint():
    client = TestClient(analysis_app)
    response = client.post(
        "/api/v1/stat/run",
        json={
            "csv_text": "性别,偏好\n男,A\n男,A\n男,B\n女,A\n女,B\n女,B\n",
            "test": "chi_square",
            "params": {"row": "性别", "col": "偏好"},
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["test"] == "chi_square"
    assert data["statistic_label"] == "χ²"
    assert data["effect_label"] == "Cramér's V"
    assert data["n"] == 6
    assert sorted(data["detail"]["列联表"]["rows"]) == sorted(["男", "女"])


def test_analysis_stat_run_rejects_unknown_test():
    client = TestClient(analysis_app)
    response = client.post(
        "/api/v1/stat/run",
        json={"csv_text": "a\n1\n2\n", "test": "magic_test", "params": {}},
    )
    assert response.status_code == 422


def test_analysis_stat_run_rejects_missing_column():
    client = TestClient(analysis_app)
    response = client.post(
        "/api/v1/stat/run",
        json={
            "csv_text": "a\n1\n2\n3\n4\n",
            "test": "normality",
            "params": {"col": "不存在的列"},
        },
    )
    assert response.status_code == 422
    assert "不存在" in response.json()["detail"]
