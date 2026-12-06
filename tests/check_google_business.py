"""google-business/gmaps.py reads a listing, its reviews and nearby competitors from
Places API (New), and builds, shows and (only with --confirm) sends Business Profile
changes. A stand-in for the network plays Google, so no key, token or network is
needed. The recorded responses are made-up businesses in the shapes Google's
reference pages give (named on each fixture); real responses were not available
when this was written, so a field name wrong in both the code and a fixture would
pass here.

    python3 tests/check_google_business.py
"""

import importlib.util
import io
import json
import os
import sys
import tempfile
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "plugins/yudame/skills/google-business"
spec = importlib.util.spec_from_file_location("gmaps", SKILL / "gmaps.py")
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)

KEY = "AIzaTESTKEY-not-real-0123456789"
TOKEN = "ya29.TEST-token-not-real"

# Places API (New) Place resource:
# https://developers.google.com/maps/documentation/places/web-service/reference/rest/v1/places
OWN = {
    "id": "ChIJown", "displayName": {"text": "Bakery Example", "languageCode": "en"},
    "formattedAddress": "1 Example Rd, Town", "primaryType": "bakery",
    "primaryTypeDisplayName": {"text": "Bakery"}, "nationalPhoneNumber": "02 000 0000",
    "websiteUri": "https://bakery.example", "businessStatus": "OPERATIONAL",
    "rating": 4.4, "userRatingCount": 120, "googleMapsUri": "https://maps.google.com/?cid=1",
    "location": {"latitude": 13.7, "longitude": 100.5},
    "regularOpeningHours": {"weekdayDescriptions": ["Monday: 8:00 AM – 5:00 PM"]},
    "photos": [{"name": "places/ChIJown/photos/a"}, {"name": "places/ChIJown/photos/b"}],
    "reviews": [{"rating": 2, "relativePublishTimeDescription": "a week ago",
                 "text": {"text": "Slow service."}, "authorAttribution": {"displayName": "Pat"}}],
}
# places.searchNearby response:
# https://developers.google.com/maps/documentation/places/web-service/reference/rest/v1/places/searchNearby
NEARBY = {"places": [
    {"id": "ChIJa", "displayName": {"text": "A Bakery"}, "rating": 4.8, "userRatingCount": 40},
    {"id": "ChIJown", "displayName": {"text": "Bakery Example"}, "rating": 4.4, "userRatingCount": 120},
    {"id": "ChIJb", "displayName": {"text": "B Bakery"}, "rating": 4.4, "userRatingCount": 300},
    {"id": "ChIJc", "displayName": {"text": "C Bakery"}},
]}
# places.searchText response:
# https://developers.google.com/maps/documentation/places/web-service/reference/rest/v1/places/searchText
TEXT = {"places": [{"id": "ChIJown", "displayName": {"text": "Bakery Example"},
                    "formattedAddress": "1 Example Rd, Town", "primaryType": "bakery"}]}
# Business Information API Location:
# https://developers.google.com/my-business/reference/businessinformation/rest/v1/accounts.locations
LOCATION = {
    "name": "locations/77", "title": "Bakery Example",
    "phoneNumbers": {"primaryPhone": "02 000 0000", "additionalPhones": ["02 000 0001"]},
    "websiteUri": "https://bakery.example",
    "profile": {"description": "Bread since 2010."},
    "categories": {"primaryCategory": {"name": "categories/gcid:bakery", "displayName": "Bakery"},
                   "additionalCategories": [{"name": "categories/gcid:cafe", "displayName": "Cafe"}]},
    "regularHours": {"periods": [{"openDay": "MONDAY", "openTime": {"hours": 8},
                                  "closeDay": "MONDAY", "closeTime": {"hours": 17}}]},
}

failures = []


def check(name, cond, detail=""):
    if not cond:
        failures.append(f"{name}: {detail}")


class Google:
    """Records requests and answers from a route table: (method, url-substring) -> (status, body)."""

    def __init__(self, routes):
        self.routes, self.calls = routes, []

    def __call__(self, method, url, headers, body=None):
        self.calls.append((method, url, headers, body))
        for (m, part), resp in self.routes.items():
            if m == method and part in url:
                return resp() if callable(resp) else resp
        return 404, {"error": {"message": f"no route for {method} {url}"}}

    def sent(self, method):
        return [c for c in self.calls if c[0] == method]


