# Snip

[![CI](https://github.com/Shaangupta28/snip/actions/workflows/ci.yml/badge.svg)](https://github.com/Shaangupta28/snip/actions/workflows/ci.yml)

A full-stack link shortener with click analytics. Sign in with a passkey (fingerprint, face or
device PIN), turn long URLs into short ones, and see how many people click each link, where they
came from and what device they used.

**Stack:** React · TypeScript · Tailwind CSS · Python · FastAPI · SQLAlchemy · PostgreSQL · Docker · GitHub Actions

![Dashboard](docs/dashboard.png)
![Link statistics](docs/stats.png)

## Features

- Passwordless sign-up and login with WebAuthn passkeys
- Short links with random 7-character codes, or a custom name
- Optional expiry, edit the destination, delete a link
- Click analytics: clicks per day, top referrers, device split
- Search across your links, a summary of total clicks and the last 7 days
- Rate limiting, input validation and ownership checks on every route
- 45 automated tests, run on both SQLite and PostgreSQL in CI

## How it works

```mermaid
flowchart LR
    V[Visitor] -->|GET /aB3xK9q| A[FastAPI]
    A -->|1. look up| C[(In-memory cache)]
    C -.miss.-> D[(PostgreSQL)]
    A -->|2. 302 redirect| V
    A -->|3. after responding| K[Record click]
    K --> D
    U[Link owner] -->|React app| A
```

1. A visitor opens a short link. The server finds the destination (cache first, database on a miss)
   and sends a redirect straight away.
2. The click is saved after the response has been sent, so recording it never slows the visitor down.
3. The owner's dashboard reads the saved clicks and groups them into charts.

## Run it

### Option 1: Docker (one command)

```bash
docker compose up --build
```

Open http://localhost:8000. This starts PostgreSQL and the app together.

### Option 2: without Docker

You need Python 3.13+ and Node 22+. This uses SQLite, so there is no database to install.

```bash
# Terminal 1: backend
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cd ../frontend && npm install && npm run build && cd ../backend
uvicorn app.main:create_app --factory --reload
```

Open http://localhost:8000 (use `localhost`, not `127.0.0.1`).

For live-reloading frontend work, run `npm run dev` in `frontend/` and start the backend with
`ORIGIN=http://localhost:5173`. Then open http://localhost:5173.

### Sample data

Create an account in the app first, then fill it with example links and clicks:

```bash
cd backend && python -m app.seed --username YOUR_USERNAME
```

## Tests

```bash
cd backend
python -m pytest -v                                                    # SQLite
TEST_DATABASE_URL=postgresql://user:pass@localhost:5432/db python -m pytest -v   # PostgreSQL
```

A software authenticator stands in for a real fingerprint reader, so the full sign-up and login
flow is tested without hardware.

## API

Interactive docs are at `/docs` when the server is running.

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/register/options`, `/api/register/verify` | Create an account with a passkey |
| POST | `/api/login/options`, `/api/login/verify` | Log in with a passkey |
| GET | `/api/me`, POST `/api/logout` | Current user, end session |
| POST | `/api/links` | Create a short link |
| GET | `/api/links?q=` | List your links with click counts |
| GET / PATCH / DELETE | `/api/links/{id}` | Read, change destination, delete |
| GET | `/api/links/{id}/stats?days=30` | Clicks per day, referrers, devices |
| GET | `/api/summary` | Totals for the dashboard |
| GET | `/{code}` | The short link itself: redirects to the destination |

## Design decisions

| Decision | Why |
|---|---|
| Random codes, not a counter | Codes can't be guessed by counting up. 62^7 is about 3.5 trillion combinations, and a collision is retried. |
| `302` redirect, not `301` | Browsers cache a `301` forever and would skip the server, so clicks would not be counted. |
| Click saved in a background task | The visitor is redirected first. The trade-off: a crash at that moment loses one click. |
| Cache with expiry, cleared on edit and delete | Popular links skip the database. Clearing on change stops old destinations being served. |
| Index on `(link_id, clicked_at)` | Every stats query filters by link and date range. |
| One grouped query for click counts | Avoids running one query per link on the dashboard. |
| Empty days filled in by the server | Days with no clicks have no rows, but the chart needs a point for each day. |
| Only `http` and `https` links, no embedded passwords | Stops `javascript:` and similar links from being shortened. |
| Passkeys, hashed session tokens, `HttpOnly` `SameSite=Strict` cookie | No password to leak, and a stolen database can't be used to log in. |

## Deploying

Passkeys need HTTPS on a real domain. Set these on your host:

| Variable | Example |
|---|---|
| `DATABASE_URL` | the connection string from your PostgreSQL provider |
| `RP_ID` | `snip-yourname.onrender.com` (domain only) |
| `ORIGIN` | `https://snip-yourname.onrender.com` |

The Dockerfile reads the `PORT` variable that most hosts provide.

## Limitations

This is a learning project. Tables are created on startup rather than with migrations. The cache and
rate limiter live in one process's memory, so running several copies would need Redis. There is no
account recovery, and each user has one passkey.
