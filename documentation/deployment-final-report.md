# Deployment Configuration Report: Wellness Pledge

> **Date**: March 2026
> **Synthesized from**: 4 component research reports with cross-compatibility analysis
> **Reports**: [Frontend](deployment-research-frontend.md) | [Backend](deployment-research-backend.md) | [Database](deployment-research-database.md) | [Workers+Redis](deployment-research-workers-redis.md)

---

## Executive Summary

The Wellness Pledge application has 5 deployed components: a Next.js frontend, a FastAPI backend, a PostgreSQL database, RQ background workers, and a Redis message broker. This report ranks full-stack deployment configurations by **affordability** and **ease of use**, incorporating cross-component compatibility analysis.

### Key Architectural Findings

These findings from the research significantly narrow the options:

1. **Workers connect to the backend API via HTTP, not directly to PostgreSQL.** This decouples worker deployment from database deployment and simplifies connection pooling requirements.
2. **Only the FastAPI backend connects to PostgreSQL** (pool of 10-30 connections). External connection pooling is nice-to-have, not required at current scale.
3. **APScheduler runs in-process in the backend.** This eliminates all serverless/scale-to-zero options for the backend: AWS Lambda (disqualified), Render free tier (disqualified), Cloud Run default mode (disqualified).
4. **In-memory rate limiting (slowapi) works on single-instance only.** Multi-instance scaling requires a minor code change to use Redis-backed storage.
5. **A `REDIS_URL` code change is needed** in 3 evaluator files for compatibility with any managed Redis service.

### Platforms Not Recommended

| Platform | Reason |
|----------|--------|
| **AWS Lambda** | Fundamentally incompatible with APScheduler and in-memory rate limiting |
| **AWS ECS/Fargate** | $60-120/mo minimum (NAT Gateway alone costs $32/mo). Massive overkill. |
| **Render (as unified platform)** | Free tier kills APScheduler; free Redis has no persistence; paid tiers cost more than Railway with fewer features |
| **Vercel (as unified platform)** | Frontend-only; backend must be deployed separately, adding CORS complexity and cost |
| **Netlify** | Credit-based pricing is unpredictable; SSR support lags behind |
| **Fly.io Managed Postgres** | $38/mo entry — 4-8x more expensive than alternatives for equivalent functionality |
| **Supabase** | $25/mo Pro — overpaying for bundled features (auth, storage) that this project doesn't use |

---

## Ranked Configurations

### #1: Hetzner VPS + Coolify (Self-Hosted)

| | |
|---|---|
| **Monthly cost** | **$4-6** (Hetzner CX22: 2 vCPU, 4 GB RAM, 40 GB SSD) |
| **Ease of use** | Medium — initial setup ~30 min, then PaaS-like via Coolify UI |
| **Best for** | Budget-conscious teams comfortable with basic server management |

| Component | Platform | Cost |
|-----------|----------|------|
| Frontend | Docker on Hetzner (via Coolify) | included |
| Backend API | Docker on Hetzner (via Coolify) | included |
| PostgreSQL | Docker on Hetzner | included |
| Redis | Docker on Hetzner | included |
| RQ Worker + Scheduler | Docker on Hetzner | included |
| **CDN** | Cloudflare free tier (recommended) | $0 |

**Why it works**: All 6 services run in Docker containers on one server, communicating over `localhost` / Docker network. Zero latency between components. Coolify provides a web UI for deployments, environment variables, and logs — giving ~90% of the Railway/Render experience for the cost of a bare VPS. Existing `docker-compose.yml` patterns translate directly.

**Estimated RAM usage**: Next.js (~200 MB) + FastAPI (~200 MB) + PostgreSQL (~500 MB) + Redis (~50 MB) + Worker (~200 MB) + Scheduler (~100 MB) = ~1.25 GB, leaving ~2.5 GB headroom on a 4 GB VPS.

**Trade-offs**:
- Single point of failure (mitigated: VPS providers offer 99.9% SLA)
- DIY backups required (pg_dump + cron + Hetzner Object Storage)
- DIY monitoring (Coolify provides basic health checks)
- No CORS needed if frontend and API share the same domain via path-based routing through Traefik
- Upgrade path: Hetzner CX32 (4 vCPU, 8 GB, ~$7/mo) if RAM gets tight

**Code changes required**: None — current `REDIS_HOST`/`REDIS_PORT` env vars work with local Docker Redis.

---

