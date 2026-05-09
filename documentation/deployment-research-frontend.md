# Frontend Deployment Research: Next.js 15 Application

**Date**: March 2026
**Application**: Next.js 15 with App Router, TypeScript, Tailwind CSS, NextAuth.js
**Requirements**: SSR for public pages, CSR for authenticated pages, standalone Docker output, backend API connectivity (FastAPI), OAuth environment variables

---

## Quick Comparison Table

| Platform | Free Tier | Paid Starting | Next.js SSR | Auto-Scaling | Lock-in Risk | Best For |
|---|---|---|---|---|---|---|
| **Vercel** | Yes (non-commercial) | $20/user/mo | Native (best) | Serverless | High | Fastest time-to-deploy, best DX |
| **Netlify** | Yes (300 credits) | $9/mo (Personal) | Via OpenNext adapter | Serverless | Medium | Static-heavy sites, forms |
| **AWS Amplify** | Yes (12 months) | Pay-as-you-go | Yes (no Edge) | AWS Lambda | Medium | AWS ecosystem integration |
| **Railway** | $5 one-time trial | $5/mo (Hobby) | Yes (Docker) | Vertical + Horizontal | Low | Full-stack apps with DB |
| **Render** | Yes (750 hrs) | $7/mo (Starter) | Yes (Docker) | Manual | Low | Simple deployments |
| **Fly.io** | 2-hr trial only | ~$2/mo (min) | Yes (Docker) | Per-region Machines | Low | Multi-region, low latency |
| **Coolify** | Free (self-hosted) | VPS cost only | Yes (Docker/Nixpacks) | Manual | None | Full control, cost optimization |
| **Docker on VPS** | N/A | ~$4/mo (DO) / ~$4/mo (Hetzner) | Yes (standalone) | Manual | None | Maximum control, lowest cost |

---

## 1. Vercel

**Overview**: The creators of Next.js. First-class, zero-config Next.js hosting with edge network, serverless functions, and deep framework integration.

### Pricing (March 2026)

| Plan | Cost | Included |
|---|---|---|
| Hobby | Free | 100 GB bandwidth, 1M function invocations, 4 hrs active CPU, non-commercial only |
| Pro | $20/user/mo | $20 usage credit, 1 TB bandwidth, 10M edge requests, unlimited viewer seats |
| Enterprise | Custom | 99.99% SLA, SAML SSO, advanced security |

**Overage costs**: Bandwidth $40/100 GB, function invocations $0.60/1M, additional usage beyond credits billed per resource.

### Scalability
- Serverless auto-scaling with no configuration required
- Edge network with global distribution (100+ PoPs)
- Fluid Compute (enabled by default since April 2025): functions run up to 1 min on free, 14 min on paid; multiple invocations share a single instance to reduce cold starts
- Bytecode caching on Node.js 20+ reduces cold start times

### Ease of Use
- Zero-config deployment from Git push
- Automatic preview deployments per PR
- Built-in analytics and speed insights
- Best-in-class developer experience for Next.js
- Instant rollbacks

### Portability
- **High lock-in risk**: Features like ISR, Image Optimization (next/image), Link prefetching, and caching are optimized for Vercel's infrastructure. Migrating away requires replacing these with custom implementations.
- Next.js 15 improved self-hosting support (custom cache handlers), but full feature parity elsewhere still requires effort.
- OpenNext project exists to bridge the gap but always lags behind Vercel releases.

### Next.js Compatibility
- **Best available**: Native support for all Next.js features including SSR, SSG, ISR, middleware, API routes, Edge Runtime, App Router, Server Components, Server Actions.
- New Next.js features land on Vercel first.

### Limitations
- Hobby plan: non-commercial use only, 10s serverless function timeout
- Pro plan: 60s serverless function timeout (14 min with Fluid Compute)
- 50 MB max serverless function size (compressed)
- Environment variables visible in dashboard (no secrets at rest encryption on Hobby)
- Costs can escalate unpredictably with traffic spikes

### Verdict
Best developer experience and Next.js support. Ideal for getting started quickly. Cost and lock-in become concerns at scale.

---

## 2. Netlify

**Overview**: Established JAMstack platform. Originally built for static sites, now supports SSR via the OpenNext adapter.

### Pricing (March 2026 -- Credit-Based Model)

Since September 2025, Netlify uses credit-based billing for all new accounts.

| Plan | Cost | Credits Included |
|---|---|---|
| Free | $0 | 300 credits/mo (hard limits, no overages) |
| Personal | $9/mo | 1,000 credits/mo |
| Pro | $20/mo | 5,000 credits/mo |

Credits cover: production deploys, compute (SSR), forms, bandwidth, web requests. Auto-recharge is off by default (prevents surprise bills). Concurrent build add-on: $40/extra slot.

**Legacy pricing** (accounts before Sept 2025): Free/Starter = 100 GB bandwidth + 300 build minutes; Pro = 1 TB bandwidth + 25K build minutes.

