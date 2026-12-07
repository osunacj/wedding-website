# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Django 4.2 wedding guest management system. Python 3.12. Single-app structure: `guests/` handles all guest/RSVP logic; `bigday/` is the Django project root.

## Development

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver         # http://localhost:8000
```

Run tests:

```bash
python manage.py test              # discovers tests under guests/tests/
```

### Local database

`docker compose up -d postgres` starts a local Postgres 18 container on host port 5432, using `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` from `.env`. Data persists in the `postgres-data` volume (`docker compose down -v` wipes it). For `runserver` on the host, set `POSTGRES_SERVER=localhost` in `.env`; the `wedding` compose service overrides it to `postgres`. The role needs `CREATEDB` for `manage.py test`.

### Testing against Neon locally

Production Postgres is hosted on Neon. The `neon` compose service (profile `neon`, run it instead of `postgres`, since both use port 5432) is Neon Local: it creates a throwaway branch of the Neon project's default branch on start and deletes it on `docker compose down`. It needs `NEON_API_KEY` and `NEON_PROJECT_ID` in `.env`, user `neon` / password `npg`, and `POSTGRES_SSLMODE=require`: `docker compose --profile neon up -d neon`.

## Deployment (Docker)

```bash
docker-compose up --build          # starts local Postgres + Django on port 8080
```

The Dockerfile's `CMD` runs collectstatic, migrate, and optional superuser creation automatically before starting nginx + gunicorn.

Required env vars for Docker:

- `SECRET_KEY` — must be changed from the default in settings.py
- `DEBUG` — set to `False` in production
- `ALLOWED_HOSTS` — comma-separated list of allowed hostnames (e.g. `example.com,www.example.com`)
- `CSRF_TRUSTED_ORIGINS` — comma-separated origins with scheme (e.g. `https://example.com,https://www.example.com`); required for the RSVP form to submit over HTTPS
- `POSTGRES_SERVER`, `POSTGRES_USER`, `POSTGRES_DB`, `POSTGRES_PASSWORD`, `POSTGRES_PORT`
- `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_EMAIL`, `DJANGO_SUPERUSER_PASSWORD`

## Configuration

Settings are layered: `bigday/settings.py` → `bigday/localsettings.py` (gitignored, optional) → `.env` (read via django-environ if present). Copy `bigday/localsettings.py.template` to create a local override.

Email backend is toggled with `MAIL_BACKEND`: `"console"` (default, logs to stdout) or `"smtp"` (real sending). Wedding-specific values (couple names, date, location, website URL) live in `localsettings.py`.

## Guest Management Commands

```bash
python manage.py import_guests <csv_file>        # e.g. guests/guest_list.csv; safe to re-run
python manage.py wipe_guest_list                 # destructive — resets all guest data
```

Guests RSVP through a public form on the homepage, not through emailed/personalized invitation links — there is no invitation-sending system. A guest must find their own name on the guest list (`Guest`) to respond, and can also respond for any other guests on the list; each guest responded for gets their own `RSVP` row (with `submitted_by`), and `Guest.is_attending` mirrors their latest answer. There are no parties/households — that model was removed.

CSV import expects UTF-8 with a header row and `first_name,last_name` columns (`last_name` may be empty).

## Git Workflow

Use feature branches and PRs for non-trivial changes; direct commits to master is fine for small fixes.

## Gotchas

- `docker-compose.yml` is local-only. The default `postgres` service keeps data in a local volume; the optional `neon` service is a throwaway Neon branch deleted on `docker compose down`, so don't treat data written there as persistent.
- The Fabric-based `fabfile.py` (`fab production deploy`) is a legacy deployment path targeting `czue.org`. Docker is the preferred path going forward.
