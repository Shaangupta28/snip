import pytest

from app.cache import TTLCache
from app.ratelimit import RateLimiter
from app.urls import clean_url, device_from_user_agent, generate_code, referrer_host


class Clock:
    now = 0.0
    def __call__(self):
        return self.now


def test_rate_limiter_window_slides():
    clock = Clock()
    limiter = RateLimiter(2, window=10, clock=clock)
    assert limiter.allow("a") and limiter.allow("a") and not limiter.allow("a")
    assert limiter.allow("b")            # other keys are independent
    clock.now = 10.1                     # the first two events have left the window
    assert limiter.allow("a")


def test_cache_expiry_and_eviction():
    clock = Clock()
    cache = TTLCache(max_size=2, ttl_seconds=5, clock=clock)
    cache.set("a", 1); cache.set("b", 2)
    cache.get("a")                       # "a" is now the most recently used
    cache.set("c", 3)                    # evicts "b", the least recently used
    assert cache.get("b") is None and cache.get("a") == 1 and cache.get("c") == 3
    clock.now = 6
    assert cache.get("a") is None        # expired


def test_generated_codes_look_right():
    codes = {generate_code() for _ in range(500)}
    assert len(codes) == 500 and all(len(c) == 7 and c.isalnum() for c in codes)


@pytest.mark.parametrize("ua,expected", [
    ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0) Mobile/15E148", "mobile"),
    ("Mozilla/5.0 (iPad; CPU OS 17_0)", "tablet"),
    ("Mozilla/5.0 (Windows NT 10.0) Chrome/120", "desktop"),
    ("Googlebot/2.1", "bot"), ("curl/8.0", "bot"), (None, "bot"),
])
def test_device_detection(ua, expected):
    assert device_from_user_agent(ua) == expected


def test_referrer_host():
    assert referrer_host("https://news.ycombinator.com/item?id=1") == "news.ycombinator.com"
    assert referrer_host(None) is None and referrer_host("") is None


@pytest.mark.parametrize("raw", ["javascript:alert(1)", "mailto:a@b.co", "data:text/html,hi", "ftp://x.com/f"])
def test_non_web_schemes_get_a_clear_error(raw):
    with pytest.raises(ValueError, match="Only http and https"):
        clean_url(raw)


def test_host_and_port_without_scheme_is_accepted():
    assert clean_url("example.com:8080/x") == "https://example.com:8080/x"
