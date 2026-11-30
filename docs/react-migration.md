# React redesign review guide

This work lives on `react-redesign`. It has not been pushed, merged, or deployed. The Flask routes, SQLAlchemy models, migrations, login sessions, CSRF protection, and Groq service continue to own their existing behavior. The original Jinja templates and legacy assets remain in the repository for rollback.

## Architecture

Previously Flask rendered page-specific Jinja templates and `assistant.js` drove chat. On this branch, Flask renders a small `react.html` shell and a JSON bootstrap object. React and TypeScript render the pages. Existing Flask form POST handlers still validate and write data, then redirect. The AI chat still POSTs to `/assistant/ask` with the session cookie and CSRF header. The token-based `/api/*` interface is unchanged and is not used for browser sign-in.

`app/frontend.py` serializes only presentation data. It does not alter queries or business rules. The React build is served by Flask from `app/static/react` on the same origin. Vite produces the hashed asset manifest used by `react.html`. Flask retains direct URL handling and form redirects, so React Router is unnecessary for these routes.

The new source is organized under `frontend/src`: `pages/` for individually designed screens, `components/` for shared layout and form controls, `types.ts` for server data contracts, `styles.css` for visual tokens and responsive rules, and `main.tsx` for the React entry point. The visual system uses ink, warm off-white, and deep green; a restrained type scale; square-edged surfaces; visible focus rings; semantic status colors; and reduced-motion support. Motion is limited to a brief page entrance.

## Feature parity map

| Existing interface | React replacement | Existing route or action |
| --- | --- | --- |
| Landing page, account and application counts | `Home` | `/`, `/home` |
| Registration and field validation | `Auth` | `/auth/register` GET and POST |
| Login, logout, session cookie | `Auth`, `Layout` | `/auth/login`, `/auth/logout` |
| Dashboard status counts and profile completeness | `Dashboard` | `/dashboard` |
| Application search, status filters, pagination | `ApplicationList` | `/dashboard` query parameters |
| Application records, edit and delete | `ApplicationList` | `/application/edit/<id>`, `/application/delete/<id>` |
| Add and edit application with all original fields | `ApplicationFormPage` | `/application/new`, `/application/edit/<id>` |
| AI suggestions, consent, history, Markdown, errors | `Chat` | `/assistant/ask` |
| Academic profile and password change | `ProfilePage` | `/profile` with original `form_type` values |
| HTML error pages | `ErrorPage` | existing 403, 404, 500 handlers |
| JSON API | unchanged Flask API | `/api/*` |

## Local run

Use an isolated database. The `.env` file may contain a production `DATABASE_URL`, so override it explicitly in the command environment.

```sh
cd frontend
npm ci
npm run build
cd ..
export DEVTRACK_LOCAL_SECRET="$(openssl rand -hex 32)"
DATABASE_URL=sqlite:////tmp/devtrack-react-preview.sqlite SECRET_KEY="$DEVTRACK_LOCAL_SECRET" GROQ_API_KEY='' venv/bin/python -c 'from app import create_app, db; app=create_app(); app.app_context().push(); db.create_all()'
DATABASE_URL=sqlite:////tmp/devtrack-react-preview.sqlite SECRET_KEY="$DEVTRACK_LOCAL_SECRET" GROQ_API_KEY='' venv/bin/flask --app run:app run --no-reload --host 127.0.0.1 --port 5000
```

Then open `http://127.0.0.1:5000`. The chat is disabled in this preview because the Groq key is intentionally blank. For a real local AI test, set the actual key only in the backend shell environment, while keeping the SQLite override. Never put the Groq key into Vite environment variables. Create a disposable account in the isolated local database if needed. Local account credentials and the preview database are excluded from Git.

## Production preparation, after approval

