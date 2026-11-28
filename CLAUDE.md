# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

GameLib: a self-hosted game library (Lutris-style cover grid) for a games folder on a NAS/Unraid
server. One Flask app + SQLite + gunicorn, single container, no external services. It tracks
versioned game folders on a share, imports them via a Scan flow, and lets you upload, play HTML
games in-browser, and manage metadata. Full feature list and operational docs (install, backup,
reverse proxy, security model) are in `README.md` — read it for user-facing behavior before
changing related code.

## Commands

```bash
# setup
python3.12 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt

# run all tests
.venv/bin/python -m pytest -q

# run a single test file / test
.venv/bin/python -m pytest -q tests/test_scan_rules.py
.venv/bin/python -m pytest -q tests/test_scan_rules.py::test_name

# run the app locally
DATA_DIR=./dev/data GAMES_DIR=./dev/games GAMELIB_PASSWORD=demo \
  .venv/bin/gunicorn -c gunicorn.conf.py -b 127.0.0.1:8099 'app:create_app()'

# build the container image (tags gamelib:<version> and gamelib:latest)
sh ./scripts/build.sh
```

There is no separate lint config; keep changes consistent with the existing style (no type hints,
module-level docstring explaining intent, short helper functions above the routes that use them).

## Architecture

### Request flow and modules (`app/`)

- `__init__.py` — `create_app()`: config from env vars, creates `/data` subfolders, wires up
  `db`, `auth`, `jobs`, blueprints (`views.bp`, `play.bp`), starts job workers and the rescan
  scheduler. Read this first to see what's wired together and in what order.
- `auth.py` — single-user session login. A `before_request` guard on *every* request enforces,
  in order: same-origin check (`Origin`/`Referer` vs `Host` or `TRUSTED_ORIGINS`) → `Content-Length`
  required (no chunked bodies) → size limit → login required → CSRF token. This runs before any
  request body is read. `TOKEN_ENDPOINTS` (the HTML-game player routes in `play.py`) bypass the
  session guard entirely because the sandboxed game iframe is cookie-less and uses a signed token
  instead (see `play.py`).
- `db.py` — raw `sqlite3`, no ORM. Schema lives as an ordered list of SQL strings in
  `MIGRATIONS`; the applied count is stored in `PRAGMA user_version`. **Never edit an existing
  migration** — append a new one and bump nothing else; `SCHEMA_VERSION` is derived from
  `len(MIGRATIONS)`. A pre-migration backup is taken automatically before migrating an existing DB.
  `VERSION_ORDER` documents the ordering that defines "which version is a game's default"
  (manual `position`, else newest first). Note the constant is currently unused: the same SQL
  fragment is inlined at nine call sites (`views.py`, `tools.py`, `tasks.py`, `suggest.py`), so
  changing the rule means changing all of them — see `docs/spec/version-order.md`.
