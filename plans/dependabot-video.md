# Plan: Dependabot for the present skill's video template, security updates only, 3-day cooldown

## Request

Weekly dependency review of this repository, 2026-12-09, finding `config:update-tool`: no update tool is configured (no `.github/dependabot.yml`, no Renovate), so nothing tells us when the video template's npm packages (`plugins/yudame/skills/present/video/package.json`: Remotion, React, TypeScript) need a security fix, and the review's 3-day release cooldown check (D8) stays open. The review's suggested fix: Dependabot for npm in that directory, security updates only, 3-day cooldown, because this repository lands by push to `main`, not by a stream of pull requests.

How this repository lands work: by push to `main` (recent commits `829331e`, `3318ea6`, `aaae58f` landed without a PR; earlier ones went through PRs #12–#16). It has no CLAUDE.md or CONTRIBUTING. The repository is public, so nothing here names a client.

## What gets built

- **`.github/dependabot.yml`** (new), version 2, one entry:
  - `package-ecosystem: npm`, `directory: /plugins/yudame/skills/present/video`, `schedule.interval: weekly`.
  - `open-pull-requests-limit: 0`: no routine version-bump PRs. Dependabot security update PRs are not counted against this limit and still open, so the only PRs this file can cause are fixes for a known vulnerability.
  - `cooldown.default-days: 3`: a new release is not proposed until it is three days old. GitHub applies cooldown to version updates, not security updates, so today it is dormant; it is set so that if version updates are ever turned on (raise the limit), they wait three days, which is what D8 asks.
- **README**, Layout section: one sentence that Dependabot watches the video template's npm packages for security fixes only, and that security PRs need the repository's Dependabot alerts and security updates settings on.

## Out of scope

- Upgrading Remotion and committing the template's `package-lock.json`: the sibling fix for `vuln:GHSA-37g9-w4hg-h9qr`, `vuln:GHSA-mrhx-c7xc-m3w5` and `config:npm-lockfile` (task c69c9d30dd37). Without that lockfile Dependabot sees only the direct pins in `package.json`, not transitive packages such as `ws` and `zod`; once it lands, Dependabot sees both. Not duplicated here.
- Python (the voice script's dependencies): no manifest Dependabot reads (`requirements.txt` or `pyproject.toml`) exists, so there is nothing to point it at.
- GitHub Actions: the repository has no workflows.
- Turning on the repository's Dependabot alerts and security updates settings: needs repository admin. The settings read returned 404 for this account, so whether they are on is unknown; the delivery says so.

## Governance

Does this add a check, gate, hook, validator, review round or approval step? No. Dependabot opens a pull request when a vulnerability has a fix; it blocks nothing, and merging stays as it is. No grant is needed.

## Tests

- The file parses as YAML, and validates against the published Dependabot v2 schema (SchemaStore `dependabot-2.0.json`), so GitHub will accept the `cooldown` and `open-pull-requests-limit` keys.
- The `directory` exists and holds `package.json`.
- `python3 tests/check_skills.py` and `sh tests/check_install.sh` still pass (nothing they read changes; run as a regression check).
- No new test file: the config is data GitHub reads, and the schema check above is the evidence it is well-formed. After merge, GitHub's Insights → Dependency graph → Dependabot tab shows whether it parsed; that needs repository admin to view, and is named in the delivery as not verified if this account cannot.

## Stakes

A config file GitHub reads; a mistake at worst means no Dependabot PRs or a parse error shown on GitHub, undone by a revert. Critique rounds: 0. Review rounds: 0.

## Tech debt

None added.
