# Browser player and server-side saves (1.5.0)

## Goal

Run a version whose start file is an `.html` page full-window inside GameLib. The game's saves
are kept on the server, per game, so they follow the user to any browser and carry over to new
versions. Game code must never get access to GameLib's session, pages or API.

## Pieces

- `GET /play/<vid>`: player page (`templates/player.html`). It has a bar (Back, title, save
  state, Restart, Full screen) and an `<iframe sandbox="…">` **without `allow-same-origin`**, so
  the game runs on an opaque origin. Logged-in route.
- `GET /play/t/<token>/<path>`: the version's files. Token = `<vid>.<exp>.<hmac32>`:
  - HMAC-SHA256 with a key derived as `sha256("play:" + secret_key)`.
  - `exp = (now // 86400 + 2) * 86400`, so links stay the same for a day and expire after 1–2 days.
  - One token covers one version; `check_token` rejects others.
- `GET /play/t/<token>/__gamelib__/boot.js`: the shim (`BOOT_JS` in `play.py`).
- `POST|OPTIONS /play/t/<token>/__gamelib__/save`: save changes.
- `GET /games/<gid>/saves.json`: export. `POST /games/<gid>/saves/import`: replace all saves
  (format `gamelib-saves`). `POST /games/<gid>/saves/delete` (needs `confirm=yes`). These are on
  the game page's **Browser saves** panel (`#saves`).

`TOKEN_ENDPOINTS = ("play.files", "play.boot", "play.save")` in `auth.py` skip the session/CSRF
guard. Their authorization is the token. The frame has no cookies, so it couldn't send them
anyway. `RESERVED = "__gamelib__"` can't be used as a game path.

## Response headers on token routes

- `Content-Security-Policy: sandbox …` (same flags as the iframe). This keeps a page sandboxed
  even when someone opens the token URL directly in a tab.
- `Access-Control-Allow-Origin: *`. The opaque origin sends `Origin: null`, and fetch/XHR of the
  game's own files must work.
- `resp.frameable = True`, so `auth.security_headers` skips X-Frame-Options and the app CSP.
- `.br`/`.gz` pre-compressed files (Unity/Godot) are served with `Content-Encoding` and the type
  of the inner file. `EXTRA_TYPES` covers `.wasm`, `.data`, `.pck`, and so on.

## Asset paths (1.8.0)

`play.files` resolves a request with `storage.resolve_asset`: the exact path
first, then one that differs only in case or Unicode form
(`_inexact_match` walks the segments, each matching one entry of its
directory; a per-directory index is cached by mtime). Games made on Windows or
macOS ask for `img/Actor1.png` when the file is `img/actor1.png`, which only
404s on a case-sensitive share. Segments `""`, `"."` and `".."` are refused and
the result goes back through `resolve_in`, so the fallback cannot leave the
version folder or follow a symlink out. A match can only ever be another file
in the game's own folder.

**Test asset serving on a case-sensitive filesystem** - macOS is
case-insensitive and passes either way. See `status.md`.

## HTML injection

`inject()` adds `<script src="…/__gamelib__/boot.js">` right after `<meta charset>`, or else
after `<head>`, or else at the start. It does this for every HTML page served, so it runs before
any game script. Pages larger than `MAX_INJECT` (64 MB) are served unchanged and get no saves.

## boot.js (what the game sees)

- `localStorage` is replaced by a Proxy-backed Storage. It starts from the saves embedded in
  boot.js and syncs changes to `…/save`:
  - Each request body is text/plain JSON `{"clear": bool, "del": [...], "set": {k: v}}`.
    text/plain keeps it a simple request with no preflight.
  - Writes are debounced (700 ms) and retried with backoff. On `pagehide`/`visibilitychange`
    they are flushed with `fetch(..., {keepalive: true})`.
  - Save state (saving/saved/error) is sent to the player page with `postMessage`. The player
    checks that `event.source` is its own iframe.
- `sessionStorage` is kept in memory. `indexedDB` is hidden (undefined), so libraries such as
  localForage fall back to localStorage. A `document.cookie` jar shim exists because sandboxed
  documents throw on cookie access.
- `HTMLImageElement` / `HTMLMediaElement` `src` setters and `setAttribute` are patched to set
  `crossOrigin = "anonymous"` for same-host URLs. Without this, images drawn to canvas taint it
  (opaque origin ≠ file origin), and WebGL `texImage2D` / `getImageData` throw `SecurityError`.
  The patch was tested: "2d ok, webgl ok".

## Save storage

Table `saves(game_id, key, value, updated_at, PRIMARY KEY(game_id, key))`. Saves belong to the
game, not a version. `apply_saves` runs in one transaction. It rolls back if the total would go
over `MAX_GAME_SAVES` (200 MB) or a key is longer than `MAX_KEY` (1024). Request cap is
`MAX_SAVE_REQUEST` (32 MB). Merging duplicate games copies saves with `INSERT OR IGNORE`, so the
kept game's values win. Saves are in the DB, so DB backups include them.

## Which version Play opens

`game_detail` sets `playable` to the first version in `VERSION_ORDER` whose resolved start file
is HTML. Each version row also has its own ▶ Play.

## Known limitation

Games that save only to IndexedDB (most Unity WebGL and Godot exports) run, but their saves last
only until the tab closes. A possible fix (not requested): an IndexedDB shim backed by the same
save endpoint.

## Tests

`tests/test_play.py` (17): token validity and expiry, the guard exemption, headers, injection,
save limits and rollback, import/export/delete, start-file resolution.