### Scalability
- Serverless function-based scaling (similar to Vercel)
- Global CDN for static assets
- No cold start issues for static content; SSR functions may have cold starts

### Ease of Use
- Git-based deployments with preview deploys
- Good CI/CD integration
- Plugin ecosystem for extending build pipeline
- Credit-based billing model is confusing and hard to predict actual costs

### Portability
- **Medium lock-in**: Uses OpenNext adapter for Next.js SSR, which is an open standard
- Netlify-specific features (Netlify Forms, Identity, Functions) create some lock-in if used
- Standard Docker-based apps can be migrated relatively easily

### Next.js Compatibility
- SSR support via OpenNext adapter -- always one step behind Vercel
- Supports App Router, Server Components, ISR
- Dedicated framework team ensures compatibility with major releases
- May lag on cutting-edge Next.js features

### Limitations
- Credit system makes cost prediction difficult
- SSR compute-heavy workloads drain credits quickly
- Free plan has hard limits (sites pause when credits exhausted)
- Next.js support depends on OpenNext adapter updates
- No native Docker deployment support

### Verdict
Viable for Next.js but not the best fit for SSR-heavy applications. Credit-based pricing adds unpredictability. Better suited for static-heavy sites.

---

## 3. AWS Amplify

**Overview**: AWS's managed frontend hosting service with built-in CI/CD. Supports Next.js SSR via Lambda@Edge.

### Pricing (March 2026)

| Resource | Free Tier (12 months) | Paid |
|---|---|---|
| Build minutes | 1,000/mo | $0.01/min (Standard), $0.025/min (Large) |
| Bandwidth | 15 GB/mo | $0.15/GB |
| Storage | 5 GB | $0.023/GB/mo |
| SSR requests | 500,000/mo | $0.30/million |
| SSR compute | 100 GB-hours/mo | $0.20/GB-hour |

New AWS accounts (after July 2025) receive $200 in free tier credits valid for 12 months.

### Scalability
- Auto-scales via AWS Lambda for SSR
- CloudFront CDN for global distribution
- Inherits AWS's massive infrastructure and regional presence
- No manual scaling configuration needed

### Ease of Use
- Git-based deployments (GitHub, GitLab, Bitbucket)
- AWS Console can be overwhelming compared to simpler platforms
- Good CI/CD pipeline built-in
- More complex initial setup than Vercel/Netlify
- Well-documented but AWS documentation style can be verbose

### Portability
- **Medium lock-in**: Standard Next.js app, but deployment config is AWS-specific
- Uses AWS Lambda and CloudFront under the hood
- Application code remains portable; infrastructure config does not
- Skills transfer within AWS ecosystem

### Next.js Compatibility
- Supports Next.js 12-15 with SSR
- **Does NOT support Edge API Routes** -- must use non-edge APIs and middleware
- **Does NOT support On-Demand ISR** (revalidation)
- Maximum build output size: 220 MB for SSR apps
- Node.js 20 and 22 supported (14, 16, 18 dropped Sept 2025)

### Limitations
- No Edge Runtime support (significant gap)
- No On-Demand ISR
- 220 MB max SSR build output
- Free tier expires after 12 months
- AWS billing complexity
- Cold starts on Lambda functions
- Slower to adopt new Next.js features compared to Vercel

### Verdict
Good choice if already invested in AWS ecosystem. Generous free tier but temporary. Notable gaps in Edge and ISR support make it less suitable for cutting-edge Next.js features.

---

## 4. Railway

**Overview**: Developer-focused PaaS with usage-based pricing. Deploys Docker containers with excellent DX.

### Pricing (March 2026)

| Plan | Cost | Included |
|---|---|---|
| Trial | Free (one-time) | $5 credit, 30-day limit |
| Hobby | $5/mo | $5 usage credit included |
| Pro | $20/mo | $20 usage credit included, team seats |
| Enterprise | Custom | Custom limits, SLA |

**Usage rates**: vCPU ~$0.000463/min, Memory ~$0.000231/GB/min, Egress $0.10/GB, Disk $0.25/GB/mo.

A typical small Next.js app (0.5 vCPU, 512 MB RAM) costs approximately $3-5/mo in usage.

### Scalability
- Vertical autoscaling (CPU/memory scale up to plan limits automatically)
- Horizontal scaling with configurable replicas (Pro plan)
- Regions: US-West, US-East, EU-West, Southeast Asia
- 5-minute request timeout
- Can experience cold starts when scaling from zero

### Ease of Use
- Excellent DX: connect GitHub repo, auto-detect framework, deploy
- Built-in PostgreSQL, Redis, and other databases as services
- Environment variable management in dashboard
- Logs, metrics, and observability built-in
- Supports deploying entire stack (frontend + backend + DB) in one project

### Portability
- **Low lock-in**: Runs standard Docker containers
- Uses Nixpacks for auto-detection (same as Coolify)
- Application code and Dockerfiles are fully portable
- Can use `railway.toml` for config but it is simple

