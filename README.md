# DevTrack

A Flask application for tracking internship and job applications, preparing for interviews, and keeping career details in one place.

**Live site:** https://devtrack-fjw4.onrender.com

## Features

- Account registration, login, and profile management
- Application tracking with status, search, filters, and pagination
- Responsive dashboard with application insights and profile progress
- AI career coach for personalized internship and job-search guidance
- Token-authenticated REST API and custom error pages

## Stack

Flask, SQLAlchemy, Flask-Login, Flask-WTF, PostgreSQL on Render, and the Groq Chat Completions API. Local development can use SQLite. The AI integration uses Python's standard library and adds no package dependency.

## Local setup

```bash
git clone https://github.com/Sahil-1727/devtrack.git
cd devtrack
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Set SECRET_KEY and DATABASE_URL in .env, then optionally set GROQ_API_KEY.
flask db upgrade
python run.py
```

Run checks with `python -m unittest discover -s tests -v`.

## AI coach setup

Create a Groq API key and set `GROQ_API_KEY` as an environment variable in Render (and in `.env` for local use). Do not put the key in JavaScript or commit it to Git. The default model is `openai/gpt-oss-20b`; set `GROQ_MODEL` to another Groq Chat Completions model ID to change it. Without a key, the dashboard remains usable and shows that AI guidance is unavailable.

Each AI request requires the signed-in user to acknowledge that their profile and application data will be sent to Groq. The server loads only that user's career fields and applications; it never sends passwords, API tokens, or email addresses. Obvious vague and unrelated questions are handled locally without calling the model. The conversation history stays in the browser tab and is sent only with the next question. A per-worker rate limit of six AI requests per minute protects the shared API allowance. Groq's free plan has its own limits, so this setup is suitable for a small project or demo rather than unlimited production traffic.

## Configuration

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY` | Flask session and CSRF signing secret |
| `DATABASE_URL` | PostgreSQL connection in production; local SQLite fallback |
| `GROQ_API_KEY` | Server-side key for the AI coach |
| `GROQ_MODEL` | Optional model ID; defaults to `openai/gpt-oss-20b` |

## API

The existing bearer-token API exposes login, application CRUD, stats, and a health check under `/api`. The AI coach uses a separate signed-in, CSRF-protected endpoint at `POST /assistant/ask` and is not part of the bearer-token API.

## Author

Sahil Teltumde

### Abuse protection

Backend limits return HTTP 429 with `Retry-After`; blocked AI requests do not call Groq.
- AI: 6 requests/minute and 40/day per account, plus 200/day across the site.
- Login (browser and bearer API share counters): 10/minute and 100/hour per IP, plus 10 attempts/15 minutes per email address. Attempts include successful logins.
- Registration: 3/hour and 10/day per IP, including invalid submissions.
- Authenticated API routes: 120/minute per IP shared across routes. Health and static assets are exempt.

Set the backend-only `RATELIMIT_STORAGE_URI` to a Redis connection URL (`redis://` or `rediss://`) for shared counters that survive application restarts. Keep the URL secret, outside Git and frontend variables. Without Redis, the default `memory://` counters are per process and reset on restart; the site-wide cap is only per worker in that mode. A configured Redis outage fails protected requests closed; health checks remain available. This is request limiting, not a guaranteed Groq token/spending cap or a replacement for Render's edge DDoS protection. Distributed attackers can still consume the shared budget.

On Render (`RENDER=true`), rate-limit IP keys use the final proxy-appended `X-Forwarded-For` address. Direct/local runs ignore forwarded headers. Revalidate proxy behavior if hosting or proxy topology changes. No production database schema changes are required. Deploy reviewed source after approval using the existing build command and `gunicorn run:app --no-control-socket`.
