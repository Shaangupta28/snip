"""Checking and generating the pieces of a short link."""
import re
import secrets
import string
from urllib.parse import urlsplit

ALPHABET = string.ascii_letters + string.digits  # 62 characters
CODE_LENGTH = 7  # 62**7 is about 3.5 trillion possible codes
ALIAS_PATTERN = re.compile(r"^[A-Za-z0-9_-]{3,32}$")
MAX_URL_LENGTH = 2048

# Names the website itself uses, so a short link can never take them over.
RESERVED = {"api", "assets", "dashboard", "login", "docs", "redoc", "openapi.json",
            "health", "favicon.svg", "favicon.ico", "robots.txt", "static", "admin"}


def generate_code() -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(CODE_LENGTH))


def clean_url(raw: str, own_host: str | None = None) -> str:
    """Return a safe http(s) URL or raise ValueError with a message the user can act on."""
    url = raw.strip()
    if not url:
        raise ValueError("Enter a link to shorten")
    if "://" not in url:
        # "javascript:alert(1)" or "mailto:a@b.c" have a scheme but no "//". "example.com:8080/x" is a host and port.
        if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:(?!\d)", url):
            raise ValueError("Only http and https links can be shortened")
        url = "https://" + url  # let people paste "example.com/page"
    if len(url) > MAX_URL_LENGTH:
        raise ValueError("That link is too long (2048 characters at most)")
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https"):
        raise ValueError("Only http and https links can be shortened")
    if not parts.hostname or "." not in parts.hostname:
        raise ValueError("That doesn't look like a full web address")
    if parts.username or parts.password:
        raise ValueError("Links that contain a username or password are not allowed")
    if own_host and parts.hostname.lower() == own_host.lower():
        raise ValueError("That link already points to this site")
    return url


def clean_alias(raw: str) -> str:
    if not ALIAS_PATTERN.match(raw):
        raise ValueError("Use 3-32 letters, numbers, dashes or underscores")
    if raw.lower() in RESERVED:
        raise ValueError("That name is reserved. Pick another one")
    return raw


def device_from_user_agent(user_agent: str | None) -> str:
    ua = (user_agent or "").lower()
    if not ua or any(w in ua for w in ("bot", "crawler", "spider", "preview", "curl", "python-", "headless")):
        return "bot"
    if "ipad" in ua or "tablet" in ua:
        return "tablet"
    if "mobi" in ua or "iphone" in ua or "android" in ua:
        return "mobile"
    return "desktop"


def referrer_host(referer: str | None) -> str | None:
    if not referer:
        return None
    return urlsplit(referer).netloc[:255] or None
