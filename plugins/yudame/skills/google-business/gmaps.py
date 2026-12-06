#!/usr/bin/env python3
"""Read a business's Google Maps listing and compare it with nearby competitors
(Places API (New)), and update a listing the signed-in account manages (Business
Profile APIs). Standard library only.

Reading needs a Places API (New) key: GOOGLE_MAPS_API_KEY, else the macOS
Keychain item `google-maps-api-key`. Updating needs an OAuth access token with
the business.manage scope: GBP_ACCESS_TOKEN, else
`gcloud auth application-default print-access-token`. Neither is ever printed.

    gmaps.py find "Business name, town"
    gmaps.py place PLACE_ID
    gmaps.py compare PLACE_ID [--radius 1500] [--max 5] [--type TYPE]

    gmaps.py gbp accounts
    gmaps.py gbp locations ACCOUNT
    gmaps.py gbp show LOCATION
    gmaps.py gbp categories "bakery" --region TH
    gmaps.py gbp diff LOCATION [--phone P] [--website U] [--description-file F]
                     [--hours-file F] [--primary-category C] [--additional-categories C,C]
                     [--out change.json]
    gmaps.py gbp apply change.json [--confirm]
    gmaps.py gbp reviews ACCOUNT LOCATION
    gmaps.py gbp reply ACCOUNT LOCATION REVIEW --text-file F [--confirm]
    gmaps.py gbp post ACCOUNT LOCATION --text-file F [--url U] [--confirm]

Nothing is sent to a listing without --confirm. See references/setup.md.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

PLACES = "https://places.googleapis.com/v1"
ACCOUNTS = "https://mybusinessaccountmanagement.googleapis.com/v1"
INFO = "https://mybusinessbusinessinformation.googleapis.com/v1"
V4 = "https://mybusiness.googleapis.com/v4"
SETUP = "See references/setup.md in the google-business skill."

FIND_MASK = "places.id,places.displayName,places.formattedAddress,places.primaryType"
PLACE_MASK = ",".join([
    "id", "displayName", "formattedAddress", "primaryType", "primaryTypeDisplayName",
    "nationalPhoneNumber", "websiteUri", "regularOpeningHours", "businessStatus",
    "rating", "userRatingCount", "reviews", "photos", "googleMapsUri", "location",
])
NEARBY_MASK = ",".join("places." + f for f in [
    "id", "displayName", "formattedAddress", "primaryType", "rating", "userRatingCount",
])
# Business Information API v1 requires readMask on every read.
READ_MASK = "name,title,phoneNumbers,categories,websiteUri,regularHours,profile,storefrontAddress"
DAYS = ["MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY", "SUNDAY"]


class Fail(Exception):
    pass


def today() -> str:
    return datetime.date.today().isoformat()


def http(method: str, url: str, headers: dict, body=None):
    """One HTTP request; returns (status, parsed JSON). Tests replace this."""
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read()
            return r.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, {"error": {"message": raw.decode(errors="replace")[:300]}}


def run(cmd: list) -> str:
    """Run a command, return stdout or '' on failure. Tests replace this."""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return r.stdout.strip() if r.returncode == 0 else ""


# ---------- secrets ----------

def maps_key() -> str:
    key = os.environ.get("GOOGLE_MAPS_API_KEY") or run(
        ["security", "find-generic-password", "-s", "google-maps-api-key", "-w"])
    if not key:
        raise Fail("No Places API key: GOOGLE_MAPS_API_KEY is unset and the Keychain has "
                   "no 'google-maps-api-key' item. " + SETUP)
    return key


def gbp_token() -> str:
    tok = os.environ.get("GBP_ACCESS_TOKEN") or run(
        ["gcloud", "auth", "application-default", "print-access-token"])
    if not tok:
        raise Fail("No Business Profile access token: GBP_ACCESS_TOKEN is unset and "
                   "gcloud application-default credentials gave none. " + SETUP)
    return tok


def redact(text: str, *secrets: str) -> str:
    for s in secrets:
        if s:
            text = text.replace(s, "[redacted]")
    return text


# ---------- errors ----------

def explain(status: int, payload: dict, api: str) -> str:
    err = payload.get("error", {}) if isinstance(payload, dict) else {}
    msg = err.get("message", "")
    details = err.get("details", []) or []
    reasons = {d.get("reason") for d in details if isinstance(d, dict)}
    blob = json.dumps(details)
    if status == 429:
        zero = '"quota_limit_value": "0"' in blob or "limit: 0" in msg or "Limit: 0" in msg
        if zero and api == "gbp":
            return ("This Cloud project is not approved for the Business Profile APIs "
                    "(its quota is 0 requests a minute). An owner or manager of a verified "
                    "listing must apply with this project's number. " + SETUP)
        return "Google is rate-limiting this project; wait a minute and retry. (" + msg + ")"
    if status == 403 and "SERVICE_DISABLED" in reasons:
        name = "Places API (New)" if api == "places" else "the Business Profile API it names"
        return f"{name} is not enabled on the Cloud project. {SETUP} ({msg})"
    if status == 403 and api == "places":
        return ("The key was refused for Places API (New): it is not enabled for this key "
                "or its project has no billing. " + SETUP)
    if status == 403:
        return ("Access denied: the token lacks the business.manage scope, or the signed-in "
                "account does not manage this listing. " + SETUP + " (" + msg + ")")
    if status == 401:
        return "The access token is expired or invalid; sign in again. " + SETUP
    return f"Google returned {status}: {msg}"


def call(method, url, headers, body=None, api="places", secret=""):
    status, payload = http(method, url, headers, body)
    if status >= 400:
        raise Fail(redact(explain(status, payload, api), secret))
    return payload


# ---------- reading (Places API (New)) ----------

def places(method, path, mask, body=None):
    key = maps_key()
    headers = {"X-Goog-Api-Key": key, "X-Goog-FieldMask": mask}
    return call(method, f"{PLACES}/{path}", headers, body, "places", key)


def find(query: str) -> list:
    return places("POST", "places:searchText", FIND_MASK,
                  {"textQuery": query, "pageSize": 5}).get("places", [])


def place(place_id: str) -> dict:
    pid = place_id.removeprefix("places/")
    return places("GET", f"places/{urllib.parse.quote(pid)}", PLACE_MASK)


def nearby(center: dict, ptype: str, radius: float, count: int) -> list:
    body = {
        "includedTypes": [ptype],
        "maxResultCount": min(count, 20),
        "rankPreference": "POPULARITY",
        "locationRestriction": {"circle": {"center": center, "radius": radius}},
    }
    return places("POST", "places:searchNearby", NEARBY_MASK, body).get("places", [])


def name_of(p: dict) -> str:
    return (p.get("displayName") or {}).get("text", "?")


def rank(own: dict, others: list) -> list:
    """Own place plus competitors, best first: rating, then review count; unrated last."""
    rows = [own] + [p for p in others if p.get("id") != own.get("id")]
    return sorted(rows, key=lambda p: (p.get("rating") is None,
                                       -(p.get("rating") or 0),
                                       -(p.get("userRatingCount") or 0)))


def compare(place_id: str, radius: float, maximum: int, ptype: str | None) -> dict:
    own = place(place_id)
    ptype = ptype or own.get("primaryType")
    if not ptype or not own.get("location"):
        raise Fail("The listing has no primary type or location to search around; pass --type.")
    maximum = max(1, min(maximum, 10))
    others = [p for p in nearby(own["location"], ptype, radius, maximum + 1)
              if p.get("id") != own.get("id")][:maximum]
    rows = rank(own, others)
    return {"own": own, "type": ptype, "radius": radius, "ranked": rows,
            "position": rows.index(own) + 1}


def fmt_place(p: dict) -> str:
    hours = (p.get("regularOpeningHours") or {}).get("weekdayDescriptions") or []
    lines = [
        f"{name_of(p)} ({p.get('primaryTypeDisplayName', {}).get('text') or p.get('primaryType', '?')})",
        f"  Address: {p.get('formattedAddress', '-')}",
        f"  Phone: {p.get('nationalPhoneNumber', '-')}   Website: {p.get('websiteUri', '-')}",
        f"  Status: {p.get('businessStatus', '-')}",
        f"  Rating: {p.get('rating', '-')} from {p.get('userRatingCount', 0)} reviews",
        f"  Photos: {len(p.get('photos') or [])} returned (Google returns at most 10)",
        f"  Maps: {p.get('googleMapsUri', '-')}",
        "  Hours: " + ("; ".join(hours) if hours else "not listed"),
    ]
    for r in p.get("reviews") or []:
        text = ((r.get("text") or r.get("originalText") or {}).get("text") or "").replace("\n", " ")
        who = (r.get("authorAttribution") or {}).get("displayName", "?")
        lines.append(f"  Review {r.get('rating', '?')}/5, {r.get('relativePublishTimeDescription', '')}, "
                     f"{who}: {text[:240]}")
    lines.append(f"  (observed on Google Maps, {today()})")
    return "\n".join(lines)


def fmt_compare(c: dict) -> str:
    lines = [f"{name_of(c['own'])}: position {c['position']} of {len(c['ranked'])} "
             f"'{c['type']}' listings within {int(c['radius'])} m, by rating then review count"]
    for i, p in enumerate(c["ranked"], 1):
        mark = "  <- this business" if p is c["own"] else ""
        lines.append(f"  {i}. {name_of(p)}: {p.get('rating', 'no rating')} "
                     f"({p.get('userRatingCount', 0)} reviews){mark}")
    lines.append(f"  (observed on Google Maps, {today()}; Google picks nearby results by popularity)")
    return "\n".join(lines)


# ---------- updating (Business Profile APIs) ----------

def gbp(method, url, body=None):
    tok = gbp_token()
    headers = {"Authorization": f"Bearer {tok}"}
    if os.environ.get("GBP_QUOTA_PROJECT"):
        headers["x-goog-user-project"] = os.environ["GBP_QUOTA_PROJECT"]
    return call(method, url, headers, body, "gbp", tok)


def loc_name(loc: str) -> str:
    return loc if loc.startswith("locations/") else f"locations/{loc}"


def loc_id(loc: str) -> str:
    return loc.rsplit("/", 1)[-1]


def acct_id(acct: str) -> str:
    return acct.rsplit("/", 1)[-1]


def v4_location(acct: str, loc: str) -> str:
    return f"{V4}/accounts/{acct_id(acct)}/locations/{loc_id(loc)}"


def get_location(loc: str) -> dict:
    q = urllib.parse.urlencode({"readMask": READ_MASK})
    return gbp("GET", f"{INFO}/{loc_name(loc)}?{q}")


def parse_time(t: str) -> dict:
    h, _, m = t.strip().partition(":")
    out = {"hours": int(h)}
    if m and int(m):
        out["minutes"] = int(m)
    return out


def parse_hours(text: str) -> dict:
    """Lines like 'MON 09:00-17:00, 18:00-22:00' or 'SUN closed'. Days not listed are
    closed. A close earlier than the open runs past midnight into the next day."""
    periods = []
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        day_word, _, spans = line.partition(" ")
        day = next((d for d in DAYS if d.startswith(day_word.upper()[:3])), None)
        if not day or len(day_word) < 3:
            raise Fail(f"Hours line '{raw}': start with a day, e.g. 'MON 09:00-17:00'.")
        if spans.strip().lower() == "closed":
            continue
        for span in spans.split(","):
            o, sep, c = span.strip().partition("-")
            if not sep:
                raise Fail(f"Hours line '{raw}': each span is HH:MM-HH:MM.")
            ot, ct = parse_time(o), parse_time(c)
            later = (ct["hours"], ct.get("minutes", 0)) <= (ot["hours"], ot.get("minutes", 0))
            close_day = DAYS[(DAYS.index(day) + 1) % 7] if later and ct["hours"] != 24 else day
            periods.append({"openDay": day, "openTime": ot, "closeDay": close_day, "closeTime": ct})
    return {"periods": periods}


def wanted(args, live: dict) -> dict:
    """The fields the user asked to change, in Location's own shape."""
    new = {}
    if args.phone is not None:
        new["phoneNumbers"] = dict(live.get("phoneNumbers") or {}, primaryPhone=args.phone)
    if args.website is not None:
        new["websiteUri"] = args.website
    if args.description_file:
        with open(args.description_file, encoding="utf-8") as f:
            new["profile"] = {"description": f.read().strip()}
    if args.hours_file:
        with open(args.hours_file, encoding="utf-8") as f:
            new["regularHours"] = parse_hours(f.read())
    if args.primary_category or args.additional_categories is not None:
        cats = live.get("categories") or {}
        primary = args.primary_category or (cats.get("primaryCategory") or {}).get("name")
        extra = ([{"name": c.strip()} for c in args.additional_categories.split(",") if c.strip()]
                 if args.additional_categories is not None
                 else [{"name": c.get("name")} for c in cats.get("additionalCategories") or []])
        for c in [primary] + [e["name"] for e in extra]:
            if c and not c.startswith("categories/gcid:"):
                raise Fail(f"Category '{c}' is not a category id; find it with "
                           "'gbp categories \"<words>\" --region XX' (ids look like categories/gcid:bakery).")
        new["categories"] = {"primaryCategory": {"name": primary}, "additionalCategories": extra}
    return new


