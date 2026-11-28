# Checking UI and player behavior in a browser

Unit tests cover the server side. Anything in `app.js`, `boot.js` or the player needs a real
browser.

## Local demo server

```bash
DATA_DIR=./dev/data GAMES_DIR=./dev/games GAMELIB_PASSWORD=demo \
  .venv/bin/gunicorn -c gunicorn.conf.py -b 127.0.0.1:8099 'app:create_app()'
```

(`dev/` is gitignored.) The Flask dev server and gunicorn without reload cache templates, so
**restart after editing a template**. If the browser still has an old `app.js`, fetch it again
with `fetch(url, {cache: 'reload'})` or do a hard reload.

## Headless Chrome over CDP (needed for the player)

Embedded browser panes may block sandboxed iframes and opaque-origin requests
(`ERR_BLOCKED_BY_CLIENT`), so test the player in a real Chrome:

```bash
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new \
  --remote-debugging-port=9333 --user-data-dir=<temp dir> about:blank
```

- Drive it from Python with `websocket-client` (`pip install websocket-client`). Connect with
  `websocket.create_connection(ws_url, suppress_origin=True)`; Chrome rejects the default Origin
  header.
- Log in by POSTing the login form in the page, or navigate and fill it in.
- The game iframe runs out of process. To evaluate inside it, find its target in
  `http://127.0.0.1:9333/json/list` (the URL contains `/play/t/`) and connect to that target's
  `webSocketDebuggerUrl`.

What was checked this way at 1.5–1.7, and what to check again after related changes:
- Saves survive a reload. A click right before leaving the page is saved (keepalive flush).
- Inside the frame, `fetch('/')` to app pages fails and `document.cookie` holds no session.
- Canvas 2D `getImageData` and WebGL `texImage2D` with game images work (crossOrigin patch).
- Autocomplete: `/` focuses, ↑/↓/Enter work, fuzzy "hollw" shows "Did you mean Hollow Knight".
- An upload fills Title/Version/Platform; editing a field stops it being replaced.
- Version drag with the mouse saves on the first drag; keyboard ↑ works; "Newest first" resets.
