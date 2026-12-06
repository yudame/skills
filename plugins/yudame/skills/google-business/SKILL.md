---
name: google-business
description: "Read and update a business's Google Maps listing: its details, hours, rating and reviews, and how they compare with nearby competitors; and, for a listing the signed-in Google account manages, change its hours, description, categories, website, phone, posts or review replies, shown as a before-and-after diff and sent only when the user confirms. Use for 'check our Google listing', 'how do our reviews compare', 'what do people say about us on Google', 'update our hours on Google', or 'reply to that review'. Not for building lead lists or scraping many businesses, and not for advice on what to change in the marketing (marketing-council)."
---

# Google business listing

Goal: someone asks about their business on Google Maps and gets the facts as Google shows them today (listing, rating, reviews, where they stand against the businesses around them), and, when they want a change, sees exactly what will change on the live listing before anything is sent.

Everything runs through `gmaps.py` in this skill's directory (Python 3, no packages). Run it with the full path; `--json` on any command prints Google's response instead of the summary.

## Setup

Reading and updating use different Google access; [references/setup.md](references/setup.md) has the steps for each.

- **Reading** needs a Places API (New) key, from `GOOGLE_MAPS_API_KEY` or the macOS Keychain item `google-maps-api-key`.
- **Updating** needs Google's approval of the Cloud project for the Business Profile APIs and a sign-in as an owner or manager of the listing with the `business.manage` scope; the token comes from `GBP_ACCESS_TOKEN` or `gcloud auth application-default print-access-token`.

Never print, paste or commit the key or token. When a command fails, `gmaps.py` says which access is missing (no key, API not enabled, project not approved, account doesn't manage the listing); pass that on with the setup step, don't retry.

## Reading

```bash
gmaps.py find "Business name, town"           # candidates: place id, name, address, type
gmaps.py place PLACE_ID                       # details, hours, rating, up to 5 recent reviews
gmaps.py compare PLACE_ID --max 5             # the business ranked among nearby businesses of its type
```

- Confirm the right business from `find` (name and address) before going on; ask if two candidates fit.
- `compare` searches around the listing's location for its primary type (`--type` to override, `--radius` in metres, default 1500, `--max` at most 10). It ranks by rating, then review count, and gives the business's position. Google chooses which nearby businesses come back, by popularity, so say "among the N Google returned", not "in the area".
- Google's reviews are the five it chooses as most relevant, not all of them, and the rating is over every review. Say so when quoting them.
- Report a short answer to what was asked, then the facts, each marked `observed, Google Maps, <date>`. Gaps worth naming: missing hours, no website, few photos, a rating or review count well below the competitors', recent reviews with a shared complaint, reviews with no reply (the owner's view only, through `gbp reviews`).

## Updating

Only for a listing the signed-in account manages. Every change follows the same steps:

1. **Find it.** `gmaps.py gbp accounts`, then `gbp locations ACCOUNT` for the location id; `gbp show LOCATION` for the live values.
2. **Diff.** `gmaps.py gbp diff LOCATION` with the changes, which writes `change.json` and has Google validate it without writing:
   - `--hours-file F`: one line per open day, `MON 09:00-17:00`, two spans as `MON 09:00-12:00, 13:00-17:00`, `SUN closed`; days not listed are closed; a close before the open runs past midnight. The file replaces all regular hours.
   - `--description-file F` (up to 750 characters, no links or offers by Google's rules), `--phone`, `--website`.
   - `--primary-category` / `--additional-categories`: category ids (`categories/gcid:...`), found with `gbp categories "words" --region XX`. Setting either replaces the whole category list; the one not given keeps its live value.
3. **Show the diff** to the user as printed: each field, before and after.
4. **Send only on their confirmation in this turn**: `gmaps.py gbp apply change.json --confirm`. Without `--confirm` it prints the diff and sends nothing. A confirmation from an earlier turn, or for a different diff, does not count; if the request changed, diff again.
5. It re-reads the listing after sending. Google can hold an edit for review before it shows; when the re-read still shows the old value, say the edit is waiting on Google, not that it failed.

Review replies and posts work the same way, printing what would be sent until `--confirm`:

```bash
gmaps.py gbp reviews ACCOUNT LOCATION
gmaps.py gbp reply ACCOUNT LOCATION REVIEW_ID --text-file reply.txt [--confirm]
gmaps.py gbp post ACCOUNT LOCATION --text-file post.txt [--url https://...] [--confirm]
```

Draft replies and posts through the writing skill, and the de-slop skill for posts: thank by name where it fits, answer the specific complaint, no promises the business can't keep, no review incentives.

## What it costs

Places API (New), Google's list price in December 2026: a `place` lookup with reviews is about $0.025, a `compare` search about $0.035 plus one `place`; around 1,000 of each are free a month. A one-off check stays in the free tier; don't loop it over many businesses. The Business Profile APIs have no charge.

## Not for

Lead lists, bulk scraping or exporting other businesses' data (it reads at most 10 competitors, for comparison); asking for, buying, filtering or gating reviews; editing a listing the user does not manage; photos and verification (do those in Business Profile on Google).

## With the marketing council

When a marketing ask is about a business with a physical location, the marketing council runs `place` and `compare` for local evidence and lists the results as observed facts with the date. Without a key, the council goes on with those facts marked assumed and names the setup step.
