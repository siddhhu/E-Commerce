# Pranjay — Deploying the Backend (no Vercel, no card)

## Where things stand

| Piece | Current state |
|-------|---------------|
| Android app | Built, but its API URL points at the dead Vercel backend |
| Backend (FastAPI) | Code is ready to run on any host — proven to boot in 13 s using 132 MB |
| Frontend (Next.js) | Was on Render (`pranjay-frontend.onrender.com`); Vercel project is billing-blocked |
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

This only works with **one** free service on the account (see the 750-hour note above).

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
