<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="frontend/public/brand/scolia-lockup-white.svg">
    <img src="frontend/public/brand/scolia-lockup.svg" alt="Scolia" width="280">
  </picture>
</p>

Scolia is an open-source social network for academic life: a place to ask questions, share what you've learned, join communities around a subject and find useful resources. Anyone can join, from any country, with or without a university.

**Status:** early development. Working now: accounts and profiles; posts with Markdown; threaded replies; Insightful reactions; bookmarks; following and blocking; a feed with For you, Following and Latest; communities you can join and post in; questions and answers with votes and accepted answers; reputation; search across posts, questions, people and communities; and reporting with a moderators' review queue. The resource library, notifications and appeals are planned, not built. Emails are written to the API's log for now, so Scolia can't be opened to the public yet.

## Why Scolia

- **Academic only.** Learning, teaching, research and scholarly discussion, without the noise of a general network.
- **Open to everyone.** Communities form around disciplines and topics, not only institutions. Affiliation is optional.
- **Pseudonymous.** You choose a public username. Email addresses and private details are never shown.
- **Calm.** No streaks or badge counts, and a chronological feed is always one tap away.
- **Private and secure by design.** Permissions are enforced on the server, and only necessary data is collected.

## Roadmap

| Stage | Scope | State |
| --- | --- | --- |
| 1. Foundation | API and app skeletons, CI, documentation | Done |
| 2. Accounts | Registration, email verification, sign-in, profiles, interests | Done |
| 3. Social core | Posts, comments, reactions, follows, feed, reporting | Done |
| 4. Communities and Q&A | Communities, questions, answers, votes, reputation | Done |
| 5. Search | People, posts, questions and communities | Done |
| Later | Resource library, notifications, appeals, public launch | Next |

This order brings Q&A forward and moves the resource library back compared with the original [blueprint](docs/ARCHITECTURE.md#16-implementation-roadmap).

## Architecture

Scolia is a **modular monolith**: one API to deploy, split inside into modules with clear boundaries. Solid lines exist in the skeleton; dashed lines are planned.

```mermaid
flowchart TD
    B["Browser<br/>React + TypeScript"] -->|"HTTPS, /api/v1"| A["FastAPI<br/>modular monolith"]
    A --> P[("PostgreSQL<br/>source of truth")]
    A -.-> R[("Redis<br/>cache and job queue")]
    A -.-> S[("Object storage<br/>private files")]
    R -.-> W["Workers<br/>email, scanning, notifications"]
    W -.-> S
    W -.-> V["Sandboxed preview worker<br/>no outbound network"]
```

Each feature module will handle a request the same way:

```mermaid
flowchart LR
    Q[Request] --> RT["router<br/>HTTP and dependencies"] --> SC["schemas<br/>validation"] --> SV["service<br/>rules and permissions"] --> M["models<br/>SQLAlchemy"] --> DB[(PostgreSQL)]
```

Key decisions:

- **Sessions, not tokens in the browser.** Sign-ins use server-side sessions in HttpOnly cookies, with a CSRF token on every change ([ADR 1](docs/adr/0001-authentication.md)).
- **One error format.** Every API error returns `{"error": {"code", "message", "fields"}}`.
- **Simple first.** No microservices, Kubernetes or machine-learning ranking until there's a proven need.

The full reasoning is in [ARCHITECTURE.md](docs/ARCHITECTURE.md).

### Stack

| Layer | Technology |
| --- | --- |
| Frontend | React, TypeScript, Vite, Tailwind CSS, React Router, TanStack Query |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy, Alembic |
| Data | PostgreSQL |
| Quality | Pytest, Ruff, Vitest, ESLint, GitHub Actions |

### Folders

```text
backend/
  app/core/       settings, database, errors, logging, health checks
  app/modules/    one package per domain (auth, posts, questions…)
  migrations/     Alembic database migrations
  tests/
frontend/
  public/brand/   logo files
  src/app/        routes and providers
  src/components/ shared layout and UI
  src/features/   one folder per feature
  src/lib/        API client, theme, translations, cursor
  src/styles/     design tokens and component styles
docs/             architecture, design system and decision records
```

## Run it locally

### With Docker

```bash
docker compose up --build
```

Open <http://localhost:8080>.

### Without Docker

You need Python 3.12 or later, Node.js 24 and PostgreSQL. In `psql`, as an administrator, create the database:

```sql
CREATE ROLE scolia LOGIN;
\password scolia
CREATE DATABASE scolia OWNER scolia;
```

Start the API:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate      # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -e ".[dev]"
cp .env.example .env           # then put your database password in .env
alembic upgrade head
uvicorn app.main:app --reload
```

In a second terminal, start the app:

```bash
cd frontend
npm ci
npm run dev
```

Open <http://localhost:5173>. The API reference is at <http://localhost:8000/api/v1/docs>.

No email is sent yet. Confirmation and password-reset links appear in the API's terminal instead.

If another project uses port 8000, start the API with `--port 8010` and put `API_URL=http://127.0.0.1:8010` in `frontend/.env`.

### Reputation

Reputation follows [blueprint section 8.5](docs/ARCHITECTURE.md). Every change is stored as an event, and each member's total always equals the sum of their events.

| Event | Points |
| --- | --- |
| Your answer is accepted | +15 (not for accepting your own answer) |
| Your answer is voted up | +5 |
| Your question is voted up | +2 |
| Your question or answer is voted down | −1 |

Withdrawing a vote, deleting an answer or a moderator removing content reverses the points it earned. Voting down needs 15 reputation and starting a community needs 50. Moderators are exempt from both limits. The thresholds are settings (`DOWNVOTE_REPUTATION`, `CREATE_COMMUNITY_REPUTATION`). Ten starter communities are created by the migrations, so a new install has somewhere to post.

### Search

Search uses PostgreSQL full-text search, with no extra service to run. Posts and questions store a `tsvector` column that PostgreSQL keeps up to date, indexed with GIN. Question titles rank above their bodies. Each word matches as a prefix, so "entro" finds "entropy", and English stemming means "increasing" finds "increase". People match on username, display name and institution, and communities on name and description. Results follow the same rules as the feeds: nothing from people you blocked or who blocked you, and nothing removed, deleted or from suspended accounts.

### Moderators

Reports about posts, replies, questions, answers and accounts go to a review queue at `/moderation`. To make someone a moderator, run this in `backend/`:

```bash
python -m app.cli set-role their_username moderator
```

## Checks

```bash
# in backend/
ruff check . && ruff format --check . && pytest

# in frontend/
npm run lint && npm test && npm run build
```

Backend tests need PostgreSQL. They use the database in `DATABASE_URL` if its name ends in `_test`; otherwise they use your `.env` database with `_test` added to its name (`scolia_test`). Tests that can't reach it are skipped. CI runs everything, including the Docker setup.

## Documentation

- [Architecture](docs/ARCHITECTURE.md): how the platform is built, and why
- [Design system](docs/DESIGN_SYSTEM.md): how it looks, reads and behaves
- [Decision records](docs/adr/)
- [Contributing](CONTRIBUTING.md)

## Licence

[MIT](LICENSE)
