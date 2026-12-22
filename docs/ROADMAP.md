# Roadmap

Stages 1 to 5 are complete: foundation, accounts, the social core, communities with questions and answers, and search. The [README](../README.md#what-works) lists what works today. This document plans the remaining work, from a working staging environment to a public launch.

The order follows dependencies. Staging comes first, because the current code can't run there. The resource library comes after background workers and the trust and safety tools, because it needs both.

| Stage | Scope | Done when |
| --- | --- | --- |
| 6. Staging readiness | Real email, correct visitor addresses behind a proxy, deployment setup, migrations on deploy, a deployment guide | Two testers can sign up on staging with real emails and complete the full journey |
| 7. Background jobs and notifications | Redis and a worker, queued email with retries, in-app notifications, rate limits in Redis | Notifications arrive reliably, and sign-up emails retry if the provider fails |
| 8. Trust and safety | Appeals, community moderator tools, underage reports, account export and deletion, an audit view | Every moderation decision can be appealed and traced, and members can export or delete their data |
| 9. Resource library | File storage, uploads, quotas, malware scanning, sandboxed previews, downloads, resource search, copyright takedowns | Members can share and download files safely, and a takedown can be carried out end to end |
| 10. Beta and release | Security, accessibility and load testing, published policies, production deployment, monitoring, incident procedures | The release checklist passes and the policies are live |

## 6. Staging readiness

Four gaps stop the current code from running on a staging server:

- **Email.** In staging and production the code neither sends nor logs emails, so nobody can confirm their account. Add an SMTP email backend that works with any provider, configured through settings.
- **Visitor addresses.** Behind a hosting proxy, every request appears to come from the proxy, so all visitors share one rate limit. The API must trust forwarded addresses, but only from the proxy.
- **Frontend to API routing.** The web container forwards `/api/` to a host named `api`. That works with Docker Compose on one server but not where the two run as separate services. The address must come from a setting.
- **Migrations.** The API image doesn't run them, so each deploy needs a release step that runs `alembic upgrade head`.

Also in this stage:

- A deployment guide (`docs/DEPLOYMENT.md`) listing every setting and how to create the first moderator.
- Deployment from GitHub Actions after CI passes.
- A staging smoke test: the two-account journey run against the staging address.

**Decisions needed:** the hosting option (separate managed services, or one server running Docker Compose), the email provider, and the staging domain.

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
