"""Game assets asked for with the wrong case or Unicode form.

A game made on Windows or macOS refers to its files the way those
case-insensitive filesystems accept them; an Unraid share is case- and
byte-sensitive, so those requests used to 404.

Note: the dev Mac's filesystem is itself case-insensitive, so the
end-to-end tests here pass trivially there and only exercise the fallback on
a case-sensitive filesystem (CI, Linux). The _inexact_match tests below call
the resolver directly, so the logic is covered everywhere."""
import os
import unicodedata

import pytest

from app import storage
from test_play import html_game, play_src


def test_inexact_match_finds_a_different_case(tmp_path):
    (tmp_path / "img").mkdir()
    real = tmp_path / "img" / "actor1.png"
    real.write_bytes(b"x")
    # The spelling returned may be the caller's own on a case-insensitive
    # filesystem (macOS), so assert what actually matters: it points at the file.
    for asked in ("img/Actor1.png", "IMG/ACTOR1.PNG"):
        got = storage._inexact_match(str(tmp_path), asked)
        assert got is not None, asked
        assert os.path.samefile(os.path.join(tmp_path, got), real), asked
    assert storage._inexact_match(str(tmp_path), "img/missing.png") is None


def test_inexact_match_finds_the_other_unicode_form(tmp_path):
    nfd = unicodedata.normalize("NFD", "café.png")      # as a mac-made zip stores it
    nfc = unicodedata.normalize("NFC", "café.png")      # as the page asks for it
    (tmp_path / nfd).write_bytes(b"x")
    got = storage._inexact_match(str(tmp_path), nfc)
    assert got is not None
    assert unicodedata.normalize("NFC", got) == nfc


def test_inexact_match_never_escapes_the_folder(tmp_path):
    (tmp_path / "inside").mkdir()
    (tmp_path / "secret.txt").write_bytes(b"x")
    for bad in ("../secret.txt", "inside/../../secret.txt", "/etc/passwd", "inside//..", "."):
        assert storage._inexact_match(str(tmp_path), bad.strip("/")) is None, bad


def test_resolve_asset_refuses_paths_outside_the_folder(tmp_path):
    base = tmp_path / "game"
    base.mkdir()
    (tmp_path / "outside.txt").write_bytes(b"x")
    (base / "ok.txt").write_bytes(b"x")
    assert storage.resolve_asset(str(base), "ok.txt") == str((base / "ok.txt").resolve())
    assert storage.resolve_asset(str(base), "../outside.txt") is None
    assert storage.resolve_asset(str(base), "nope.txt") is None


def test_resolve_asset_does_not_follow_a_symlink_out(tmp_path):
    base = tmp_path / "game"
    base.mkdir()
    (tmp_path / "outside.txt").write_bytes(b"secret")
    try:
        (base / "link.txt").symlink_to(tmp_path / "outside.txt")
    except OSError:
        pytest.skip("symlinks not supported here")
    assert storage.resolve_asset(str(base), "link.txt") is None


def test_player_serves_an_asset_asked_for_in_the_wrong_case(client, dirs):
    _data, games = dirs
    _gid, vid = html_game(client, games, files={
        "index.html": "<!doctype html><html><head></head><body>hi</body></html>",
        "img/actor1.png": "pngdata"})
    src = play_src(client, vid)
    base = src.rsplit("/", 1)[0]
    anon = client.app.test_client()                  # the frame has no session
    assert anon.get(f"{base}/img/actor1.png").status_code == 200
    r = anon.get(f"{base}/img/Actor1.png")
    assert r.status_code == 200, "a game asking for the wrong case must still get its asset"
    assert r.data == b"pngdata"


def test_player_still_refuses_a_missing_asset(client, dirs):
    _data, games = dirs
    _gid, vid = html_game(client, games)
    src = play_src(client, vid)
    base = src.rsplit("/", 1)[0]
    anon = client.app.test_client()
    assert anon.get(f"{base}/img/nope.png").status_code == 404
    assert anon.get(f"{base}/../../etc/passwd").status_code in (301, 308, 404)