### Next.js Compatibility
- Full SSR support via Docker/standalone output
- Middleware works (runs in Node.js, not Edge)
- API routes work normally
- ISR works with filesystem-based cache (single instance) or custom cache handler
- No native Edge Runtime (runs as Node.js server)

### Limitations
- Trial plan is only 30 days with $5 credit
- Hobby plan limited to $5 usage (may not cover high-traffic apps)
- 5-minute request timeout
- Limited regions compared to global edge platforms
- No built-in CDN (must add separately)
- Horizontal scaling requires Pro plan

### Verdict
Excellent balance of DX and cost. Ideal for deploying Next.js alongside a FastAPI backend in the same project. Low lock-in, predictable pricing. Best choice for full-stack deployments.

---

## 5. Render

**Overview**: Simple cloud platform focused on ease of use. Supports web services, static sites, databases, and cron jobs.

### Pricing (March 2026)

| Instance Type | Cost | Specs |
|---|---|---|
| Free | $0 | 750 hrs/mo, spins down after 15 min inactivity |
| Starter | $7/mo | 512 MB RAM, 0.5 CPU, no spin-down |
| Standard | $25/mo | 2 GB RAM, 1 CPU |
| Pro | $85/mo | 4 GB RAM, 2 CPU |

**Additional**: Bandwidth $30/100 GB overage, 100 GB/mo included on paid plans. Free PostgreSQL (1 GB, 90-day expiry on free tier).

### Scalability
- Manual scaling (choose instance type)
- No auto-scaling on web services
- Single region per service
- Available regions: US (Oregon, Ohio), EU (Frankfurt), Asia (Singapore)

### Ease of Use
- Very simple Git-based deployment
- Dashboard is clean and intuitive
- Built-in PostgreSQL, Redis
- Preview environments on PRs
- Less feature-rich than Railway but simpler

### Portability
- **Low lock-in**: Standard Docker containers or native runtimes
- `render.yaml` for infrastructure-as-code (simple format)
- Application code fully portable

### Next.js Compatibility
- Full SSR support via Docker or native Node.js runtime
- Middleware works in Node.js mode
- API routes work normally
- ISR works with filesystem cache (single instance)
- No Edge Runtime

### Limitations
- **Free tier spins down after 15 min of inactivity** (10-30 second cold starts)
- No auto-scaling for web services
- No built-in CDN
- Free PostgreSQL expires after 90 days
- Build times can be slow on free tier
- No horizontal scaling without multiple services

### Verdict
Simple and affordable for small projects. The free tier spin-down is a dealbreaker for production use. Paid Starter at $7/mo is reasonable. Less sophisticated than Railway for full-stack deployments.

---

## 6. Fly.io

**Overview**: Container-based platform optimized for running apps close to users in multiple regions simultaneously.

### Pricing (March 2026)

| Resource | Cost |
|---|---|
| Shared 1x CPU, 256 MB | ~$1.94/mo (continuous) |
| Shared 1x CPU, 1 GB | ~$5.70/mo (continuous) |
| Dedicated 1x CPU, 2 GB | ~$29/mo (continuous) |
| IPv4 address | $2/mo per app |
| Outbound bandwidth | $0.02/GB (NA/EU) |
| Persistent storage | $0.15/GB/mo |

**No free tier for new accounts** (as of 2024). Only a 2-hour or 7-day trial, whichever comes first.

Optional support plans: $29/mo or $99/mo.

### Scalability
- Machines auto-stop when idle, auto-start on request (pay only for active time)
- Multi-region deployment: deploy to 30+ regions worldwide
- Fast boot times (~300ms for lightweight apps)
- Scale to zero supported
- Horizontal scaling by adding machines in more regions

### Ease of Use
- CLI-based workflow (`flyctl`)
- Auto-generates Dockerfile for Next.js
- More DevOps knowledge required than Vercel/Railway
- Good documentation
- No web-based dashboard for deployment management (CLI-first)

### Portability
- **Low lock-in**: Standard Docker containers, `fly.toml` config
- Application code fully portable
- Infrastructure config is Fly-specific but simple

### Next.js Compatibility
- Full SSR support via Docker standalone output
- Middleware works in Node.js mode
- API routes work normally
- Multi-region deployment possible (unique advantage)
- No Edge Runtime (but multi-region Machines approximate edge behavior)

### Limitations
- No free tier (significant barrier for experimentation)
- $2/mo IPv4 charge per app adds up
- CLI-first workflow (no GitHub-integrated auto-deploy by default)
- Memory constraints on small instances can be tight for Next.js
- No built-in database (must provision separately)
- Requires more DevOps knowledge

### Verdict
Best for multi-region deployments where latency matters. Excellent infrastructure but steeper learning curve. The lack of free tier and CLI-first approach may deter some teams. Cost-effective for always-on services.

---

