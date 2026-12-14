# Deploying Reportify

Reportify is one Docker image: FastAPI serves the API and the built frontend on
a single port (`$PORT`, default `8091`). It needs a PostgreSQL database and
nothing else — no object storage, Redis, or background workers. That keeps the
free options simple.

Two rules apply to every platform:

- **Do not keep data on the container filesystem.** It is wiped on redeploy,
  restart, and scale-to-zero. Point `REPORTIFY_DATABASE_URL` at a real
  PostgreSQL database.
- **The demo account is the app's login.** The frontend has no login or signup
  screen yet; it automatically signs in as `demo@reportify.dev` / `demo1234`
  (`frontend/src/features/workspace/http-api.ts`). Leave `REPORTIFY_SEED_DEMO`
  at its default so the deployed app can authenticate. Turning it off breaks
  the app until a real login UI exists.
- **A public deployment is one shared workspace.** Because every visitor uses
  the same demo account, anyone with the URL can edit the same diagrams. That is
  fine for a demo or portfolio link; do not put private content in it. Adding
  per-user accounts is a product change, not a hosting change.

## Options at a glance

| Option | Cost | Always on? | Database | Effort | Best for |
| --- | --- | --- | --- | --- | --- |
| **Render Free + Neon** (recommended) | $0, no card | No, sleeps after 15 min idle (~1 min wake) | Neon free Postgres | ~10 min | Fastest free public URL |
| **Oracle Cloud Always Free + Docker Compose** (recommended for production) | $0, card for verification | Yes | PostgreSQL container on a volume | ~30 min | Always-on, own data, custom domain |
| Google Cloud Run + Neon | $0 inside free allowance, billing account required | No, scale-to-zero | Neon free Postgres | ~20 min | If you already use GCP |
| Koyeb Free + Neon | $0 | No, sleeps after 1 h | Neon free Postgres | ~15 min | Alternative PaaS |
| Hugging Face Spaces + Neon | $0 | No, sleeps after 48 h | Neon free Postgres | ~15 min | Public demo, not real data |

Not free for a new account in 2026: **Fly.io** (trial credits only),
**Railway** ($1/month credit is not enough for an always-on service),
**Heroku** (paid only). Render's own free PostgreSQL **expires after 30 days**,
which is why these recipes use Neon, whose free plan is permanent (1 GB
storage, 100 CU-hours/month, scale-to-zero, no credit card).

---

## Option 1 — Render + Neon (fastest fully free option)

### 1. Create the database

1. Sign up at <https://neon.com> (no card).
2. Create a project and copy the **direct** connection string (the host
   *without* `-pooler`; the app keeps one long-lived connection, so pooling is
   not needed). It looks like
   `postgresql://user:password@ep-xxx.eu-central-1.aws.neon.tech/neondb?sslmode=require`.
3. Keep it for the next step. Tables are created automatically on first start.

### 2. Deploy the app

1. Push this repository to GitHub.
2. In <https://dashboard.render.com> choose **New → Blueprint** and select the
   repository. Render reads [`render.yaml`](../render.yaml).
3. When prompted for `REPORTIFY_DATABASE_URL`, paste the Neon string. Render
   generates `REPORTIFY_SECRET_KEY` itself.
4. Click **Apply** and wait for the image build (the frontend build is the slow
   part).
5. Open the service in Render → **Settings → Build & Deploy**, copy the
   **Deploy Hook** URL, then add it to GitHub under
   **Settings → Secrets and variables → Actions** as `RENDER_DEPLOY_HOOK_URL`.
   The CI workflow runs all backend, frontend, integration, and E2E tests on
   pushes to `main`; only after every job passes does it POST to this hook to
   trigger a Render deploy. [`render.yaml`](../render.yaml) sets
   `autoDeploy: false` so Render does not deploy independently of CI.

Your app is at `https://<service-name>.onrender.com`. The first request after
15 idle minutes takes about a minute while Render wakes the container; Neon
also wakes from zero in well under a second.

### Free-tier limits to know

- Free web services get 750 instance hours/month per workspace — enough for one
  service running continuously (720–744 h). A service that sleeps uses less.
- 512 MB RAM, 0.1 CPU. Fine for this app; heavy diagrams just respond slower.
- Render may restart a free service at any time. Data is safe in Neon; nothing
  else is stored locally.
- The free image build runs in Render's pipeline; large dependency changes can
  consume monthly build minutes.

---

## Option 2 — Oracle Cloud Always Free + Docker Compose (always on)

Oracle's Always Free tier includes 2 ARM OCPUs / 12 GB RAM (Ampere A1) and
200 GB of block storage for the life of the account, plus 10 TB/month egress.
That is more than enough to run this stack with no cold starts.

**Caveats:** a credit card is required at signup (not charged), ARM capacity is
sometimes unavailable in a region (`out of host capacity` — retry or pick
another availability domain), and Oracle may reclaim instances that stay below
20% CPU/network/memory for 7 days. Home-lab-scale apps usually survive; a tiny
uptime monitor or any regular traffic avoids the "idle" definition.

