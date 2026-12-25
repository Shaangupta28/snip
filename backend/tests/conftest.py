import os

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.models import Base
from tests.fake_authenticator import FakeAuthenticator


def make_settings(tmp_path, **overrides):
    url = os.getenv("TEST_DATABASE_URL") or f"sqlite:///{tmp_path / 'test.db'}"
    return Settings(database_url=url, rp_id="localhost", origin="http://localhost:8000",
                    static_dir=None, **overrides)


@pytest.fixture
def app(tmp_path):
    app = create_app(make_settings(tmp_path))
    yield app
    Base.metadata.drop_all(app.state.engine)  # start every test from empty tables
    app.state.engine.dispose()


@pytest.fixture
def client(app):
    return TestClient(app)


def sign_up(client, username="shaan"):
    """Register a new user through the real API and return their fake device."""
    device = FakeAuthenticator()
    flow = client.post("/api/register/options", json={"username": username}).json()
    res = client.post("/api/register/verify",
                      json={"flow_id": flow["flow_id"], "credential": device.create(flow["options"])})
    assert res.status_code == 200, res.text
    return device


@pytest.fixture
def user(client):
    sign_up(client)
    return client


@pytest.fixture
def other_user(app):
    second = TestClient(app)
    sign_up(second, "mira")
    return second
