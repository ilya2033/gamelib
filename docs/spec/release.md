# Releasing and verifying

## Steps

1. Make sure `.venv/bin/python -m pytest -q` passes (242 tests at 1.8.0).
2. Bump `__version__` in `app/version.py`.
3. In `CHANGELOG.md`, rename `## Unreleased` to `## X.Y.Z (YYYY-MM-DD)`. If the schema changed,
   start the section with the "Database schema vN: on first start, a `pre-vN` backup is
   written…" line.
4. Update the README feature bullets if user-facing behavior changed.
5. Commit, tag `vX.Y.Z` and push both: `git push origin main vX.Y.Z`. Follow the repository's
   commit rules (see `CLAUDE.local.md` if present).

The workflows then take over:
- `release.yml` checks that the tag matches `app/version.py` and runs pytest. It builds
  linux/amd64 and linux/arm64 and pushes `ghcr.io/<owner>/gamelib:{X.Y.Z, X.Y, latest}`.
  Pre-release tags get no `latest`.
- `release-files.yml` creates the GitHub Release with `gamelib.xml` and `docker-compose.yml`,
  with the owner filled in.
- `ci.yml` runs tests on pushes.

## Verify (all must hold)

- The `release` workflow run for the tag has conclusion `success`.
- The latest GitHub Release is `vX.Y.Z` with both files attached.
- GHCR has tags `X.Y.Z` and `X.Y`, and `latest` has the same digest as `X.Y.Z`.

These can be checked without credentials:
- Workflow runs and releases: `https://api.github.com/repos/<owner>/gamelib/actions/runs?event=push`
  and `/releases/latest`.
- GHCR: get an anonymous token from
  `https://ghcr.io/token?scope=repository:<owner>/gamelib:pull`, then
  - `GET https://ghcr.io/v2/<owner>/gamelib/tags/list`, and
  - `HEAD …/manifests/<tag>` with `Accept: application/vnd.oci.image.index.v1+json`. Compare
    the `Docker-Content-Digest` header across tags.

Poll the workflow every ~30 s from a background script. A run takes a few minutes.

## Updating an install (what to tell the user)

On Unraid, open the Docker tab, click **Check for updates**, then **apply update**. **Never**
suggest downloading `gamelib.xml` again on an existing install. That replaces `my-GameLib.xml`
and resets the saved password, ports and paths. New variables are added with **Edit → Add
another Path, Port, Variable**. On first start after a schema change, the app writes a
`pre-vN` backup and migrates. The footer shows the running version.
