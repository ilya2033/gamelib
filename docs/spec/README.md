# GameLib specs

Design notes for features added in 1.5.0 to 1.8.0, plus how the project is released and checked.
User-facing behavior is in `README.md` and `CHANGELOG.md`. These files explain *how* it works and
*why*, so changes keep the same rules.

| File | Covers | Code |
|---|---|---|
| [browser-player.md](browser-player.md) | Playing HTML games in the browser, sandbox, signed links, server-side saves | `app/play.py`, `templates/player.html` |
| [start-file.md](start-file.md) | Choosing a version's start (entry) file, auto-detection | `app/play.py`, `views.version_edit` |
| [search-suggest.md](search-suggest.md) | Top-bar autocomplete | `app/suggest.py`, `static/app.js` |
| [upload-metadata.md](upload-metadata.md) | Name/version/platform guess from uploaded zip/html | `app/archive_meta.py`, `artwork.exe_version_info` |
| [version-order.md](version-order.md) | Drag-and-drop version order; top = default | `db.VERSION_ORDER`, `views.versions_order` |
| [release.md](release.md) | Release steps and how to verify a release | `.github/workflows/`, `app/version.py` |
| [browser-testing.md](browser-testing.md) | Checking UI and player behavior locally (headless Chrome over CDP) | none (scripts are written as needed) |
| [status.md](status.md) | Current state, schema version, known limitations, ideas not yet requested | — |

## Schema history (`PRAGMA user_version`)

| v | Release | Change |
|---|---|---|
| 1 | 1.0 | base |
| 2 | 1.1.0 | statuses |
| 3 | 1.2.0 | groups / categories / folder rules |
| 4 | 1.3.0 | jobs, scan cache |
| 5 | 1.4.0 | personal fields, missing folders, settings, saved views |
| 6 | 1.5.0 | `versions.entry`, `saves` table |
| 7 | 1.7.0 | `versions.position` |
| 8 | 1.8.0 | `games.last_played` |

A `pre-vN` backup goes to `/data/backups` before each migration. Never edit an existing
migration: add a new one.
