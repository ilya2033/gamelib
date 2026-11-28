# Name and version from uploads (1.7.0)

When a `.zip` / `.html` is uploaded on **Add game** or **New version** and the user left Title /
Version empty, they are filled from the file.

## Flow

1. The chunked uploader finishes, and `app.js` calls `fillFromUpload(id)`, which runs
   `GET /api/uploads/<upload_id>/meta` (`views.upload_guess`).
2. `views.upload_meta(upload_id)` runs `archive_meta.inspect_upload` once and caches the result
   in the upload's JSON sidecar.
3. The JS fills `[data-guess="title|version"]` fields that are empty or still hold an earlier
   guess (class `guessed`). It changes Platform only if the select is untouched. Typing in a
   field clears its guessed state. The upload box says where each value came from
   (`title_from`, `version_from`).
4. On the server, `game_new` (when `source == "upload"`) uses the guess for an empty title or
   label. A label still empty becomes `"1"`. If there is still no title, the form shows "Couldn't
   find the game's name in the uploaded file. Type a title." `version_new` does the same for the
   version. So it also works without JS.

## `archive_meta.inspect_upload(path, filename)`

It returns `{title, title_from, version, version_from, platform}` and never raises: a bad zip
falls back to the file name.

`_Zip` reads only the zip directory (≤ `MAX_MEMBERS` 50000) and small members (`MAX_SMALL` 1 MB,
an exe up to `MAX_EXE` 64 MB, in memory). If all files share one top folder, that folder is
stripped, as `safe_extract` does, unless its name ends in `.app`. Encrypted or broken members
read as None.

Sources, from most trusted:

| Source | Title | Version |
|---|---|---|
| `X.app/Contents/Info.plist` | CFBundleDisplayName / CFBundleName | CFBundleShortVersionString |
| Unity `*_Data/app.info` | line 2 | — |
| Ren'Py `game/options.rpy` | `define config.name` | `define config.version` |
| `package.json` (NW.js/Electron/RPG Maker) | productName / window.title / prettified `name` (not scoped) | `version` unless 1.0.0 / 0.1.0 |
| best `.exe` (≤ depth 3, not `EXE_SKIP`; prefers name matching the file stem) | VS_VERSIONINFO ProductName | ProductVersion, FileVersion |
| `index.html` / `www/index.html` `<title>` | yes | — |
| archive top folder | `from_name` | `from_name` |
| file name | `from_name` | `from_name` |

Priority (`_choose`):
- **Title:** game metadata first, then the top folder, then the file name. File names are often
  slugs.
- **Version:** the file name first, then the top folder, then metadata. The version the uploader
  chose to show wins.

Filters:
- `good_title` drops names in `GENERIC` (engine defaults such as "Unity WebGL Player",
  "RPG Maker MV", "game", "download", …), Unity crash names and anything longer than 200 chars.
  It strips a "Unity WebGL Player |" prefix.
- `good_version` strips `v`, requires a leading digit and ≤40 chars, trims Windows padding
  (`1.2.0.0` → `1.2.0`, never below 3 parts) and rejects 0 / 0.0 / 0.0.0.
- `clean_stem` removes `.zip/.html` and up to 4 trailing platform/build words (`JUNK_SUFFIX`:
  win64, x86_64, linux, mac, webgl, html5, build, release, portable, itch, steam, drm-free, …).
  "game" is intentionally not junk.
- `from_name` reuses `storage.parse_folder_name`. A dotted slug with no spaces becomes spaced
  words.
- `platform_of(paths)`: unity_webgl > windows > linux > macos > html.

## PE version resource (`artwork.py`)

The PE reader is the `_PE` class, also used for icons. `exe_version_info(f)` finds the RT_VERSION
(16) resource and walks the VS_VERSIONINFO → StringFileInfo → string table tree
(`_version_strings`). It returns a dict such as ProductName, ProductVersion, FileVersion. It is
defensive: bounds checks everywhere, and `{}` on anything odd.

## Tests

`tests/test_archive_meta.py`. It has builders `_blk`, `version_resource`, `make_pe` that
create a minimal PE with a version resource. Example checked by hand: `hk-win64.zip` gave
*Hollow Knight* / *1.5.78* / Windows from the exe.