## 7. Coolify (Self-Hosted PaaS)

**Overview**: Open-source, self-hosted PaaS alternative to Vercel/Netlify. Install on any VPS for a Heroku-like experience.

### Pricing (March 2026)

| Option | Cost |
|---|---|
| Self-hosted (open source) | Free forever (you pay for VPS only) |
| Coolify Cloud (managed) | $5/mo per server |

**Total cost** = VPS cost + domain. A Hetzner CX22 (2 vCPU, 4 GB RAM) at ~$4/mo can host multiple applications.

### Scalability
- Manual scaling (add more VPS instances)
- No auto-scaling built-in
- Can deploy to multiple servers from one dashboard
- Load balancing via Traefik (built-in)
- Limited by VPS resources

### Ease of Use
- Web dashboard for deployment management
- Git push deploys (GitHub, GitLab, Bitbucket, Gitea)
- Automatic SSL via Let's Encrypt (Traefik)
- One-click database provisioning (PostgreSQL, Redis, MySQL, etc.)
- Nixpacks auto-detection for frameworks
- Preview deployments for PRs
- **Setup effort**: ~30 min to install Coolify on a VPS, then similar to managed PaaS

### Portability
- **No lock-in**: You own the server, the code, the data
- Standard Docker containers under the hood
- Can migrate to any other Docker-based platform
- Open source (Apache 2.0 license)

### Next.js Compatibility
- Full SSR support via Docker or Nixpacks
- Nixpacks auto-detects Next.js and builds accordingly
- **Known issue**: Next.js 15 + Nixpacks can fail due to legacy peer dependencies during npm install (workaround: use custom Dockerfile)
- Middleware, API routes, ISR all work in Node.js mode
- No Edge Runtime

### Limitations
- Requires VPS management knowledge (updates, security, monitoring)
- No global CDN (single server location unless you add Cloudflare)
- Nixpacks issues with some Next.js versions (use Dockerfile as fallback)
- Community support only (no SLA)
- Monitoring and alerting are basic compared to managed platforms
- You are responsible for backups, uptime, and security

### Verdict
Best value proposition for teams comfortable with basic server management. Combines the DX of managed PaaS with the cost of raw VPS hosting. Excellent for running frontend + backend + database on a single server. Add Cloudflare in front for CDN and DDoS protection.

---

## 8. Docker on VPS (DigitalOcean / Hetzner)

**Overview**: Direct Docker deployment on a Virtual Private Server. Maximum control, minimum cost.

### Pricing (March 2026)

**DigitalOcean Droplets:**

| Plan | Cost | Specs |
|---|---|---|
| Basic | $4/mo | 1 vCPU, 512 MB RAM, 10 GB SSD, 500 GB transfer |
| Basic | $6/mo | 1 vCPU, 1 GB RAM, 25 GB SSD, 1 TB transfer |
| Premium | $7/mo | 1 vCPU, 1 GB RAM, 25 GB NVMe, 1 TB transfer |

Per-second billing (as of Jan 2026). All include 500 GB/mo outbound transfer and free monitoring/firewall.

**Hetzner Cloud:**

| Plan | Cost | Specs |
|---|---|---|
| CX22 | ~$4/mo | 2 vCPU, 4 GB RAM, 40 GB SSD, 20 TB transfer |
| CX32 | ~$7/mo | 4 vCPU, 8 GB RAM, 80 GB SSD, 20 TB transfer |

**Note**: Hetzner price increase effective April 1, 2026 (~30-40% on some plans). CX22 expected to remain under $6/mo.

### Scalability
- Manual scaling only (resize droplet or add load balancer)
- DigitalOcean Load Balancer: $12/mo
- No auto-scaling without additional tooling (Kubernetes, Docker Swarm)
- Single region per server

### Ease of Use
- **High setup effort**: Must configure Docker, reverse proxy (Nginx/Caddy/Traefik), SSL, CI/CD pipeline, process management, monitoring
- No built-in Git deployment (must set up GitHub Actions or similar)
- Full control over every aspect of the stack
- Requires Linux system administration knowledge
- Typical setup: Docker Compose + Caddy/Nginx + Let's Encrypt + GitHub Actions

### Portability
- **No lock-in**: Standard Docker containers, any VPS provider works
- Fully portable between cloud providers
- Infrastructure as code via Docker Compose

### Next.js Compatibility
- Full SSR support via `output: 'standalone'` in next.config
- All features work: SSR, middleware, API routes, ISR
- Image optimization requires Sharp installed in Docker image
- No Edge Runtime (Node.js server only)
- Multi-stage Docker build reduces image from ~1 GB to ~100-200 MB

### Limitations
- No managed CI/CD (must build your own pipeline)
- No preview deployments without additional tooling
- No built-in monitoring/alerting (must add Grafana, Prometheus, etc.)
- You handle all security patches, backups, SSL renewal
- No CDN included (add Cloudflare for free)
- Single point of failure without redundancy setup
- Higher operational burden than any managed option

