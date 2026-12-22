# 2. Background jobs queued in PostgreSQL

**Status:** accepted and implemented, December 2026.

## Context

Some work shouldn't happen inside a request: sending email, which can be slow or fail, and periodic clean-up. The [blueprint](../ARCHITECTURE.md) plans Redis with Celery "or an equivalent", and Redis plus a worker process "when required".

Staging runs on Render's free plan, which has no free background workers, and the web service sleeps after 15 minutes without visitors. A separate Celery worker and Redis would add a monthly cost and two more services, for a few emails a day.

Until now, emails were sent with FastAPI's background tasks, after the response. If the process stopped in between, the email was lost, and a failure was never retried.

## Decision

- Jobs are rows in a `jobs` table. A request adds its job in the same transaction as the change that needs it, so the job exists exactly when the change does.
- Workers claim due jobs with `FOR UPDATE SKIP LOCKED`, so any number of them can share the queue. Claiming a job leases it for 5 minutes: if its worker dies, the job runs again.
- A failed job is retried after 30 seconds, then 2, 10 and 30 minutes. After 5 attempts it's marked failed and logged. The log names the job and the error type, never the payload.
- A job's payload holds only IDs. An email job looks up the address when it runs, and creates its link at that moment, so no working link waits in the queue.
- Where jobs run is a setting, `WORKER`:
  - `thread` runs them in the API process and wakes the moment a request queues one. Render uses this.
  - `separate` runs them in their own process, `python -m app.worker`. Docker Compose uses this.
  - `inline` runs them straight after each commit. The tests use this.
- Rate limits are counted in PostgreSQL too, so they hold across restarts and API processes.

## Consequences

- No extra service or cost. Moving to a separate worker is a setting, not a rewrite.
- On Render's free plan, jobs only run while the service is awake. Emails are queued by requests, which wake it, so they go out at once. A retry that falls due while the service sleeps waits until the next visit.
- PostgreSQL does a little more work: one small query per rate-limited request, and a check for due jobs about once a minute while the service is awake.
- If job volume grows to many per second, or jobs need priorities and scheduling that this queue doesn't offer, Redis with a dedicated worker can replace it behind the same `enqueue` call.
