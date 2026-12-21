# Scolia — system architecture and implementation blueprint

A global, open-membership academic social network.

**Version 1.1 · December 2026** · Technology baseline: React · TypeScript · FastAPI · PostgreSQL

> **Related:** brand, design tokens, components and logo are in [`DESIGN_SYSTEM.md`](DESIGN_SYSTEM.md). This document covers how the platform is built; that one covers how it looks and reads.

## Contents

- [Document purpose](#document-purpose)
- [Changes in version 1.1](#changes-in-version-11)
- [1. Product and architectural principles](#1-product-and-architectural-principles)
- [2. High-level system architecture](#2-high-level-system-architecture)
- [3. Recommended technology stack](#3-recommended-technology-stack)
- [4. Backend architecture](#4-backend-architecture)
- [5. Frontend architecture](#5-frontend-architecture)
- [6. Data architecture and database design](#6-data-architecture-and-database-design)
- [7. API design](#7-api-design)
- [8. Core product workflows](#8-core-product-workflows)
- [9. Security, privacy and trust](#9-security-privacy-and-trust)
- [10. Legal, compliance and content policy](#10-legal-compliance-and-content-policy)
- [11. Infrastructure and deployment](#11-infrastructure-and-deployment)
- [12. Testing and quality strategy](#12-testing-and-quality-strategy)
- [13. Observability and operations](#13-observability-and-operations)
- [14. Repository and collaboration model](#14-repository-and-collaboration-model)
- [15. Team workstreams](#15-team-workstreams)
- [16. Implementation roadmap](#16-implementation-roadmap)
- [17. Initial development milestone](#17-initial-development-milestone)
- [18. Decisions to confirm before feature implementation](#18-decisions-to-confirm-before-feature-implementation)
- [19. Explicitly out of scope for the first release](#19-explicitly-out-of-scope-for-the-first-release)
- [20. Architecture decisions summary](#20-architecture-decisions-summary)
- [21. Closing recommendation](#21-closing-recommendation)

## Document purpose

This document describes the proposed technical architecture for a global, open-membership, academic-only social network that combines social publishing, academic communities, questions and answers, and a searchable resource library. It is intended to align frontend, backend, UI/UX, cybersecurity and infrastructure contributors before implementation.

The architecture is a starting baseline, not an irreversible commitment. The product is named Scolia; trademark and domain checks are to be completed before public launch. The system should remain an open-source community project; the design does not assume a monetisation model.

## Changes in version 1.1

Version 1.1 incorporates an architecture review of version 1.0. The main changes are:

- **Legal and compliance:** new Section 10 covering data protection (GDPR and Nigeria’s NDPA 2023), minimum age, copyright notice-and-takedown for uploaded resources, and the policies required before launch.
- **Authentication decided:** server-side sessions in Secure, HttpOnly, SameSite cookies with CSRF tokens; frontend and API must share a parent domain.
- **Document processing isolated:** preview and conversion run in a sandboxed worker with no network access.
- **Data model corrected:** question ownership and votes, comment authorship and threading, polymorphic report targets, a shared files table for post media and resources, and reputation tables.
- **Reputation and contributor trust defined** (Section 8.5); questions confirmed as a separate entity from posts.
- **API conventions:** DELETE counterparts for reversible actions and enumeration-safe authentication responses.
- **Smaller decisions recorded:** rich-text format, notification delivery, internationalisation readiness, storage quotas and resource search scope.
- **Roadmap:** basic reporting moves into Phase 3 so no build ships without a way to flag abuse.
- **Editorial:** numbered lists restart in each section; duplicate repository entry removed.
- **Design system and logo:** defined separately in `DESIGN_SYSTEM.md` (tokens, components, cursor, logo files).
- **Product name:** the platform is named Scolia, subject to trademark and domain checks.

## 1. Product and architectural principles

- Global and open membership: anyone can join; academic affiliation is optional.
- Academic-only content: the platform is for learning, teaching, research, scholarly discussion and useful academic resources.
- Pseudonymous public identity: public usernames may differ from private account details; email addresses and private data must never be exposed publicly.
- Cross-institution and cross-country participation: communities are organised around disciplines and topics as well as institutions.
- Responsive web first: build a high-quality web application before considering native mobile clients.
- Security and privacy by design: enforce authorisation on the server, protect uploaded files and minimise collection of personal data.
- Modular monolith first: one deployable backend with clear domain boundaries; extract services only when there is a demonstrated operational need.
- API-first collaboration: publish and version API contracts so frontend and backend contributors can work independently.
- Maintainability over premature scale: avoid microservices, Kubernetes, Kafka and complex ML ranking in the initial release.

## 2. High-level system architecture

The browser-based React client communicates with a versioned FastAPI REST API over HTTPS. FastAPI contains domain modules for accounts, profiles, publishing, communities, resources, search, notifications and moderation. PostgreSQL is the system of record. Object storage holds uploaded documents and media. Redis supports caching and background-job coordination. Separate workers process asynchronous tasks such as email delivery, file scanning, previews and notifications.

```text
Users / Browsers
       |
       | HTTPS
       v
CDN / Edge / Web hosting  --------------------> React + TypeScript client
       |
       | /api/v1/*
       v
FastAPI application (modular monolith)
       |             |               |
       v             v               v
 PostgreSQL       Redis        S3-compatible object storage
(system of       (cache,       (private files and media)
 record)          queue)
                      |
                      v
                Background workers
                (email, scanning,
                 previews, notifications)
```

The frontend and API may be deployed separately, but they must be served from the same registrable parent domain (for example app.\<domain\> and api.\<domain\>) so that SameSite session cookies work without cross-site exceptions. The API, worker and supporting services can be containerised. Production should use managed database and object-storage services where practical, with backups, monitoring and restricted network access.

## 3. Recommended technology stack

| Layer                 | Technology                                       | Purpose / notes                                                                            |
|-----------------------|--------------------------------------------------|--------------------------------------------------------------------------------------------|
| Frontend              | React + TypeScript                               | Responsive single-page web application; typed components and feature modules.              |
| Styling               | Tailwind CSS                                     | Consistent responsive styling and design-system implementation.                            |
| Routing               | React Router                                     | Client-side route management.                                                              |
| Rich text             | Markdown (CommonMark) + nh3 sanitiser            | User content stored as Markdown; rendered HTML sanitised server-side against an allowlist. |
| Internationalisation  | react-i18next                                    | UI strings externalised from day one; English-only at launch. Timestamps stored in UTC.    |
| Notification delivery | Polling via TanStack Query                       | Interval polling at launch; Server-Sent Events later if needed. No WebSockets in v1.       |
| Server state          | TanStack Query                                   | API fetching, caching, mutations and invalidation.                                         |
| Backend               | Python + FastAPI                                 | Versioned REST API, dependency injection and OpenAPI documentation.                        |
| Validation            | Pydantic                                         | Request/response validation and typed schemas.                                             |
| ORM                   | SQLAlchemy                                       | Database access and persistence.                                                           |
| Migrations            | Alembic                                          | Version-controlled database schema migrations.                                             |
| Database              | PostgreSQL                                       | Relational source of truth; full-text search initially.                                    |
| Cache / job broker    | Redis                                            | Caching, throttling support and background-job coordination.                               |
| Background jobs       | Celery (or equivalent)                           | Email, file processing, notifications and other non-request work.                          |
| Malware scanning      | ClamAV (or managed equivalent)                   | Signature scanning of every upload before it becomes available.                            |
| Document previews     | LibreOffice headless / PDF renderer in a sandbox | Preview generation in an isolated, network-less worker container.                          |
| File storage          | S3-compatible object storage                     | Private storage for documents, images and generated previews.                              |
| Testing               | Pytest + Vitest / React Testing Library          | Backend, frontend and integration tests.                                                   |
| Containers            | Docker + Docker Compose                          | Repeatable local development and deployment packaging.                                     |
| CI/CD                 | GitHub Actions                                   | Linting, tests, dependency checks and controlled deployment.                               |
| Monitoring            | Structured logs + error tracking + metrics       | Operational visibility and incident investigation.                                         |

FastAPI is recommended because the project needs a dedicated API backend, strong request validation, automatic API documentation and a Python ecosystem. It is not selected merely because a contributor is learning it. Django + Django REST Framework remains a valid alternative if the team values Django's built-in admin and integrated conventions more than a lightweight API-first design.

## 4. Backend architecture

Use a modular monolith organised by business domain. Each module owns its router, schemas, models and service logic. Modules may call shared services through explicit interfaces; avoid circular imports and direct access to another module's internal implementation.

```text
backend/
  app/
    main.py
    core/
      config.py
      database.py
      security.py
      permissions.py
      exceptions.py
      logging.py
    modules/
      auth/
      users/
      profiles/
      posts/
      comments/
      reactions/
      follows/
      bookmarks/
      communities/
      resources/
      questions/
      answers/
      search/
      notifications/
      moderation/
      reputation/
      legal/
    integrations/
      storage/
      email/
      malware_scanning/
    workers/
      celery_app.py
      tasks.py
      preview_sandbox/   # isolated document-preview worker
    utils/
  migrations/
  tests/
  requirements.txt
  Dockerfile
  .env.example
```

### 4.1 Module responsibilities

| Module              | Responsibilities                                                                                                            |
|---------------------|-----------------------------------------------------------------------------------------------------------------------------|
| auth                | Registration, login, logout, email verification, password reset, refresh sessions and account recovery.                     |
| users               | Private account data, account status, preferences and account lifecycle.                                                    |
| profiles            | Public profile, username, biography, optional institution, interests and contribution summary.                              |
| posts               | Post creation, editing, deletion, visibility and feed eligibility.                                                          |
| comments            | Threaded comment and reply creation (parent_comment_id, bounded depth), editing, deletion and moderation state.             |
| reactions           | Supported reaction types and reaction records.                                                                              |
| follows             | Follow relationships, blocks and relevant privacy rules.                                                                    |
| bookmarks           | Private saved posts and resources.                                                                                          |
| communities         | Community creation, membership, moderators, community rules and community posts.                                            |
| resources           | Upload metadata, file ownership, categories, access checks, downloads and resource lifecycle.                               |
| questions / answers | Academic questions and answers as a separate entity from posts; question and answer votes, accepted answers and references. |
| search              | Search across people, posts, communities and resources.                                                                     |
| notifications       | In-app notifications and delivery preferences.                                                                              |
| moderation          | Reports against any content type, review queues, decisions, restrictions, appeals and audit records.                        |
| reputation          | Reputation events, totals and the contributor-trust signal used by ranking and moderation privileges (see 8.5).             |
| legal               | Copyright notices and counter-notices, repeat-infringer tracking and versioned policy acceptance.                           |

### 4.2 Module internal pattern

```text
feature/
  router.py       # HTTP endpoints and dependency wiring
  schemas.py      # Pydantic request/response models
  models.py       # SQLAlchemy persistence models
  service.py      # Business rules and use cases
  repository.py   # Optional data-access abstraction
  dependencies.py # Feature-specific dependencies, if needed
  tests/
```

Do not create empty layers for ceremony. Add repositories or extra abstractions where they make testing, query complexity or module boundaries clearer.

## 5. Frontend architecture

Organise the frontend by feature. Shared design-system components live separately from feature-specific UI. API access should be centralised rather than scattered through components.

```text
frontend/
  public/
  src/
    app/
      App.tsx
      router.tsx
      providers.tsx
    components/
      ui/
      layout/
      shared/
    features/
      auth/
      feed/
      posts/
      profiles/
      communities/
      resources/
      questions/
      search/
      notifications/
      moderation/
    hooks/
    services/
    lib/
    types/
    assets/
    styles/
  package.json
  Dockerfile
```

- Use TanStack Query for remote/server state; do not duplicate API data unnecessarily in global client state.
- Keep authentication/session handling in one well-reviewed area.
- Use shared components for buttons, inputs, dialogs, cards, navigation and feedback states.
- Include loading, empty, error and permission-denied states in every major feature.
- Ensure keyboard accessibility, responsive layouts and sensible screen-reader labels.
- Generate or share TypeScript API types from the OpenAPI contract where practical.

## 6. Data architecture and database design

PostgreSQL is the primary source of truth. Use UUID identifiers, foreign keys, unique constraints, check constraints where appropriate, created_at / updated_at timestamps and indexes based on actual query patterns. Use Alembic migrations for all schema changes.

| Domain         | Proposed tables / entities                                                                                                 |
|----------------|----------------------------------------------------------------------------------------------------------------------------|
| Accounts       | users (including age confirmation), sessions, email_verifications, password_reset_tokens                                   |
| Profiles       | profiles, institutions, academic_interests, profile_interests                                                              |
| Social graph   | follows, blocks                                                                                                            |
| Publishing     | posts, post_media, comments (with parent_comment_id and depth)                                                             |
| Files          | files (object-storage key, checksum, detected MIME type, size, scan status, owner) shared by post_media and resource_files |
| Engagement     | reactions, bookmarks                                                                                                       |
| Communities    | communities, community_members, community_moderators                                                                       |
| Resources      | resources, resource_categories, resource_files, resource_downloads                                                         |
| Q&A            | questions, answers, question_votes, answer_votes; accepted_answer_id on questions                                          |
| Notifications  | notifications, notification_preferences                                                                                    |
| Moderation     | reports (target_type, target_id), moderation_actions, appeals, content_status_history                                      |
| Reputation     | reputation_events, user_reputation (materialised total)                                                                    |
| Legal          | copyright_notices, counter_notices, infringement_strikes, policy_versions, policy_acceptances                              |
| Administration | roles, permissions, role_permissions, audit_logs                                                                           |

### 6.1 Important data rules

- Keep private account fields (such as email and authentication data) separate from public profile fields.
- Never use a public username as an authorisation secret or assume an object ID proves ownership.
- Enforce ownership and community permissions in server-side service logic.
- Use unique constraints for usernames and other identifiers that must be unique.
- Use database transactions for multi-step operations that must succeed or fail together.
- Use soft deletion only where product, moderation, legal and retention requirements justify it; define eventual purge rules.
- Store file metadata and object-storage keys in PostgreSQL, not the file bytes themselves.
- Route every uploaded binary, whether post media or a resource, through the shared files table so that one scanning, quarantine and quota pipeline applies to both.
- Model report targets polymorphically (target_type + target_id) and validate the pair in service logic, because a database foreign key cannot span several tables.
- Limit comment nesting depth (for example three levels) to keep queries and rendering bounded.
- Track per-user storage usage against a quota before accepting new uploads.
- Use cursor pagination for high-volume feeds and timelines; use deterministic ordering to avoid duplicates.

### 6.2 Initial entity relationships

```text
User 1 ---- 1 Profile
User 1 ---- * Posts
User 1 ---- * Comments
User 1 ---- * Questions
User 1 ---- * Answers
User 1 ---- * Resources
User * ---- * User        (Follows / Blocks)
User * ---- * Post        (Bookmarks / Reactions)
User * ---- * Community   (CommunityMembership)
Community 0..1 ---- * Posts   (a post may belong to no community)
Post 1 ---- * Comments
Comment 0..1 ---- * Comments  (replies via parent_comment_id)
Post 1 ---- * PostMedia * ---- 1 File
Resource 1 ---- * ResourceFiles * ---- 1 File
Question 1 ---- * Answers
Question 1 ---- 0..1 Answer   (accepted answer)
User * ---- * Question    (QuestionVotes)
User * ---- * Answer      (AnswerVotes)
User 1 ---- * ReputationEvents
Report * ---- 1 Reporter (User)
Report * ---- 1 Target   (post | comment | question | answer |
                          resource | user | community)
ModerationAction * ---- 1 Moderator (User)
CopyrightNotice * ---- 1 Resource
```

This is a conceptual relationship map, not a final physical schema. Confirm optionality, deletion behaviour, uniqueness and indexes during the ERD and migration design.

## 7. API design

Expose a versioned REST API under /api/v1. Use consistent response shapes, clear HTTP status codes, pagination metadata, validation errors and OpenAPI documentation. Avoid exposing database models directly as API responses.

```text
/api/v1/
  /auth
  /users
  /profiles
  /feed
  /posts
  /comments
  /reactions
  /follows
  /bookmarks
  /communities
  /resources
  /questions
  /answers
  /search
  /notifications
  /reports
  /copyright-notices
  /moderation
```

| Method        | Endpoint example                              | Purpose                                                   |
|---------------|-----------------------------------------------|-----------------------------------------------------------|
| POST          | /api/v1/auth/register                         | Create an account.                                        |
| POST          | /api/v1/auth/login                            | Authenticate a user.                                      |
| POST          | /api/v1/auth/logout                           | End the current session.                                  |
| GET           | /api/v1/feed                                  | Fetch the current user's feed.                            |
| POST          | /api/v1/posts                                 | Create a post.                                            |
| GET           | /api/v1/posts/{post_id}                       | Retrieve a post.                                          |
| POST          | /api/v1/posts/{post_id}/comments              | Add a comment.                                            |
| PUT / DELETE  | /api/v1/posts/{post_id}/reaction              | Set or remove the current user's reaction.                |
| POST          | /api/v1/users/{user_id}/follow                | Follow a user.                                            |
| DELETE        | /api/v1/users/{user_id}/follow                | Unfollow a user.                                          |
| POST          | /api/v1/resources                             | Create a resource upload record / initiate upload.        |
| GET           | /api/v1/resources/{resource_id}/download      | Authorise a download and return a short-lived signed URL. |
| POST / DELETE | /api/v1/communities/{community_id}/membership | Join or leave a community.                                |
| GET           | /api/v1/search                                | Search supported platform content.                        |
| GET           | /api/v1/notifications?cursor=                 | Fetch notifications (polled by the client).               |
| POST          | /api/v1/reports                               | Submit a report.                                          |
| POST          | /api/v1/copyright-notices                     | Submit a copyright takedown notice.                       |

The endpoint list is illustrative. Finalise request and response schemas, authentication requirements, pagination conventions and error formats in an API contract before parallel implementation.

- **Reversible actions:** every action that has an undo (follow, react, bookmark, join) exposes a DELETE on the same path, so the convention is fixed before the team implements it.
- **Enumeration-safe authentication:** registration, login failure and password-reset endpoints return the same response and similar timing whether or not the email exists. When someone tries to register an existing address, the owner receives an email instead of the client receiving an error.

## 8. Core product workflows

### 8.1 Registration and onboarding

1. User submits registration details, confirms they meet the minimum age and accepts the current Terms of Service and Privacy Policy.
2. Backend validates the request, applies rate limits and bot protection, records the policy versions accepted and creates a pending account. The response does not reveal whether the email was already registered.
3. Email verification is sent through a background task.
4. User verifies the email address.
5. User chooses a public username and completes optional profile details.
6. User selects academic interests and may optionally add institution, faculty or department.
7. User enters the platform and receives an initial feed.

### 8.2 Feed and ranking

Start with a transparent rule-based ranking approach. Candidate posts may come from followed accounts, joined communities and relevant public content. Ranking signals can include interest relevance, recency, meaningful engagement, resource quality, accepted answers and contributor trust. Apply freshness decay and diversification so the feed does not become dominated by a small number of popular accounts or subjects.

- Avoid ranking solely by likes, follower count or raw engagement.
- Include new contributors and less-covered disciplines.
- Contributor trust is an internal ranking input derived from verified email, account age, reputation and moderation history. It is not shown publicly.
- Filter content that is removed, quarantined, blocked or outside platform rules.
- Keep a chronological option or explain ranking signals where appropriate.
- Do not introduce machine-learning recommendations until there is sufficient data and a clear evaluation plan.

### 8.3 Resource upload and retrieval

1. Client requests an upload operation; backend checks authentication, permissions, size limits, allowed formats and the user's remaining storage quota. The uploader confirms they have the right to share the file.
2. Backend creates a pending resource record and returns a short-lived upload destination or accepts the upload through a controlled service.
3. File is stored in a private object-storage bucket.
4. A background worker verifies file signatures, scans for malware and checks the file hash against previously removed files. Previews are generated in a separate sandboxed worker (see Section 11).
5. Unsafe or suspicious files are quarantined and made unavailable pending review.
6. Safe files become available according to resource visibility and access rules.
7. Downloads are authorised by the backend and delivered through short-lived signed URLs or a controlled download endpoint.

Never trust the extension or client-provided MIME type alone. Set file size limits, restrict dangerous formats, prevent path traversal, and avoid publicly exposing raw storage buckets.

Post images and other post media follow the same pipeline through the shared files table. Search covers resource metadata (title, description, category, discipline) at launch; indexing text extracted from documents is deferred until storage and indexing costs are understood.

### 8.4 Moderation lifecycle

1. A user submits content or another user reports it.
2. Automated checks identify likely spam, prohibited content, suspicious files or policy risks.
3. Low-risk content may publish; uncertain or high-risk content enters a review queue.
4. A moderator reviews context and records a reasoned decision.
5. The affected user is notified where appropriate and may appeal.
6. Actions, evidence references and appeal outcomes are recorded in an audit trail.

Automated classification must not be the sole authority for nuanced academic content. Legitimate scholarly debate, research criticism and controversial academic subjects should remain permitted. Moderation rules should target unrelated content, harassment, spam, abuse and other clearly defined violations.

Copyright complaints follow the separate notice-and-takedown process in Section 10.3, not the general report queue.

### 8.5 Questions, answers and reputation

Questions and answers are a separate entity from posts. They need accepted answers, votes and their own listing and search behaviour, which would complicate the post model. Questions can still appear in the feed as a distinct card type.

Reputation is recorded as an append-only log of events, with a materialised total per user. Proposed starting values, to be tuned after beta:

| Event                         | Reputation change                            |
|-------------------------------|----------------------------------------------|
| Answer accepted               | +15 to the answerer                          |
| Answer upvoted                | +5                                           |
| Question upvoted              | +2                                           |
| Resource marked helpful       | +2                                           |
| Content downvoted             | −1                                           |
| Content removed by moderation | Reverse all reputation earned from that item |

Reputation unlocks limited privileges, such as voting and community creation, and feeds the contributor-trust signal. It is not used alone to rank the feed, and the rules are published so contributors understand them.

## 9. Security, privacy and trust

| Area                | Baseline controls                                                                                                                                                                                                            |
|---------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Passwords           | Hash with Argon2id using a maintained library; never store plaintext passwords.                                                                                                                                              |
| Authentication      | Server-side sessions stored in PostgreSQL/Redis and referenced by an opaque, random session ID. No JWTs or tokens in browser storage. Rotate the session on login and privilege change; revoke on logout and password reset. |
| Browser security    | Session cookie set as Secure, HttpOnly, SameSite=Lax on the shared parent domain. CSRF tokens on every state-changing request, a strict CORS allowlist and a Content-Security-Policy.                                        |
| Authorisation       | Check ownership, role, community membership and resource visibility on every protected operation.                                                                                                                            |
| Input handling      | Validate with Pydantic; use parameterised ORM/database operations. Store rich text as Markdown and sanitise rendered HTML server-side with an allowlist.                                                                     |
| Rate limiting       | Apply limits to login, registration, password reset, posting, comments, reactions and upload initiation.                                                                                                                     |
| Account enumeration | Identical responses and similar timing for existing and non-existing accounts on registration, login and password reset.                                                                                                     |
| Bot protection      | Challenge (for example Cloudflare Turnstile or hCaptcha) on registration and password reset once rate thresholds are reached.                                                                                                |
| File safety         | Validate actual file type, size and signature; scan uploads; quarantine suspicious files; keep storage private.                                                                                                              |
| Document processing | Preview and conversion run in a dedicated container with no outbound network, a read-only filesystem, CPU, memory and time limits, and its own queue.                                                                        |
| Storage quotas      | Per-user upload quotas enforced at upload initiation; storage growth monitored.                                                                                                                                              |
| Secrets             | Keep credentials outside source control; use environment-specific secret management.                                                                                                                                         |
| Transport           | HTTPS for all production traffic; secure internal service communication where appropriate.                                                                                                                                   |
| Logging             | Record security-relevant events without logging passwords, tokens or unnecessary personal data.                                                                                                                              |
| Backups             | Encrypted backups, restricted access and regular restoration tests.                                                                                                                                                          |
| Dependencies        | Automated dependency and container scanning; update vulnerable packages promptly.                                                                                                                                            |

### 9.1 Privacy principles

- Collect only data needed to operate the service.
- Keep email, authentication details and private settings out of public API responses.
- Make academic institution and study details optional unless a feature genuinely requires them.
- Define data retention, account deletion, export and moderation-evidence policies.
- Use least-privilege access for staff, moderators, workers and infrastructure services.
- Document what is public, private, visible to community members and visible only to moderators.

## 10. Legal, compliance and content policy

This section records engineering requirements. It is not legal advice; obtain a legal review before public launch.

### 10.1 Data protection

- Design to the EU GDPR and Nigeria’s Data Protection Act 2023 (NDPA) as the baseline regimes, because the platform is global and the founding team is in Nigeria.
- Record the lawful basis for each category of personal data and keep a record of processing activities.
- Support data-subject requests: self-service account export and deletion, with a documented process for other requests.
- Maintain a breach-response procedure that can meet regulator notification deadlines (72 hours under both GDPR and the NDPA).
- Document cross-border transfers, including the hosting region and every third-party processor (email, storage, monitoring).
- Use essential cookies only at launch, which keeps the cookie notice simple.

### 10.2 Minimum age

- Proposed baseline: a minimum age of 16, confirmed at registration. This avoids parental-consent flows under GDPR (where the age of digital consent is 13 to 16 depending on the country) and keeps users clear of COPPA's under-13 rules.
- Store only the confirmation and its timestamp, not a full date of birth, unless a later feature requires it.
- Provide a way to report a suspected underage account and to close it.

### 10.3 Copyright and uploaded resources

- Uploaders confirm they have the right to share each file. The upload screen states that copyrighted textbooks and paid materials are not allowed.
- Operate a notice-and-takedown process: a public form and endpoint for rights holders, prompt removal of the content, notification to the uploader and a counter-notice route.
- Apply a repeat-infringer policy with recorded strikes leading to upload restrictions and then account suspension.
- Block re-uploads of removed files by checksum.
- If the platform relies on US DMCA safe harbour, register a designated agent with the US Copyright Office.
- Name an owner for copyright handling; it is separate from community moderation.

### 10.4 Policies required before public launch

- Terms of Service, Privacy Policy, Community Guidelines (acceptable use), Copyright Policy and Cookie Notice.
- Version every policy and record which version each user accepted (policy_versions, policy_acceptances). Ask users to accept again after material changes.

## 11. Infrastructure and deployment

```text
Internet
  |
  v
DNS / CDN / TLS
  |
  +------> Frontend hosting (React build or frontend container)
  |
  +------> API ingress / reverse proxy
               |
               +------> FastAPI API container(s)
               |            |
               |            +---- PostgreSQL (private network)
               |            +---- Redis (private network)
               |            +---- Object storage (private bucket)
               |
               +------> Worker container(s)
               |            |
               |            +---- Redis / job broker
               |            +---- Email provider
               |            +---- Object storage
               |            +---- Malware scanning service
               |
               +------> Preview worker (sandboxed)
                            |
                            +---- Object storage (scoped access only)
                            +---- No other network access
```

- Use separate development, staging and production environments.
- Keep PostgreSQL and Redis off the public internet; restrict access to application services.
- Use managed PostgreSQL with automated backups where available.
- Use private object storage and short-lived signed URLs.
- Run API and worker containers as non-root users where practical.
- Run document preview and conversion in a separate worker with no outbound network, a read-only filesystem, strict resource limits and its own queue.
- Enforce per-user storage quotas and review storage cost monthly.
- Use health checks, resource limits and controlled deployment/rollback procedures.
- Keep secrets and production credentials out of Docker images and GitHub logs.

## 12. Testing and quality strategy

| Test level           | What to test                                                                                                                                             |
|----------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------|
| Unit tests           | Business rules, validation, ranking helpers, permission checks and utility functions.                                                                    |
| API tests            | Endpoint behaviour, authentication, authorisation, status codes and error responses.                                                                     |
| Database integration | Constraints, migrations, transactions and query behaviour against PostgreSQL.                                                                            |
| Frontend tests       | Components, forms, navigation, loading/error states and user interactions.                                                                               |
| End-to-end tests     | Registration, publishing, commenting, following, joining communities and uploading resources.                                                            |
| Security tests       | Access-control failures, IDOR, injection, XSS, CSRF, account enumeration, rate limits, file-upload abuse and malicious documents in the preview sandbox. |
| Performance tests    | Feed pagination, search, upload flow, common database queries and concurrent requests.                                                                   |
| Recovery tests       | Backup restoration and recovery procedures.                                                                                                              |

Every pull request should pass formatting/lint checks and automated tests. Security-sensitive changes should receive review from a contributor familiar with the relevant threat model.

## 13. Observability and operations

- Use structured application logs with request IDs and correlation IDs.
- Track API latency, error rates, request volume and worker queue depth.
- Monitor database connections, slow queries, storage usage and growth, quota breaches and backup status.
- Capture application exceptions without leaking secrets or sensitive request bodies.
- Create alerts for service availability, repeated authentication failures, queue backlogs and backup failures.
- Maintain a short incident-response runbook and a process for rotating exposed credentials.

## 14. Repository and collaboration model

```text
project-root/
  frontend/
  backend/
  infrastructure/
    docker/
    scripts/
  docs/
    PRD.md
    ARCHITECTURE.md
    DATABASE.md
    API.md
    SECURITY.md
    LEGAL.md
    adr/   # architecture decision records
  .github/
    workflows/
    ISSUE_TEMPLATE/
  docker-compose.yml
  .gitignore
  README.md
  CONTRIBUTING.md
  LICENSE
```

- Use feature branches and pull requests; protect the main branch.
- Require review and passing CI checks before merging.
- Create issues with scope, acceptance criteria and owner.
- Agree on API schemas and database ownership before parallel work.
- Record significant decisions (such as the authentication approach) as short architecture decision records in docs/adr/.
- Document local setup, environment variables and test commands.
- Choose an open-source licence deliberately with the project maintainers; MIT and Apache-2.0 are common options with different terms.

## 15. Team workstreams

| Workstream              | Initial ownership                                                                                                 |
|-------------------------|-------------------------------------------------------------------------------------------------------------------|
| Frontend engineering    | Application shell, responsive layouts, design-system components, authentication screens and feed UI.              |
| Backend engineering     | FastAPI foundation, PostgreSQL schema, authentication, API contracts and domain modules.                          |
| UI/UX                   | User journeys, wireframes, prototypes, accessibility and design-system specifications.                            |
| Cybersecurity           | Threat modelling, authentication review, authorisation matrix, upload security, secure configuration and testing. |
| Infrastructure / DevOps | Docker, CI/CD, environments, deployment, monitoring, backups and secrets handling.                                |
| Product / coordination  | Scope, acceptance criteria, documentation, issue triage and release planning.                                     |

Contributors may hold more than one workstream. Assign a clear owner for each module and cross-cutting decision, even in a volunteer team.

## 16. Implementation roadmap

| Phase                         | Scope                                                                                                                                  | Exit criteria                                                                                      |
|-------------------------------|----------------------------------------------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------|
| 1\. Foundation                | Repository, React and FastAPI skeletons, Docker Compose, PostgreSQL, migrations, CI and documentation.                                 | A contributor can clone the repo, run the stack locally and pass CI.                               |
| 2\. Accounts                  | Registration, login, verification, password recovery, profiles, interests and follow/block foundations.                                | A user can securely register, verify and maintain a profile.                                       |
| 3\. Social core               | Posts, comments, reactions, bookmarks, following, first feed ranking and basic reporting (report button and admin review queue).       | Users can publish, interact and report content end-to-end.                                         |
| 4\. Communities and resources | Communities, memberships, uploads, storage quotas, sandboxed previews, downloads, search and copyright notice-and-takedown.            | Users can discover communities and safely share and retrieve resources; takedowns can be actioned. |
| 5\. Trust and engagement      | Notifications, full moderation workflow, appeals, Q&A and reputation.                                                                  | Moderation and user reporting workflows operate with auditability.                                 |
| 6\. Beta and release          | Security, accessibility and performance testing, legal review, published policies, bug fixes, documentation and production deployment. | Release checklist passes; policies are live; support and incident processes are ready.             |

## 17. Initial development milestone

Start with the foundation. Do not implement every product feature in parallel.

1. Create the GitHub repository and project board.
2. Name the repository and project board "scolia".
3. Agree on the initial architecture and module ownership; record the authentication decision as the first architecture decision record.
4. Create the React + TypeScript frontend shell.
5. Create the FastAPI application and health endpoint.
6. Connect PostgreSQL and configure Alembic.
7. Create Docker Compose for local development.
8. Add GitHub Actions for linting and automated tests.
9. Document environment setup and the first API contract.
10. Design the initial ERD before building feature-specific database models.

## 18. Decisions to confirm before feature implementation

- Trademark and domain checks for the name Scolia (WIPO Global Brand Database, Nigerian Trademarks Registry; classes 9, 41 and 42).
- FastAPI confirmation by the backend team; Django REST Framework remains the main alternative.
- Email provider. (The authentication approach is decided in this version: see Section 9.)
- Initial file-size limits and allowed resource formats.
- Resource visibility model: public, community-only or owner-restricted.
- Post visibility and community moderation rules.
- Roles and permission matrix for users, moderators and administrators.
- Data retention, deletion and appeal policies.
- Initial deployment provider, regions, budget constraints and backup requirements.
- Open-source licence and contribution governance.
- Minimum age: confirm the proposed baseline of 16.
- Owner for copyright notices, and whether to register a DMCA designated agent.
- Legal review of the data-protection approach and launch policies.
- Per-user storage quota.
- Reputation point values and the privileges they unlock.
- Comment nesting depth.

## 19. Explicitly out of scope for the first release

- Native Android and iOS applications.
- Direct messaging, voice/video calls and livestreaming.
- AI tutor or AI-generated research features.
- Real-time collaborative document editing.
- University administration or student-management systems.
- Complex gamification and token/reward economies.
- Machine-learning recommendation infrastructure.
- WebSocket real-time delivery (notifications are polled at launch).
- Translated interface languages (strings are externalised so translation can follow).
- Full-text indexing of the contents of uploaded documents.
- Microservices, Kubernetes, Kafka and a separate search cluster without a demonstrated need.

## 20. Architecture decisions summary

| Decision                | Baseline                                                                                       |
|-------------------------|------------------------------------------------------------------------------------------------|
| Architecture style      | Modular monolith                                                                               |
| Client                  | React + TypeScript + Tailwind CSS                                                              |
| Backend                 | FastAPI, subject to team confirmation                                                          |
| API                     | Versioned REST API with OpenAPI                                                                |
| Authentication          | Server-side sessions; Secure, HttpOnly, SameSite=Lax cookie; CSRF tokens; shared parent domain |
| Primary database        | PostgreSQL                                                                                     |
| ORM and migrations      | SQLAlchemy + Alembic                                                                           |
| File storage            | Private S3-compatible object storage                                                           |
| File processing         | Malware scan + sandboxed, network-less preview worker; shared files table; per-user quotas     |
| Rich text               | Markdown, sanitised server-side                                                                |
| Notifications           | Client polling at launch                                                                       |
| Cache / background jobs | Redis + worker process when required                                                           |
| Search                  | PostgreSQL full-text search initially                                                          |
| Deployment              | Dockerised services; managed database and storage where practical                              |
| Delivery                | GitHub Actions, pull requests and automated tests                                              |
| Compliance baseline     | GDPR + NDPA 2023; minimum age 16 (proposed); copyright notice-and-takedown                     |

## 21. Closing recommendation

Build a secure, well-documented modular monolith and prove the core user journeys before adding infrastructure complexity. The first technical milestone is a working local development environment, a reviewed ERD, an authentication foundation, a versioned API contract and the legal baseline in Section 10. This creates a stable base for frontend, backend, UI/UX and cybersecurity contributors to work together.
