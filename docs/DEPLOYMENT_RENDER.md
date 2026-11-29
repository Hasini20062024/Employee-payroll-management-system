# PayrollPro on Render

This guide documents the current PayrollPro deployment. It does not contain live service URLs or secret values.

## Current deployment

- **Web service:** `payrollpro`, created manually in Render as a Free Web Service.
- **Blueprint:** The service is standalone and is not managed by a Blueprint. The repository's `render.yaml` contains `services: []`, so it defines no resources and does not create or manage this service.
- **Database:** The service connects to the separately managed Neon PostgreSQL database through the `DATABASE_URL` environment variable. The new database has been created and its Django migrations have been applied.
- **Frontend and API:** Django and WhiteNoise serve the static frontend and `/api/` from the same HTTPS origin.
- **Media:** Uploaded files currently use Render's local filesystem, which is ephemeral. Files may be lost after a restart or redeploy.

## Render service configuration

Configure the service from the Render dashboard; do not use Blueprint sync to create it.

- **Repository root:** the repository root (no subdirectory root).
- **Build Command:**
  ```sh
  pip install -r backend/requirements.txt && python backend/manage.py collectstatic --noinput
  ```
- **Start Command:**
  ```sh
  gunicorn --chdir backend config.wsgi:application --bind 0.0.0.0:$PORT
  ```

The build command installs dependencies and collects static files. It does **not** run migrations. Render provides the `PORT` value used by Gunicorn.

Do not substitute `build.sh` without deliberately changing the deployment procedure: that script also runs `python backend/manage.py migrate`.

## Environment variables

Set values in the Render service's Environment settings. Never commit actual secrets or print them in logs.

Required for the production service:

- `DATABASE_URL` — the Neon PostgreSQL connection string. Keep its value private and ensure it points to the intended database.
- `DJANGO_SECRET_KEY` — a unique production secret key.
- `DJANGO_DEBUG=False`
- `DJANGO_ALLOWED_HOSTS` — the exact Render hostname (host name only, without `https://`).
- `PYTHON_VERSION` — pin the Python version selected for the service; use the version supported by the project and confirm it in Render settings. The empty `render.yaml` does not set it.

Optional, only when the corresponding feature is enabled:

- Google sign-in: `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI`, `FRONTEND_URL`
- Gemini AI: `GEMINI_API_KEY` (and any optional model/timeout settings)
- SMTP email: `EMAIL_BACKEND`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, and `DEFAULT_FROM_EMAIL`
- Cross-origin hosting only: configure the exact `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS` values required by the deployment. The current same-origin setup normally avoids this.

Do not copy the Neon connection string, Django key, OAuth secrets, or email password into this document, source files, or Git.

## Deploying application changes

1. In Render, confirm you are changing the manually created `payrollpro` service, not creating a Blueprint resource.
2. Verify the service's repository, branch, runtime, commands, environment-variable **names**, and Free plan in the dashboard. Do not reveal or copy secret values into logs.
3. Deploy the reviewed application revision using the service's configured deployment flow.
4. Check the build and runtime logs. The build should install `backend/requirements.txt` and complete `collectstatic`; migrations are not part of this build.
5. Open the HTTPS service URL and verify the frontend, login page, API, and static assets.

The Render Free service may spin down after inactivity, causing a delay on its next request. Free-tier limits and behavior can change; confirm current Render terms and quotas in the dashboard.

## Neon and manual migrations

The current Neon database is separate from the Render service. The service must receive its connection through `DATABASE_URL`; do not create, reset, or replace a database as part of an application deploy. Migrations for the current new database have already been applied.

For a future application revision that adds migrations:

1. Review the migration files and test them against a disposable database. Look for data migrations and destructive operations.
2. Back up the intended Neon database and any separately stored media. Confirm through the Render service settings that `DATABASE_URL` points to the intended database; never print its value.
3. Open the Shell for the `payrollpro` service and preview pending operations:
   ```sh
   python backend/manage.py migrate --plan
   ```
4. If the plan is expected and approved, apply migrations once:
   ```sh
   python backend/manage.py migrate
   ```
5. Review the command output and application logs. Do not run reset/flush commands, and do not apply an unexpected migration plan.

If there are no pending migrations, no migration command is needed. The Render build command intentionally does not migrate the database.

## Static files and uploaded media

`collectstatic` prepares static assets for WhiteNoise during each build. This does not make uploaded media persistent.

Uploaded profile photos and employee documents are currently stored on Render's ephemeral filesystem and may disappear during restarts, redeploys, or instance replacement. Do not treat that filesystem as a durable backup. Before relying on uploads, arrange storage and backups that persist independently of the web instance. Employee documents are private and must remain protected by the application's authenticated access controls. No object-storage integration is configured by this guide.

## Optional manual browser check

[`test_selenium.py`](../test_selenium.py) can be pointed at a service by setting `PAYROLLPRO_BASE_URL` to that service's HTTPS origin. It has no default live URL. Authenticated screenshots can contain sensitive employee information; keep the script's local artifacts private and review them before sharing.