- `jobs.py` — a SQLite-backed job queue with two lanes: `share` (1 worker — serializes
  share-heavy work so a NAS array isn't thrashed) and `light` (N workers, `JOB_LIGHT_WORKERS`).
  Everything long-running (scan, import, uploads, deletes, size checks, artwork lookup, scheduled
  rescans) goes through `@handler(kind, lane=...)`. Jobs persist across restarts: a job still
  `running` when the process died is re-queued if its handler is `retry_on_restart`, otherwise
  marked `interrupted` and its `CLEANUP` hook runs. Jobs also carry a `version`; bumping a
  handler's `version` and registering `@migrates(kind, old_version)` is how in-flight/queued jobs
  from an older build get upgraded instead of crashing on unknown params. In tests (`JOBS_SYNC`),
  `enqueue()` runs the job inline instead of handing it to a worker thread.
- `views.py` — the main blueprint: library listing/filtering/sorting, game/version CRUD, scan
  rule handling (group vs. game-folder detection), uploads, jobs UI, settings for statuses, and
  most of the HTML routes. This is the largest module (~1700 lines); look at the `^@bp` route list
  before assuming something isn't implemented.
- `storage.py` — all filesystem logic for the games share: safe path resolution under the share
  root (rejects `..`/absolute paths/symlinks escaping the share), the version-folder-name parser
  (`Name v1.2`, `Name (v1.2)`, etc.), `walk_share` (the group/category/version folder classifier
  used by Scan), platform detection, zip extraction with the zip-bomb/traversal/symlink guards
  described in the README's Security section, and streaming zip download.
- `play.py` — the in-browser HTML game player. Serves a version's files through a **signed,
  time-limited token** on its own path prefix, rewriting the page to run sandboxed and cookie-less
  (so it can't reach GameLib's own session), and persists the game's `localStorage` as save data in
  SQLite (`saves` table), keyed by game so it's shared across that game's versions.
- `tools.py` — the `/tools` pages: missing-folder relink/forget, export/import (JSON, merges by
  version folder then title), bulk edit, SteamGridDB cover lookup, duplicate detection/merge, old
  version cleanup, storage report, saved views, and app `settings` (key/value table).
- `archive_meta.py` — extracts a title/version/platform guess from an uploaded file (exe version
  info, `Info.plist`, Unity/Ren'Py/RPG Maker metadata, HTML `<title>`, filename) to prefill Upload.
- `artwork.py`, `suggest.py`, `steamgriddb.py`, `backup.py` — artwork auto-discovery in game
  folders, search autocomplete, optional SteamGridDB cover integration, and manual DB backup
  (`python -m app.backup`), respectively.

### Cross-cutting conventions worth knowing before editing

- **Folder classification** (group vs. category vs. version-folder-that-is-a-game) is inferred by
  `storage.walk_share`/`looks_like_version`, overridable per-path via the `folder_rules` table and
  the Scan page's "this is a group" / "this is a game" actions (`views.py` scan_rule / apply_rules).
  A game's group/category is *derived* from its newest version's folder location, not stored
  independently — see `sync_folder_categories`.
- **Everything that touches the share for more than a moment runs as a job**, not inline in a
  request handler, so pages never block on NAS I/O. If you add share-walking or bulk-file work,
  register it as a job handler rather than doing it in a view function.
- **Security-sensitive invariants** (documented in README "Security notes" — keep changes
  consistent with it): write requests need same-origin + CSRF; every share path must resolve
  inside `GAMES_DIR` with no symlink escape; zip extraction is pre-validated before anything is
  written to disk, into a hidden staging folder removed on failure.
- **Releasing**: bump `__version__` in `app/version.py`, append (never edit) a `MIGRATIONS` entry
  in `db.py` if the schema changed, add a `CHANGELOG.md` entry, run the tests, then tag
  `vX.Y.Z` matching `app/version.py` — `.github/workflows/release.yml` builds and publishes the
  image from the tag.

### Feature specs and working notes

`docs/spec/` holds the design notes for the newer features (browser player and saves, start
file, search suggestions, upload metadata, version order), the release/verification procedure,
how to check browser-only behavior with headless Chrome, and the current status/backlog. Read
`docs/spec/README.md` before changing any of those areas. `docs/PLAN.md` is the original
1.1–1.4 plan (historical; its numbering of later releases is out of date).

### Tests (`tests/`)

`tests/conftest.py` provides the `app` fixture (temp `DATA_DIR`/`GAMES_DIR`, `JOBS_SYNC=True` so
jobs run inline) and a `client` fixture (`Client` wraps Flask's test client to add the `Origin`
header and CSRF token automatically, and follows the redirect to a job's page since jobs finish
synchronously in tests). Use `make_zip(files, symlinks=...)` to build upload fixtures and
`game_id_from(resp)` to pull an id out of a redirect. Test files are one per module/feature area
(`test_scan_rules.py`, `test_storage.py`, `test_play.py`, etc.) — put new tests next to the
existing ones for the module being changed.