### Verdict
Lowest possible cost and maximum control. Best for teams with DevOps experience who want to optimize every dollar. Hetzner offers exceptional value (4 GB RAM for ~$4/mo). Consider Coolify on top of a VPS to get managed PaaS benefits without the managed PaaS price.

---

## Analysis by Use Case

### For This Project (Wellness Pledge)

The application has these specific needs:
- **NextAuth.js**: Requires server-side API routes (rules out pure static hosting)
- **OAuth flow**: Needs stable server-side callback URLs
- **Backend API connectivity**: FastAPI runs separately; frontend needs `NEXT_PUBLIC_API_BASE_URL`
- **Standalone Docker output**: Already configured for containerized deployment
- **Low-to-moderate traffic** (fitness commitment platform, not viral consumer app)

### Recommended Tiers

**Tier 1 -- Best Overall Value**:
1. **Railway** ($5/mo): Deploy Next.js + FastAPI + PostgreSQL in one project. Excellent DX, low lock-in, predictable costs. Auto-detects standalone Next.js.
2. **Coolify on Hetzner** (~$4-6/mo): Self-hosted PaaS with managed-like DX. Run entire stack on one server. Best cost-to-capability ratio.

**Tier 2 -- Best DX / Fast Start**:
3. **Vercel** (Free to $20/mo): Unbeatable Next.js DX, but only hosts frontend. Backend must be deployed separately. Lock-in risk and cost escalation at scale.

**Tier 3 -- Viable Alternatives**:
4. **Fly.io** (~$4-8/mo): Best multi-region option. Good for latency-sensitive deployments. Steeper learning curve.
5. **Render** ($7/mo Starter): Simple but less capable than Railway. Free tier spin-down is problematic.
6. **Docker on VPS** (~$4-6/mo): Maximum control, maximum effort. Use if you enjoy DevOps.

**Tier 4 -- Situational**:
7. **AWS Amplify**: Only if already deep in AWS. Missing Edge and On-Demand ISR support.
8. **Netlify**: Credit-based pricing is unpredictable. SSR support lags behind Vercel. Better for static sites.

---

## Key Takeaways

1. **Vercel is the best platform for Next.js features** but creates vendor lock-in and costs escalate with team size and traffic.

2. **Railway offers the best balance** for full-stack projects: deploy frontend, backend, and database together with excellent DX and predictable pricing.

3. **Coolify on a cheap VPS (Hetzner)** is the most cost-effective option for teams comfortable with basic server management -- you get 90% of the managed PaaS experience at 20% of the cost.

4. **Avoid Netlify for SSR-heavy Next.js apps** -- the credit-based pricing model is confusing and SSR support depends on the OpenNext adapter which lags behind.

5. **AWS Amplify has notable gaps** (no Edge Runtime, no On-Demand ISR) that may affect future Next.js feature adoption.

6. **All Docker-based platforms** (Railway, Render, Fly.io, Coolify, raw VPS) work well with the project's existing `standalone` output configuration.

7. **For this project's scale**, any option from $4-20/mo will handle the expected traffic. The decision should weigh DX, operational burden, and full-stack deployment convenience.

---

## Cross-Component Compatibility Analysis

This section evaluates how the frontend deployment options interact with the findings from the backend, database, and workers+Redis research. The goal is to identify which combinations work well together and which create friction.

### Constraint Summary from Other Components

Before evaluating pairings, these hard constraints narrow the field:

- **Backend**: APScheduler requires a long-lived process. AWS Lambda is disqualified. Render free tier kills the scheduler on spin-down. Cloud Run needs always-on CPU mode (extra cost).
- **Database**: Connection pooling is essential for serverless/multi-connection environments. Railway PG lacks built-in pooling. Fly.io PG is expensive at $38/mo entry.
- **Workers+Redis**: RQ workers need a persistent Redis instance. Render Redis free tier has no persistence (disqualified for RQ). Upstash free tier works for low volume. A code change to support `REDIS_URL` env var is needed regardless of platform.

### Pairing Analysis: Unified vs. Mixed Platforms

#### Option A: Railway All-in-One (Frontend + Backend + DB + Workers + Redis)

| Component | Service | Est. Cost |
|---|---|---|
| Frontend (Next.js) | Railway web service | ~$3-5/mo usage |
| Backend (FastAPI) | Railway web service | ~$3-5/mo usage |
| PostgreSQL | Railway managed PG | ~$10-18/mo |
| RQ Worker | Railway worker service | ~$3-5/mo usage |
| Redis | Railway managed Redis | ~$3-5/mo usage |
| **Total** | | **~$22-38/mo (Hobby) or within $20 Pro credit** |

**Networking**: All services communicate over Railway's private network. No public internet hops between frontend and backend API. The frontend's `NEXT_PUBLIC_API_BASE_URL` can point to an internal Railway service URL for server-side calls (NextAuth callbacks, SSR data fetching) while still exposing a public URL for client-side API calls.

