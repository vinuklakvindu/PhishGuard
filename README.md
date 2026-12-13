# PhishGuard

A web application that estimates whether a link is a phishing website, explains why, and teaches
users how to stay safe. It analyses only the address and the domain's WHOIS record; the linked
page is never opened.

> **The bundled model is trained on synthetic data.** It lets everything run out of the box.
> Train on a real dataset before reporting any accuracy figure (see below).

**New to the project?** Follow the step-by-step [setup guide (PDF)](docs/PhishGuard-Setup-Guide.pdf).

## Quick start (Docker)

```bash
cp .env.example .env      # then fill in every blank value
docker compose up --build
```

Open <http://localhost:8080>. The first start applies the migrations, trains a model if none
exists, and creates the admin account, a demo account with 15 scans, five lessons and the quiz.
Sign in with `ADMIN_EMAIL` / `ADMIN_PASSWORD` or `DEMO_EMAIL` / `DEMO_PASSWORD` from `.env`.

`docker compose down` stops the stack and keeps the data; add `-v` to delete the data too.

## Running without Docker

Requires Python 3.11+ and Node 20.19+.

```bash
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env               # set SECRET_KEY, JWT_SECRET_KEY and the passwords
flask --app app db upgrade
python -m app.ml.train
flask --app app seed
flask --app app run

cd ../frontend                     # in a second terminal
npm install
npm run dev                        # http://localhost:5173
```

Without `DATABASE_URL` the backend uses a local SQLite file. Set it to use MySQL 8.

## Training on a real dataset

1. Download verified phishing URLs from [PhishTank](https://phishtank.org) or
   [OpenPhish](https://openphish.com), and the [Tranco](https://tranco-list.eu) top-sites CSV.
   Check each source's terms of use.
2. Build a labelled file:

   ```bash
   cd backend
   python -m app.ml.build_dataset --phishing verified_online.csv --tranco tranco.csv \
       --legit-urls legit_urls.txt --out ../data/real_urls.csv
   ```

3. Train. Add `--whois` to look up domain ages (slow: up to 3 seconds per new domain).

   ```bash
   python -m app.ml.train --data ../data/real_urls.csv
   ```

   With Docker, files in `./data` are visible to the container:

   ```bash
   docker compose exec backend python -m app.ml.train --data /data/datasets/real_urls.csv --out /data/model
   docker compose restart backend
   ```

Things that can make real-data scores misleading:

- **Bare legitimate domains.** Tranco has no paths, so without `--legit-urls` the model learns
  that any path means phishing.
- **Domain age.** Phishing domains are often taken down before you look them up, so "age unknown"
  can become a shortcut for "phishing". Without `--whois` the age is unknown for every row and the
  model ignores it.
- **Model selection.** The best model is chosen by test-set F1 (recall breaks ties), so that score
  is slightly optimistic. Validation scores are saved in `metrics.json` for comparison.

Training writes `model.joblib`, `metrics.json` and `feature_importance.json` to
`backend/app/ml/artifacts/`. Restart the API to load a new model.

## Environment variables

| Variable | Used by | Purpose |
|---|---|---|
| `SECRET_KEY`, `JWT_SECRET_KEY` | backend | Signing secrets (required) |
| `DATABASE_URL` | backend | SQLAlchemy URL; SQLite if unset (set by Compose) |
| `FRONTEND_ORIGIN` | backend | The only origin allowed by CORS |
| `JWT_COOKIE_SECURE` | backend | `true` whenever served over HTTPS |
| `ACCESS_TOKEN_MINUTES`, `REFRESH_TOKEN_DAYS` | backend | Token lifetimes (15, 14) |
| `RISK_LOW_THRESHOLD`, `RISK_HIGH_THRESHOLD` | backend | Risk bands (0.35, 0.70) |
| `SUSPICIOUS_TLDS` | backend | Comma-separated list; retrain after changing it |
| `GUEST_SCAN_LIMIT`, `USER_SCAN_LIMIT`, `AUTH_LIMIT` | backend | Rate limits |
| `TRUSTED_PROXIES` | backend | Number of reverse proxies in front of the API |
| `MODEL_DIR` | backend | Where the model artifacts live |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `DEMO_EMAIL`, `DEMO_PASSWORD` | seed | Seeded accounts |
| `VITE_API_URL`, `API_PROXY_TARGET` | frontend | API base path and dev proxy target |
| `MYSQL_PASSWORD`, `MYSQL_ROOT_PASSWORD`, `WEB_PORT` | Compose | Database passwords and web port |

## API

All paths start with `/api/v1`. Errors look like
`{"error": {"code": "...", "message": "...", "details": {}}}`.

| Method and path | Access | Description |
|---|---|---|
| `GET /health` | public | Status and whether a model is loaded |
| `POST /auth/register`, `POST /auth/login` | public | Returns an access token and sets the refresh cookie |
| `POST /auth/refresh` | refresh cookie + `X-CSRF-TOKEN` | New access token |
| `POST /auth/logout` | public | Revokes the user's tokens on all devices |
| `GET`, `PATCH`, `DELETE /auth/me` | user | Profile, name and password, delete account |
| `POST /scans` | public | `{url}`; saved only for signed-in users |
| `POST /scans/bulk` | user | `{urls}`, up to 20 |
| `GET`, `DELETE /scans/:id` | owner or admin | One scan |
| `POST /scans/:id/feedback` | owner or admin | `{is_correct, comment?}` |
| `GET /history` | user | `page`, `page_size`, `risk`, `q`, `from`, `to`, `sort` |
| `GET /history/export?format=csv` | user | Same filters |
| `GET /stats/me` | user | Totals, last 30 days, top warning signs |
| `GET /learn/lessons`, `GET /learn/lessons/:slug` | public | Lessons |
| `GET /learn/quiz`, `POST /learn/quiz/submit` | public | `{answers: [{question_id, answer}]}` |
| `GET /admin/overview`, `/admin/model`, `/admin/feedback` | admin | Administration |

## Tests and code quality

```bash
cd backend
pytest --cov=app/ml --cov=app/services --cov-report=term-missing
ruff check app tests && black --check app tests

cd ../frontend
npm test
npm run lint && npm run build
```

## Security notes

- Only `http` and `https` are accepted. Localhost, private, link-local and obfuscated addresses
  (for example `http://2130706433`) are rejected before any lookup. The server never connects to
  the scanned site; its only outbound request is the WHOIS query for the registered domain.
- Passwords are hashed with Argon2. The access token is kept in memory; the refresh token is in an
  httpOnly cookie with CSRF protection.
- Rate-limit counters are held in memory, so the API runs as one process. Use Redis
  (`RATELIMIT_STORAGE_URI`) before adding more.
- A missing scheme is treated as `https`.
- For public hosting, serve over HTTPS and set `JWT_COOKIE_SECURE=true`.

## Project layout

```
backend/app/        api/  models/  services/  ml/  utils/
backend/migrations/ database migrations
backend/tests/      pytest suite
frontend/src/       api/  components/  pages/  lib/  styles/
ml-notebooks/       dataset preparation and model comparison
data/               your training CSVs (not committed)
```

Design note: in dark mode, links use a lighter blue (`#60a5fa`) than `#2563EB`, which is below
WCAG AA contrast on the dark background. Risk colours mark only dots, borders and the gauge.
