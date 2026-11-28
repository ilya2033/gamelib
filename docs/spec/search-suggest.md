# Search autocomplete (1.6.0)

## API

`GET /api/suggest?q=…` (logged in, `Cache-Control: no-store`). The query is cut to 100 chars.
It returns `{q, games[≤8], tags[≤4], categories[≤4], fuzzy, all_url}`. Each game has id, title,
url, cover, platform label, status and its color, the default version label (first in
`VERSION_ORDER`) and favorite. A category item has `kind` = `group` or `category`; a tag item
has `kind` = `tag`.

## Ranking (`suggest.py`), in Python, not SQL

`norm()`: NFKD, accents removed, lower case, non-alphanumerics become single spaces.
`score(q, title)` (lower is better):

| score | rule | example |
|---|---|---|
| 0 | exact | |
| 1 | title starts with query | |
| 2 | every query word starts some title word, any order | `knight hol` |
| 3 | initials of leading words, optionally followed by the rest | `ff vii`, `ffvii`, `hk` |
| 4 | substring with spaces ignored | `witcher3` |

Ties are broken by title length, then alphabetically. If nothing matches and the normalized
query has ≥3 chars, `difflib.get_close_matches` runs on whole titles (cutoff 0.6) and on title
prefixes of query length + 1 (cutoff 0.7). The results come back with `fuzzy=true` and are shown
under "Did you mean". Tags and categories accept only scores ≤2. Categories with no games are
left out.

The whole library is ranked on every call. That is fine for thousands of games; past that, think
about caching the normalized titles.

## Front end (`static/app.js`, `base.html`)

- The search input is an ARIA combobox (`role=combobox`, `aria-expanded`, `aria-activedescendant`,
  `data-suggest`), and `#suggest-list` is a listbox.
- Requests are debounced 120 ms, results are cached per query, and an AbortController cancels
  the previous request.
- Matches are highlighted by building DOM nodes. Never innerHTML with titles.
- Keys: ↑/↓ move, Enter opens the highlighted item (or submits the normal search if none), Esc
  closes, `/` anywhere (outside inputs) focuses the box.
- Styles: `.suggest`, `.sg-*` in `style.css`.

## Tests

`tests/test_suggest.py` (6).