**Strengths**: Single dashboard, single billing, zero networking configuration, shared environment variables across services, deploy everything from one `railway.toml`. Best developer experience for a small team.

**Weaknesses**: Railway PG has no built-in connection pooling -- the backend may need to manage pool size carefully or add PgBouncer as a sidecar service. Railway's 5-min request timeout is not a frontend concern (Next.js requests are fast) but could affect long-running backend API calls if any exist. Total cost may push past the $5 Hobby credit, requiring the $20 Pro plan. At $22-38/mo all-in, Railway is convenient but not the cheapest.

#### Option B: Coolify on Hetzner All-in-One (Everything on One Server)

| Component | Service | Est. Cost |
|---|---|---|
| All services | Hetzner CX22 (2 vCPU, 4 GB RAM) + Coolify | ~$4-6/mo |
| Domain + Cloudflare CDN | Free tier | $0 |
| **Total** | | **~$4-6/mo** |

**Networking**: All containers run on the same Docker network on a single server. Frontend-to-backend latency is sub-millisecond (localhost). No ingress/egress costs between services. Coolify's Traefik reverse proxy routes external traffic to the correct container by hostname.

**Strengths**: Lowest possible cost by a wide margin. A Hetzner CX22 with 4 GB RAM can comfortably run Next.js (~200 MB), FastAPI (~150 MB), PostgreSQL (~200 MB), Redis (~50 MB), and an RQ worker (~100 MB) simultaneously. Docker Compose or Coolify orchestrates everything. No inter-service networking complexity. Full control over PostgreSQL configuration including connection pooling (install PgBouncer in the same Compose stack).

**Weaknesses**: Single point of failure (one server). No geographic redundancy. Must manage server updates, backups, and monitoring yourself (Coolify helps but is not fully hands-off). If the CX22 runs out of RAM under load, you need to resize to CX32 (~$7/mo). No auto-scaling. Putting Cloudflare in front is strongly recommended for CDN, DDoS protection, and caching of static assets.

#### Option C: Vercel Frontend + Railway/Hetzner Backend Stack

| Component | Service | Est. Cost |
|---|---|---|
| Frontend (Next.js) | Vercel Pro | $20/user/mo |
| Backend (FastAPI) | Railway or Hetzner | $5-7/mo |
| PostgreSQL | Neon or Railway | $5-18/mo |
| Workers + Redis | Railway or Hetzner | $3-7/mo |
| **Total** | | **~$33-52/mo** |

**Networking**: This is a split-platform deployment. The frontend on Vercel must reach the backend API over the public internet. This introduces:
- **CORS configuration**: The FastAPI backend must allow requests from the Vercel frontend domain.
- **Latency**: Each SSR page that fetches data from the backend adds a network round-trip. If Vercel renders in a US edge region but the backend is in EU, this could be 100-200ms per API call.
- **Environment variables**: `NEXT_PUBLIC_API_BASE_URL` must point to the backend's public URL. NextAuth callbacks flow through Vercel's serverless functions to the backend -- ensure the backend is reachable and stable.
- **Cold starts compound**: If both Vercel serverless functions AND the backend have cold starts, the user experiences the sum of both delays.

**Strengths**: Best possible Next.js feature support (Vercel). Backend runs on a platform suited to long-lived processes (Railway/Hetzner). Clean separation of concerns.

**Weaknesses**: Most expensive option. Two platforms to manage. Cross-platform networking adds latency and CORS complexity. Vercel lock-in applies to the frontend. The cost premium over Railway or Coolify all-in-one is significant ($33-52 vs. $4-38) for marginal frontend DX gains.

#### Option D: Fly.io Frontend + Fly.io Backend + External DB

| Component | Service | Est. Cost |
|---|---|---|
| Frontend (Next.js) | Fly.io Machine (shared 1x, 512 MB) | ~$3-4/mo |
| Backend (FastAPI) | Fly.io Machine (shared 1x, 512 MB) | ~$3-4/mo |
| PostgreSQL | Neon Launch (external) | ~$5-10/mo |
| RQ Worker | Fly.io Machine | ~$2-3/mo |
| Redis | Upstash free tier | $0 |
| IPv4 addresses | 2-3 apps | $4-6/mo |
| **Total** | | **~$17-27/mo** |

**Networking**: Fly.io services in the same organization can communicate over a private IPv6 network (Flycast), avoiding public internet for frontend-to-backend calls. The database is external (Neon), so DB queries traverse the public internet -- Neon provides connection pooling and low-latency endpoints.

**Strengths**: Multi-region deployment possible (run frontend close to users, backend close to database). Fly.io Machines auto-stop when idle, so costs can be lower than estimates if traffic is low. Good fit if you want geographic flexibility later.

