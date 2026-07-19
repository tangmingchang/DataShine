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
