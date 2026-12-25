"""Builds the app: API routes first, then the short-link redirect, then the React site."""
from pathlib import Path

from fastapi import BackgroundTasks, Depends, FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import auth, links
from app.cache import TTLCache
from app.config import Settings
from app.db import make_engine, make_session_factory
from app.deps import get_db
from app.models import Base, Click, Link, utcnow
from app.ratelimit import RateLimiter
from app.urls import RESERVED, device_from_user_agent, referrer_host


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    engine = make_engine(settings.database_url)
    Base.metadata.create_all(engine)  # a real project would use migrations (Alembic) here

    app = FastAPI(title="Snip")
    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = make_session_factory(engine)
    app.state.cache = TTLCache(ttl_seconds=settings.cache_seconds)
    app.state.create_limiter = RateLimiter(settings.create_limit_per_minute)
    app.state.auth_limiter = RateLimiter(settings.auth_limit_per_minute)

    app.include_router(auth.router)
    app.include_router(links.router)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    def spa_page(status_code=200):
        """Serve the React app. Unknown short links get the same page with a 404 status."""
        index = settings.static_dir / "index.html" if settings.static_dir else None
        if index and index.is_file():
            return FileResponse(index, status_code=status_code)
        return JSONResponse({"detail": "Frontend not built. Run: cd frontend && npm run build"},
                            status_code=status_code if status_code != 200 else 404)

    @app.get("/", include_in_schema=False)
    def home():
        return spa_page()

    @app.get("/login", include_in_schema=False)
    def login_page():
        return spa_page()

    @app.get("/dashboard", include_in_schema=False)
    @app.get("/dashboard/{rest:path}", include_in_schema=False)
    def dashboard_pages(rest: str = ""):
        return spa_page()

    def record_click(link_id: int, referer: str | None, user_agent: str | None):
        """Runs after the redirect has been sent, so it never slows the visitor down."""
        with app.state.session_factory() as db:
            db.add(Click(link_id=link_id, referrer=referrer_host(referer),
                         device=device_from_user_agent(user_agent)))
            db.commit()

    @app.get("/{code}", include_in_schema=False)
    def follow(code: str, request: Request, background: BackgroundTasks, db: Session = Depends(get_db)):
        # Files from the React build at the site root (favicon and similar).
        if settings.static_dir and code not in RESERVED - {"favicon.svg", "robots.txt", "favicon.ico"}:
            asset = settings.static_dir / code
            if code not in {".", ".."} and asset.is_file():
                return FileResponse(asset)

        cache = app.state.cache
        entry = cache.get(code)
        if entry is None:
            link = db.scalar(select(Link).where(Link.code == code))
            if link is None:
                return spa_page(404)
            entry = (link.id, link.target_url, link.expires_at)
            cache.set(code, entry)
        link_id, target, expires_at = entry
        if expires_at and expires_at <= utcnow():
            return spa_page(410)

        background.add_task(record_click, link_id, request.headers.get("referer"),
                            request.headers.get("user-agent"))
        # 302 (temporary) so browsers ask us every time and every click is counted.
        return RedirectResponse(target, status_code=302)

    assets = settings.static_dir / "assets" if settings.static_dir else None
    if assets and assets.is_dir():
        from fastapi.staticfiles import StaticFiles
        app.mount("/assets", StaticFiles(directory=assets), name="assets")

    return app