def cli(argv, google, env=None, keychain=""):
    g.http = google
    g.run = lambda cmd: keychain
    old = dict(os.environ)
    os.environ.pop("GOOGLE_MAPS_API_KEY", None)
    os.environ.pop("GBP_ACCESS_TOKEN", None)
    os.environ.update(env if env is not None else {"GOOGLE_MAPS_API_KEY": KEY, "GBP_ACCESS_TOKEN": TOKEN})
    out, err = io.StringIO(), io.StringIO()
    try:
        with redirect_stdout(out), redirect_stderr(err):
            code = g.main(argv)
    finally:
        os.environ.clear(); os.environ.update(old)
    return code, out.getvalue(), err.getvalue()


# ---- reading ----
gg = Google({("POST", "places:searchText"): (200, TEXT)})
code, out, err = cli(["find", "Bakery Example, Town"], gg)
check("find lists the match", code == 0 and "ChIJown" in out and "Bakery Example" in out, out + err)
m, url, h, body = gg.calls[0]
check("find sends the key header and a field mask", h.get("X-Goog-Api-Key") == KEY and
      h.get("X-Goog-FieldMask") == g.FIND_MASK and body == {"textQuery": "Bakery Example, Town", "pageSize": 5}, h)

gg = Google({("GET", "places/ChIJown"): (200, OWN)})
code, out, err = cli(["place", "ChIJown"], gg)
check("place summary", code == 0 and "4.4 from 120 reviews" in out and "Slow service." in out
      and "Photos: 2" in out and "observed on Google Maps" in out, out + err)
check("place asks for reviews and hours", "reviews" in gg.calls[0][2]["X-Goog-FieldMask"]
      and "regularOpeningHours" in gg.calls[0][2]["X-Goog-FieldMask"])

gg = Google({("GET", "places/ChIJown"): (200, OWN), ("POST", "places:searchNearby"): (200, NEARBY)})
code, out, err = cli(["compare", "ChIJown", "--max", "3"], gg)
lines = [l for l in out.splitlines() if l.strip()[:2] in ("1.", "2.", "3.", "4.", "5.")]
check("compare ranks rating then review count, unrated last",
      [l.split(". ", 1)[1].split(":")[0] for l in lines] == ["A Bakery", "B Bakery", "Bakery Example", "C Bakery"], out)
check("compare gives the position", "position 3 of 4" in out and "<- this business" in lines[2], out)
nb = gg.sent("POST")[0][3]
check("compare searches the listing's type around its location",
      nb["includedTypes"] == ["bakery"] and nb["locationRestriction"]["circle"]["center"] == OWN["location"], nb)

gg = Google({("GET", "places/ChIJown"): (200, OWN), ("POST", "places:searchNearby"): (200, {"places": NEARBY["places"][:1]})})
code, out, err = cli(["compare", "ChIJown"], gg)
check("compare adds the business when Google's nearby list leaves it out", "position 2 of 2" in out, out + err)
gg = Google({("GET", "places/ChIJown"): (200, OWN), ("POST", "places:searchNearby"): (200, NEARBY)})
cli(["compare", "ChIJown", "--max", "50"], gg)
check("max is capped at 10", gg.sent("POST")[0][3]["maxResultCount"] == 11, gg.sent("POST")[0][3])

# key handling
gg = Google({("POST", "places:searchText"): (200, TEXT)})
code, out, err = cli(["find", "x"], gg, env={}, keychain=KEY)
check("Keychain key used when env is unset", code == 0 and gg.calls[0][2]["X-Goog-Api-Key"] == KEY, err)
code, out, err = cli(["find", "x"], Google({}), env={}, keychain="")
check("no key: setup message, non-zero", code == 1 and "references/setup.md" in err and not out, err)

denied = (403, {"error": {"code": 403, "message": f"Permission denied for key {KEY}", "status": "PERMISSION_DENIED",
                          "details": [{"@type": "type.googleapis.com/google.rpc.ErrorInfo", "reason": "ACCESS_DENIED"}]}})
code, out, err = cli(["find", "x"], Google({("POST", "places:searchText"): denied}))
check("403 from Places names the key and setup", code == 1 and "Places API (New)" in err, err)
check("the key never appears in output", KEY not in out + err, err)

