# Pranjay — Deploying the Backend (no Vercel, no card)

## Where things stand

| Piece | Current state |
|-------|---------------|
| Android app | Built, but its API URL points at the dead Vercel backend |
| Backend (FastAPI) | Code is ready to run on any host — proven to boot in 13 s using 132 MB |
| Frontend (Next.js) | **Cloudflare Workers** (Freebuff Sites, Next 16 + OpenNext) — always on, no cold start. Production: `https://pranjay-n74hxf.freebuff.site`. The old Render `pranjay-frontend` is **suspended** (reversible) so the 750 h pool belongs to the backend |
| Database | **Supabase** (free, always-on) — keep port **6543** on the connection string |
| Vercel | Whole project returns `402 Payment required / DEPLOYMENT_DISABLED`. Not used any more. |

Two hosts can run the backend. Pick one:

| Host | Cost | Always on? | Notes |
|------|------|-----------|-------|
| **Render — free web service** | **$0** | Sleeps after 15 min idle, ~60 s to wake | No card. Recommended to start. The app waits up to 75 s, so a cold start no longer errors. |
| Railway — Hobby | **$5/month** | **Yes** | No cold start ever. Your usage is ~$1.80/month, so the $5 minimum covers it. |

Render's free tier gives **750 instance-hours/month**. That is roughly one always-on service
(~730 h), so run **only the backend** there. A second free service (e.g. the frontend) pushes
you over and Render suspends both.

---

## Option A — Render free (recommended, $0)

### 1. Deploy the backend