MASK_PATHS = {
    "phoneNumbers": "phoneNumbers.primaryPhone",
    "websiteUri": "websiteUri",
    "profile": "profile.description",
    "regularHours": "regularHours",
    "categories": "categories",  # replaces primary and additional together
}


def comparable(field: str, value):
    if field == "phoneNumbers":
        return (value or {}).get("primaryPhone")
    if field == "profile":
        return (value or {}).get("description")
    if field == "categories":
        v = value or {}
        return ((v.get("primaryCategory") or {}).get("name"),
                [c.get("name") for c in v.get("additionalCategories") or []])
    return value


def make_change(loc: str, live: dict, new: dict) -> dict:
    changed = [f for f in new if comparable(f, new[f]) != comparable(f, live.get(f))]
    return {
        "location": loc_name(loc),
        "updateMask": ",".join(MASK_PATHS[f] for f in changed),
        "before": {f: live.get(f) for f in changed},
        "after": {f: new[f] for f in changed},
    }


def show_value(field: str, value) -> str:
    if field == "regularHours":
        ps = (value or {}).get("periods") or []
        if not ps:
            return "(none)"
        def t(x):
            return f"{x.get('hours', 0):02d}:{x.get('minutes', 0):02d}"
        return "; ".join(f"{p['openDay'][:3]} {t(p.get('openTime', {}))}-"
                         f"{'' if p.get('closeDay') == p['openDay'] else p.get('closeDay', '')[:3] + ' '}"
                         f"{t(p.get('closeTime', {}))}" for p in ps)
    c = comparable(field, value)
    return json.dumps(c, ensure_ascii=False) if not isinstance(c, str) else c


