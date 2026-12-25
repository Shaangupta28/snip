import pytest

from tests.conftest import make_settings, sign_up
from tests.fake_authenticator import FakeAuthenticator
from app.main import create_app
from app.models import Base
from fastapi.testclient import TestClient


def start(client, kind, username="shaan"):
    res = client.post(f"/api/{kind}/options", json={"username": username})
    assert res.status_code == 200, res.text
    return res.json()


def finish(client, kind, flow, credential):
    return client.post(f"/api/{kind}/verify", json={"flow_id": flow["flow_id"], "credential": credential})


def test_register_logout_login(client):
    device = sign_up(client)
    assert client.get("/api/me").json() == {"username": "shaan"}
    client.post("/api/logout")
    assert client.get("/api/me").status_code == 401
    flow = start(client, "login")
    assert finish(client, "login", flow, device.get(flow["options"])).status_code == 200
    assert client.get("/api/me").status_code == 200


def test_duplicate_username_rejected(client):
    sign_up(client)
    assert client.post("/api/register/options", json={"username": "shaan"}).status_code == 409


def test_challenge_cannot_be_replayed(client):
    device = sign_up(client)
    flow = start(client, "login")
    answer = device.get(flow["options"])
    assert finish(client, "login", flow, answer).status_code == 200
    assert finish(client, "login", flow, answer).status_code == 400


def test_phishing_site_is_rejected(client):
    device = sign_up(client)
    device.origin = "http://evil.example"
    flow = start(client, "login")
    assert finish(client, "login", flow, device.get(flow["options"])).status_code == 401


def test_wrong_private_key_is_rejected(client):
    device = sign_up(client)
    attacker = FakeAuthenticator()
    attacker.credential_id = device.credential_id
    flow = start(client, "login")
    assert finish(client, "login", flow, attacker.get(flow["options"])).status_code == 401


def test_sign_count_going_backwards_is_rejected(client):
    device = sign_up(client)
    flow = start(client, "login")
    finish(client, "login", flow, device.get(flow["options"]))
    device.sign_count = 0
    flow = start(client, "login")
    assert finish(client, "login", flow, device.get(flow["options"])).status_code == 401


def test_expired_challenge_is_rejected(client, monkeypatch):
    monkeypatch.setattr("app.auth.CHALLENGE_SECONDS", -1)
    flow = start(client, "register")
    res = finish(client, "register", flow, FakeAuthenticator().create(flow["options"]))
    assert res.status_code == 400


def test_bad_username_rejected(client):
    assert client.post("/api/register/options", json={"username": "a b"}).status_code == 422


def test_login_attempts_are_rate_limited(tmp_path):
    app = create_app(make_settings(tmp_path, auth_limit_per_minute=3))
    try:
        client = TestClient(app)
        codes = [client.post("/api/login/options", json={"username": "nobody"}).status_code
                 for _ in range(5)]
        assert codes == [404, 404, 404, 429, 429]
    finally:
        Base.metadata.drop_all(app.state.engine)
        app.state.engine.dispose()
