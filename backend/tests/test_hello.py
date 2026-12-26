from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client(tmp_path: Path) -> TestClient:
    (tmp_path / "index.html").write_text("<html><body>Kanban Studio</body></html>")
    assets = tmp_path / "_next" / "static"
    assets.mkdir(parents=True)
    (assets / "app.js").write_text("console.log('kanban');")
    return TestClient(create_app(tmp_path))


def test_hello_api_returns_message(client: TestClient):
    response = client.get("/api/hello")
    assert response.status_code == 200
    assert response.json() == {"message": "hello world"}


def test_root_serves_frontend_index(client: TestClient):
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "Kanban Studio" in response.text


def test_next_static_assets_are_served(client: TestClient):
    response = client.get("/_next/static/app.js")
    assert response.status_code == 200
    assert "kanban" in response.text


def test_unknown_api_path_returns_404_not_index(client: TestClient):
    response = client.get("/api/does-not-exist")
    assert response.status_code == 404
    assert "Kanban Studio" not in response.text
