# Plan: the present skill's video template forces semver 7.8.6 with an npm override

## Request

The weekly dependency review (2026-12-16) found `vuln:GHSA-rfgr-cjwv-66j6`, a moderate ReDoS (a slow-regex denial of service) in `semver` `>=7.0.0 <7.8.6`. Remotion pins `semver` at exactly 7.5.3 in `@remotion/cli`, `@remotion/bundler`, `@remotion/studio` and `@remotion/studio-server`, and even 4.0.550, the newest release, still pins it. So neither a Remotion bump nor Dependabot can fix it. On main today, `npm audit` in `video/` reports 5 moderate hits, all from this one advisory (observed, 2026-12-16).

The real risk is close to none, because Remotion only parses its own version strings and renders run locally. It is still one line to fix.

This repository lands work the same way as the 2026-12-09 fixes (`a641f70`, `22844f3`): one commit with a test, pushed to its branch, with no pull request.

## What gets built

1. **`video/package.json`**: add `"overrides": {"semver@>=7.0.0 <7.8.6": "7.8.6"}`. The range is scoped, so Babel's `semver` 6.3.2 is left alone.
2. **`video/package-lock.json`**: regenerate it with `npm install --package-lock-only --no-audit --no-fund` in `video/`. The only change should be that `node_modules/semver` resolves to 7.8.6 (npm then drops css-loader's nested 7.8.6 copy and 7.5.3's own `lru-cache` and `yallist`, which the hoisted 7.8.6 no longer needs). Checked in a scratch copy on 2026-12-16: `npm audit` reports 0, and Babel's nested `semver` copies stay at 6.3.2.
3. **`VIDEO.md`, Gotchas**: one line saying that the `semver` override is there because Remotion pins a vulnerable `semver` (GHSA-rfgr-cjwv-66j6), and that it should be dropped, and the lockfile regenerated, once a Remotion release pins 7.8.6 or later.
4. **Test** in `tests/check_present.py`, in `lockfile()`. For each `name@range: version` entry in `package.json`'s `overrides`, every lockfile entry for that package (a key ending in `node_modules/<name>`) with the same major version as the target must resolve to the target. This covers the case where someone adds or changes an override and forgets to regenerate the lockfile. `npm ci` would then install the old pinned version silently, because only the root dependencies are checked for being in step. The docstring and the README's `check_present.py` sentence each gain a clause about it.

One commit, with a message in the repository's style. The builder requests a `push_branch` for it, and the kernel merges.

## Out of scope

- Bumping Remotion to 4.0.550. It doesn't fix this advisory, and nothing else asks for it.
- Removing the override later. The `VIDEO.md` line records when to do it, and the weekly review will see when Remotion unpins.

## Tests and verification

- `python3 tests/check_present.py` passes. As a negative check, done in a scratch copy and not committed: put the old lockfile back with the new `package.json`, and the new check names `semver` 7.5.3.
- `python3 tests/check_skills.py` and `sh tests/check_install.sh` still pass.
- In `video/`, `npm audit` reports 0, and `git diff package-lock.json` touches only the `semver` entries.
- In a scratch copy outside the repo, `npm ci --no-audit --no-fund` succeeds and `npm ls semver` shows 7.8.6 under the @remotion packages and 6.3.2 under Babel. Then `npx remotion render` of a two-scene made-up `scenes.json` passes the `VIDEO.md` Done checks: duration, `mean_volume`, and frame 0. This proves the minor bump inside 7.x didn't break Remotion's version checks. If no voiceover engine or network is available, the delivery says so.

## Stakes

A shared template that every Yudame video render installs from: a broken override stops renders until it is reverted. Nothing is stored or sent, so a revert undoes it.

Critique rounds: 0. Review rounds: 0.

No governance is added. The new assertion tests the template's documented install (`npm ci` against a lockfile in step with `package.json`, overrides included); it is not a gate.
