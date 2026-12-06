# Google access for the google-business skill

Reading and updating use different access. Neither key nor token goes in a repo, a chat or a log.

## Reading: a Places API (New) key

Done once, by someone with Owner (or Editor plus Billing) on a Google Cloud project that has billing turned on:

1. Cloud console, the project, **APIs & Services > Library**: enable **Places API (New)** (`places.googleapis.com`).
2. **APIs & Services > Credentials > Create credentials > API key**. Under **API restrictions**, restrict it to Places API (New) only.
3. Optionally, **Quotas**: cap the daily requests, so a mistake can't run up a bill.
4. Store it in the team password vault, then on each Mac that uses it:

   ```bash
   security add-generic-password -s google-maps-api-key -a "$USER" -w
   ```

   (it prompts for the key), or set `GOOGLE_MAPS_API_KEY` in the environment.

Check: `gmaps.py find "Any public business, town"` lists it.

## Updating: Business Profile API approval and a sign-in

Google approves access per Cloud project, and an unapproved project has a quota of 0 requests a minute (`gmaps.py` reports it as "not approved").

1. **Who applies:** a person whose Google account is an owner or manager of a Business Profile that is verified, has been active for 60 days or more, and has a website.
2. **Which project:** the Cloud project that owns the OAuth client you will sign in through. Quota is counted against that client's project, so an approval on any other project still shows 0.
3. **Apply** at https://support.google.com/business/contact/api_default, choosing "Application for Basic API Access", with that project's number (Cloud console dashboard). Google answers by email, usually within days.
4. **After approval**, enable in that project: My Business Account Management API, My Business Business Information API, and Google My Business API (v4, for reviews and posts; it appears in the library only after approval).
5. **Sign in** as an owner or manager of the listing, through an OAuth client in that project:

   ```bash
   gcloud auth application-default login \
     --client-id-file=client_secret.json \
     --scopes=https://www.googleapis.com/auth/business.manage,https://www.googleapis.com/auth/cloud-platform
   ```

   `gmaps.py` then gets its token from `gcloud auth application-default print-access-token`. Or set `GBP_ACCESS_TOKEN` to a token with the `business.manage` scope from any other sign-in. If requests are billed to the wrong project, set `GBP_QUOTA_PROJECT` to the approved project's id.

`business.manage` is not one of the Cloud scopes the README warns against adding to the `gws` sign-in; still, keep it in this separate sign-in rather than in `gws`.

Check: `gmaps.py gbp accounts` lists the account.
