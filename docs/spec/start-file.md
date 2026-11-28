# Start file per version (1.5.0)

Column `versions.entry` (TEXT, NULL = automatic). It is set on **Edit version**
(`templates/version_edit.html`, "Start file" select) and shown on each version row of the game
page (`.v-entry`).

## Candidates (`play.candidates`)

The list walks the version folder up to `WALK_DEPTH` 4. It skips `SKIP_DIRS` (`__macosx`,
`node_modules`, `.git`), stops after `WALK_FILES` 20000 entries and keeps at most
`MAX_CANDIDATES` 300. A file is listed if its extension is in `RUN_EXTS`: html/htm plus
`.exe .bat .cmd .lnk .sh .command .x86_64 .x86 .appimage .jar .apk …`.

## Automatic choice (`play.auto_entry`)

1. `index.html` / `index.htm` at the top.
2. The same inside one of `HTML_DIRS` (`www html html5 web game build dist public`), for
   RPG Maker and exports.
3. The only HTML page in the folder, if there is exactly one.
4. Otherwise `artwork.pick_exe` (best-matching exe, skipping installers/crash handlers/redists).

`resolve_entry(version, title)` returns `(entry, auto)`. A stored entry whose file no longer
exists is reported as missing (`entry_missing` in the form) and falls back to automatic.

## Validation

`clean_entry(rel)` normalizes the path and raises `EntryError` on absolute paths, `..` and the
reserved `__gamelib__` prefix. `entry_file(base, rel)` checks that the file exists and stays
inside the folder (no symlink escape). The `version_form()` helper in views supplies `entries`,
`auto_entry` and `entry_missing` to the template.

## Other uses

- `artwork.find_artwork(folder, title, entry)` uses the chosen page (favicon resolved relative to
  that page, see `html_favicon(folder, page)`) or the chosen exe (icon). `views.auto_cover` passes
  `play.entry_for_folder(folder)`.
- Export/import carries `entry` per version. Import sets it only where it is NULL.
