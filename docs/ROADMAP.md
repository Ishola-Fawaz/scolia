# Roadmap

Stages 1 to 9 are complete: foundation, accounts, the social core, communities with questions and answers, search, a staging environment, notifications with background jobs, trust and safety, and the resource library. The [README](../README.md#what-works) lists what works today. This document plans the remaining work, up to a public launch.

The order follows dependencies. The resource library comes after background workers and the trust and safety tools, because it needs both.

| Stage | Scope | Done when |
| --- | --- | --- |
| 6. Staging readiness (done) | Real email, correct visitor addresses behind a proxy, deployment setup, migrations on deploy, a deployment guide | Two testers can sign up on staging with real emails and complete the full journey |
| 7. Background jobs and notifications (done) | A job queue and worker, queued email with retries, in-app notifications, shared rate limits | Notifications arrive reliably, and sign-up emails retry if the provider fails |
| 8. Trust and safety (done) | Appeals, community moderator tools, underage reports, account export and deletion, an audit view | Every moderation decision can be appealed and traced, and members can export or delete their data |
| 9. Resource library (done) | File storage, uploads, quotas, malware scanning, sandboxed previews, downloads, resource search, copyright takedowns | Members can share and download files safely, and a takedown can be carried out end to end |
| 10. Beta and release | Security, accessibility and load testing, published policies, production deployment, monitoring, incident procedures | The release checklist passes and the policies are live |

## 6. Staging readiness (done)

Staging runs on Render and Neon. The [deployment guide](DEPLOYMENT.md) covers setup, every setting and troubleshooting.

- **Email** is sent over SMTP with any provider. Staging and production refuse to start without it, so links are never logged there.
- **Visitor addresses** behind proxies come from `X-Forwarded-For`, trusting only as many proxies as `TRUSTED_PROXIES` says. `/api/v1/health/client` shows the result.
- **One service on Render.** The container serves the API and the built web app together. On Render's free plan this avoids two cold starts in a row, and services can't receive private traffic, so this replaced the planned setting for the frontend-to-API address.
- **Migrations** run when the container starts, because Render's free plan has no pre-deploy step. A database lock stops two containers migrating at once.
- **Deploys** happen automatically after GitHub Actions passes on `main`. CI builds the Render image and checks it in staging mode.
- A database that is asleep or unreachable gives a "Try again in a moment" error (HTTP 503) instead of a bare server error. Staging also sends security headers and asks search engines not to index it.

## 7. Background jobs and notifications (done)

- **Jobs are queued in PostgreSQL**, not Redis ([ADR 2](adr/0002-background-jobs.md)). On Render's free plan the worker runs inside the web service; Docker Compose runs it as its own container. Redis comes back when something needs it.
- **Emails are sent from the queue**, with retries after 30 seconds, 2, 10 and 30 minutes. A job holds only an ID, and each link is created when its email is sent. `python -m app.cli jobs` and `retry-failed-jobs` show and rerun them.
- **In-app notifications** for replies, answers, accepted answers and new followers, checked about once a minute. They're shown as a quiet dot, never a count, and are never emailed. Following someone again soon after unfollowing, or re-accepting an answer, isn't news; blocking someone deletes the notifications between you.
- **Notification settings** turn each kind on or off.
- **Rate limits** are counted in PostgreSQL, so they hold across restarts and API processes.
- **Hourly clean-up** of expired sessions and links, finished jobs, old rate-limit records and notifications read more than six months ago.

## 8. Trust and safety (done)

- **Appeals.** When a moderator removes something or suspends an account, its owner is told, without the moderator being named, and sees what was decided and why. They can appeal once while the decision stands. A suspended member can't sign in, so they appeal with their email and password at `/appeal`.
- **Someone else reviews each appeal**: never the moderator who decided, unless they're an admin and no other moderator could. Overturning brings the content back with its reputation, or lifts the suspension. The outcome stays on record.
- **Community moderators.** A community's creator is its first moderator. Its moderators write its rules, shown on its About tab, choose other members as moderators, and remove posts, replies, questions and answers in it from each one's menu. Scolia's moderators can do the same in any community. Appeals against a community's decisions go to Scolia's moderators.
- **Underage accounts** can be reported as under 16. Closing one erases it at once ([blueprint 10.2](ARCHITECTURE.md)).
- **Export and deletion** from the account page, as GDPR and Nigeria's Data Protection Act require ([blueprint 10.1](ARCHITECTURE.md)). Export is an instant JSON download of everything Scolia holds about you. Deleting needs your password: the account is hidden and signed out at once, and erased after 30 days unless you sign in again. Questions and answers stay under "Deleted account", so threads others rely on stay whole ([ADR 4](adr/0004-account-deletion.md)).
- **The moderation log.** The Moderation page has Reports, Appeals and Log tabs. The log lists every decision newest first, with who made it, the note, the report's reason and the appeal's outcome. It can be filtered by kind.
- Moderation notices are always shown in Scolia; no setting turns them off. Like other notifications, they're never emailed.

## 9. Resource library (done)

How it's built, and what the free hosting can't do yet, is in [ADR 5](adr/0005-resource-library.md). Turning it on for staging is in the [deployment guide](DEPLOYMENT.md#turn-on-the-resource-library).

- **Storage.** Files go to a private bucket on any S3-compatible service (Backblaze B2 on staging) under random keys. Downloads need an account and use links that expire after five minutes. Development and tests use a folder.
- **Uploads** start as soon as a file is chosen, with progress shown, while the uploader fills in a title, description, kind of resource and community. They confirm they have the right to share it; the form says copyrighted textbooks and paid materials aren't allowed. Files can be up to 25 MB, and each member has 500 MB (settings).
- **Checks before anyone else sees a file**, on a queue and worker thread of their own, in a separate process with no credentials and, on Linux, limits on memory, CPU and file writes. The real type comes from the file's bytes. Scripts and embedded files in PDFs, Office macros, embedded objects, remote templates, zip bombs and huge images are refused, with the reason shown to the uploader. Photos lose their location and other metadata.
- **Virus scanning** through ClamAV when `CLAMAV_ADDRESS` is set. Render's free plan doesn't have the memory, so staging labels files "Not virus-scanned".
- **Previews**: pages, slides or sheets, the start of a document's text, and images shown in the browser.
- **The library page** lists resources newest first, filtered by kind (notes, slides, past questions, papers, datasets) or community, and shows your own uploads with their checks. Resources appear in search, can be reported and removed like any content, and are part of account export and erasure.
- **Copyright** ([blueprint 10.3](ARCHITECTURE.md)): a public notice form at `/copyright`, handled by admins on a Copyright tab apart from reports. A takedown removes the resource, blocks the same file from being uploaded again, tells the uploader who sent the notice and what it claims, and emails the rights holder. Two upheld notices stop a member's uploads; three suspend the account. The uploader can send a counter-notice, which goes to the rights holder, and an admin can put the resource back, which withdraws the strike.

**Still needed before launch:** a virus scanner, file checks in a container with no network, a lawyer's review of the copyright process, and a US DMCA agent if Scolia relies on DMCA safe harbour.

## 10. Beta and release

- Security testing: dependency audit, a review against common web vulnerabilities, and ideally an external penetration test.
- An accessibility audit with automated checks and manual screen reader testing.
- Load testing of the feed, search and sign-in.
- File safety: a virus scanner (ClamAV) on a server with the memory it needs, and file checks in a container of their own with no network ([ADR 5](adr/0005-resource-library.md)).
- Policies published and versioned: Terms of Service, Privacy Policy, Community Guidelines, Copyright Policy and Cookie Notice ([blueprint 10.4](ARCHITECTURE.md)). Members then accept the published versions in place of the current drafts.
- A legal review of the policies, which needs a lawyer.
- Production deployment with automated, encrypted backups and a tested restore.
- Monitoring and alerts for availability, failed sign-ins, queue backlogs and backups.
- Incident and breach-response procedures that meet the 72-hour notification deadlines under GDPR and Nigeria's Data Protection Act, and a support contact.