# ---- updating ----
def gbp_env():
    return {"GBP_ACCESS_TOKEN": TOKEN}


gg = Google({("GET", "locations/77"): (200, LOCATION), ("PATCH", "locations/77"): (200, LOCATION)})
with tempfile.TemporaryDirectory() as d:
    hours = Path(d, "hours.txt"); hours.write_text("MON 08:00-12:00, 13:00-17:00\nFRI 18:00-02:00\nSUN closed\n")
    desc = Path(d, "desc.txt"); desc.write_text("Bread since 2010.")  # unchanged
    change = Path(d, "change.json")
    code, out, err = cli(["gbp", "diff", "locations/77", "--hours-file", str(hours), "--description-file", str(desc),
                          "--phone", "02 999 9999", "--website", "https://bakery.example",
                          "--primary-category", "categories/gcid:pastry_shop", "--out", str(change)], gg, env=gbp_env())
    check("diff ok", code == 0, err)
    get = gg.sent("GET")[0][1]
    check("location read sends readMask", "readMask=" + g.READ_MASK.replace(",", "%2C") in get, get)
    patches = gg.sent("PATCH")
    check("diff only validates (validateOnly=true), one PATCH", len(patches) == 1 and "validateOnly=true" in patches[0][1], patches)
    ch = json.loads(change.read_text())
    check("updateMask has only the changed fields, exact paths",
          ch["updateMask"] == "phoneNumbers.primaryPhone,regularHours,categories", ch["updateMask"])
    check("phone keeps additional phones", ch["after"]["phoneNumbers"] ==
          {"primaryPhone": "02 999 9999", "additionalPhones": ["02 000 0001"]}, ch["after"])
    check("hours periods", ch["after"]["regularHours"]["periods"] == [
        {"openDay": "MONDAY", "openTime": {"hours": 8}, "closeDay": "MONDAY", "closeTime": {"hours": 12}},
        {"openDay": "MONDAY", "openTime": {"hours": 13}, "closeDay": "MONDAY", "closeTime": {"hours": 17}},
        {"openDay": "FRIDAY", "openTime": {"hours": 18}, "closeDay": "SATURDAY", "closeTime": {"hours": 2}},
    ], ch["after"]["regularHours"])
    check("primary category change keeps the additional categories",
          ch["after"]["categories"] == {"primaryCategory": {"name": "categories/gcid:pastry_shop"},
                                        "additionalCategories": [{"name": "categories/gcid:cafe"}]}, ch["after"])
    check("diff prints before and after", "- before: 02 000 0000" in out and "+ after:  02 999 9999" in out, out)

    gg = Google({("GET", "locations/77"): (200, LOCATION)})
    code, out, err = cli(["gbp", "apply", str(change)], gg, env=gbp_env())
    check("apply without --confirm sends nothing", code == 0 and not gg.calls and "Not sent" in out, (gg.calls, out))

    after = dict(LOCATION, **ch["after"])
    gg = Google({("PATCH", "locations/77"): (200, after), ("GET", "locations/77"): (200, after)})
    code, out, err = cli(["gbp", "apply", str(change), "--confirm"], gg, env=gbp_env())
    p = gg.sent("PATCH")
    check("apply --confirm sends one PATCH with the mask, not validate-only",
          len(p) == 1 and "updateMask=phoneNumbers.primaryPhone%2CregularHours%2Ccategories" in p[0][1]
          and "validateOnly" not in p[0][1] and p[0][3] == ch["after"]
          and p[0][2]["Authorization"] == f"Bearer {TOKEN}", p)
    check("apply re-reads and reports live", "now shows the new values" in out, out)

    gg = Google({("PATCH", "locations/77"): (200, LOCATION), ("GET", "locations/77"): (200, LOCATION)})
    code, out, err = cli(["gbp", "apply", str(change), "--confirm"], gg, env=gbp_env())
    check("an edit not yet visible is reported as waiting on Google, not failed",
          code == 0 and "review before they appear" in out, out + err)

    code, out, err = cli(["gbp", "diff", "77", "--primary-category", "Bakery", "--out", str(change)],
                         Google({("GET", "locations/77"): (200, LOCATION)}), env=gbp_env())
    check("a category name instead of an id is refused with the lookup command", code == 1 and "gbp categories" in err, err)

    code, out, err = cli(["gbp", "diff", "77", "--website", "https://bakery.example", "--out", str(change)],
                         gg := Google({("GET", "locations/77"): (200, LOCATION)}), env=gbp_env())
    check("no change: says so, no PATCH", code == 0 and "nothing to change" in out and not gg.sent("PATCH"), out)

    text = Path(d, "reply.txt"); text.write_text("Thanks Pat, we've added a second till.")
    gg = Google({("PUT", "/reply"): (200, {})})
    code, out, err = cli(["gbp", "reply", "accounts/5", "locations/77", "r1", "--text-file", str(text)], gg, env=gbp_env())
    check("reply without --confirm sends nothing", code == 0 and not gg.calls and "Not sent" in out, out)
    code, out, err = cli(["gbp", "reply", "accounts/5", "locations/77", "r1", "--text-file", str(text), "--confirm"], gg, env=gbp_env())
    check("reply PUT to the full v4 path", gg.calls and gg.calls[0][0] == "PUT" and gg.calls[0][1] ==
          "https://mybusiness.googleapis.com/v4/accounts/5/locations/77/reviews/r1/reply"
          and gg.calls[0][3] == {"comment": "Thanks Pat, we've added a second till."}, gg.calls)

    gg = Google({("POST", "/localPosts"): (200, {})})
    code, out, err = cli(["gbp", "post", "5", "77", "--text-file", str(text), "--url", "https://bakery.example"], gg, env=gbp_env())
    check("post without --confirm sends nothing", code == 0 and not gg.calls, gg.calls)
    code, out, err = cli(["gbp", "post", "5", "77", "--text-file", str(text), "--url", "https://bakery.example", "--confirm"], gg, env=gbp_env())
    check("post to the full v4 path", gg.calls and gg.calls[0][1] ==
          "https://mybusiness.googleapis.com/v4/accounts/5/locations/77/localPosts"
          and gg.calls[0][3]["callToAction"]["url"] == "https://bakery.example", gg.calls)

