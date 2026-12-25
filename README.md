<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="frontend/public/brand/scolia-lockup-white.svg">
    <img src="frontend/public/brand/scolia-lockup.svg" alt="Scolia" width="280">
  </picture>
</p>

Scolia is an open-source social network for academic life: a place to ask questions, share what you've learned, join communities around a subject and find useful resources. Anyone can join, from any country, with or without a university.

**Status:** stages 1 to 9 of 10 are built and tested, and running on staging: Render and Neon, with real email through Resend ([deployment guide](docs/DEPLOYMENT.md)). Every push to `main` deploys once CI passes, and the full journey works end to end in a browser. Scolia is ready for a demo or a private beta, not a public launch: see [Before a public launch](#before-a-public-launch).

## What works

- **Accounts:** registration with email verification, sign-in and sign-out, password reset, and profiles with interests.
- **Posts:** Markdown posts, replies threaded three levels deep, Insightful reactions and bookmarks.
- **People:** following and blocking. Blocking hides each person's content from the other everywhere.
- **Feed:** For you (a transparent, rule-based ranking), Following and Latest.
- **Communities:** browse, join and leave, and post or ask inside a community you've joined.
- **Questions and answers:** asking and answering, up and down votes, and an accepted answer chosen by the asker.
- **Reputation:** earned from votes and accepted answers. It unlocks voting down and starting communities.
- **Search:** posts, questions, people and communities, matching partial words.
- **Notifications:** replies, answers, accepted answers and new followers, shown with a quiet dot (never a count), with a setting for each kind. They stay in Scolia and are never emailed.
- **Background jobs:** emails are queued in PostgreSQL and retried if the provider is down. Expired sessions, old links and old records are cleaned up every hour.
- **Moderation:** reports on any content or account, and a review queue where moderators remove content, suspend accounts, or close accounts reported as under 16. The member is told without the moderator being named, and can appeal once; a different moderator reviews it. Every decision and appeal is in a log.
- **Community moderators:** a community's creator moderates it, writes its rules and can choose other moderators. They remove what breaks the rules in their community.
- **Resource library:** share lecture notes, slides, past questions and other files: PDF, Word, PowerPoint, Excel, images, text and CSV. Each file is checked before anyone else sees it: its real type, and no scripts, macros or embedded objects. Photos lose their location and other metadata. Browse by kind or community, search, and download with an account.
- **Copyright notices:** rights holders send a notice through a public form. Admins handle them apart from moderation: a takedown blocks the same file from being uploaded again, and the uploader can send a counter-notice. Repeated notices stop a member's uploads, then suspend the account.
- **Your data:** download everything Scolia holds about you as JSON, or delete your account. It's hidden at once and erased after 30 days, unless you sign in again. Questions and answers you wrote stay, as "Deleted account".
- **Interface:** light and dark themes, a phone layout with a bottom dock, keyboard navigation and screen reader support. Pages, pills, menus and lists move on Apple-style springs. Reactions, votes, accepted answers and follows get small moments, dialogs on phones are sheets you pull down to close, and large titles tuck into the top bar as you scroll. Everything only fades when the system asks for reduced motion.

## Not built yet

- Stage 10: security, accessibility and load testing, published policies, production hosting and monitoring
- Virus scanning on staging: ClamAV support is built, but it needs a server with 2 to 3 GB of memory, so staging labels files "Not virus-scanned"
- Rendered previews of documents: previews are their page count and opening text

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
| 6. Staging | Real email, deployment to Render and Neon, migrations on deploy | Done: see [DEPLOYMENT.md](docs/DEPLOYMENT.md) |
| 7. Notifications | In-app notifications, background jobs, rate limits that hold across processes | Done |
| 8. Trust and safety | Appeals, community moderators, underage reports, data export and deletion, a moderation log | Done |
| 9. Resource library | Private storage, checked uploads, downloads, search, copyright notices | Done |
| 10. Beta and release | Testing, published policies, production hosting | Planned: see [ROADMAP.md](docs/ROADMAP.md) |

This order brings Q&A forward and moves the resource library back compared with the original [blueprint](docs/ARCHITECTURE.md#16-implementation-roadmap).

## Architecture

Scolia is a **modular monolith**: one API to deploy, split inside into modules with clear boundaries. Dashed lines are optional or planned.

```mermaid
flowchart TD
    B["Browser<br/>React + TypeScript"] -->|"HTTPS, /api/v1"| A["FastAPI<br/>modular monolith"]
    A --> P[("PostgreSQL<br/>source of truth and job queue")]
    W["Worker<br/>email, file checks, clean-up"] --> P
    A --> S[("Object storage<br/>private bucket")]
    W --> S
    W --> I["File inspector<br/>separate process, no credentials"]
    W -.-> C["ClamAV<br/>virus scanning"]
```

Each feature module handles a request the same way:

```mermaid
flowchart LR
    Q[Request] --> RT["router<br/>HTTP and dependencies"] --> SC["schemas<br/>validation"] --> SV["service<br/>rules and permissions"] --> M["models<br/>SQLAlchemy"] --> DB[(PostgreSQL)]
```

Key decisions:

- **Sessions, not tokens in the browser.** Sign-ins use server-side sessions in HttpOnly cookies, with a CSRF token on every change ([ADR 1](docs/adr/0001-authentication.md)).
- **Jobs in PostgreSQL.** Background work is queued in the same transaction as the change that needs it. The worker runs inside the API on Render's free plan, or as its own process ([ADR 2](docs/adr/0002-background-jobs.md)).
- **Files are checked before they're shared.** Uploads go to a private bucket, then a worker inspects each one in a separate, limited process before anyone else can download it ([ADR 5](docs/adr/0005-resource-library.md)).
- **Motion that stays light.** Springs come from the Motion library, whose animation code loads after the first page, and page changes use the browser's view transitions ([ADR 3](docs/adr/0003-motion.md)).
- **One error format.** Every API error returns `{"error": {"code", "message", "fields"}}`.
- **Simple first.** No microservices, Kubernetes or machine-learning ranking until there's a proven need.

The full reasoning is in [ARCHITECTURE.md](docs/ARCHITECTURE.md).

### Stack

| Layer | Technology |
| --- | --- |
| Frontend | React, TypeScript, Vite, Tailwind CSS, React Router, TanStack Query, Motion |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy, Alembic |
| Data | PostgreSQL |
| Staging | Render (one container), Neon (PostgreSQL), Resend over SMTP, Backblaze B2 (files); any SMTP or S3-compatible provider works |
| Quality | Pytest, Ruff, Vitest, ESLint, GitHub Actions |

### Folders

```text
backend/
  app/core/       settings, database, errors, logging, health checks
  app/modules/    one package per domain (auth, posts, questions…)
  app/jobs/       background job queues and hourly clean-up (app/worker.py runs them)
  app/sandbox/    the file inspector, run as a separate process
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

Open <http://localhost:8080>. The API runs the database migrations when it starts, and a separate worker container sends emails from the queue.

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

Background jobs run inside the API process. Locally, emails aren't sent: confirmation and password-reset links appear in the API's terminal, and uploaded files are kept in `backend/storage/`. Staging sends real email over SMTP and keeps files in a bucket.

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

Reports about posts, replies, questions, answers, resources and accounts go to a review queue at `/moderation`, which also holds appeals and the log of every decision. Admins also see copyright notices there. A community's creator moderates it from the start, and its moderators can add others on its About tab. To make someone one of Scolia's moderators, run this in `backend/`:

```bash
python -m app.cli set-role their_username moderator
```

Use `admin` instead of `moderator` for someone who also handles copyright notices.

## Checks

```bash
# in backend/
ruff check . && ruff format --check . && pytest

# in frontend/
npm run lint && npm test && npm run build
```

Backend tests need PostgreSQL. They use the database in `DATABASE_URL` if its name ends in `_test`; otherwise they use your `.env` database with `_test` added to its name (`scolia_test`). Tests that can't reach it are skipped. CI runs everything, including the Docker setup.

## Before a public launch

These are needed before Scolia is opened to the public ([blueprint section 10](docs/ARCHITECTURE.md)):

- **Policies:** publish the Terms of Service and Privacy Policy, and have them reviewed by a lawyer. Sign-ups currently record acceptance of draft versions (`2026-12-draft`).
- **Email:** staging already sends from the project's own domain through Resend. Check that the provider's plan allows enough emails for the expected sign-ups.
- **Copyright:** have a lawyer review the notice process and the Copyright Policy, and register a US DMCA agent if Scolia relies on DMCA safe harbour.
- **File safety:** run a virus scanner (ClamAV needs 2 to 3 GB of memory) and move file checks into a container with no network ([ADR 5](docs/adr/0005-resource-library.md)).
- **Data protection:** the Privacy Policy must explain account deletion: erasure after 30 days, and questions and answers kept as "Deleted account" ([ADR 4](docs/adr/0004-account-deletion.md)).
- **Hosting:** the domain and HTTPS are in place. Production still needs a service that doesn't sleep (Render's free plan sleeps after 15 minutes without visitors), automated backups with a tested restore, and monitoring with alerts.

The full checklist, including security, accessibility and load testing, is stage 10 of the [roadmap](docs/ROADMAP.md#10-beta-and-release).

## Documentation

- [Architecture](docs/ARCHITECTURE.md): how the platform is built, and why
- [Roadmap](docs/ROADMAP.md): the remaining stages, up to public launch
- [Deployment](docs/DEPLOYMENT.md): setting up staging on Render and Neon
- [Design system](docs/DESIGN_SYSTEM.md): how it looks, reads and behaves
- [Decision records](docs/adr/)
- [Contributing](CONTRIBUTING.md)

## Licence

[MIT](LICENSE)
