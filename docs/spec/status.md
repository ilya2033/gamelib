# Status (as of 2026-11-28)

- **Released:** 1.7.0 (tag `v1.7.0`). Workflow green, Release has both files, GHCR `1.7.0` /
  `1.7` / `latest` are one digest.
- **Schema:** v7.
- **Tests:** 220 passing.
- **Working tree:** clean apart from Claude docs (`CLAUDE.md`, `docs/spec/`).
- **Release history this cycle:** 1.5.0 (browser player, saves, start file, PNG cover fix), 1.6.0
  (autocomplete), 1.7.0 (upload metadata, version order).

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