def fmt_change(ch: dict) -> str:
    if not ch["updateMask"]:
        return f"{ch['location']}: nothing to change; the live listing already matches."
    lines = [f"Change to {ch['location']} (updateMask={ch['updateMask']}):"]
    for f in ch["after"]:
        lines.append(f"  {MASK_PATHS[f]}")
        lines.append(f"    - before: {show_value(f, ch['before'].get(f))}")
        lines.append(f"    + after:  {show_value(f, ch['after'][f])}")
    return "\n".join(lines)


def patch_url(ch: dict, validate: bool) -> str:
    q = {"updateMask": ch["updateMask"]}
    if validate:
        q["validateOnly"] = "true"
    return f"{INFO}/{ch['location']}?{urllib.parse.urlencode(q)}"


def diff(args) -> dict:
    live = get_location(args.location)
    ch = make_change(args.location, live, wanted(args, live))
    if ch["updateMask"]:
        gbp("PATCH", patch_url(ch, validate=True), ch["after"])  # Google checks it, writes nothing
    return ch


def apply(change: dict, confirm: bool) -> str:
    out = [fmt_change(change)]
    if not change["updateMask"]:
        return out[0]
    if not confirm:
        out.append("Not sent. Show this to the user; send only when they confirm, with --confirm.")
        return "\n".join(out)
    gbp("PATCH", patch_url(change, validate=False), change["after"])
    after = get_location(change["location"])
    pending = [f for f in change["after"]
               if comparable(f, after.get(f)) != comparable(f, change["after"][f])]
    if pending:
        out.append("Sent. Google has not shown " + ", ".join(MASK_PATHS[f] for f in pending) +
                   " yet: edits can wait in Google's review before they appear. Check again later.")
    else:
        out.append("Sent. The live listing now shows the new values.")
    return "\n".join(out)


