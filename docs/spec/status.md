# Status (as of 2026-11-30)

- **Released:** 1.8.0 (tag `v1.8.0`).
- **Schema:** v8 (`games.last_played`, added in 1.8.0).
- **Tests:** 242 passing. Run them once on a case-sensitive filesystem before touching asset
  serving: macOS hides the bug class that 1.8.0 fixed (`hdiutil create -fs "Case-sensitive APFS"`,
  then `pytest --basetemp=/Volumes/<vol>/pt`).
- **Release history this cycle:** 1.5.0 (browser player, saves, start file, PNG cover fix), 1.6.0
  (autocomplete), 1.7.0 (upload metadata, version order), 1.7.1 (cover 404 with a relative
  `DATA_DIR`), 1.7.2 (AVIF covers, honest cover errors), 1.8.0 (last played, remembered sort,
  case-insensitive asset paths).

## In progress, not released

- **IndexedDB saves for Godot / Unity exports.** `app/play_boot.py` holds the localStorage layer
  moved out of `play.py` plus an IndexedDB shim over the same save channel (stores, indexes,
  cursors, key ranges, binary values base64'd; written for Emscripten IDBFS and localForage).
  It is **not imported by `play.py` yet**, so the shipped player still hides `indexedDB`. Still to
  do: wire it up, add the server-side write rate limit and row-count cap, tests, and verify
  against a real Godot export in a browser. Security notes in `browser-player.md`.
- **Unraid Community Applications submission.** Audited against ca.unraid.net/submit: needs
  `ca_profile.xml` at the repo root, a template with real (non-placeholder) URLs under
  `templates/`, a valid `<Category>`, and a support link. Blocked on a decision about putting the
  real owner/image URLs in tracked files (`CLAUDE.local.md` keeps them generic today).

## PNG cover fix (1.5.0), for context

The server always accepted PNG. The fix was on the client:
- The cover `<input>` uses `accept="image/*,.png,.jpg,.jpeg,.webp,.gif"` with
  `data-cover-input`, so a file without an image MIME type can be picked.
- An image dropped into or picked in the game-files box is moved to the cover field.
- Covers get a preview.
- Submitting *Upload* with no game file says the game file is missing, not the cover.

Edit game uses the same picker. Test: `tests/test_cover_upload.py`.

## Known limitations

- IndexedDB-only games (Unity WebGL, Godot) keep saves only until the tab closes (see
  `browser-player.md`).
- `/api/suggest` ranks the whole library in Python on every request.

## Ideas not requested (don't start without asking)

- An IndexedDB shim persisted through the save endpoint.
- Plugin REST API / tokens and webhooks: in `docs/PLAN.md` §5b/§6 but never built. The release
  numbers there are out of date.
