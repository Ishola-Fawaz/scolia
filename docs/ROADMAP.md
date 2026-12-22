# Roadmap

Stages 1 to 6 are complete: foundation, accounts, the social core, communities with questions and answers, search, and a staging environment. The [README](../README.md#what-works) lists what works today. This document plans the remaining work, up to a public launch.

The order follows dependencies. The resource library comes after background workers and the trust and safety tools, because it needs both.

| Stage | Scope | Done when |
| --- | --- | --- |
| 6. Staging readiness (done) | Real email, correct visitor addresses behind a proxy, deployment setup, migrations on deploy, a deployment guide | Two testers can sign up on staging with real emails and complete the full journey |
| 7. Background jobs and notifications | Redis and a worker, queued email with retries, in-app notifications, rate limits in Redis | Notifications arrive reliably, and sign-up emails retry if the provider fails |
| 8. Trust and safety | Appeals, community moderator tools, underage reports, account export and deletion, an audit view | Every moderation decision can be appealed and traced, and members can export or delete their data |
| 9. Resource library | File storage, uploads, quotas, malware scanning, sandboxed previews, downloads, resource search, copyright takedowns | Members can share and download files safely, and a takedown can be carried out end to end |
| 10. Beta and release | Security, accessibility and load testing, published policies, production deployment, monitoring, incident procedures | The release checklist passes and the policies are live |

## 6. Staging readiness (done)

Staging runs on Render and Neon. The [deployment guide](DEPLOYMENT.md) covers setup, every setting and troubleshooting.

- **Email** is sent over SMTP with any provider. Staging and production refuse to start without it, so links are never logged there.
- **Visitor addresses** behind proxies come from `X-Forwarded-For`, trusting only as many proxies as `TRUSTED_PROXIES` says. `/api/v1/health/client` shows the result.
- **One service on Render.** The container serves the API and the built web app together. On Render's free plan this avoids two cold starts in a row, and services can't receive private traffic, so this replaced the planned setting for the frontend-to-API address.
- **Migrations** run when the container starts, because Render's free plan has no pre-deploy step. A database lock stops two containers migrating at once.
- **Deploys** happen automatically after GitHub Actions passes on `main`. CI builds the Render image and checks it in staging mode.
- A database that is asleep or unreachable gives a "Try again in a moment" error (HTTP 503) instead of a bare server error. Staging also sends security headers and asks search engines not to index it.

## 7. Background jobs and notifications

- Redis and a background worker (Celery or an equivalent, per [the blueprint](ARCHITECTURE.md)).
- Emails sent from the queue, with retries.
- In-app notifications for replies, answers, accepted answers and new followers, fetched by polling. In line with the design principles, they're shown as a quiet dot, never as a count.
- Notification preferences.
- The rate limiter moved to Redis, so limits hold across several API processes.

## 8. Trust and safety

- Appeals against moderation decisions, with the outcome recorded.
- Tools for community moderators to remove content in their own community, and community rules.
- Reporting a suspected underage account, and closing it ([blueprint 10.2](ARCHITECTURE.md)).
- Self-service account export and deletion, as GDPR and Nigeria's Data Protection Act require ([blueprint 10.1](ARCHITECTURE.md)).
- A moderation audit view built on the existing action log.

## 9. Resource library

- Private, S3-compatible storage with short-lived signed links for uploads and downloads.
- Limits on file type and size, and storage quotas per member.
- Malware scanning in the worker before a file is available.
- Previews generated in an isolated worker with no network access.
- Resource search.
- Uploaders confirm they have the right to share each file.
- The copyright process ([blueprint 10.3](ARCHITECTURE.md)): a public notice form, removal, a counter-notice route, strikes for repeat infringers, and blocking re-uploads by checksum.

**Decisions needed:** the storage provider, and a named person responsible for copyright notices, separate from community moderation.

## 10. Beta and release

- Security testing: dependency audit, a review against common web vulnerabilities, and ideally an external penetration test.
- An accessibility audit with automated checks and manual screen reader testing.
- Load testing of the feed, search and sign-in.
- Policies published and versioned: Terms of Service, Privacy Policy, Community Guidelines, Copyright Policy and Cookie Notice ([blueprint 10.4](ARCHITECTURE.md)). Members then accept the published versions in place of the current drafts.
- A legal review of the policies, which needs a lawyer.
- Production deployment with automated, encrypted backups and a tested restore.
- Monitoring and alerts for availability, failed sign-ins, queue backlogs and backups.
- Incident and breach-response procedures that meet the 72-hour notification deadlines under GDPR and Nigeria's Data Protection Act, and a support contact.
