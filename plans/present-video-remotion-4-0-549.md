# Plan: the present skill's video template on Remotion 4.0.549, with its lockfile committed

## Request

The weekly dependency review (2026-12-09) found three things in `plugins/yudame/skills/present/video/`, and one change fixes all three:

- `vuln:GHSA-37g9-w4hg-h9qr`: Remotion 4.0.535 pins `ws` 8.21.0, which has a high-severity memory-exhaustion bug.
- `vuln:GHSA-mrhx-c7xc-m3w5`: it also pins `zod` 4.5.4, which has a high-severity memory-exhaustion bug.
- `config:npm-lockfile`: there is no `package-lock.json`, so every install resolves its dependencies fresh and nothing in the repository can be audited.

The review tested each release in a scratch copy. 4.0.549 is the first release that fixes both (4.0.546–548 fix only `zod`), and it resolves `ws` 8.23.0 (Remotion pins it exactly; the review noted 8.23.1, but 8.23.0 already carries the fix) and `zod` 4.6.7 with `npm audit` at 0. The real risk is low because renders run locally on our own scenes, but it is worth fixing this week.

How this repository lands work: it has no CLAUDE.md or CONTRIBUTING, and work lands by push to its branch with no pull request. Past fixes such as `3318ea6` and `aaae58f` landed by direct push as one commit with a test and a README test line (`6c46613` came through PR #14, the exception). This fix follows the same pattern.

## What gets built

1. **`video/package.json`**: `remotion`, `@remotion/cli` and `@remotion/google-fonts` go from `4.0.535` to `4.0.549`, still pinned exactly. React, TypeScript and `@types/react` stay as they are unless 4.0.549's peer range rejects them; in that case they move to the lowest version it accepts, and the delivery says so.
2. **`video/package-lock.json`**: generated with `npm install --package-lock-only --no-audit --no-fund` in `video/`, so no `node_modules` lands in the repo. Afterwards, `ws` must resolve to 8.23.0 or later and `zod` to at least 4.6.7.
3. **`VIDEO.md`, Commands**: `npm install --no-audit --no-fund` becomes `npm ci --no-audit --no-fund`. With `npm ci`, every work directory installs exactly what the lockfile pins, which is what makes the committed lockfile count. The `allowScripts`/esbuild gotcha line is rechecked against the new install and kept, changed or dropped to match what npm actually prints.
4. **Test** in `tests/check_present.py`, offline. It checks that `video/package-lock.json` exists, that its root `packages[""]` dependencies and devDependencies equal `package.json`'s, and that every package `package.json` names has a `node_modules/<name>` entry at that exact version. This covers the template's documented `npm ci` step, which fails on a lockfile out of step with its manifest; the test catches a future bump that forgets the lockfile.
5. **README**: the `check_present.py` sentence adds that it checks the video template's lockfile matches its `package.json`.

One commit, with a message in the repository's style. The builder requests a `push_branch` for it, and the kernel merges.

## Out of scope

- The Dependabot config and its 3-day cooldown (`config:update-tool`). That is a separate FIX line for a separate task.
- The Remotion licence note for teams over 3 people. It is already in `VIDEO.md`, and no code change fixes it.
- Other template changes, such as visuals or the TTS pipeline.

## Tests and verification

- `python3 tests/check_present.py` passes. As a negative check, the new assertion fails when `package.json` is set back to 4.0.535 without regenerating the lockfile (done in a scratch copy, not committed).
- The other suites still pass: `python3 tests/check_skills.py` and `sh tests/check_install.sh`.
- `npm audit` run on the lockfile in `video/` (it reads the lockfile and needs no `node_modules`) reports 0 vulnerabilities, and `npm ls ws zod` in the scratch copy shows the fixed versions.
- A real render, in a scratch directory outside the repo, following `VIDEO.md` as written: copy the template, write a two-scene `scenes.json` with made-up text, run `tts.py` (Kokoro or `say`, whichever is present), then `npm ci` and `npx remotion render`. Then the `VIDEO.md` Done checks: the `ffprobe` duration equals the sum of the scene lengths, `mean_volume` is above -60 dB, and frame 0 shows the first title. This proves the 14-release jump did not break the template's components or `calculateMetadata`.

## Stakes

A shared template that every Yudame video render installs from: a bad bump breaks video renders until it is reverted, and nothing is stored or sent. Reversible by a revert.

Critique rounds: 0. Review rounds: 0.

No governance is added. The new assertion tests the template's documented install step (`npm ci` against a committed lockfile); it is not a gate.
