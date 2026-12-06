# Plan: google-business skill in the yudame plugin

## Request

Tom, 2026-12-03 11:51 UTC, team chat (marketing-council thread): "Let's also add a Google Maps reading and business info updating skill to the marketing skill stack."

Reading built on: one skill that (a) reads a business's Google Maps presence (listing facts, rating, reviews) and the same for nearby competitors, and (b) updates the business's own Google Business Profile (hours, description, categories, website, phone, posts, review replies) for listings the signed-in Google account manages. Not lead lists or bulk scraping.

## Access (checked 2026-12-03, rechecked 2026-12-06)

- Reading: none. The Google key on the build Mac (`GOOGLE_API_KEY`, the Gemini key) gets 403 `ACCESS_DENIED` from `places.googleapis.com`. gcloud as the Valor account needs an interactive re-login, so a task cannot enable the API or mint a key. No Maps key in the Keychain or the shared vault.
- Updating: none. The `gws` sign-in has no `business.manage` scope; approval for the Business Profile APIs is unknown (an unapproved project shows 0 QPM).
- Asked in the thread 3 Dec, reminded 5 Dec, no answer. Going ahead on the stated defaults: build both halves, test against recorded API responses, apply for nothing on anyone's behalf, and put the exact steps in the report.

Cost (Google's pricing page, Dec 2026): Place Details with reviews is the Enterprise + Atmosphere SKU, $25 / 1,000, 1,000 free a month; Text/Nearby Search with ratings $35 / 1,000 (Enterprise), $40 with reviews, 1,000 free. One "how do our reviews compare" run is one search plus up to six details calls.

## What gets built

`plugins/yudame/skills/google-business/`:

- `SKILL.md`, in this plugin's style (goal line first, other skills named in plain words).
  - Description (trigger): "Read and update a business's Google Maps listing: its details, hours, rating and reviews, and how they compare with nearby competitors; and, for a listing the signed-in Google account manages, change its hours, description, categories, website, phone, posts or review replies, shown as a before-and-after diff and sent only on the user's confirmation. Use for 'check our Google listing', 'how do our reviews compare', 'what do people say about us on Google', 'update our hours on Google', or 'reply to that review'. Not for building lead lists or scraping many businesses, and not for marketing advice on what to change (marketing-council)."
  - Sections: Goal; Setup (the key, the OAuth sign-in, both with the exact steps); Reading (find, details, reviews, competitors; output as a short summary plus a facts list tagged `observed` with the date and source "Google Maps"); Updating (load live, diff, confirm, send, re-read to show the result); What it costs; What it is not for (lead lists, more than a handful of competitors, fake or incentivised reviews, review gating); Use by the marketing council.
- `gmaps.py`, stdlib only, Python 3, one file, two halves:
  - Read: `find "<name, town>"` (Text Search, one result id), `place <id>` (Place Details with reviews), `compare <id> [--radius M] [--max N≤10] [--type T]` (the business plus Nearby Search of its primary type, ranked by rating and review count, with the business's position). Field masks kept to what the output uses. `--json` prints raw-ish JSON; default prints a short readable block.
  - Key: `GOOGLE_MAPS_API_KEY` env, else macOS Keychain item `google-maps-api-key` (`security find-generic-password -s google-maps-api-key -w`). Never printed; errors name which source was tried, not the value. A 403 says plainly that the key lacks Places API (New) and what to do.
  - Update: `gbp accounts`, `gbp locations <account>`, `gbp show <location>`, `gbp diff <location> --set field=value ... | --hours-file F | --description-file F`, `gbp apply <location> <change-file> --confirm`, `gbp reply <account/location/review> --text-file F [--confirm]`, `gbp post <location> --text-file F [--url U] [--confirm]`, `gbp reviews <location>` (v4 list).
    - Business Information API v1 `locations.get` / `locations.patch` with `updateMask` built from only the changed fields; v4 `reviews.list`, `reviews/{id}/reply` PUT, `localPosts` POST.
    - Token: `GBP_ACCESS_TOKEN` env (from `gcloud auth print-access-token` or `gws` once it holds `business.manage`); the script never stores it.
    - `diff` and every command without `--confirm` prints the before/after and the exact request, and sends nothing. `--confirm` sends the request and re-reads the listing to show the result. That is the requested behaviour (shown as a diff, sent only on the user's confirm in that turn); no other check is added.
  - HTTP through one `urlopen` function the tests replace, as `check_ask.py` does.
- `references/setup.md`: the two access steps in full, for the report and for any user:
  1. Places key: someone with Owner on a billed Yudame Cloud project enables "Places API (New)", creates an API key restricted to that API, stores it in 1Password "Yudame Secrets" as "Google Maps Places API key", and on each Mac `security add-generic-password -s google-maps-api-key -a "$USER" -w` (or sets `GOOGLE_MAPS_API_KEY`).
  2. Business Profile: an owner or manager of a verified listing active 60+ days with a website applies at the GBP API contact form ("Application for Basic API Access") with the Cloud project number; after approval, enable My Business Account Management, Business Information and the Google My Business (v4) APIs, and sign in with the `https://www.googleapis.com/auth/business.manage` scope as a manager of the listing.

Marketing-council link: one line in `marketing-council/SKILL.md` "Before starting" step 3: when the ask is about a business with a physical location, run the google-business skill's read (listing and competitor compare) and put its results on the facts list as observed, dated. No other change to the council.

`tests/check_google_business.py`, no network or key, with recorded responses (made-up businesses, shapes from Google's reference docs):
- find/place/compare parse a recorded Text Search, Details and Nearby response into the summary; compare ranks by rating then review count and places the business correctly, including when it is missing from the nearby results and when a competitor has no rating.
- The request sends the field mask and the key header, and the key never appears in stdout or stderr, including on a 403 error.
- Key lookup: env wins; else the Keychain command is called; neither present gives the setup message, exit non-zero.
- `diff` builds `updateMask` from only changed fields (hours, description, phone, website, categories) and sends no request; `apply` without `--confirm` sends nothing; `apply --confirm` sends one PATCH with that mask.
- `reply` and `post` without `--confirm` send nothing; with it, one PUT / POST to the right v4 path with the text.
- 0-QPM / 403 from the Business Profile API is reported as "this project is not approved for the Business Profile APIs" with the setup pointer.
- SKILL.md description names the plain asks and excludes lead lists; `check_skills.py` covers frontmatter.

README: the skill in the yudame "What's here" Marketing line, its needs in the plugin table (a Maps key for reading; Business Profile API approval for updating), the new test in the test line. Marketplace description gains "Google listing". `check_council.py` still passes with the one added council line.

## Out of scope

Lead lists, bulk scraping, more than 10 competitors per run, photo upload, verification flows, multi-location bulk edits, review sentiment models, requesting any Google access on anyone's behalf, any write to a real listing during build.

## Run on a public business

Not possible without a key. After the build, `gmaps.py find "<public business>"` is run once to show it fails with the setup message, not a stack trace; the live read stays unverified and the report says so.

## Stakes

A public skill whose update half can change a real business's Google listing; the confirm-and-recheck flow keeps that from happening unasked, and the code is a revert away. One review round, no critique round.