# Business Profile errors: three causes, three messages
zero = (429, {"error": {"code": 429, "status": "RESOURCE_EXHAUSTED",
                        "message": "Quota exceeded for quota metric 'Requests' and limit 'Requests per minute'",
                        "details": [{"@type": "type.googleapis.com/google.rpc.ErrorInfo", "reason": "RATE_LIMIT_EXCEEDED",
                                     "metadata": {"quota_limit_value": "0"}}]}})
disabled = (403, {"error": {"code": 403, "status": "PERMISSION_DENIED", "message": "API has not been used in project 1",
                            "details": [{"@type": "type.googleapis.com/google.rpc.ErrorInfo", "reason": "SERVICE_DISABLED"}]}})
scope = (403, {"error": {"code": 403, "status": "PERMISSION_DENIED", "message": "Request had insufficient authentication scopes.",
                         "details": [{"@type": "type.googleapis.com/google.rpc.ErrorInfo", "reason": "ACCESS_TOKEN_SCOPE_INSUFFICIENT"}]}})
msgs = {}
for name, resp in [("zero", zero), ("disabled", disabled), ("scope", scope)]:
    code, out, err = cli(["gbp", "accounts"], Google({("GET", "accounts"): resp}), env=gbp_env())
    msgs[name] = err
    check(f"gbp {name}: non-zero, no token in output", code == 1 and TOKEN not in out + err, err)
check("0 QPM reads as not approved", "not approved" in msgs["zero"], msgs["zero"])
check("SERVICE_DISABLED reads as not enabled", "not enabled" in msgs["disabled"], msgs["disabled"])
check("scope reads as business.manage / not a manager", "business.manage" in msgs["scope"]
      and "does not manage" in msgs["scope"], msgs["scope"])
check("three distinct messages", len(set(msgs.values())) == 3)
code, out, err = cli(["gbp", "accounts"], Google({}), env={}, keychain="")
check("no token: setup message", code == 1 and "references/setup.md" in err, err)

# the trigger
desc = (SKILL / "SKILL.md").read_text().split("description:", 1)[1].split("\n", 1)[0]
for phrase in ["check our Google listing", "how do our reviews compare", "update our hours on Google", "lead lists"]:
    check(f"description names '{phrase}'", phrase in desc, desc)

if failures:
    print("\n".join(failures))
    sys.exit(1)
print("check_google_business: ok")
