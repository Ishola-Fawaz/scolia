# Deploying the staging environment

Staging runs on [Render](https://render.com), with the database on [Neon](https://neon.tech) and email sent through an SMTP provider. The examples use [Resend](https://resend.com), but any SMTP provider works.

On Render, Scolia is **one web service**. The same container runs the API and serves the built web app, so there's one address, one cold start and no extra network hop between them. The image is built from [deploy/Dockerfile](../deploy/Dockerfile), and [render.yaml](../render.yaml) describes the service. Docker Compose and local development still run the API and the app separately.

Setup takes about 30 minutes, most of it waiting for DNS and the first build.

## 1. Create the database on Neon

1. Create a Neon project. Choose the region **AWS Europe Central 1 (Frankfurt)**, the same region as the Render service.
2. On the project's dashboard, open **Connect** and turn **Connection pooling** off. The address must not contain `-pooler`. Migrations run over this connection, and the API needs only a few connections.
3. Copy the connection string. It starts with `postgresql://` and ends with `?sslmode=require`, sometimes followed by `&channel_binding=require`. Keep it exactly as it is: Scolia accepts it in that form.

## 2. Set up email on Resend

1. Create a Resend account and add your domain under **Domains**. Add the DNS records Resend shows (SPF and DKIM) at your domain registrar, and wait until the domain shows as verified.
2. Under **API keys**, create a key with sending access. This key is the SMTP password.
3. Choose the sender address, for example `Scolia <no-reply@yourdomain.org>`. It must use the verified domain.

Without a verified domain, Resend only delivers to your own account's address. That's enough to try staging alone, but not for other testers.

> Render's free plan blocks outgoing connections on ports 25, 465 and 587. That's why `render.yaml` uses port **2587** (STARTTLS), which Resend also accepts. With another provider, use one of its alternative ports, such as 2525.

## 3. Create the service on Render

1. In the Render dashboard, choose **New** → **Blueprint** and connect the GitHub repository. Render reads `render.yaml` and proposes a web service named `scolia-staging`.
2. Render asks for the three values the file leaves blank:

   | Setting | Value |
   | --- | --- |
   | `DATABASE_URL` | The Neon connection string from step 1 |
   | `SMTP_PASSWORD` | The Resend API key from step 2 |
   | `EMAIL_FROM` | The sender address, for example `Scolia <no-reply@yourdomain.org>` |

3. Apply the Blueprint. The first build takes several minutes. When the container starts, it runs the database migrations and then the API. Render waits for `/api/v1/health/ready` to answer before sending visitors to it.

The site's address is shown at the top of the service's page, for example `https://scolia-staging.onrender.com`. Render adds a suffix if the name is taken. Scolia uses it automatically for the links in emails.

Render asks for these values only when the Blueprint is first created. To change one later, open the service's **Environment** page.

## 4. Check that it works

1. Open `/api/v1/health/ready` on the staging address. It should show `{"status":"ok"}`.
2. Open `/api/v1/health/client`. It shows which address the API thinks you're visiting from:
   - `client_ip` must be your own public address. Compare it with any "what is my IP" site.
   - If it isn't, look at `forwarded_for`. If your address is followed by *n* other addresses, set `TRUSTED_PROXIES` to *n* + 1. Change it on the **Environment** page for an immediate fix, and in `render.yaml` too: when the Blueprint syncs, it can put the file's value back.

   In December 2026, Render passed three addresses: the visitor's, then Render's edge, then an internal hop. That's why `render.yaml` sets `3`.

   This matters because rate limits are counted per visitor. If the setting is too low, every tester shares one limit and sign-ups soon fail with "Too many attempts". If it's too high, people can choose the address they're counted under.
3. Open the site, join with your own email address and confirm it from the email.
4. Make yourself a moderator. Run this on your own computer, in `backend/`, which works on every Render plan:

   ```powershell
   $env:DATABASE_URL = "<the Neon connection string>"
   .venv\Scripts\python -m app.cli set-role your_username moderator
   Remove-Item Env:DATABASE_URL
   ```

## Use your own domain

1. On the service's **Settings** page, under **Custom Domains**, add the domain, for example `scolia.xyz`. Render adds the `www` version as well and redirects it.
2. At your DNS provider, set two records, and delete any `AAAA` records on the domain:

   | Type | Name | Value |
   | --- | --- | --- |
   | `A` | `@` | `216.24.57.1`, Render's address. A bare domain can't use a `CNAME`. |
   | `CNAME` | `www` | The service's address without `https://`, for example `scolia-staging.onrender.com` |

   Edit the provider's existing `A` record rather than adding a second one. Leave the email records alone.
3. Click **Verify** on Render. It creates the HTTPS certificate itself.
4. On the **Environment** page, set `FRONTEND_URL` to the new address, such as `https://scolia.xyz`, so email links use it.

To stop the site also answering at `onrender.com`, set **Render Subdomain** to **Disabled** under **Custom Domains**.

## Deploys

Every push to `main` deploys automatically once GitHub Actions passes (`autoDeployTrigger: checksPass`). To deploy by hand, use **Manual Deploy** on the service's page. Migrations run each time the container starts. If two containers start at once, the second waits for the first.

## Settings

| Setting | Staging value | Meaning |
| --- | --- | --- |
| `ENVIRONMENT` | `staging` | Turns on secure cookies and HSTS, and keeps staging out of search engines. Staging refuses to start without email settings. |
| `DATABASE_URL` | from Neon | The database. Connection strings that start with `postgres://` or `postgresql://` are accepted as they are. |
| `RUN_MIGRATIONS` | `true` | Run `alembic upgrade head` when the container starts. Render's free plan has no pre-deploy step. |
| `WORKER` | `thread` | Run background jobs, such as sending email, inside the service. Free services can't have a separate worker ([ADR 2](adr/0002-background-jobs.md)). |
| `TRUSTED_PROXIES` | `3` | Proxies in front of the API that add to `X-Forwarded-For`. Check with `/api/v1/health/client`. |
| `EMAIL_BACKEND` | `smtp` | `console` writes emails to the log, and is only allowed in development and tests. |
| `SMTP_HOST` | `smtp.resend.com` | The provider's SMTP server. |
| `SMTP_PORT` | `2587` | Not 25, 465 or 587 on Render's free plan. |
| `SMTP_SECURITY` | `starttls` | `starttls` for ports such as 587 and 2587, `ssl` for 465 and 2465, `none` only for a local test server. |
| `SMTP_USERNAME` | `resend` | The provider's SMTP user name. |
| `SMTP_PASSWORD` | the API key | Secret. Enter it only in Render. |
| `EMAIL_FROM` | your sender | Must use a domain verified with the provider. |
| `FRONTEND_URL` | your domain | The address used in email links, without a slash at the end. On Render it defaults to the service's own address. Set it on the **Environment** page when you add a custom domain. |
| `PORT` | set by Render | The port the container listens on. |

## What to expect on the free plans

- **Render** puts the service to sleep after 15 minutes without visitors. The next visit wakes it, which takes about a minute. Background jobs run only while it's awake: emails go out at once, because the request that queues them wakes the service, but a retry that falls due while it sleeps waits for the next visit.
- **Neon** suspends the database after a few minutes idle, and wakes it on the next query. If the database can't be reached, the API answers "Try again in a moment" (HTTP 503) instead of failing silently.
- Staging data is test data. Don't invite people to put anything private on staging.

## Troubleshooting

| Problem | Likely cause |
| --- | --- |
| The deploy fails with "staging needs real email" | One of `EMAIL_BACKEND`, `SMTP_HOST` or `EMAIL_FROM` is missing. |
| Confirmation emails don't arrive | The port is blocked (use 2587 on Render's free plan), the API key is wrong, or the sender's domain isn't verified. The service log says "email failed" with the error type. From your computer, with `DATABASE_URL` set as in step 4, `python -m app.cli jobs` lists failed email jobs, and `python -m app.cli retry-failed-jobs` sends them again once the problem is fixed. |
| Sign-in seems to work, but the next page shows you signed out | The site was opened over `http://`. Staging cookies need HTTPS: use the `https://` address. |
| Everyone gets "Too many attempts" | `TRUSTED_PROXIES` is too low. See step 4. |
| The first page takes about a minute | The free service was asleep. |
| The deploy fails during migrations | Check that `DATABASE_URL` is the direct (not pooled) Neon address, and read the service log. |

## Testing the email settings

To check an SMTP provider's settings from your own computer, set the same email settings in `backend/.env` and run:

```powershell
.venv\Scripts\python -m app.cli send-test-email you@yourdomain.org
```

This tests your provider account, not Render's port rules.
