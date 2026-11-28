# Version order, top = default (1.7.0)

## Data

Column `versions.position INTEGER` (schema v7). NULL means "no manual position".

```python
VERSION_ORDER = "(position IS NULL) DESC, position, added_at DESC, id DESC"   # app/db.py
```

Unpositioned versions sort first, newest first. So a version added after the user set an order
goes **on top** and becomes the default. Then come positioned ones by position. With no manual
order this is plain "newest first", the same as before v7.

**The first version in `VERSION_ORDER` is the game's default everywhere:**
- ▶ Play (first HTML one) and ⬇ Download;
- the version shown in the library and in search suggestions;
- artwork lookup;
- the folder that decides group/category (`sync_folder_categories`);
- the version *Tools → Old versions* always keeps.

Every place that lists versions must order by this (views, tools, tasks, suggest). Never write
`ORDER BY added_at DESC` again.

Caveat as of 1.7.0: the `VERSION_ORDER` constant is **not actually imported anywhere** — all nine
call sites spell the fragment out inline. Changing the ordering rule today means editing each one
(`views.py` 217, 569, 744, 806, 955; `tools.py` 564, 592; `tasks.py` 322; `suggest.py` 61).
Wiring those up to the constant is a wanted cleanup. `tools.py` 140 (export) orders by
`added_at, id` on purpose: an export is chronological, not default-first.

## Endpoint

`POST /games/<gid>/versions/order` (`views.versions_order`):
- `reset=1` sets every position to NULL ("Newest first" button).
- Otherwise `order` is a comma-separated list of version ids. It must be **exactly** the
  game's version ids. If not, it returns 409 "The versions changed meanwhile. Reload the page and
  try again." Positions are saved with `enumerate`.
- Then it calls `sync_folder_categories(gid)`.
- It returns JSON when `Accept: application/json`, else a flash message and a redirect. The app
  error handler returns JSON for `/api/` paths or a JSON Accept header, including 409.

## UI (`game.html`, `app.js`, `style.css`)

- `<ol data-sortable data-order-url=…>`, `<li data-vid=…>`, a `.drag` ⠿ button per row.
- Pointer-based drag. `pointermove` and `pointerup` listeners are attached to `document` on
  `pointerdown`. Pointer capture on the handle is lost when the `li` moves in the DOM; that bug
  made the first drag never save.
- Keyboard: focus the handle, ↑/↓ moves the row one step.
- After a change it POSTs, adds `.saving` and reloads. Focus goes back to the moved handle
  through `sessionStorage`.
- The badge reads *default* when `manual_order` is true, else *latest*. A hint line and a reset
  form sit under the list.
- Export/import keeps `position`. Import sets it only where NULL.

## Tests

`tests/test_version_order.py` (6).
