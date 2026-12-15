# hiking-profiles

**Profili in aktivnosti**: the hiker's profile (fitness, experience, preferences, gear), the
wishlist of trails they want to walk, and the log of completed hikes with the actual walking time.
The planner and the AI advisor read this data to tailor trips to the person.

Built from the same template as [hiking-catalog](https://github.com/rso-hiking/hiking-catalog)
(clean architecture, FastAPI, SQLAlchemy + Alembic, Helm, GitHub Actions). If you know one,
you know the other.

```
app/
├── main.py            composition root: picks the adapter, wires use cases, creates the app
├── config.py          Settings (all configuration, R14)
├── domain/            Profile, WishlistItem, CompletedHike, errors, the ProfileRepository port
├── usecases/          profile.py, wishlist.py, hikes.py (business rules live here)
├── adapters/
│   ├── memory.py      in-memory repository (tests, runs without a DB)
│   └── db/            SQLAlchemy models, PostgreSQL repository, seed script
└── web/               routes (/me/...), schemas (JSON + OpenAPI), health, error mapping
```

## Shortcuts (Makefile)

`make help` lists everything. The most used: `make run`, `make check` (same checks as CI),
`make db-start`, `make migrate`, `make seed`, `make test-db`.

## Run locally

```bash
uv sync
uv run uvicorn app.main:app --reload --port 8002
# http://localhost:8002/docs
```

Without `DATABASE_URL` the service keeps everything in memory (lost on restart).

## Configuration

| Variable | Purpose | Default | Example |
|---|---|---|---|
| `DATABASE_URL` | SQLAlchemy URL of the profiles database. Unset = in-memory storage. | unset | `postgresql+psycopg://profiles:profiles@localhost:5433/profiles` |

Read from environment variables, or from `.env` for local runs (`cp .env.example .env`).

## Database

Plain PostgreSQL 16 (no PostGIS needed). Own database, own user: no other service reads it,
and it has **no foreign keys to trails**. Trail ids are the catalog's ids, stored as plain UUIDs.

| Table | Content |
|---|---|
| `profiles` | one row per user: display name, fitness, experience, max daily hours, preferred difficulty, gear (`text[]`) |
| `wishlist` | `(user_id, trail_id)` primary key, so a trail is wished at most once |
| `completed_hikes` | id, user, trail, date, actual duration (minutes), optional note |

```bash
# 1. PostgreSQL in Docker, on port 5433 so it runs next to catalog-db (5432)
make db-start
# 2. Config
cp .env.example .env
# 3. Tables
make migrate
# 4. Demo profiles ana, bor, cene (idempotent)
make seed
```

## API

All user endpoints live under `/me`, so a user can only ever touch their own data. The caller
is identified by the `X-User-Id` header. For now the UI sets it; from Phase 3 the API gateway
sets it from the verified Keycloak token. A missing header gives `401`.

| Method | Path | What it does |
|---|---|---|
| GET | `/me/profile` | my profile (`404 PROFILE_NOT_FOUND` before the first save) |
| PUT | `/me/profile` | create or replace my profile; gear is trimmed and de-duplicated |
| GET | `/me/wishlist` | my wished trails, newest first |
| PUT | `/me/wishlist/{trailId}` | add a trail (`204`, idempotent) |
| DELETE | `/me/wishlist/{trailId}` | remove a trail (`204`, idempotent) |
| GET | `/me/hikes` | my completed hikes, newest first |
| POST | `/me/hikes` | log a hike (`201`; `422 INVALID_HIKE` if in the future or duration not 1–1440 min) |
| GET | `/health/live` | liveness: the process runs |
| GET | `/health/ready` | readiness: the database answers `SELECT 1` (`503` otherwise) |

Full OpenAPI docs with examples and error models: `/docs` and `/openapi.json`.
Every deliberate error has the shape `{"code": "...", "message": "..."}`.

```bash
curl -H 'X-User-Id: ana' localhost:8002/me/profile
curl -X PUT -H 'X-User-Id: ana' localhost:8002/me/wishlist/6f1c2a3e-1b7d-4c1a-9f2e-0a1b2c3d4e03
curl -X POST -H 'X-User-Id: ana' -H 'Content-Type: application/json' \
  -d '{"trailId":"6f1c2a3e-1b7d-4c1a-9f2e-0a1b2c3d4e03","hikedOn":"2026-09-01","durationMin":540}' \
  localhost:8002/me/hikes
```

## Deploy to Kubernetes (Helm)

Same chart as the catalog (see its README for the full walkthrough); differences:
plain `postgres:16` image, and the readiness probe uses `/health/ready`.

```bash
# kind
docker build -t hiking-profiles:dev . && kind load docker-image hiking-profiles:dev --name rso
helm upgrade --install profiles helm -f helm/values-dev.yaml \
  --set postgresql.auth.password=<password> -n dev --create-namespace
```

Production deploys happen only through CI/CD.

## CI/CD

`.github/workflows/ci-cd.yml`, the same pipeline as the catalog. On every push and PR it runs
ruff, pytest and `helm lint`. On a push to `main` it builds the image, pushes it to ACR and runs
`helm upgrade --install profiles` into namespace `prod`.

One-time setup for this repo (in addition to the org secrets/variables the catalog uses):
- GitHub → Settings → Environments → `prod` (deployment branch: `main`), secret `PROFILES_DB_PASSWORD`;
- Azure: a federated credential on the `hiking-ci` identity for `repo:rso-hiking/hiking-profiles` + environment `prod`.

## Tests

```bash
uv run pytest                    # unit tests (database tests are skipped)
make db-start && make test-db    # + database tests against profiles_test (it gets emptied!)
```