**Weaknesses**: No free tier. IPv4 charges ($2/app/mo) add up. CLI-first workflow is more complex than Railway or Coolify. Fly.io PG is expensive ($38/mo), so an external DB is strongly recommended -- but that adds another platform to manage. Operational overhead is higher than Railway.

### Cross-Cutting Concerns

#### 1. Frontend-to-Backend Networking

This is the most critical compatibility factor. The Next.js app needs to reach the FastAPI backend for:
- **Client-side API calls** (browser to backend): Always over public internet regardless of platform. CORS headers required on backend.
- **Server-side API calls** (NextAuth callbacks, SSR `fetch`): Can use private networking if frontend and backend are co-located.

**Unified platforms win here.** Railway private networking, Coolify/Docker localhost, and Fly.io Flycast all eliminate public internet hops for server-side calls. A Vercel frontend always requires public internet to reach any non-Vercel backend.

#### 2. Environment Variable Management

The frontend requires:
- `NEXT_PUBLIC_API_BASE_URL` -- must resolve to the backend (internal or public URL depending on deployment)
- `WHOOP_CLIENT_ID`, `WHOOP_CLIENT_SECRET` -- OAuth secrets for NextAuth
- `NEXTAUTH_URL` -- the canonical frontend URL
- `NEXTAUTH_SECRET` -- encryption key

On unified platforms (Railway, Coolify), all env vars live in one place and can reference other services by internal hostname. On split platforms (Vercel + Railway), you must manually coordinate URLs and ensure secrets are duplicated correctly across dashboards.

#### 3. Cost Efficiency at Different Scales

| Monthly Budget | Recommended Stack |
|---|---|
| **$4-6/mo** | Coolify on Hetzner CX22 (all components on one server) |
| **$15-25/mo** | Railway all-in-one (Hobby/Pro) with Railway PG + Redis |
| **$20-35/mo** | Fly.io frontend+backend + Neon DB + Upstash Redis |
| **$35-55/mo** | Vercel frontend + Railway backend + Neon DB |

The cheapest viable production stack is Coolify on Hetzner at ~$5/mo total. The most comfortable DX is Railway at ~$20-25/mo. Vercel only makes sense if Next.js edge features (ISR, image optimization, edge middleware) are critical -- they are not for this application, which uses CSR for authenticated pages and basic SSR for public pages.

#### 4. Database Connectivity from Frontend

The frontend does not connect directly to PostgreSQL -- all DB access goes through the FastAPI backend. However, NextAuth.js could optionally use a database adapter for session storage. The current architecture uses JWT sessions, which is the correct choice for deployment flexibility: no frontend-to-database connection needed.

If JWT sessions are maintained (recommended), the database choice has zero impact on frontend deployment. Any frontend platform works with any database platform.

#### 5. Worker/Redis Impact on Frontend

The RQ workers and Redis have no direct interaction with the frontend. The evaluator service communicates with the backend API via HTTP (using a bearer token), not with the frontend. This means:
- Workers can run anywhere without affecting frontend deployment choice
- Redis location is irrelevant to the frontend
- The only shared concern is that workers and backend must be able to reach each other

#### 6. Render Compatibility Warning

Render appears in both frontend and backend research as a viable option, but the other researchers found critical issues:
- **Render Redis free tier has no persistence** -- disqualifies it for RQ job queues
- **Render free tier spins down** -- kills APScheduler on the backend and causes 10-30s cold starts on the frontend

If using Render, you must use paid tiers for both frontend ($7/mo) and backend ($7/mo), plus paid Redis, pushing total cost to $20+/mo with fewer features than Railway at the same price point. **Render is not recommended as a unified platform for this project.**

#### 7. AWS Ecosystem Compatibility Warning

AWS Amplify (frontend) + AWS Lambda (backend) might seem like a natural pairing, but:
- Lambda is **disqualified** for the backend (APScheduler incompatibility)
- Amplify lacks Edge Runtime and On-Demand ISR support
- The remaining AWS option (ECS/Fargate for backend) costs $59.50/mo minimum

**AWS is not recommended for this project** unless there is an existing organizational commitment to the AWS ecosystem.

### Final Pairing Recommendations

**Recommended for early stage (MVP / launch)**:

1. **Coolify on Hetzner CX22** -- all components. ~$5/mo. Single server, Docker Compose, Coolify dashboard for deploys. Add Cloudflare free tier for CDN. Upgrade to CX32 ($7/mo) if RAM becomes tight. Best cost-to-capability ratio.

2. **Railway Pro** -- all components. ~$20-25/mo within the $20 credit. Best DX of any option. Single dashboard for frontend, backend, database, workers, Redis. Consider external Neon DB ($5/mo) if Railway PG pooling becomes an issue.

**Recommended for growth stage**:

3. **Fly.io frontend + backend + Neon DB + Upstash Redis**. ~$20-30/mo. Better multi-region story than Railway. More operational overhead but more infrastructure flexibility.

