"""Cover images on Add game: any PNG kind, any file name or content type."""
import io
import os
import sqlite3

import pytest
from PIL import Image


def png(mode):
    b = io.BytesIO()
    img = Image.new(mode, (40, 40))
    if mode == "P":
        img.info["transparency"] = 0
    img.save(b, "PNG")
    b.seek(0)
    return b


@pytest.mark.parametrize("mode,name,ctype", [
    ("RGBA", "cover.png", "image/png"),
    ("RGB", "MY COVER.PNG", "application/octet-stream"),   # upper-case name, unknown type
    ("P", "logo", ""),                                     # no extension at all
    ("LA", "a.png", "image/png"),
    ("I;16", "deep.png", "image/png"),                     # 16-bit
])
def test_new_game_png_cover(client, mode, name, ctype):
    r = client.post("/games/new", {"title": "T " + name, "platform": "other", "source": "none",
                                   "cover": (png(mode), name, ctype or None)}, content_type="multipart/form-data")
    assert r.status_code == 302, r.data
    con = sqlite3.connect(client.app.config["DB_PATH"])
    cover = con.execute("SELECT cover FROM games WHERE title=?", ("T " + name,)).fetchone()[0]
    assert cover and os.path.exists(os.path.join(client.app.config["COVERS_DIR"], cover))


def test_cover_is_served_with_a_relative_data_dir(tmp_path, monkeypatch):
    """A local run uses DATA_DIR=./dev/data. Flask resolves a relative
    send_from_directory root against the app package, so every cover 404'd."""
    from app import create_app
    from conftest import Client

    monkeypatch.chdir(tmp_path)
    (tmp_path / "data").mkdir()
    (tmp_path / "games").mkdir()
    app = create_app({"TESTING": True, "DATA_DIR": "./data", "GAMES_DIR": "./games",
                      "USERNAME": "admin", "PASSWORD": "secret", "JOBS_SYNC": True})
    client = Client(app).login()
    r = client.post("/games/new", {"title": "Rel", "platform": "other", "source": "none",
                                   "cover": (png("RGBA"), "cover.png", "image/png")},
                    content_type="multipart/form-data")
    assert r.status_code == 302, r.data
    con = sqlite3.connect(app.config["DB_PATH"])
    name = con.execute("SELECT cover FROM games WHERE title='Rel'").fetchone()[0]
    assert name
    got = client.get("/covers/" + name)
    assert got.status_code == 200, f"cover {name} not served from a relative DATA_DIR"
    assert got.data[:4] == b"RIFF"       # WebP


def test_cover_input_accepts_images_by_extension_too(client):
    page = client.get("/games/new").get_data(as_text=True)
    assert 'accept="image/*,.png,.jpg,.jpeg,.webp,.gif,.avif" data-cover-input' in page


def test_avif_cover_named_png(client):
    """Images saved from a browser are often AVIF with a .png name. Pillow
    reads the file, not the name, so this must simply work."""
    b = io.BytesIO()
    Image.new("RGB", (120, 40), (10, 20, 30)).save(b, "AVIF")
    b.seek(0)
    assert b.getvalue()[4:8] == b"ftyp"
    r = client.post("/games/new", {"title": "Avif", "platform": "other", "source": "none",
                                   "cover": (b, "bannerbanner7.25.png", "image/png")},
                    content_type="multipart/form-data")
    assert r.status_code == 302, r.data
    con = sqlite3.connect(client.app.config["DB_PATH"])
    name = con.execute("SELECT cover FROM games WHERE title='Avif'").fetchone()[0]
    assert name and os.path.exists(os.path.join(client.app.config["COVERS_DIR"], name))


@pytest.mark.parametrize("body,says", [
    (b"%PDF-1.7\nstuff", "a PDF"),
    (b"PK\x03\x04" + b"\0" * 20, "a zip file"),
    (b"<svg xmlns='http://www.w3.org/2000/svg'></svg>", "an SVG"),
    (b"\x00\x00\x00\x1cftypheic\x00\x00\x00\x00", "a HEIC image"),
])
def test_unreadable_cover_says_what_the_file_really_is(client, body, says):
    r = client.post("/games/new", {"title": "Bad " + says, "platform": "other", "source": "none",
                                   "cover": (io.BytesIO(body), "cover.png", "image/png")},
                    content_type="multipart/form-data")
    assert r.status_code == 400
    page = r.get_data(as_text=True)
    assert says in page, page[:400]
    assert "whatever it is named" in page


def test_damaged_png_is_reported_as_damaged_not_as_the_wrong_kind(client):
    good = png("RGB").getvalue()
    r = client.post("/games/new", {"title": "Cut", "platform": "other", "source": "none",
                                   "cover": (io.BytesIO(good[:len(good) // 2]), "cover.png", "image/png")},
                    content_type="multipart/form-data")
    assert r.status_code == 400
    page = r.get_data(as_text=True)
    assert "a PNG, but it could not be read" in page
    assert "whatever it is named" not in page
