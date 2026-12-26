def test_hello_api_returns_message(client):
    response = client.get("/api/hello")
    assert response.status_code == 200
    assert response.json() == {"message": "hello world"}


def test_root_serves_frontend_index(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "Kanban Studio" in response.text


def test_unknown_api_path_returns_404_not_index(client):
    response = client.get("/api/does-not-exist")
    assert response.status_code == 404
    assert "Kanban Studio" not in response.text
