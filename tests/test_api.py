import pytest


def test_health_does_not_need_key(client):
    del client.headers["X-API-Key"]
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize("key", [None, "", "wrong", "한글".encode()])
@pytest.mark.parametrize("path", ["/v1/questions", "/v1/reasons"])
def test_wrong_key_is_401(client, path, key):
    del client.headers["X-API-Key"]
    headers = {} if key is None else {"X-API-Key": key}
    response = client.post(path, json={}, headers=headers)
    assert response.status_code == 401
    assert response.json() == {"code": "UNAUTHORIZED"}