### #2: Hetzner VPS + Neon Database (Hybrid)

| | |
|---|---|
| **Monthly cost** | **$9-16** |
| **Ease of use** | Medium — same as #1 but offloads database operations |
| **Best for** | Teams who want cheap compute but don't want to manage PostgreSQL backups |

| Component | Platform | Cost |
|-----------|----------|------|
| Frontend | Docker on Hetzner (via Coolify) | included in VPS |
| Backend API | Docker on Hetzner | included in VPS |
| PostgreSQL | **Neon Launch** | $5-10/mo |
| Redis | Docker on Hetzner | included in VPS |
| RQ Worker + Scheduler | Docker on Hetzner | included in VPS |
| VPS | Hetzner CX22 | ~$4-6/mo |

**Why it works**: Offloads the most critical stateful component (database) to Neon, which provides built-in PgBouncer connection pooling, continuous WAL backups, and point-in-time recovery. The VPS only runs stateless/ephemeral services — easy to rebuild from Docker images if the server dies.

**Neon scale-to-zero is not a problem**: The always-on FastAPI backend maintains SQLAlchemy connection pool, keeping Neon warm. Workers don't connect to the database directly.

**Trade-offs**:
- Two vendors (Hetzner + Neon)
- Cross-provider DB latency: ~5-20ms (negligible for this workload)
- Still DIY for compute monitoring and Docker management
- Neon has some PostgreSQL extension limitations

**Code changes required**: None for workers (local Redis). Backend needs `DATABASE_URL` pointing to Neon pooler endpoint.

---

### #3: Fly.io + Neon + Upstash (All Managed)

| | |
|---|---|
| **Monthly cost** | **$13-30** |
| **Ease of use** | Medium — CLI-first, more DevOps knowledge needed |
| **Best for** | Teams who want fully managed infrastructure with multi-region potential |

| Component | Platform | Cost |
|-----------|----------|------|
| Frontend | Fly.io Machine (shared 1x, 512 MB) | $3-6/mo |
| Backend API | Fly.io Machine (shared 1x, 512 MB) | $3-6/mo |
| PostgreSQL | Neon Launch | $5-10/mo |
| Redis | Upstash free tier | $0 |
| RQ Worker | Fly.io Machine (shared 1x, 256 MB) | $2-4/mo |
| RQ Scheduler | Fly.io Machine (shared 1x, 256 MB) | $2-4/mo |
| IPv4 addresses | 2-3 apps × $2/mo | $4-6/mo |

**Why it works**: Fly.io provides internal private networking (`*.internal`) for worker-to-backend communication. Neon handles database with pooling and backups. Upstash provides durable serverless Redis at zero cost for this workload's low command volume (~10K commands/day).

**Trade-offs**:
- Three vendors to manage
- Fly.io has no free tier for new accounts
- IPv4 address costs ($2/app) add up
- CLI-first workflow (`flyctl`) — less polished UI than Railway
- Must configure `min_machines_running = 1` for backend (APScheduler)
- Multi-region is a future benefit, not needed now

**Code changes required**: `REDIS_URL` support in evaluator (3 files, ~5 lines each).

---

### #4: Railway Compute + Neon Database

| | |
|---|---|
| **Monthly cost** | **$26-47** |
| **Ease of use** | **Easiest** — best developer experience of all options |
| **Best for** | Teams who prioritize DX and are willing to pay for convenience |

| Component | Platform | Cost |
|-----------|----------|------|
| Frontend | Railway | $3-5/mo |
| Backend API | Railway | $5-10/mo |
| PostgreSQL | **Neon Launch** (external) | $5-10/mo |
| Redis | Railway | $5-10/mo |
| RQ Worker | Railway | $5-7/mo |
| RQ Scheduler | Railway | $3-5/mo |
| Railway Pro plan | base subscription | $20/mo (includes $20 credit) |

**Why it works**: Railway provides the best PaaS experience — git push to deploy, integrated environment variables, private internal networking between all services, real-time logs, and a single dashboard. Using Neon for the database (instead of Railway PG) adds built-in connection pooling and PITR that Railway's PostgreSQL lacks.

**Trade-offs**:
- Most expensive managed option
- Two vendors (Railway + Neon)
- Railway's 5-minute request timeout (not an issue for normal API calls)
- Total usage may exceed the $20 Pro credit, resulting in overage charges
- Single region (US-West, US-East, or EU-West)

