from datetime import timedelta

from fastapi.testclient import TestClient

from app.main import create_app
from app.models import Base, Link, utcnow
from tests.conftest import make_settings, sign_up

PHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) Mobile/15E148"
DESKTOP = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0 Safari/537.36"


def create(client, url="https://example.com/some/very/long/page", **extra):
    return client.post("/api/links", json={"url": url, **extra})


def visit(client, code, **headers):
    return client.get(f"/{code}", follow_redirects=False, headers=headers)


# ---- creating links ----

def test_create_requires_login(client):
    assert create(client).status_code == 401


def test_create_returns_short_code(user):
    res = create(user)
    assert res.status_code == 201
    body = res.json()
    assert len(body["code"]) == 7
    assert body["short_url"] == f"http://localhost:8000/{body['code']}"
    assert body["clicks"] == 0


def test_url_without_scheme_gets_https(user):
    assert create(user, "example.com/page").json()["target_url"] == "https://example.com/page"


def test_unsafe_or_invalid_urls_are_rejected(user):
    for bad in ["javascript:alert(1)", "ftp://example.com/x", "https://user:pw@example.com",
                "http://localhost:8000/abc", "not a url", "", "https://" + "a" * 2100 + ".com"]:
        assert create(user, bad).status_code == 422, bad


def test_custom_alias(user):
    assert create(user, alias="my-cv").json()["code"] == "my-cv"
    assert visit(user, "my-cv").status_code == 302


def test_duplicate_alias_conflicts(user, other_user):
    assert create(user, alias="taken").status_code == 201
    assert create(other_user, alias="taken").status_code == 409


def test_reserved_and_malformed_aliases_rejected(user):
    for bad in ["api", "dashboard", "LOGIN", "ab", "has space", "x" * 40]:
        assert create(user, alias=bad).status_code == 422, bad


def test_creation_is_rate_limited(tmp_path):
    app = create_app(make_settings(tmp_path, create_limit_per_minute=3))
    try:
        client = TestClient(app)
        sign_up(client)
        codes = [create(client).status_code for _ in range(5)]
        assert codes == [201, 201, 201, 429, 429]
    finally:
        Base.metadata.drop_all(app.state.engine)
        app.state.engine.dispose()


# ---- following links ----

def test_redirect_goes_to_target(user):
    code = create(user, "https://example.com/target").json()["code"]
    res = visit(user, code)
    assert res.status_code == 302
    assert res.headers["location"] == "https://example.com/target"


def test_unknown_code_is_404(client):
    assert visit(client, "doesnotexist").status_code == 404


def test_expired_link_returns_410(user, app):
    link = create(user).json()
    with app.state.session_factory() as db:
        db.get(Link, link["id"]).expires_at = utcnow() - timedelta(minutes=1)
        db.commit()
    assert visit(user, link["code"]).status_code == 410


def test_second_visit_is_served_from_cache(user, app):
    code = create(user).json()["code"]
    visit(user, code)
    visit(user, code)
    assert app.state.cache.misses == 1 and app.state.cache.hits == 1


def test_deleting_a_link_clears_the_cache(user):
    link = create(user).json()
    assert visit(user, link["code"]).status_code == 302
    assert user.delete(f"/api/links/{link['id']}").status_code == 204
    assert visit(user, link["code"]).status_code == 404


def test_editing_a_link_clears_the_cache(user):
    link = create(user, "https://example.com/old").json()
    visit(user, link["code"])
    res = user.patch(f"/api/links/{link['id']}", json={"url": "https://example.com/new"})
    assert res.status_code == 200
    assert visit(user, link["code"]).headers["location"] == "https://example.com/new"


# ---- ownership ----

def test_users_cannot_touch_each_others_links(user, other_user):
    link = create(user).json()
    assert other_user.get(f"/api/links/{link['id']}").status_code == 404
    assert other_user.get(f"/api/links/{link['id']}/stats").status_code == 404
    assert other_user.patch(f"/api/links/{link['id']}", json={"url": "https://evil.example.com"}).status_code == 404
    assert other_user.delete(f"/api/links/{link['id']}").status_code == 404
    assert other_user.get("/api/links").json()["total"] == 0


# ---- listing and analytics ----

def test_list_shows_click_counts_and_search(user):
    a = create(user, "https://example.com/alpha", alias="alpha").json()
    create(user, "https://example.org/beta", alias="beta")
    for _ in range(3):
        visit(user, a["code"])
    items = {i["code"]: i["clicks"] for i in user.get("/api/links").json()["items"]}
    assert items == {"alpha": 3, "beta": 0}
    found = user.get("/api/links", params={"q": "ORG"}).json()
    assert [i["code"] for i in found["items"]] == ["beta"] and found["total"] == 1


def test_stats_group_clicks(user):
    link = create(user).json()
    visit(user, link["code"], referer="https://news.ycombinator.com/item?id=1", **{"user-agent": DESKTOP})
    visit(user, link["code"], referer="https://news.ycombinator.com/", **{"user-agent": PHONE})
    visit(user, link["code"], **{"user-agent": PHONE})
    stats = user.get(f"/api/links/{link['id']}/stats", params={"days": 7}).json()
    assert stats["total_clicks"] == 3 and stats["period_clicks"] == 3
    assert len(stats["daily"]) == 7                       # empty days are filled with zero
    assert stats["daily"][-1]["clicks"] == 3              # all of today's clicks
    assert stats["referrers"][0] == {"name": "news.ycombinator.com", "clicks": 2}
    assert {"name": "Direct", "clicks": 1} in stats["referrers"]
    assert stats["devices"][0] == {"name": "mobile", "clicks": 2}


def test_old_clicks_fall_outside_the_period(user, app):
    from app.models import Click
    link = create(user).json()
    with app.state.session_factory() as db:
        db.add(Click(link_id=link["id"], clicked_at=utcnow() - timedelta(days=40), device="desktop"))
        db.commit()
    stats = user.get(f"/api/links/{link['id']}/stats", params={"days": 30}).json()
    assert stats["total_clicks"] == 1 and stats["period_clicks"] == 0


def test_summary(user):
    a = create(user).json()
    create(user)
    visit(user, a["code"])
    assert user.get("/api/summary").json() == {"links": 2, "clicks_total": 1, "clicks_7d": 1}


def test_deleting_a_link_deletes_its_clicks(user, app):
    from sqlalchemy import func, select
    from app.models import Click
    link = create(user).json()
    visit(user, link["code"])
    user.delete(f"/api/links/{link['id']}")
    with app.state.session_factory() as db:
        assert db.scalar(select(func.count()).select_from(Click)) == 0


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}
