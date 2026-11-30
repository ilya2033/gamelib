"""1.8.0: last played, and the library remembering its sort."""
import re

from test_play import html_game
from test_tools import add, html, q


def played_of(client, gid):
    return q(client, "SELECT last_played FROM games WHERE id=?", gid)[0]["last_played"]


def sort_option(page):
    """The sort currently selected in the library toolbar."""
    m = re.search(r'<option value="([a-z_]+)" selected>', page)
    return m.group(1) if m else None


def titles(page):
    """Game titles in the order the library shows them."""
    return re.findall(r'<div class="title" title="[^"]*">([^<]+)</div>', page)


# ----------------------------------------------------------- last played

def test_played_now_button_sets_and_edit_clears(client, dirs):
    _data, games = dirs
    gid = add(client, games, "Game A v1")
    assert played_of(client, gid) is None

    r = client.post(f"/games/{gid}/personal", {"played_now": "1"})
    assert r.status_code == 302
    stamp = played_of(client, gid)
    assert stamp and stamp.startswith("20")
    assert "Last played" in html(client.get(f"/games/{gid}"))

    # Editing other fields must not touch the timestamp...
    r = client.post(f"/games/{gid}/edit", {"title": "Game A", "platform": "windows",
                                           "last_played": stamp[:10], "hours": "3"})
    assert r.status_code == 302
    assert played_of(client, gid) == stamp, "same date resubmitted must keep the time of day"

    # ...but an empty field clears it, and a different date sets it.
    r = client.post(f"/games/{gid}/edit", {"title": "Game A", "platform": "windows", "last_played": "2026-01-02"})
    assert r.status_code == 302
    assert played_of(client, gid).startswith("2026-01-02")
    r = client.post(f"/games/{gid}/edit", {"title": "Game A", "platform": "windows", "last_played": ""})
    assert r.status_code == 302
    assert played_of(client, gid) is None


def test_bad_last_played_date_is_rejected(client, dirs):
    _data, games = dirs
    gid = add(client, games, "Game B v1")
    r = client.post(f"/games/{gid}/edit", {"title": "Game B", "platform": "windows",
                                           "last_played": "last tuesday"})
    assert r.status_code == 400
    assert "must be a date" in html(r)
    assert played_of(client, gid) is None


def test_opening_the_player_records_a_play(client, dirs):
    _data, games = dirs
    gid, vid = html_game(client, games)
    assert played_of(client, gid) is None
    assert client.get(f"/play/{vid}").status_code == 200
    assert played_of(client, gid) is not None


def test_sort_by_last_played_puts_never_played_last(client, dirs):
    _data, games = dirs
    old = add(client, games, "Old v1")
    recent = add(client, games, "Recent v1")
    add(client, games, "Never v1")
    client.post(f"/games/{old}/edit", {"title": "Old", "platform": "windows", "last_played": "2020-05-05"})
    client.post(f"/games/{recent}/personal", {"played_now": "1"})

    page = html(client.get("/?sort=played"))
    order = titles(page)
    assert order[:2] == ["Recent", "Old"], order
    assert order.index("Never") > order.index("Old")

    asc = html(client.get("/?sort=played&dir=asc"))
    assert titles(asc)[0] == "Never", "ascending starts with the never-played ones"


def test_last_played_survives_export_import_and_merge(client, dirs):
    _data, games = dirs
    gid = add(client, games, "Round v1")
    client.post(f"/games/{gid}/edit", {"title": "Round", "platform": "windows", "last_played": "2026-03-04"})
    data = client.get("/tools/export").get_json()
    assert data["games"][0]["last_played"].startswith("2026-03-04")

    client.post(f"/games/{gid}/edit", {"title": "Round", "platform": "windows", "last_played": ""})
    assert played_of(client, gid) is None
    r = client.post("/tools/import", {"file": (io_json(data), "x.json", "application/json")},
                    content_type="multipart/form-data")
    assert r.status_code == 302
    assert played_of(client, gid).startswith("2026-03-04")


def io_json(data):
    import io
    import json
    return io.BytesIO(json.dumps(data).encode())


# --------------------------------------------------- remembered sorting

def test_library_reopens_with_the_last_sort(client, dirs):
    _data, games = dirs
    add(client, games, "Game C v1")
    assert sort_option(html(client.get("/"))) == "name"       # default

    client.get("/?sort=rating")
    assert sort_option(html(client.get("/"))) == "rating", "sort should be remembered"

    # A sort in the URL always wins, and replaces what is remembered.
    assert sort_option(html(client.get("/?sort=hours"))) == "hours"
    assert sort_option(html(client.get("/"))) == "hours"


def test_remembered_direction_comes_back_too(client, dirs):
    _data, games = dirs
    add(client, games, "Game D v1")
    client.get("/?sort=added&dir=asc")
    page = html(client.get("/"))
    assert sort_option(page) == "added"
    # Ascending shows an ↑ arrow, and the toggle button offers "desc".
    assert "↑" in page and 'name="dir" value="desc"' in page


def test_a_bad_remembered_sort_falls_back_to_name(client, dirs):
    _data, games = dirs
    add(client, games, "Game E v1")
    con = __import__("sqlite3").connect(client.app.config["DB_PATH"])
    with con:
        con.execute("INSERT INTO settings(key, value) VALUES ('library.sort','nonsense:sideways')")
    assert sort_option(html(client.get("/"))) == "name"