**Code changes required**: `REDIS_URL` support (Railway provides `REDIS_URL` env var for its Redis plugin).

---

### #5: Railway All-in-One

| | |
|---|---|
| **Monthly cost** | **$31-55** |
| **Ease of use** | **Easiest** — single vendor, single dashboard |
| **Best for** | Teams who want zero operational complexity and one bill |

| Component | Platform | Cost |
|-----------|----------|------|
| Frontend | Railway | $3-5/mo |
| Backend API | Railway | $5-10/mo |
| PostgreSQL | Railway PostgreSQL | $10-18/mo |
| Redis | Railway Redis | $5-10/mo |
| RQ Worker | Railway | $5-7/mo |
| RQ Scheduler | Railway | $3-5/mo |
| Railway Pro plan | base subscription | $20/mo (includes $20 credit) |

**Why it works**: Everything on one platform. Internal networking everywhere. Single deploy pipeline. Shared environment variables reference services by internal hostname.

**Trade-offs**:
- Most expensive configuration overall
- Railway PostgreSQL has no built-in connection pooling or PITR
- All eggs in one basket (single vendor)
- May need PgBouncer as a sidecar service for connection pooling if scaling backend

**Code changes required**: `REDIS_URL` support.

---

## Quick Comparison

| Config | Monthly Cost | Ease of Use | Reliability | Lock-in | Scale Path |
|--------|-------------|-------------|-------------|---------|------------|
| **#1: Hetzner + Coolify** | $4-6 | Medium | Good (99.9% VPS SLA) | None | Upgrade VPS or add server |
| **#2: Hetzner + Neon** | $9-16 | Medium | Better (managed DB backups) | Very Low | Upgrade VPS; Neon scales automatically |
| **#3: Fly.io + Neon + Upstash** | $13-30 | Medium | Good (all managed) | Low | Add Fly machines; Neon/Upstash auto-scale |
| **#4: Railway + Neon** | $26-47 | **Easiest** | Good | Low | Add Railway replicas; Neon scales |
| **#5: Railway All-in** | $31-55 | **Easiest** | Moderate (no PITR) | Low | Add Railway replicas |

---

## Required Code Changes (All Configurations)

### 1. `REDIS_URL` Support (Required for configs #3, #4, #5)

Add to `evaluator/worker.py`, `evaluator/scheduler.py`, and `evaluator/tasks.py`:

```python
import os
from redis import Redis

redis_url = os.getenv("REDIS_URL")
if redis_url:
    redis_conn = Redis.from_url(redis_url)
else:
    redis_conn = Redis(host=os.getenv("REDIS_HOST", "localhost"),
                       port=int(os.getenv("REDIS_PORT", 6379)))
```

### 2. Production Configuration Checklist

| Item | What to configure |
|------|-------------------|
| CORS origins | Set `CORS_ORIGINS` to exact frontend domain(s) |
| Trusted hosts | Update `TrustedHostMiddleware` in `middleware.py` |
| Database URL | Use pooler endpoint if available (Neon, DO) |
| Worker API URL | Internal hostname (same platform) or public HTTPS URL |
| WHOOP OAuth redirect | Must match WHOOP developer portal |
| JWT secret | Generate strong `SECRET_KEY` for production |
| TLS | Automatic on PaaS; Caddy/Certbot on VPS |
| Cloudflare | Recommended for CDN + DDoS on VPS deployments |

---

## Recommendation

**Start with Configuration #1 (Hetzner + Coolify) at $4-6/mo** for MVP launch. It's the cheapest, has zero vendor lock-in, and the existing Docker Compose setup translates directly. Add Cloudflare in front for free CDN and DDoS protection.

**Graduate to Configuration #2 ($9-16/mo)** when you want managed database backups without the operational burden of pg_dump scripts.

**Graduate to Configuration #4 ($26-47/mo)** when the team grows and DX becomes more important than cost optimization.

All configurations use standard Docker containers and PostgreSQL — migration between them is straightforward.

---

## Detailed Reports

For full pricing breakdowns, platform-specific limitations, and source links:

- [Frontend Research](deployment-research-frontend.md) — 8 platforms analyzed
- [Backend Research](deployment-research-backend.md) — 9 platforms analyzed
- [Database Research](deployment-research-database.md) — 10 providers analyzed
- [Workers + Redis Research](deployment-research-workers-redis.md) — 7 Redis + 8 worker platforms analyzed