### 1. Create the server

1. Sign up at <https://cloud.oracle.com/free> and choose a home region.
2. **Compute → Instances → Create.** Shape `VM.Standard.A1.Flex`, 2 OCPU,
   12 GB. Image: Ubuntu 24.04. Boot volume: 50 GB.
3. Save the SSH key, note the public IP.
4. **Networking → VCN → Security Lists → Default Security List**: add ingress
   rules for TCP 80 and 443 from `0.0.0.0/0`.
5. On the host, open the local firewall:

   ```sh
   sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 80 -j ACCEPT
   sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 443 -j ACCEPT
   sudo netfilter-persistent save
   ```

   (Ubuntu images on OCI ship with iptables rules that persist; `ufw` is
   usually inactive. Use whichever firewall the image actually runs.)

6. Point an `A` record (and `AAAA` if you enabled IPv6) for your domain at the
   instance's public IP. Let's Encrypt needs this to resolve before first boot.

### 2. Install Docker and start the stack

```sh
ssh ubuntu@<public-ip>

curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker "$USER"   # log out and back in afterwards

git clone https://github.com/<you>/<repo>.git reportify
cd reportify/deploy/oracle-cloud
cp .env.example .env
```

Edit `.env`:

```env
DOMAIN=reportify.example.com
REPORTIFY_SECRET_KEY=<openssl rand -hex 32>
POSTGRES_PASSWORD=<a strong password>
```

Then:

```sh
docker compose up -d --build
docker compose ps
docker compose logs -f caddy   # watch the certificate being issued
```

Open `https://<DOMAIN>`. Caddy renews the certificate automatically.

The stack is defined in
[`deploy/oracle-cloud/docker-compose.yaml`](../deploy/oracle-cloud/docker-compose.yaml):
app + PostgreSQL + Caddy, with the app reachable only through Caddy. All data
is in the `reportify-prod_reportify-postgres` volume.

### 3. Operations

```sh
# Update after a git push
git pull && docker compose up -d --build

# Back up
docker compose exec -T db pg_dump -U reportify reportify > backup-$(date +%F).sql

# Restore
docker compose exec -T db psql -U reportify reportify < backup.sql

# Logs / restart
docker compose logs -f app
docker compose restart app
```

Reboot safety: Docker starts enabled services on boot, and both app and
database use `restart: unless-stopped`.

Back up the `caddy_data` volume too if you want to keep certificates across a
full teardown (otherwise Caddy just re-issues them).

---

## Option 3 — Google Cloud Run + Neon

Cloud Run's free allowance (2M requests, 180k vCPU-seconds, 360k GiB-seconds
per month) covers a low-traffic app, and it injects `$PORT` — which this
Dockerfile now honors.

```sh
gcloud run deploy reportify \
  --source . \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars REPORTIFY_DATABASE_URL='postgresql://...neon.tech/neondb?sslmode=require',REPORTIFY_SECRET_KEY='<secret>'
```

Requirements and gotchas:

- A billing account is required, so this is "$0 within the allowance", not
  "cannot bill you". Artifact Registry storage beyond the free 0.5 GB and
  egress beyond the free tier can produce a small charge.
- Cloud Run's filesystem is in-memory; never rely on SQLite there.
- Set a minimum instance count of 0 to stay free; expect cold starts.
- If you use Neon's **pooled** endpoint, add `?sslmode=require` and keep the
  connection pool small (Cloud Run scales instances horizontally).

---

## Option 4 — Koyeb + Neon

Koyeb's free plan is one web service (512 MB, 0.1 vCPU, 2 GB SSD) with
scale-to-zero. It has **no persistent volume**, so use Neon for the database.

1. Create a Neon project as in Option 1.
2. In Koyeb: **Create Service → GitHub**, pick the repo, builder **Dockerfile**,
   instance type **Free**.
3. Environment: `REPORTIFY_DATABASE_URL` (Neon) and `REPORTIFY_SECRET_KEY`.
4. Health check path `/health`, port from `$PORT` (Koyeb sets it).

Koyeb's own free PostgreSQL only allows 5 active hours/month — do not use it as
the database for this app.

---

## Option 5 — Hugging Face Spaces (demo)

Free Docker Spaces give 2 vCPU / 16 GB, but storage is ephemeral and the Space
is public. Use Neon for data and treat it as a demo link rather than a home for
real projects. Sleeps after ~48 h idle.

---

## Checklist before going public

- [ ] `REPORTIFY_SECRET_KEY` is a long random value (not the repo default).
- [ ] `REPORTIFY_DATABASE_URL` points at managed PostgreSQL with TLS.
- [ ] Demo seeding left **on** (the frontend logs in as the demo account; turn
      it off only after adding a login/signup screen).
- [ ] Backups scheduled (`pg_dump` or the provider's managed backups).
- [ ] Custom domain + HTTPS if you want a stable URL.
- [ ] If you change `backend/app/db_models.py` later, add a migration — startup
      only creates missing tables, it does not alter existing ones.