0. In [dashboard.render.com](https://dashboard.render.com), open the old/dead **pranjay-backend**
   service (the one that no longer answers) → **Settings → Delete Web Service**. This frees the
   name so the new service gets exactly `https://pranjay-backend.onrender.com` again
   (the app, CORS list and docs all assume that hostname).
1. **New +** → **Blueprint**
2. Pick the repo `siddhhu/E-Commerce` → **Connect**
3. Render reads `render.yaml`, which now declares **only `pranjay-backend`** — the frontend is
   deliberately left out so the Blueprint does not create a second free service (which would
   blow the shared 750 instance-hours). The live `pranjay-frontend` service is untouched.
4. **Apply / Deploy Blueprint**. It builds with `pip install -r requirements.txt` and starts
   `uvicorn app.main:app --host 0.0.0.0 --port $PORT` on Python 3.11.9, health check `/health`.

Do **not** add `alembic upgrade head` to the start command: the schema already exists in
Supabase, so replaying migrations would fail and the service would never boot. `app.main`
runs `create_all` and idempotent column/index migrations on startup instead.

### 2. Paste the secrets

Service **pranjay-backend** → **Environment** → add each of these (values only in the dashboard):

```
DATABASE_URL                  = postgresql+asyncpg://postgres.<project>:<password>@aws-1-ap-northeast-1.pooler.supabase.com:6543/postgres
FIREBASE_SERVICE_ACCOUNT_JSON = <firebase-adminsdk.json, minified to one line>
SUPABASE_URL                  = https://<project>.supabase.co
SUPABASE_KEY                  = <supabase service_role key>
RESEND_API_KEY                = re_<...>
RAZORPAY_KEY_ID               = rzp_live_<...>
RAZORPAY_KEY_SECRET           = <live secret>
```

Minify the Firebase JSON:

```bash
python3 -c "import json; print(json.dumps(json.load(open('backend/firebase-adminsdk.json'))))"
```

`APP_ENV=production`, `DEBUG=false`, generated `SECRET_KEY` / `JWT_SECRET_KEY`, `PYTHON_VERSION=3.11.9`
and the CORS list are already in `render.yaml`. Save → Render redeploys automatically.

Only `DATABASE_URL` is strictly required for the API to serve data. Without
`FIREBASE_SERVICE_ACCOUNT_JSON` phone OTP login fails; without `SUPABASE_*` product image uploads
fail; without `RESEND_API_KEY` emails are skipped (logged, not fatal). If you leave the two
`RAZORPAY_*` values empty the live keys already compiled into `app/config.py` are used.

### 3. Prove it is alive

```bash
curl -sS https://pranjay-backend.onrender.com/health
# {"status":"healthy"}

curl -sS -o /dev/null -w '%{http_code}\n' https://pranjay-backend.onrender.com/api/v1/home/bootstrap
# 200
```

First call after idle can take ~60 s. That is the free tier waking up, not a bug.

---

## Option B — Railway Hobby ($5/month, never sleeps)

1. [railway.com](https://railway.com) → **Login with GitHub** → **New Project** → **Deploy from GitHub repo** → `siddhhu/E-Commerce`
2. Service → **Settings** → **Root Directory** = `/backend`
3. Service → **Settings** → **Config-as-code path** = `/backend/railway.json` (health check `/health`)
4. **Variables** → paste the same seven values as above
5. **Settings → Networking → Generate Domain** → gives `https://<name>.up.railway.app`
6. Upgrade to **Hobby ($5)** only once the deploy is green — the 30-day trial is always-on anyway
7. Workspace → **Usage** → email alert at `$5`. (The *hard* limit has a $10 minimum, so the honest worst case is $10.)

Railway builds `backend/Dockerfile`, which reads `$PORT` from the environment.

---

## Option C — Keep it warm for free (Render only)

Free services sleep after 15 minutes. To avoid the wait, create a free monitor at
[cron-job.org](https://cron-job.org) that requests your `/health` URL every 10 minutes.

### The hour budget

750 Free instance hours are **one shared pool per workspace**, not per service, and unused hours
do not roll over. Only **awake** time is charged — a service that is asleep after 15 idle minutes
costs nothing. If the pool runs out, Render suspends **every** free web service in the workspace
until the 1st of the next month.

| Plan | Hours/month | Fits in 750? |
|------|-------------|--------------|
| Both services 24/7 | ~1,460 | No — empty by ~day 15 |
| Both warm 9 AM – 11 PM | ~850 | No — empty around day 26 |
| Both warm 9 AM – 9 PM | ~730 | Yes, but only ~20 h spare |
| **Backend 9 AM – 11 PM, frontend on demand** | **~425 + real traffic** | **Yes — ~300 h spare** |

**Chosen plan (after the website moved to Cloudflare):** the website no longer runs on Render, so
the whole pool belongs to the backend. The monitor pings **only the backend**,
`https://pranjay-backend.onrender.com/health`, every 10 minutes **24 hours a day** (≈730 h, inside
the 750 h pool). Result: the website is always up on Cloudflare and the API is always awake.

Do **not** keep the old `pranjay-frontend` Render service awake at the same time — two always-on
services is ~1,460 h and Render suspends everything. Leave it asleep, or suspend it once
`pranjay.com` serves the Cloudflare deployment.

**cron-job.org setup:** Create cronjob → Title `pranjay-backend keep-warm` → URL
`https://pranjay-backend.onrender.com/health` → Execution schedule **Every 10 minutes**, all hours,
timezone **Asia/Kolkata** → Save → *Test run* twice (the first one may time out while the service
wakes).

### Frontend on Cloudflare (done)

`frontend/` was upgraded to Next 16.4.6 + React 19.1.10 (the OpenNext adapter needs Next 15.5.28+
or 16.4.1+), built with `@opennextjs/cloudflare`, and deployed through Freebuff Sites:

- Site id `8f3c1d2a-4b5e-4c7d-9a10-2e6f8b7c4d31`, preview `https://pranjay-n74hxf-preview.freebuff.site`
- `frontend/.env.production` pins `NEXT_PUBLIC_API_URL` / `BACKEND_URL` to the Render backend,
  because `NEXT_PUBLIC_*` values are baked into the client bundle at build time
- `frontend/.npmrc` sets `legacy-peer-deps=true` (Radix/lucide still declare React 18 peers)
- Rebuild + redeploy after any frontend change: `cd frontend && npx @opennextjs/cloudflare build`
  is run by the Sites build step; the manifest is `frontend/freebuff-sites-build/manifest.json`

After any change to `NEXT_PUBLIC_API_URL`, you must rebuild — editing it on a host has no effect.
Production is published at `https://pranjay-n74hxf.freebuff.site` (preview:
`https://pranjay-n74hxf-preview.freebuff.site`).

### The free hosting allowance (read before adding anything to the frontend)

Freebuff Sites runs on Cloudflare with a **per-site free allowance**. The one that bites is
**20,000 requests per day** (plus 200,000/month, 1,000,000 ms CPU/day). When the daily request
count passes the limit the whole site answers
“This site has reached its hosting allowance. Please try again later.” and **publishes/deploys are
refused too** — there is no way to serve or redeploy until the counter resets at
**00:00 UTC (05:30 Asia/Kolkata)**.

Observed on 2026-12-06: 20,143 / 20,000 daily requests → paused, while the monthly counter was
only 34,282 / 200,000. So a pause is never about monthly traffic; it is one busy day.

Every request the browser makes to `www.pranjay.com` is billed: the HTML document, each JS/CSS
chunk, `/placeholder.jpg`, `<Link>` prefetches, RSC payloads. Product images do **not** count
(Supabase/Shopify/Cloudinary), API calls do **not** count (they go to the Render backend directly).

Rules that keep the allowance under control — keep them when editing the frontend:

- **No prefetch on product/category grids.** `next/link` prefetches every `<Link>` that scrolls
  into view, so a 40-card home page used to fire ~40 extra origin requests per visitor.
  Always pass `prefetch={false}` on cards rendered in lists (`components/products/ProductCard.tsx`,
  `components/shop/ProductCard.tsx`, the category grid in `components/home/HomePageClient.tsx`).
- **No client-side route prefetching or “warm-up” fetches.** `components/layout/AppExperienceProvider.tsx`
  used to inject four `<link rel="prefetch">` and two duplicate bootstrap API calls on every page
  view; that is removed. Do not re-add it.
- **No speculative requests** (`router.prefetch`, hidden `<img>` preloads of remote galleries,
  background polling of `/api/...` on our own origin).
- **Crawlers** are kept off per-user routes by `frontend/public/robots.txt`
  (`/cart`, `/orders`, `/checkout`, `/search`, `/admin`, `/seller`, `/profile`, `/wishlist`).
- Need more headroom without paying? The 5× tier is a paid upgrade; the only free alternative is
  hosting the same Worker build on the owner’s own Cloudflare account (Workers free = 100,000
  requests/day), which means owning DNS + R2 there instead of the managed Sites setup.

If the site is paused: wait for 00:00 UTC, then rebuild and redeploy
(`sites_prepare_next` → `sites_deploy`) — and check the request counter first, because a deploy is
rejected while the site is paused.

### Pointing pranjay.com at the Cloudflare site

Sites attaches **a subdomain only — not the apex, not a wildcard**. So the site lives on
`www.pranjay.com`, and bare `pranjay.com` redirects to it.

State before starting (checked 2026-12-01): apex `A` = `216.198.79.1` (dead Vercel, returns 402),
`www` CNAME = `05bef5a8d426a087.vercel-dns-017.com` (same dead project), nameservers are name.com's
own — which URL forwarding requires, so the plan below works without moving nameservers.

1. **Add the hostname.** Freebuff → Sites → `pranjay` → **Domains** → Production → add
   `www.pranjay.com`. The panel then shows the exact CNAME target for this connection; copy it
   verbatim (it is the one value that cannot be read from outside the panel).
2. **name.com → `My Domains` → `pranjay.com` → `DNS Records`** (left sidebar; edit records here,
   not nameservers):
   - delete CNAME `www` → `05bef5a8d426a087.vercel-dns-017.com`
   - delete A `@` (empty host) → `216.198.79.1`, plus any AAAA or leftover Vercel records
   - add CNAME host `www` → *the target Sites shows*, TTL **300**
3. **name.com → same domain → `Domain Actions` (left) → `URL Forwarding`** so the bare domain
   works too (Sites cannot serve an apex):
   - Subdomain: **leave blank** (blank = the bare domain; do not type `@`)
   - Type: **Redirect** — a true `301 Permanent` may be listed as Domain Safe Pro only, in which
     case plain Redirect is the free option
   - Forwards to: `https://www.pranjay.com` (full URL, with `https://`)
   - Note: name.com cannot forward paths or folders, so `pranjay.com/some-page` lands on the
     home page. That is acceptable; the canonical host is `www`.
   - Adding the first forwarding record can itself adjust the apex A records — re-check the
     DNS record list afterwards and delete any A record it re-adds.
4. **Wait** up to 24–48 h (usually minutes). Check with `dig +short www.pranjay.com` — it must
   show the Sites target, not a Vercel IP; then
   `curl -sSI https://www.pranjay.com | head -1` must be `HTTP/2 200`. HTTPS is issued
   automatically once the record resolves.
5. **Firebase Auth → Settings → Authorized domains**: add `www.pranjay.com` (keep `pranjay.com`),
   otherwise phone/OTP sign-in fails on the new host.
6. `pranjay.com` stops returning the old Vercel 402 only after this is done.

CORS is already correct on the backend (verified: preflight from `https://www.pranjay.com` and
`https://pranjay.com` returns 200 with the origin echoed). The temporary `*.freebuff.site` origin
is **rejected** (400) — server-rendered pages work there, but signed-in API calls (login, cart,
checkout) do not, so the custom domain is required for a working store, not just cosmetic.

The `*.freebuff.site` addresses open normally from this machine as long as the Palo Alto DNS
sinkhole is not in the path (a VPN/tunnel that filters DNS returns
`sinkhole.paloaltonetworks.com` for the whole zone). With it off, `dig freebuff.site` returns
Cloudflare IPs and the site responds 200.

---

## After the backend URL exists

### 4. Point the app at it

Two places, both must match (no trailing slash, no `/api/v1`):

- `pranjay-app/app.json` → `expo.extra.apiUrl`
- `pranjay-app/src/config.ts` → `DEFAULT_API_URL`

Then bump `expo.version` (1.0.6) and `expo.android.versionCode` (11) and rebuild:

```bash
cd pranjay-app
JAVA_HOME=/opt/homebrew/opt/openjdk@17/libexec/openjdk.jdk/Contents/Home bash scripts/build-store.sh
```

Output: `pranjay-app/dist/Pranjay-1.0.6-vc11-release.apk` and `…-vc11.aab`.

### 5. Point the website at it

If the Next.js frontend is ever redeployed, set `NEXT_PUBLIC_API_URL` to the backend URL and
**redeploy** — `NEXT_PUBLIC_*` values are baked in at build time. Also update the value in
`render.yaml` if that file is the source of truth for that service.

### 6. Firebase authorized domains

Firebase Console → project `pranjay-ec` → **Authentication → Settings → Authorized domains**:
add the frontend domain (`pranjay.com`, `www.pranjay.com`, and any Render/Vercel frontend URL).
Not needed for the Android app itself.

### 7. CORS

The backend must allow the frontend origin in `CORS_ORIGINS` (already set in `render.yaml` for
`pranjay.com`, `www.pranjay.com`, `pranjay-frontend.onrender.com`, `capacitor://localhost` and
`http://localhost`). Add any new frontend URL, then redeploy the backend.

---

## Cost summary

| Item | Cost |
|------|------|
| Backend hosting (Render free) | $0 |
| Backend hosting (Railway Hobby, optional) | $5/month |
| Supabase (database + image storage) | $0 (pauses after ~7 days of full inactivity) |
| Firebase (phone OTP) | $0 |
| Resend (order emails) | $0 (3,000/month) |
| Razorpay | $0 setup + ~2% per transaction |