The `Procfile` start command is `gunicorn run:app --no-control-socket`. Gunicorn 25.1.0 can hang while forking workers after starting its control socket (upstream issue https://github.com/benoitc/gunicorn/issues/3529). Disabling that optional management socket avoids the documented startup deadlock; HTTP serving and application authentication are unaffected. Render's native Python runtime includes Node and npm; this branch pins Python `3.13.9` in `.python-version` and Node `24.13.0` in `.node-version` (the versions validated locally). Before deploy, confirm the Render service does not override either file with `PYTHON_VERSION` or `NODE_VERSION`. Build both dependencies and assets in the service Build Command:

```sh
pip install -r requirements.txt && cd frontend && npm ci && npm run build
```

Keep the existing `DATABASE_URL`, `SECRET_KEY`, and `GROQ_API_KEY` in Render's server environment. Do not add `VITE_*` copies of secrets. The build writes static assets before Gunicorn starts. The existing Flask service URL and same-origin session behavior remain in place. Direct route refreshes continue to hit Flask's current URL paths.

### Exact deployment sequence (requires explicit approval)

1. On the existing Render service, record its current linked branch, Root Directory, Runtime, Build Command, Start Command, auto-deploy setting, and the ID/commit of its last successful deploy. Confirm Runtime is Python, Root Directory is the repository root, and `DATABASE_URL`, `SECRET_KEY`, and `GROQ_API_KEY` remain server-only. Do not reveal their values.
2. Confirm the staged migration contains the intended source files and lockfiles, and commit it on `react-redesign`. Preserve the separate unstaged legacy template/CSS edits. Push the reviewed branch only after approval.
3. In Render **Settings**, turn **Auto-Deploy** off before merging. Set this existing service's Build Command to the command above. Set its Start Command to `gunicorn run:app --no-control-socket` and Health Check Path to `/api/health`. Preserve its current URL, environment values, and database connection. A restart can reuse the existing deployment's old start command; deploy the same reviewed commit to apply an updated start command, then verify the actual command in runtime logs. If a settings save starts a build of the old commit, allow it to fail or cancel it; Render keeps the last successful live deploy. Do not run `flask db upgrade`; the production Alembic revision already matches the repository head.
4. Merge the reviewed commit into the service's linked production branch through the normal Git review flow. In **Deploys → Manual Deploy**, choose **Clear build cache & deploy** for the latest commit so the changed Build Command is used. Verify the build log shows both `pip install` and `npm ci`/`vite build`, then a successful Gunicorn start. If the build fails, the previous successful deploy should remain available; do not change the database.
5. Check `/`, `/auth/login`, and an authenticated `/dashboard`; refresh `/profile` and an existing `/application/edit/<id>` directly; check the hashed CSS/JS asset requests are HTTP 200, and verify no 404/500 errors in Render logs. A consenting authenticated user can make one career question to validate Groq after deploy. Avoid creating or altering production records merely for a smoke test. Re-enable Auto-Deploy only after the new release is healthy.

### Rollback

Use the existing service's **Deploys → Rollback** action and select the recorded previous successful deploy. Render reuses that deploy's build artifact and start command; it does not require rebuilding the old commit with the React Build Command. Dashboard rollback disables auto-deploy, so restore the production branch to the last known good source and then re-enable auto-deploy only after resolving the issue. Render retains only a limited number of previous build artifacts, so check that the target deploy remains available before deployment. The pre-migration `main` commit was `40ddd66942f7f8cd42edeb3068966af26a0fce1e`, but use the actual last successful Render deploy ID as the rollback target. No database rollback is needed because this migration changes no schema or records.

## Verification record

- TypeScript and Vite production build: passed locally.
- Python suite: 12 passed, including isolated SQLite workflows for registration, login, application create/edit/delete, search, status filtering, pagination, profile and password updates, ownership, logout, and CSRF rejection.
- Browser: local landing, login, registration, dashboard with a real local sample application, application creation and editing, profile, and 403/404/500 pages rendered in headless Chrome. The landing and dashboard were checked at 1920, 1440, 1024, 768, and 390 pixels; other pages were checked at their relevant desktop, tablet, and mobile widths. Direct URL access, refresh, back, and forward passed. No tested page had horizontal document overflow or console/runtime/network errors. Full-page screenshots remain locally in `docs/screenshots/` and are excluded from the deployment commit.
- The browser check used a disposable local account and `sqlite:////tmp/devtrack-react-preview.sqlite`. A browser-only mocked `/assistant/ask` response verified chat submission and rendered Markdown on desktop and mobile. A separate real `/assistant/ask` call with CSRF, a synthetic user and application, and an in-memory SQLite database returned HTTP 200, a nonempty model answer, and the synthetic company name. The real Groq key was read only from the local gitignored `.env`; no production records were sent.
- Production Neon was inspected in a read-only transaction: the `user` and `application` tables contain all mapped SQLAlchemy columns, and the recorded Alembic revision `f9551bb3f1fb` matches the repository migration head. No production rows were read or changed. No migration is required.
- No production database write, push, merge, or Render deployment was performed.

## November 30, 2026 startup incident

Two runtime starts stopped after the Gunicorn 25.1.0 control-socket message with no worker boot log. Public DNS and certificate-validated TLS succeeded, but HTTP requests timed out. This matches the upstream control-socket/fork startup deadlock (issue #3529).

Recovery: saved Render Start Command `gunicorn run:app --no-control-socket` and Health Check Path `/api/health`, then redeployed the same reviewed commit `f5a90e95cf4db217d2a8a7baba2b5d83a6248e7d`. A simple restart first recovered availability but reused the original deployment command; it did not apply the saved command.

Deployment `dep-dc6mh9u1egvs73fjngog` succeeded at approximately 17:45 IST. Runtime logs confirmed the new command, worker boot, and Render HTTP health responses. Final HTTPS checks: health 200 (0.35 s), home 200 (0.21 s), login 200 (0.20 s). Main CSS and JS returned 200 during recovery. Chrome rendered the live homepage and displayed “Connection is secure.” Authenticated dashboard and Groq were not retested in this incident because no existing signed-in session was available. No source was pushed, no schema migration ran, and no production records were modified by the recovery work. The 12 pre-existing template/CSS modifications were excluded from deployment.
