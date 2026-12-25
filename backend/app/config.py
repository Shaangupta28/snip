"""Settings come from environment variables so the same code runs locally, in Docker and in the cloud."""
import os
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Settings:
    database_url: str = "sqlite:///./snip.db"
    rp_id: str = "localhost"              # the domain passkeys are bound to
    origin: str = "http://localhost:8000"  # exact URL of the site; also used to build short links
    static_dir: Path | None = None        # built React app
    trust_proxy: bool = False             # read the real client IP from X-Forwarded-For
    create_limit_per_minute: int = 30     # link creations per user
    auth_limit_per_minute: int = 30       # passkey requests per IP
    cache_seconds: int = 60

    @classmethod
    def from_env(cls) -> "Settings":
        default_static = Path(__file__).resolve().parents[2] / "frontend" / "dist"
        return cls(
            database_url=os.getenv("DATABASE_URL", cls.database_url),
            rp_id=os.getenv("RP_ID", cls.rp_id),
            origin=os.getenv("ORIGIN", cls.origin).rstrip("/"),
            static_dir=Path(os.getenv("STATIC_DIR", default_static)),
            trust_proxy=os.getenv("TRUST_PROXY", "") == "1",
        )
