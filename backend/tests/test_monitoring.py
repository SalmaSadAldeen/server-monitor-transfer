def test_metrics(logged_in):
    data = logged_in.get("/api/monitoring").json()
    assert 0 <= data["cpu"]["percent"] <= 100
    assert data["memory"]["total_bytes"] > 0
    assert data["disk"]["total_bytes"] > 0


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/ready").status_code == 200
