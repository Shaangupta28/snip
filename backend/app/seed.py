"""Fill an account with sample links and clicks, handy for screenshots and demos.

    python -m app.seed --username shaan
"""
import argparse
import random
from datetime import timedelta

from sqlalchemy import select

from app.config import Settings
from app.db import make_engine, make_session_factory
from app.models import Click, Link, User, utcnow
from app.urls import generate_code

SAMPLES = [
    ("https://github.com/Shaangupta28/passkey-login", "passkey", 1.0),
    ("https://www.linkedin.com/in/shaan-gupta-08322a318", "linkedin", 0.8),
    ("https://en.wikipedia.org/wiki/WebAuthn", "webauthn", 0.3),
    ("https://fastapi.tiangolo.com/tutorial/", None, 0.35),
    ("https://react.dev/learn/thinking-in-react", None, 0.2),
    ("https://www.postgresql.org/docs/current/indexes-types.html", "pg-indexes", 0.12),
]
REFERRERS = [None, None, "www.linkedin.com", "t.co", "github.com", "news.ycombinator.com", "www.google.com"]
DEVICES = ["desktop"] * 5 + ["mobile"] * 4 + ["tablet"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--username", required=True)
    args = parser.parse_args()
    factory = make_session_factory(make_engine(Settings.from_env().database_url))
    rng = random.Random(7)
    with factory() as db:
        user = db.scalar(select(User).where(User.username == args.username))
        if user is None:
            raise SystemExit(f"No user named {args.username!r}. Register in the app first.")
        for url, alias, weight in SAMPLES:
            code = alias if alias and not db.scalar(select(Link.id).where(Link.code == alias)) else generate_code()
            link = Link(code=code, target_url=url, user_id=user.id,
                        created_at=utcnow() - timedelta(days=rng.randint(20, 35)))
            db.add(link)
            db.flush()
            for day in range(30):
                busy = 1.6 if day in (3, 4, 11) else 1.0     # a few spikes make the chart interesting
                for _ in range(int(rng.random() * 14 * weight * busy)):
                    when = utcnow() - timedelta(days=day, seconds=rng.randint(0, 86000))
                    db.add(Click(link_id=link.id, clicked_at=when,
                                 referrer=rng.choice(REFERRERS), device=rng.choice(DEVICES)))
        db.commit()
    print("Added sample links and clicks.")


if __name__ == "__main__":
    main()
