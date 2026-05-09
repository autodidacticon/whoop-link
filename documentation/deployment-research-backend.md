# Backend API Deployment Research

> Research date: March 2026
> Application: FastAPI Python 3.12 backend with PostgreSQL, OAuth2, APScheduler, JWT auth, Docker containerized

## Table of Contents

- [Quick Comparison Matrix](#quick-comparison-matrix)
- [Detailed Platform Analysis](#detailed-platform-analysis)
  - [1. Railway](#1-railway)
  - [2. Render](#2-render)
  - [3. Fly.io](#3-flyio)
  - [4. AWS ECS/Fargate](#4-aws-ecsfargate)
  - [5. AWS Lambda + API Gateway (Mangum)](#5-aws-lambda--api-gateway-mangum)
  - [6. Google Cloud Run](#6-google-cloud-run)
  - [7. DigitalOcean App Platform](#7-digitalocean-app-platform)
  - [8. Coolify (Self-Hosted)](#8-coolify-self-hosted)
  - [9. Docker on VPS](#9-docker-on-vps)
- [Key Considerations for This Application](#key-considerations-for-this-application)
- [Sources](#sources)

---

## Quick Comparison Matrix

| Platform | Monthly Cost (Low Traffic) | Free Tier | Cold Starts | Background Tasks (APScheduler) | Docker Support | Scalability | Deployment Complexity | Lock-in Risk |
|---|---|---|---|---|---|---|---|---|
| **Railway** | $5-10 | $5 credit (trial) | None (always-on) | Yes (in-process) | Native | Vertical + Horizontal | Very Low | Low |
| **Render** | $7-25 | 750 hrs (spins down) | ~30s on free tier | Yes (paid tiers) | Native | Auto (dedicated only) | Very Low | Low |
| **Fly.io** | $5-15 | 2-hour trial only | None (always-on) / configurable | Yes (always-on VMs) | Native | Scale-to-zero + multi-region | Low-Medium | Low |
| **AWS ECS/Fargate** | $35-70 | None meaningful | 20-60s (new tasks) | Yes | Native | Full auto-scaling | High | Medium |
| **AWS Lambda + Mangum** | $0-5 | 1M req/mo free | 200-800ms | **No** (stateless) | Container images | Automatic, massive | Medium | High |
| **Google Cloud Run** | $0-12 | 2M req/mo free | 2-8s (default) | Requires always-on CPU | Native | Auto 0-to-N | Medium | Medium |
| **DO App Platform** | $5-25 | Static sites only | None (always-on) | Yes (workers) | Native | Auto (dedicated only) | Low | Low |
| **Coolify (Self-Hosted)** | $0 + VPS cost | Free (open source) | None | Yes | Native (Docker Compose) | Manual | Medium | None |
| **Docker on VPS** | $4-7 (VPS cost) | None | None | Yes | Full control | Manual | Medium-High | None |

---

## Detailed Platform Analysis

### 1. Railway

**Overview**: Developer-friendly PaaS with usage-based pricing and instant deployments. Auto-detects frameworks using Nixpacks or supports custom Dockerfiles.

#### Pricing
- **Hobby Plan**: $5/month, includes $5 usage credit
- **Pro Plan**: $20/month, includes $20 usage credit
- **Resource Rates**: ~$10/GB/month memory, ~$20/vCPU/month
- **Managed PostgreSQL**: Included in usage credits, one-click deploy with persistent volumes
- **Estimated cost at 1k-10k req/day**: $5-15/month (likely within Hobby credits for a single small service)

#### Scalability
- Vertical scaling up to 8 vCPU / 8 GB RAM (Hobby) or 32 vCPU / 32 GB RAM (Pro)
- Horizontal scaling available
- No cold starts -- services run continuously
- No multi-region deployment

#### Ease of Use
- Git push to deploy, auto-detects Python/FastAPI
- Built-in environment variable management
- Integrated logging and monitoring dashboard
- CI/CD via GitHub integration

#### Portability
- Supports custom Dockerfiles -- easy to migrate away
- No proprietary runtime requirements
- Low lock-in risk

#### Python/FastAPI Compatibility
- ASGI/Uvicorn fully supported
- In-process background tasks (APScheduler) work fine
- WebSocket support available
- OAuth2 outbound HTTPS works without restrictions

#### Limitations
- **5-minute request timeout** -- a hard limit, no workaround
- Single region only (no geographic distribution)
- Hobby plan resource caps (8 GB RAM / 8 vCPU per service)
- $5 credit may not cover services with managed database and application together

---

### 2. Render

**Overview**: Straightforward PaaS with clear tiered pricing. Known for simplicity and Heroku-like experience.

#### Pricing
- **Free Tier**: 750 hours/month, 1 GB PostgreSQL (spins down after 15 min inactivity)
- **Starter**: $7/month (512 MB RAM, 0.5 vCPU shared)
- **Standard**: $25/month (2 GB RAM, 1 vCPU shared)
- **Managed PostgreSQL**: Free (1 GB), paid plans at $0.30/GB/month storage
- **Bandwidth**: $15 per 100 GB beyond plan inclusion
- **Estimated cost at 1k-10k req/day**: $7-25/month (Starter or Standard depending on load)

#### Scalability
- Autoscaling available only on dedicated CPU instances ($29+/month)
- Manual scaling on shared CPU tiers
- Free tier apps spin down after 15 minutes of inactivity (30+ second cold start on wake)
- Paid tier services are always-on

#### Ease of Use
- Git push to deploy, auto-detects Python
- Native background worker support (separate component type)
- Built-in cron jobs
- Good logging and alerting
- Simple dashboard

#### Portability
- Docker support for custom deployments
- Standard buildpacks -- no proprietary lock-in
- Easy to migrate

#### Python/FastAPI Compatibility
- Full ASGI/Uvicorn support
- Background workers as separate services
- WebSocket support (native, no extra config)
- In-process APScheduler works on paid tiers (always-on)

#### Limitations
- **Free tier spins down** -- not viable for production API with APScheduler
- **Request timeout**: Up to 100 minutes on paid plans (generous)
- WebSocket idle timeout of ~1-2 minutes on some tiers
- No multi-region
- Free PostgreSQL limited to 1 GB

---

### 3. Fly.io

**Overview**: Container-focused platform with global edge deployment. Runs Docker containers as Fly Machines with multi-region support.

#### Pricing
- **Free Tier**: Removed for new accounts (2-hour trial only); legacy accounts may have free allowances
- **Shared VM (256 MB)**: ~$2/month
- **Shared VM (1 GB)**: ~$5-7/month
- **Dedicated VM**: ~$10+/month
- **Persistent Volumes**: $0.15/GB/month
- **Managed Postgres (MPG)**: From $38/month; self-managed Fly Postgres from ~$2/month (dev)
- **Bandwidth**: $0.02/GB (North America/Europe)
- **Estimated cost at 1k-10k req/day**: $5-15/month (shared VM + self-managed Postgres volume)

#### Scalability
- Scale to zero supported (machines sleep when idle, wake on request)
- Multi-region deployment (global edge locations)
- Custom autoscaling based on concurrency, CPU, or custom metrics
- Configurable min/max instances

#### Ease of Use
- CLI-driven deployment (`flyctl deploy`)
- Dockerfile-based -- slightly more setup than Railway/Render
- Good monitoring and log tailing via CLI
- Less polished web dashboard than Railway/Render

#### Portability
- Pure Docker-based -- highly portable
- No proprietary runtime
- Low lock-in

#### Python/FastAPI Compatibility
- Full Docker support -- any ASGI server works
- Background tasks work (always-on machines)
- WebSocket support (though 4+ hour connections may be interrupted)
- In-process APScheduler works on always-running machines

#### Limitations
- **No free tier for new users** -- credit card required immediately
- Scale-to-zero means APScheduler won't run when scaled down (must keep min instances = 1)
- WebSocket connections may be interrupted after extended periods (4+ hours)
- Self-managed Postgres requires more operational knowledge
- Managed Postgres (MPG) starts at $38/month -- expensive for small projects

---

### 4. AWS ECS/Fargate

**Overview**: Fully managed container orchestration. Run Docker containers without managing servers. Enterprise-grade but complex.

#### Pricing
- **No free tier** for Fargate (EC2 launch type has limited free tier)
- **1 vCPU + 2 GB RAM**: ~$35/month (running 24/7)
- **0.25 vCPU + 0.5 GB RAM** (minimum): ~$9/month
- **Additional costs**: ALB (~$16/month), NAT Gateway ($32+/month if in private subnet), CloudWatch Logs, ECR storage
- **RDS PostgreSQL**: db.t3.micro ~$15/month (or Aurora Serverless v2 from ~$48/month)
- **Estimated cost at 1k-10k req/day**: $60-120/month (Fargate + ALB + RDS + networking)

#### Scalability
- Full auto-scaling based on CPU, memory, or custom CloudWatch metrics
- Target tracking and step scaling policies
- Multi-AZ and multi-region capable
- No cold starts for running tasks; new task provisioning takes 20-60 seconds

#### Ease of Use
- **High complexity**: VPC, subnets, security groups, IAM roles, task definitions, service definitions, ALB configuration
- CI/CD via CodePipeline, GitHub Actions, or third-party tools
- CloudWatch for logging (separate service)
- Requires significant AWS knowledge

#### Portability
- Docker-based containers are portable
- AWS-specific service mesh (ALB, CloudMap, etc.) creates operational lock-in
- Infrastructure-as-code (CDK/Terraform) helps but adds complexity

#### Python/FastAPI Compatibility
- Full Docker support -- any configuration works
- Background tasks, APScheduler, long-running processes all supported
- WebSocket support via ALB
- No request timeout limitations from the container side

#### Limitations
- **Expensive for small workloads** due to fixed costs (ALB, NAT Gateway)
- High operational complexity -- overkill for a single API service
- Cold starts of 20-60 seconds when scaling up new tasks
- Cost savings plans (1-year or 3-year commitments) required for meaningful discounts (20-52%)

---

### 5. AWS Lambda + API Gateway (Mangum)

**Overview**: Serverless execution model. FastAPI runs via the Mangum adapter, converting API Gateway events to ASGI. Pay-per-invocation with massive auto-scaling.

#### Pricing
- **Free Tier**: 1 million requests/month + 400,000 GB-seconds/month (never expires)
- **Requests**: $0.20 per million
- **Compute**: $0.0000166667/GB-second (x86), $0.0000133334/GB-second (ARM, 20% cheaper)
- **API Gateway**: $1.00 per million REST API requests, $3.50 per million HTTP API requests (first 300M)
- **Note**: As of August 2025, INIT phase (cold start) is now billed
- **Estimated cost at 1k-10k req/day**: $0-5/month (likely within free tier)

#### Scalability
- Automatic scaling to thousands of concurrent executions
- No capacity planning needed
- Cold starts: 200-800ms for Python/FastAPI (lightweight)
- Provisioned Concurrency eliminates cold starts (additional cost)

#### Ease of Use
- Medium complexity: SAM/Serverless Framework/CDK for deployment
- CloudWatch Logs for monitoring
- Local testing via SAM CLI
- API Gateway configuration adds complexity

#### Portability
- **High lock-in**: Mangum adapter, API Gateway events, Lambda-specific packaging
- Application code is portable, but deployment infrastructure is AWS-specific
- Migrating away requires removing Mangum layer and repackaging

#### Python/FastAPI Compatibility
- ASGI supported via Mangum adapter
- **APScheduler WILL NOT WORK** -- Lambda is stateless, no persistent process
- **No in-memory state** -- each invocation may run on a different instance
- **slowapi rate limiting (in-memory) WILL NOT WORK** -- no shared memory between invocations
- WebSocket support requires API Gateway WebSocket API (separate, complex setup)
- Request timeout: 29 seconds (API Gateway) or 15 minutes (Lambda function URL)

#### Limitations
- **Incompatible with in-process APScheduler** -- fundamentally stateless
- **Incompatible with in-memory rate limiting** -- no shared state
- **29-second timeout** via API Gateway REST/HTTP API
- No persistent connections (WebSockets require separate infrastructure)
- 10 GB container image size limit
- 6 MB response payload limit (API Gateway)
- Cold starts now billed (August 2025 change)
- Would require architectural changes: move scheduler to EventBridge/CloudWatch Events, rate limiting to DynamoDB/ElastiCache

---

### 6. Google Cloud Run

**Overview**: Serverless container platform. Run any Docker container with automatic scaling from zero. Sits between Lambda (serverless) and ECS (always-on containers).

#### Pricing
- **Free Tier**: 180,000 vCPU-seconds + 360,000 GiB-seconds + 2 million requests/month (specific regions only)
- **CPU**: $0.0000240/vCPU-second (~$62/vCPU/month always-on)
- **Memory**: $0.0000025/GiB-second (~$6.48/GiB/month always-on)
- **Requests**: $0.40 per million (beyond free 2M)
- **Always-on (1 vCPU, 512 MB)**: ~$12/month after free credits
- **Cloud SQL PostgreSQL**: db-f1-micro ~$8/month (or $0/month with free tier)
- **Estimated cost at 1k-10k req/day**: $0-15/month (may fit within free tier with always-on CPU)

#### Scalability
- Auto-scales from 0 to N instances
- Configurable minimum instances (set to 1+ to avoid cold starts)
- Concurrency: up to 1000 concurrent requests per instance
- Multi-region deployment possible

#### Ease of Use
- Deploy via `gcloud run deploy` with Dockerfile
- Good integration with Cloud Build for CI/CD
- Cloud Logging and Cloud Monitoring built in
- Medium complexity (IAM, service accounts, networking)

#### Portability
- Docker-based -- highly portable containers
- Some lock-in via Cloud SQL, Cloud Logging integrations
- Standard container format means easy migration

#### Python/FastAPI Compatibility
- Full Docker/ASGI support
- **APScheduler requires "always allocated CPU"** -- without it, CPU is throttled to near-zero between requests
- With always-allocated CPU and min-instances=1, APScheduler works
- WebSocket support available
- Request timeout: up to 3600 seconds (1 hour)

#### Limitations
- **Default behavior throttles CPU between requests** -- APScheduler fails without "always allocated CPU" mode
- Always-allocated CPU costs more (~30-40% premium over request-based)
- Cold starts: 2-8 seconds without minimum instances
- Free tier limited to specific regions (us-central1, us-east1, us-west1)
- Must set min-instances >= 1 for APScheduler (adds cost, loses scale-to-zero benefit)

---

### 7. DigitalOcean App Platform

**Overview**: Managed PaaS from DigitalOcean. Simpler than AWS, supports Docker containers and buildpacks with straightforward pricing.

#### Pricing
- **Free Tier**: Static sites only (no backend services)
- **Starter (shared)**: $5/month (1 vCPU, 512 MB RAM, 50 GB bandwidth)
- **Basic (shared)**: $10/month (1 vCPU, 1 GB RAM, 100 GB bandwidth)
- **Standard (shared)**: $12/month (1 vCPU, 1 GB RAM, 150 GB bandwidth)
- **Pro (shared)**: $25/month (1 vCPU, 2 GB RAM, 200 GB bandwidth)
- **Dedicated**: Starting at $29/month (1 vCPU, 512 MB RAM)
- **Managed PostgreSQL**: From $15/month (1 GB RAM, 10 GB storage)
- **Estimated cost at 1k-10k req/day**: $5-25/month (app) + $15/month (database) = $20-40/month

#### Scalability
- Autoscaling available only on dedicated CPU instances
- Manual scaling on shared instances
- Up to 250 containers per app
- No scale-to-zero

#### Ease of Use
- Git push to deploy, auto-detect or Dockerfile
- Clean dashboard
- Built-in background workers (separate component type)
- Cron job support
- Per-second billing (as of Jan 2026)

#### Portability
- Docker support -- portable containers
- Low lock-in
- Standard deployment patterns

#### Python/FastAPI Compatibility
- Full Python/ASGI support
- Background workers available as separate services
- In-process APScheduler works (always-on services)
- WebSocket support (with some idle timeout issues at ~1-2 minutes)

#### Limitations
- **No free tier for backend services**
- WebSocket idle connections may be closed after 1-2 minutes
- No sticky sessions (impacts WebSocket at scale)
- Autoscaling only on dedicated (more expensive) instances
- Managed PostgreSQL adds $15+/month

---

### 8. Coolify (Self-Hosted)

**Overview**: Open-source, self-hosted PaaS alternative. Install on any VPS for a Heroku/Vercel-like experience with full control. Uses Docker under the hood with Traefik for routing.

#### Pricing
- **Self-Hosted**: Free forever (open source, all features included)
- **Cloud Managed**: From $5/month per server
- **Total cost**: Only the underlying VPS (see VPS pricing below)

#### Scalability
- Limited to the resources of your VPS(es)
- No built-in auto-scaling
- Can manage multiple servers from one Coolify instance
- Manual horizontal scaling by adding servers

#### Ease of Use
- Web UI for deployments, environment variables, domains
- Git integration (GitHub, GitLab, Bitbucket)
- Docker Compose support -- reads your existing docker-compose.yml
- Automatic SSL via Let's Encrypt (Traefik)
- Built-in CI/CD
- **Medium complexity**: Initial VPS setup + Coolify installation, then PaaS-like experience

#### Portability
- **Zero lock-in** -- standard Docker/Docker Compose
- Can migrate by simply deploying containers elsewhere
- All configuration is visible and exportable

#### Python/FastAPI Compatibility
- Full Docker support -- runs anything
- APScheduler, background tasks, long-running processes all work
- WebSocket support (Traefik handles proxying)
- No request timeout limitations (you control the proxy)

#### Limitations
- **You manage the server** -- OS updates, security patches, disk space, backups
- No automatic failover or high availability (unless you set it up)
- Database backups are manual or require configuring S3-compatible storage
- Monitoring/alerting is basic -- you may want external tools
- Single point of failure unless you configure multiple servers

---

### 9. Docker on VPS (DigitalOcean, Hetzner, Linode)

**Overview**: Run your Docker containers directly on a VPS using docker-compose. Maximum control, lowest cost, most operational responsibility.

#### Pricing

| Provider | Smallest Plan | 2 GB RAM Plan | Notes |
|---|---|---|---|
| **Hetzner** (CX) | $3.49/mo (2 vCPU, 4 GB) | Included in smallest | Cheapest; EU-only for cheapest plans; price increase April 2026 |
| **DigitalOcean** | $4/mo (1 vCPU, 512 MB) | $12/mo (1 vCPU, 2 GB) | 500 GB free bandwidth; 1-click Docker app |
| **Linode/Akamai** | $5/mo (1 vCPU, 1 GB) | $12/mo (1 vCPU, 2 GB) | 1 TB transfer included |

- **PostgreSQL**: Runs on same VPS (no additional cost) or managed DB ($15+/month)
- **Estimated cost at 1k-10k req/day**: $4-12/month total (app + database on same VPS)

#### Scalability
- Vertical: Resize the VPS (brief downtime)
- Horizontal: Manual -- add VPS instances with load balancer
- No auto-scaling
- No cold starts (always running)

#### Ease of Use
- **Medium-High complexity**: Server setup, Docker installation, SSL (Certbot/Traefik), firewall, CI/CD pipeline
- Deployment via SSH + docker-compose pull/up, or tools like Kamal, Disco
- Manual log management (or configure log shipping)
- Manual monitoring setup

#### Portability
- **Zero lock-in** -- standard Docker containers
- Move to any other VPS provider or platform
- docker-compose.yml is universally portable

#### Python/FastAPI Compatibility
- **Full control** -- any Python version, any ASGI server, any configuration
- APScheduler works perfectly (persistent process)
- WebSocket support (configure Nginx/Traefik/Caddy as reverse proxy)
- No request timeout limitations
- slowapi rate limiting works (single process, in-memory is fine)

#### Limitations
- **Full operational responsibility**: Security updates, backups, SSL renewal, monitoring
- No automatic failover
- Single server = single point of failure
- CI/CD requires manual setup (GitHub Actions, etc.)
- Database backups are your responsibility

---

## Key Considerations for This Application

### Critical Requirement: APScheduler (In-Process Background Tasks)

The application runs APScheduler in-process for token refresh. This is a **hard requirement** that eliminates or complicates certain platforms:

| Platform | APScheduler Compatible? | Notes |
|---|---|---|
| Railway | Yes | Always-on process |
| Render (paid) | Yes | Always-on on paid tiers |
| Render (free) | **No** | Spins down after 15 min |
| Fly.io | Yes | Must keep min instances >= 1 |
| AWS Fargate | Yes | Always-on tasks |
| AWS Lambda | **No** | Stateless -- fundamentally incompatible |
| Cloud Run | **Conditional** | Requires always-allocated CPU + min instances >= 1 |
| DO App Platform | Yes | Always-on services |
| Coolify / VPS | Yes | Full control |

### Critical Requirement: In-Memory Rate Limiting (slowapi)

slowapi uses in-memory storage by default. This works on single-instance deployments but breaks with multiple instances or serverless:

| Platform | In-Memory Rate Limiting? | Notes |
|---|---|---|
| Single-instance PaaS | Yes | Railway, Render, Fly (1 instance) |
| Multi-instance PaaS | **No** | Need Redis/external store for distributed rate limiting |
| AWS Lambda | **No** | No shared memory between invocations |
| Cloud Run (scale > 1) | **No** | Each instance has separate memory |

### Cost Summary for Moderate Usage (1k-10k req/day)

Ranked by estimated monthly cost (app + database):

1. **Docker on Hetzner VPS**: ~$4-7/month (self-managed PostgreSQL on same VPS)
2. **AWS Lambda + Mangum**: ~$0-5/month (requires architectural changes -- not recommended)
3. **Railway**: ~$5-15/month (managed PostgreSQL included in credits)
4. **Fly.io**: ~$5-15/month (self-managed Fly Postgres)
5. **Google Cloud Run**: ~$8-20/month (with Cloud SQL free tier or micro)
6. **Coolify on Hetzner**: ~$4-7/month (VPS cost only)
7. **Render**: ~$7-25/month (app) + $0-7/month (free/starter DB)
8. **DigitalOcean App Platform**: ~$20-40/month (app + managed DB)
9. **AWS ECS/Fargate**: ~$60-120/month (Fargate + ALB + RDS + networking)

---

## Sources

### Railway
- [Railway Pricing](https://railway.com/pricing)
- [Railway Pricing Documentation](https://docs.railway.com/pricing)
- [Railway Pricing Plans Reference](https://docs.railway.com/reference/pricing/plans)
- [Deploy FastAPI on Railway](https://railway.com/deploy/fastapi-1)
- [Railway FastAPI Guide](https://docs.railway.com/guides/fastapi)
- [Railway PostgreSQL Documentation](https://docs.railway.com/databases/postgresql)
- [Railway Pricing 2026 - SaaS Price Pulse](https://www.saaspricepulse.com/tools/railway)
- [Railway vs Render 2026 Comparison](https://thesoftwarescout.com/railway-vs-render-2026-best-platform-for-deploying-apps/)
- [Railway 5-Minute Request Timeout Workaround](https://station.railway.com/questions/any-workarounds-for-the-5-min-request-ti-b055adde)

### Render
- [Render Pricing](https://render.com/pricing)
- [Render Free Tier Infographic](https://www.freetiers.com/directory/render)
- [FastAPI Deployment Options on Render](https://render.com/articles/fastapi-deployment-options)
- [Render Pricing 2026 - SaaS Price Pulse](https://www.saaspricepulse.com/tools/render)
- [Render PostgreSQL Flexible Plans](https://render.com/docs/postgresql-refresh)
- [WebSockets on Render](https://render.com/docs/websocket)
- [Render vs Railway Comparison](https://render.com/articles/render-vs-railway)
- [Render Free Tier Spin Down Discussion](https://community.render.com/t/do-web-services-on-a-free-tier-go-to-sleep-after-some-time-inactive/3303)

### Fly.io
- [Fly.io Pricing](https://fly.io/pricing/)
- [Fly.io Resource Pricing Documentation](https://fly.io/docs/about/pricing/)
- [Fly.io Free Allowance 2026 - SaaS Price Pulse](https://www.saaspricepulse.com/tools/flyio)
- [What Is Fly.io - Complete Guide 2026](https://kuberns.com/blogs/post/what-is-flyio/)
- [Fly.io Pricing Calculator](https://fly.io/calculator)
- [Fly.io Managed Postgres](https://fly.io/mpg)
- [Fly.io Autoscaling](https://fly.io/autoscaling)
- [Fly.io Scale to Zero Guide](https://www.jacobparis.com/content/fly-autoscale-to-zero)
- [Fly.io Pricing Breakdown - Orb](https://www.withorb.com/blog/flyio-pricing)

### AWS ECS/Fargate
- [AWS Fargate Pricing](https://aws.amazon.com/fargate/pricing/)
- [Amazon ECS Pricing](https://aws.amazon.com/ecs/pricing/)
- [AWS Fargate Pricing Explained 2025](https://cloudchipr.com/blog/aws-fargate-pricing)
- [Amazon ECS Pricing Guide - Cloud Burn](https://cloudburn.io/blog/amazon-ecs-pricing)
- [Fargate Cold Starts - Sub-5-Second Task Launches](https://aws.plainenglish.io/taming-cold-starts-on-aws-fargate-the-architecture-behind-sub-5-second-task-launches-622ebd73b051)

### AWS Lambda + API Gateway
- [AWS Lambda Pricing](https://aws.amazon.com/lambda/pricing/)
- [AWS Lambda Cost Breakdown 2026 - Wiz](https://www.wiz.io/academy/cloud-cost/aws-lambda-cost-breakdown)
- [AWS Lambda Pricing Guide 2026](https://go-cloud.io/aws-lambda-pricing/)
- [Mangum - ASGI Adapter for Lambda](https://mangum.fastapiexpert.com/)
- [Simple Serverless FastAPI with AWS Lambda](https://www.deadbear.io/simple-serverless-fastapi-with-aws-lambda/)
- [Deploy FastAPI on AWS Lambda with Docker 2025](https://dev.to/dev_insights/deploy-fastapi-on-aws-lambda-with-docker-2025-3a3a)
- [FastAPI Lambda Container - Serverless 2026](https://rafrasenberg.com/fastapi-lambda/)
- [AWS Lambda Cold Starts 2025 Cost Analysis](https://edgedelta.com/company/knowledge-center/aws-lambda-cold-start-cost)

### Google Cloud Run
- [Cloud Run Pricing](https://cloud.google.com/run/pricing)
- [Cloud Run Pricing Guide 2025](https://cloudchipr.com/blog/cloud-run-pricing)
- [Cloud Run Free Tier Infographic](https://www.freetiers.com/directory/google-cloud-run)
- [Cloud Run Always-On CPU Allocation](https://cloud.google.com/blog/products/serverless/cloud-run-gets-always-on-cpu-allocation)
- [Cloud Run Background Work with Always-On CPU](https://cloud.google.com/blog/topics/developers-practitioners/use-cloud-run-always-cpu-allocation-background-work)
- [Cloud Run Request Timeout Configuration](https://docs.google.com/run/docs/configuring/request-timeout)
- [Cold Start Mitigation on Cloud Run](https://medium.com/google-cloud/3-solutions-to-mitigate-the-cold-starts-on-cloud-run-8c60f0ae7894)
- [Cloud Run Quotas and Limits](https://cloud.google.com/run/quotas)

### DigitalOcean App Platform
- [App Platform Pricing](https://www.digitalocean.com/pricing/app-platform)
- [App Platform Pricing Documentation](https://docs.digitalocean.com/products/app-platform/details/pricing/)
- [App Platform Limits](https://docs.digitalocean.com/products/app-platform/details/limits/)
- [App Platform Workers Documentation](https://docs.digitalocean.com/products/app-platform/how-to/manage-workers/)
- [Droplet Pricing](https://www.digitalocean.com/pricing/droplets)

### Coolify
- [Coolify Official Site](https://coolify.io/)
- [Coolify Pricing](https://coolify.io/pricing)
- [Coolify Self-Hosted](https://coolify.io/self-hosted)
- [Coolify GitHub Repository](https://github.com/coollabsio/coolify)
- [Coolify PostgreSQL Documentation](https://coolify.io/docs/databases/postgresql)
- [Coolify Docker Compose Guide](https://ironsoftware.com/enterprise/securedoc/blog/using-ironsecuredoc/coolify-docker-compose/)
- [Vercel vs Coolify Cost Comparison 2026](https://massivegrid.com/blog/vercel-vs-self-hosted-coolify-cost-comparison/)

### VPS Providers
- [Hetzner Cloud](https://www.hetzner.com/cloud)
- [Hetzner Cloud Review 2026 - Better Stack](https://betterstack.com/community/guides/web-servers/hetzner-cloud-review/)
- [Hetzner Price Adjustment Notice](https://docs.hetzner.com/general/infrastructure-and-availability/price-adjustment/)
- [Hetzner Pricing Calculator March 2026](https://costgoat.com/pricing/hetzner)
- [Deploy FastAPI on Hetzner with Kamal](https://www.ianwootten.co.uk/2024/10/13/deploying-a-fastapi-app-to-hetzner-with-kamal/)
- [DigitalOcean Droplets](https://www.digitalocean.com/products/droplets)
- [DigitalOcean VPS Hosting Plans](https://www.digitalocean.com/solutions/vps-hosting)
- [Linode/Akamai Cloud Pricing](https://www.linode.com/pricing/)
- [Deploy FastAPI on VPS - TurboCloud](https://turbocloud.dev/book/deploy-fastapi/)

### General Comparisons
- [Python Hosting Options Compared 2025](https://www.nandann.com/blog/python-hosting-options-comparison)
- [Fly.io vs Railway 2026 Comparison](https://thesoftwarescout.com/fly-io-vs-railway-2026-which-developer-platform-should-you-deploy-on/)
- [Railway vs Render vs Fly.io ROI Comparison](https://medium.com/ai-disruption/railway-vs-fly-io-vs-render-which-cloud-gives-you-the-best-roi-2e3305399e5b)
- [25+ Best PaaS Providers 2026](https://www.codecapsules.io/blog/best-paas-providers-2026)
- [Coolify Alternatives 2026](https://northflank.com/blog/coolify-alternatives-in-2026)

---

## Cross-Component Compatibility Analysis

This section analyzes how the backend API deployment choice constrains or enables the database, worker/Redis, and frontend components. It is based on the findings of all four deployment research reports.

### System Architecture Summary

The Wellness Pledge system has four deployed components with the following runtime connections:

```
[Frontend (Next.js)]  --HTTPS/CORS-->  [Backend API (FastAPI)]  --SQL-->  [PostgreSQL]
                                              |                              ^
                                              | (JWT Bearer)                 | (SQL)
                                              v                              |
                                       [Evaluator Workers (RQ)]  --Redis-->  [Redis]
                                              |
                                              v
                                       [WHOOP API (external)]
```

Key connection patterns from the codebase:
- **Frontend to Backend**: HTTPS with CORS (`cors_origins` config in `api/config.py`). Frontend URL configured via `NEXT_PUBLIC_API_BASE_URL`.
- **Backend to PostgreSQL**: SQLAlchemy connection pool (`pool_size=10`, `max_overflow=20` in `api/database.py`). Connection string via `DATABASE_URL`.
- **Workers to Backend API**: HTTP with JWT Bearer token (`API_BASE_URL` + `BEARER_TOKEN` in `evaluator/tasks.py`). Uses the generated `pledge_api` Python client.
- **Workers to PostgreSQL**: No direct connection. Workers talk to the database only through the Backend API.
- **Workers to Redis**: `REDIS_HOST` + `REDIS_PORT` (currently no `REDIS_URL` support -- noted as a needed code change in the workers report).
- **Backend APScheduler (token refresh)**: In-process, connects to PostgreSQL via the same engine as the API. No external dependencies.

### Constraint 1: Backend and Database Must Have Low-Latency Connectivity

The backend API opens a SQLAlchemy connection pool of 10-30 connections and holds them open. This means:

| Backend Platform | Compatible Database Options | Networking |
|---|---|---|
| **Railway** | Railway PG (internal), Neon (external), Supabase (external), any external | Internal networking for Railway PG; public internet for others |
| **Render** | Render PG (internal), Neon (external), any external | Internal networking for Render PG; public internet for others |
| **Fly.io** | Fly Managed PG (internal), Neon (external), any external | Private networking (`.internal` DNS) for Fly PG; public internet for others |
| **AWS Fargate** | AWS RDS (VPC), any external via NAT | VPC peering for RDS (lowest latency); NAT Gateway for external DB adds $32+/mo |
| **Cloud Run** | Cloud SQL (VPC connector), Neon (external), any external | Cloud SQL proxy for lowest latency; VPC connector for private networking |
| **DO App Platform** | DO Managed DB (internal), any external | Internal networking for DO DB; public internet for others |
| **Coolify / VPS** | Same-server PG (localhost), any external | Localhost is zero-latency; external adds network hop |

**Connection pooling impact**: The database research identified that connection pooling is critical because both the API (pool of 10-30) and the evaluator workers share the same database. Platforms without built-in PgBouncer (Railway PG, Render PG) require deploying a separate pooler. On a VPS, PgBouncer runs alongside PostgreSQL on the same machine.

**Best pairings for latency and pooling**:
- Railway backend + Neon DB (built-in pooling, ~1-5ms external latency)
- Fly.io backend + Fly Managed PG (private networking + built-in pooling, but $38/mo minimum)
- VPS backend + same-server PG + PgBouncer (zero network latency, DIY pooling)
- DO App Platform + DO Managed DB (internal networking + built-in PgBouncer)

### Constraint 2: Workers Must Reach Both the Backend API and Redis

The evaluator workers connect to two services:
1. **Backend API** via HTTP (`API_BASE_URL`) -- used to fetch pledges and update statuses
2. **Redis** via TCP (`REDIS_HOST:REDIS_PORT`) -- used for the RQ job queue

This creates a three-way networking requirement: workers need routes to both the API and Redis.

| Scenario | API Connection | Redis Connection | Complexity |
|---|---|---|---|
| **All on Railway** | Internal (`*.railway.internal`) | Internal | Lowest -- all services discover each other via internal DNS |
| **All on Render** | Internal (private service) | Internal (Render Redis) | Low -- private service mesh |
| **All on Fly.io** | Internal (`*.internal`) | Upstash (external TLS) or Fly Redis | Low-Medium -- internal for API, external for Upstash Redis |
| **All on one VPS** | `localhost:8000` | `localhost:6379` | Lowest -- everything is localhost |
| **Mixed: Vercel frontend + Railway backend + Fly workers** | Public HTTPS (Railway URL) | Upstash (external TLS) | Medium -- workers hit API over public internet |
| **Mixed: Vercel frontend + VPS (API+DB+Redis+Workers)** | `localhost:8000` (workers) / Public HTTPS (frontend) | `localhost:6379` | Low for workers, simple CORS for frontend |

**Critical finding**: Because workers connect to the API via HTTP (not directly to the database), workers do NOT need to be colocated with the database. They only need network access to the API's public or internal URL. This provides significant flexibility -- workers can run on a different platform than the API without performance penalty (evaluations are periodic, not latency-sensitive).

### Constraint 3: Frontend-to-Backend CORS Configuration

The frontend calls the backend API from the browser. This means:
- The backend must accept CORS requests from the frontend's origin
- The `cors_origins` setting in `api/config.py` must include the frontend's deployed URL
- Credentials (`allow_credentials=True`) means the origin cannot be `*` -- it must be explicit

| Frontend Host | Backend Host | CORS Configuration Required |
|---|---|---|
| Vercel (`app.example.com`) | Railway (`api.example.com`) | `CORS_ORIGINS=["https://app.example.com"]` |
| Vercel (`app.example.com`) | Same VPS with different subdomain | `CORS_ORIGINS=["https://app.example.com"]` |
| Railway (`app.example.com`) | Railway (`api.example.com`) | `CORS_ORIGINS=["https://app.example.com"]` -- still cross-origin even on same platform |
| Same VPS behind reverse proxy | Same VPS (proxied to `:8000`) | If same domain via path routing (`/api`), no CORS needed. If subdomains, CORS required. |

**Path-based routing eliminates CORS entirely**: If both frontend and API are behind the same reverse proxy (Nginx, Caddy, Traefik) on the same domain -- e.g., `example.com/` serves Next.js and `example.com/api/` proxies to FastAPI -- then no CORS headers are needed. This is only possible on VPS/Coolify setups or platforms that support custom routing rules.

**Trusted Host middleware**: The production config in `middleware.py` restricts allowed hosts to `api.whoop-link.com` and `staging-api.whoop-link.com`. This must be updated to match whatever domain the backend is deployed to.

### Constraint 4: APScheduler Eliminates Serverless and Scale-to-Zero

The `token_refresh_service.py` runs APScheduler in the same process as the FastAPI server. This scheduler periodically refreshes WHOOP OAuth tokens by querying the database and making outbound HTTPS calls. It requires:
- A continuously running process (not invoked per-request)
- Access to the database connection pool
- Outbound HTTPS to the WHOOP API

This is a hard constraint that shapes the entire deployment:

| Platform Category | APScheduler Status | Workaround |
|---|---|---|
| Always-on PaaS (Railway, Render paid, DO App Platform) | Works natively | None needed |
| VPS / Coolify | Works natively | None needed |
| Fly.io (min instances >= 1) | Works | Must configure `min_machines_running = 1` in `fly.toml` |
| Cloud Run (always-allocated CPU, min instances >= 1) | Works with config | Must set `--cpu-always-allocated` and `--min-instances=1` (increases cost) |
| AWS Lambda | **Incompatible** | Would require extracting token refresh into EventBridge + separate Lambda |
| Cloud Run (default, scale-to-zero) | **Breaks** | CPU throttled between requests kills the scheduler |
| Render free tier | **Breaks** | Service spins down after 15 min, scheduler dies |

**If migrating to serverless later**: The token refresh service could be extracted into a standalone scheduled task (cron job, Cloud Scheduler, EventBridge rule). This would decouple the scheduler from the API process and enable serverless deployment. But this is an architectural change, not a configuration change.

### Constraint 5: In-Memory Rate Limiting (slowapi) and Scaling

The `middleware.py` instantiates slowapi with `Limiter(key_func=get_remote_address)` using the default in-memory storage. This means:

- **Single instance**: Works correctly. All requests hit the same memory.
- **Multiple instances**: Each instance tracks rates independently. A client could get N times the intended rate limit by hitting N instances.
- **Serverless / per-request**: Completely broken. No memory persists between invocations.

At the current scale (1k-10k req/day, single API instance), this is not a problem on any always-on platform. If horizontal scaling is needed later, slowapi supports Redis as a backend storage, which would share rate state across instances. This is a code change (pass `storage_uri` to the `Limiter` constructor) but a minor one.

### Combined Cost Projections (Full Stack)

These estimates combine backend API + database + workers + Redis + frontend hosting for moderate usage (1k-10k req/day):

| Stack Combination | API | Database | Workers + Redis | Frontend | Total/mo | Notes |
|---|---|---|---|---|---|---|
| **Hetzner VPS + Coolify (all-in-one)** | $0 (same VPS) | $0 (same VPS) | $0 (same VPS) | $0 (same VPS) | **$4-7** | Single CX22 runs everything. Cheapest possible. DIY ops. |
| **Hetzner VPS (backend) + Vercel (frontend)** | $0 (same VPS) | $0 (same VPS) | $0 (same VPS) | $0 (Vercel free) | **$4-7** | Best frontend DX with cheapest backend. CORS required. |
| **Railway (all-in-one)** | ~$5-10 | ~$10-18 (Railway PG) | ~$15-19 | ~$5-10 | **$35-57** | Simplest deployment. Single platform. Usage may exceed Hobby credits. |
| **Railway API + Neon DB + Fly workers + Vercel frontend** | ~$5-10 | ~$5-10 | ~$0-7 | $0 (free) | **$10-27** | Best-of-breed per component. More env vars to manage. |
| **Render (all-in-one)** | $7-25 | $7-15 (Render PG) | $14 (workers) + $10 (Redis) | $7+ | **$45-72** | Clean separation. Purpose-built worker type. More expensive. |
| **Fly.io API + Neon DB + Fly workers + Upstash Redis + Vercel frontend** | ~$5-7 | ~$5-10 | ~$0-7 + $0 | $0 (free) | **$10-24** | Good value. Multi-region possible. No free tier for new Fly users. |
| **DO App Platform + DO Managed DB** | $5-25 | $15 | $10 + Upstash $0 | $5-25 | **$35-65** | Predictable pricing. Built-in PgBouncer. |
| **AWS Fargate + RDS + ElastiCache** | $35-70 | $15-25 | $15 + $12.50 + $32 NAT | Vercel $0 | **$110-172** | Enterprise-grade. Massive overkill for current scale. |

### Platform Combination Recommendations

#### Cheapest viable production stack: Hetzner VPS + Coolify + Vercel
- **Cost**: ~$4-7/month (VPS) + $0 (Vercel free tier for frontend)
- **Architecture**: Single Hetzner CX22 runs API + PostgreSQL + PgBouncer + Redis + Workers via Docker Compose, managed through Coolify UI. Frontend on Vercel for best developer experience and CDN.
- **CORS**: Required (Vercel domain to VPS domain). Set `CORS_ORIGINS` to include the Vercel URL.
- **Networking**: All backend components on localhost. Workers reach API at `localhost:8000`. Frontend reaches API at `https://api.yourdomain.com` (public).
- **Tradeoff**: Single point of failure. You manage the server. But at $4-7/month, you can afford a second VPS for staging.

#### Best developer experience: Railway (API + DB + Workers + Redis) + Vercel (frontend)
- **Cost**: ~$20-40/month (Railway, depending on usage) + $0 (Vercel)
- **Architecture**: Each component is a Railway service in one project. Internal networking connects everything. Frontend on Vercel for SSR performance and CDN.
- **CORS**: Required (Vercel domain to Railway domain).
- **Networking**: Railway internal DNS for API-to-DB, Workers-to-API, Workers-to-Redis. All auto-discovered via environment variables.
- **Tradeoff**: Cost adds up fast once you have API + DB + 2 workers + Redis all consuming resources. Railway PG lacks connection pooling (deploy PgBouncer as another service, or use Neon externally).

#### Best balance of cost, reliability, and simplicity: Mixed stack
- **API**: Railway or Fly.io ($5-10/month)
- **Database**: Neon Launch ($5-10/month) -- built-in pooling, PITR, scale-to-zero saves money at low traffic
- **Workers + Redis**: Fly.io machines + Upstash free ($0-7/month)
- **Frontend**: Vercel free tier ($0)
- **Total**: ~$10-27/month
- **CORS**: Required (Vercel to Railway/Fly API URL).
- **Networking**: Workers reach the API via its public URL (HTTP with Bearer token -- already the pattern in `evaluator/tasks.py`). Workers reach Upstash Redis via TLS (`rediss://` URL). Requires the `REDIS_URL` code change noted in the workers research.
- **Tradeoff**: Managing environment variables across 3-4 platforms. But each platform is best-in-class for its component.

### Networking and Security Checklist

Regardless of platform choice, the following must be configured for production:

1. **CORS origins**: Set `CORS_ORIGINS` to the exact frontend production URL(s). Do not use `*` since `allow_credentials=True`.
2. **Trusted hosts**: Update `TrustedHostMiddleware` allowed_hosts in `middleware.py` to match the production API domain.
3. **Database URL**: Use the pooler connection string if available (Neon `pooler` URL, DO PgBouncer port 25061, etc.), not the direct connection.
4. **Worker API URL**: Set `API_BASE_URL` to the backend's internal URL (if same platform) or public URL (if cross-platform). Internal URLs avoid egress costs and reduce latency.
5. **Worker Redis URL**: Add `REDIS_URL` support to `worker.py`, `scheduler.py`, and `tasks.py` for compatibility with managed Redis services that provide a connection URL instead of host/port.
6. **WHOOP OAuth redirect URI**: Set `WHOOP_REDIRECT_URI` to the production backend URL callback path. Must match the WHOOP developer portal configuration.
7. **JWT secret**: Generate a strong `SECRET_KEY` for production. Same key must be used by the API and the evaluator token generator script.
8. **TLS**: All cross-internet connections must use HTTPS/TLS. Most PaaS platforms provide this automatically. VPS deployments need Caddy/Certbot/Traefik for SSL termination.