def reply(acct, loc, review, text, confirm) -> str:
    rid = review.rsplit("/", 1)[-1]
    url = f"{v4_location(acct, loc)}/reviews/{rid}/reply"
    body = {"comment": text}
    head = f"Reply to review {rid} on {loc_name(loc)}:\n  {text}"
    if not confirm:
        return head + "\nNot sent. Send only when the user confirms, with --confirm."
    gbp("PUT", url, body)
    return head + "\nSent."


def post(acct, loc, text, url_, confirm) -> str:
    url = f"{v4_location(acct, loc)}/localPosts"
    body = {"languageCode": "en", "summary": text, "topicType": "STANDARD"}
    if url_:
        body["callToAction"] = {"actionType": "LEARN_MORE", "url": url_}
    head = f"Post on {loc_name(loc)}:\n  {text}" + (f"\n  Button: Learn more -> {url_}" if url_ else "")
    if not confirm:
        return head + "\nNot sent. Send only when the user confirms, with --confirm."
    gbp("POST", url, body)
    return head + "\nSent."


# ---------- command line ----------

def read_text(path: str) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read().strip()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="gmaps.py", description=__doc__.split("\n\n")[0])
    ap.add_argument("--json", action="store_true", help="print the raw JSON")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("find"); s.add_argument("query")
    s = sub.add_parser("place"); s.add_argument("place_id")
    s = sub.add_parser("compare"); s.add_argument("place_id")
    s.add_argument("--radius", type=float, default=1500.0)
    s.add_argument("--max", type=int, default=5)
    s.add_argument("--type")
    g = sub.add_parser("gbp").add_subparsers(dest="gcmd", required=True)
    g.add_parser("accounts")
    s = g.add_parser("locations"); s.add_argument("account")
    s = g.add_parser("show"); s.add_argument("location")
    s = g.add_parser("categories"); s.add_argument("words")
    s.add_argument("--region", required=True); s.add_argument("--lang", default="en")
    s = g.add_parser("diff"); s.add_argument("location")
    s.add_argument("--phone"); s.add_argument("--website")
    s.add_argument("--description-file"); s.add_argument("--hours-file")
    s.add_argument("--primary-category"); s.add_argument("--additional-categories")
    s.add_argument("--out", default="change.json")
    s = g.add_parser("apply"); s.add_argument("change_file"); s.add_argument("--confirm", action="store_true")
    s = g.add_parser("reviews"); s.add_argument("account"); s.add_argument("location")
    s = g.add_parser("reply"); s.add_argument("account"); s.add_argument("location"); s.add_argument("review")
    s.add_argument("--text-file", required=True); s.add_argument("--confirm", action="store_true")
    s = g.add_parser("post"); s.add_argument("account"); s.add_argument("location")
    s.add_argument("--text-file", required=True); s.add_argument("--url")
    s.add_argument("--confirm", action="store_true")
    a = ap.parse_args(argv)

    def show(obj, text):
        print(json.dumps(obj, indent=2, ensure_ascii=False) if a.json else text)

    try:
        if a.cmd == "find":
            r = find(a.query)
            show(r, "\n".join(f"{p['id']}  {name_of(p)}, {p.get('formattedAddress', '')} "
                              f"[{p.get('primaryType', '?')}]" for p in r) or "No match.")
        elif a.cmd == "place":
            p = place(a.place_id); show(p, fmt_place(p))
        elif a.cmd == "compare":
            c = compare(a.place_id, a.radius, a.max, a.type)
            show({k: v for k, v in c.items()}, fmt_compare(c))
        elif a.gcmd == "accounts":
            r = gbp("GET", f"{ACCOUNTS}/accounts")
            show(r, "\n".join(f"{x['name']}  {x.get('accountName', '')} [{x.get('type', '')}]"
                              for x in r.get("accounts", [])) or "No accounts.")
        elif a.gcmd == "locations":
            q = urllib.parse.urlencode({"readMask": READ_MASK, "pageSize": 100})
            r = gbp("GET", f"{INFO}/accounts/{acct_id(a.account)}/locations?{q}")
            show(r, "\n".join(f"{x['name']}  {x.get('title', '')}" for x in r.get("locations", []))
                 or "No locations.")
        elif a.gcmd == "show":
            r = get_location(a.location)
            show(r, "\n".join(f"{MASK_PATHS.get(k, k)}: {show_value(k, v)}" for k, v in r.items()))
        elif a.gcmd == "categories":
            q = urllib.parse.urlencode({"regionCode": a.region, "languageCode": a.lang,
                                        "filter": f"displayName={a.words}", "view": "BASIC"})
            r = gbp("GET", f"{INFO}/categories?{q}")
            show(r, "\n".join(f"{c['name']}  {c.get('displayName', '')}"
                              for c in r.get("categories", [])) or "No categories.")
        elif a.gcmd == "diff":
            ch = diff(a)
            with open(a.out, "w", encoding="utf-8") as f:
                json.dump(ch, f, indent=2, ensure_ascii=False)
            print(fmt_change(ch))
            if ch["updateMask"]:
                print(f"Google accepted it as valid (nothing written). Saved to {a.out}; "
                      f"after the user confirms: gmaps.py gbp apply {a.out} --confirm")
        elif a.gcmd == "apply":
            with open(a.change_file, encoding="utf-8") as f:
                print(apply(json.load(f), a.confirm))
        elif a.gcmd == "reviews":
            r = gbp("GET", f"{v4_location(a.account, a.location)}/reviews")
            show(r, "\n".join(
                f"{x.get('reviewId', x.get('name', '?'))}  {x.get('starRating', '?')}  "
                f"{(x.get('reviewer') or {}).get('displayName', '?')}: {(x.get('comment') or '')[:200]}"
                + ("  [replied]" if x.get("reviewReply") else "")
                for x in r.get("reviews", [])) or "No reviews.")
        elif a.gcmd == "reply":
            print(reply(a.account, a.location, a.review, read_text(a.text_file), a.confirm))
        elif a.gcmd == "post":
            print(post(a.account, a.location, read_text(a.text_file), a.url, a.confirm))
    except Fail as e:
        print(f"gmaps.py: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