**Not recommended for this project**:
- Vercel + anything (cost premium for features this app does not need, cross-platform networking overhead)
- Netlify + anything (SSR lags behind, credit pricing unpredictable)
- AWS Amplify + anything (Lambda disqualified for backend, Amplify has feature gaps)
- Render as unified platform (Redis persistence and spin-down issues)

---

## Sources

- [Vercel Pricing](https://vercel.com/pricing)
- [Vercel Plans Documentation](https://vercel.com/docs/plans)
- [Vercel Fluid Compute](https://vercel.com/docs/fluid-compute)
- [Vercel Cost Optimization Guide](https://focusreactive.com/vercel-cost-optimization/)
- [Vercel Pricing Analysis (CostBench)](https://costbench.com/software/developer-tools/vercel/)
- [Netlify Pricing](https://www.netlify.com/pricing/)
- [Netlify Credit-Based Plans](https://docs.netlify.com/manage/accounts-and-billing/billing/billing-for-credit-based-plans/credit-based-pricing-plans/)
- [Netlify Credit-Based Pricing Announcement](https://www.netlify.com/changelog/netlify-pricing-update-introducing-credit-based-plans/)
- [Complete Guide to Netlify Pricing (Flexprice)](https://flexprice.io/blog/complete-guide-to-netlify-pricing-and-plans)
- [AWS Amplify Pricing](https://aws.amazon.com/amplify/pricing/)
- [AWS Amplify SSR Supported Features](https://docs.aws.amazon.com/amplify/latest/userguide/ssr-supported-features.html)
- [AWS Amplify Next.js Support](https://docs.aws.amazon.com/amplify/latest/userguide/ssr-amplify-support.html)
- [AWS Amplify vs Vercel 2026](https://www.agilesoftlabs.com/blog/2026/01/aws-amplify-vs-vercel-2026-complete)
- [Railway Pricing](https://docs.railway.com/pricing)
- [Railway Pricing Plans](https://docs.railway.com/pricing/plans)
- [Railway Scaling](https://docs.railway.com/reference/scaling)
- [Railway Deployment Regions](https://docs.railway.com/reference/deployment-regions)
- [Railway vs Render Comparison](https://thesoftwarescout.com/railway-vs-render-2026-best-platform-for-deploying-apps/)
- [Render Pricing](https://render.com/pricing)
- [Render Free Tier Limits](https://www.freetiers.com/directory/render)
- [Render Pricing Analysis (SaaS Price Pulse)](https://www.saaspricepulse.com/tools/render)
- [Fly.io Pricing](https://fly.io/pricing/)
- [Fly.io Resource Pricing](https://fly.io/docs/about/pricing/)
- [Fly.io Free Tier Status](https://www.saaspricepulse.com/tools/flyio)
- [Fly.io Next.js Deployment Guide](https://fly.io/docs/js/frameworks/nextjs/)
- [Coolify Official Site](https://coolify.io/)
- [Coolify GitHub](https://github.com/coollabsio/coolify)
- [Coolify Next.js Documentation](https://coolify.io/docs/applications/nextjs)
- [Vercel vs Coolify Cost Comparison (MassiveGRID)](https://massivegrid.com/blog/vercel-vs-self-hosted-coolify-cost-comparison/)
- [Self-Hosting Next.js with Coolify (Medium)](https://medium.com/better-dev-nextjs-react/self-hosting-next-js-with-coolify-escaping-the-95k-vercel-bill-d186f593a540)
- [DigitalOcean Droplet Pricing](https://www.digitalocean.com/pricing/droplets)
- [DigitalOcean VPS Hosting](https://www.digitalocean.com/solutions/vps-hosting)
- [Hetzner Cloud Pricing](https://www.hetzner.com/cloud)
- [Hetzner Cloud Review 2026 (Better Stack)](https://betterstack.com/community/guides/web-servers/hetzner-cloud-review/)
- [Hetzner Price Adjustment April 2026](https://www.hetzner.com/pressroom/statement-price-adjustment/)
- [10 Best Next.js Hosting Providers in 2026 (MakerKit)](https://makerkit.dev/blog/tutorials/best-hosting-nextjs)
- [Next.js Self-Hosting Guide](https://nextjs.org/docs/app/guides/self-hosting)
- [Next.js Deploying Guide](https://nextjs.org/docs/app/getting-started/deploying)
- [Next.js Vendor Lock-in Analysis](https://medium.com/@ss-tech/the-next-js-vendor-lock-in-architecture-a0035e66dc18)
- [Vercel Anti-Lock-in Blog Post](https://vercel.com/blog/vercel-the-anti-vendor-lock-in-cloud)
- [5 Ways to Deploy Next.js in 2026](https://temps.sh/blog/5-ways-to-deploy-nextjs-app)
- [Complete Guide to Deploying Next.js in 2026](https://dev.to/zahg_81752b307f5df5d56035/the-complete-guide-to-deploying-nextjs-apps-in-2026-vercel-self-hosted-and-everything-in-between-48ia)
