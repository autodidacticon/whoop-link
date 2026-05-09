# Deployment Research: RQ Workers + Redis

## Workload Profile

Before evaluating options, here is the exact workload being deployed:

| Component | Description | Runtime behavior |
|-----------|-------------|------------------|
| **Redis** | Message broker for RQ; stores job queue, results, scheduler metadata | Low memory (< 50 MB for thousands of jobs), low throughput |
| **RQ Worker** | `python worker.py` -- long-running process consuming from `evaluations` queue | Always-on, CPU-light (HTTP calls + arithmetic), 5 min job timeout, graceful SIGTERM |
| **RQ Scheduler** | `python scheduler.py` -- long-running process scheduling cron jobs (every 1-15 min) | Always-on, near-zero CPU between scheduling ticks |
| **Docker image** | Multi-stage build, Python 3.12-slim base, ~150 MB final image | Same image for worker and scheduler (different CMD) |

**Resource requirements per process**: < 256 MB RAM, < 0.25 vCPU. Network egress to backend API and WHOOP API. Redis connection uses standard `redis://` protocol (no TLS required but supported).

**Scaling needs**: 1 worker + 1 scheduler is sufficient initially. May scale to 2-3 workers if user base grows. No need for auto-scaling -- job volume is predictable and periodic.

---

## Part 1: Redis Hosting Options

### 1. Upstash (Serverless Redis)

| Attribute | Details |
|-----------|---------|
| **Pricing model** | Pay-per-command. Free tier: 10,000 commands/day, 256 MB. Pro: $0.2/100K commands, up to 10 GB. |
| **Free tier** | 10,000 commands/day, 256 MB storage, 1 database, single region |
| **Paid costs** | Pay-as-you-go starts at ~$0.2/100K commands. Fixed plans from $10/mo for 3 GB + 10K commands/sec. |
| **Connection limits** | Free: 100 concurrent. Pro: 1,000 concurrent. |
| **Persistence** | Durable storage (disk-backed). Data survives restarts. |
| **Protocol** | REST API + standard Redis protocol. TLS required. |
| **Regions** | AWS and GCP multi-region. Global replication on higher plans. |
| **RQ compatibility** | Works with standard `redis-py` via `rediss://` (TLS). RQ and rq-scheduler confirmed compatible. |
| **Monitoring** | Built-in dashboard with command analytics, slow log, real-time stats. |
| **Limitations** | Some Redis commands blocked (e.g., `KEYS` in production, `SUBSCRIBE` has limits). Serverless model means cold-start latency possible on free tier. Max 1 MB value size (free), 100 MB (paid). |

**Fit for this project**: Excellent. RQ's command volume is low (enqueue + dequeue + heartbeat). 10K commands/day on free tier is likely sufficient for early use. Durable by default -- no data loss on restart.

---

### 2. Redis Cloud (by Redis Inc.)

| Attribute | Details |
|-----------|---------|
| **Pricing model** | Fixed plans by database size. Free: 30 MB. Paid: from $5/mo (250 MB). |
| **Free tier** | 30 MB, 30 connections, single zone, no persistence guarantees. 1 database. |
| **Paid costs** | Essentials: $5/mo (250 MB), $10/mo (1 GB). Pro: from ~$90/mo (multi-AZ, auto-scaling). |
| **Connection limits** | Free: 30. Essentials 256 MB: 256 connections. Pro: 500+. |
| **Persistence** | RDB snapshots on Essentials. AOF + RDB on Pro. |
| **Protocol** | Standard Redis protocol. TLS available. |
| **Regions** | AWS, GCP, Azure -- most major regions. |
| **RQ compatibility** | Full Redis compatibility. No command restrictions. |
| **Monitoring** | Redis Insight integration, Prometheus metrics export on Pro. |
| **Limitations** | Free tier is tiny (30 MB) and connections limited to 30. Essentials lacks multi-AZ. Pro is expensive for this workload. |

**Fit for this project**: Acceptable. Free tier's 30 MB is tight but likely sufficient for RQ with small job payloads. The 30-connection limit is fine for 1-2 workers + 1 scheduler. $5/mo Essentials plan gives comfortable headroom.

---

### 3. AWS ElastiCache

| Attribute | Details |
|-----------|---------|
| **Pricing model** | Hourly per node. Smallest: `cache.t3.micro` at ~$0.017/hr (~$12.50/mo) in us-east-1. |
| **Free tier** | 750 hours/mo of `cache.t3.micro` for 12 months (AWS Free Tier). |
| **Paid costs** | `cache.t3.micro`: ~$12.50/mo. `cache.t3.small`: ~$25/mo. Data transfer charges apply for cross-AZ. |
| **Connection limits** | Determined by instance type. t3.micro: ~65,000 connections. |
| **Persistence** | RDB snapshots to S3. AOF available but adds cost. |
| **Protocol** | Standard Redis protocol. In-VPC only (no public endpoint by default). |
| **Regions** | All AWS regions. |
| **RQ compatibility** | Full Redis compatibility. |
| **Monitoring** | CloudWatch metrics, enhanced monitoring. Excellent operational tooling. |
| **Limitations** | VPC-only access means workers must also run in AWS. No public endpoint without NAT/proxy. Minimum cost ~$12.50/mo after free tier. Operational overhead: VPC config, security groups, subnet groups. ElastiCache Serverless option starts at ~$90/mo minimum. |

**Fit for this project**: Overkill unless the rest of the stack is on AWS. The VPC requirement creates tight coupling. Good if all-in on AWS, but complex for a small project.

---

### 4. Railway Redis Add-on

| Attribute | Details |
|-----------|---------|
| **Pricing model** | Included in Railway's resource-based pricing. Redis plugin uses project compute/memory allocation. |
| **Free tier** | Trial plan: $5 of credits (one-time), no persistent storage guarantee. |
| **Paid costs** | Hobby: $5/mo base + usage. Redis memory counts toward plan's RAM allocation (~$0.000231/min/GB). Roughly $10/mo for 512 MB Redis. |
| **Connection limits** | No hard limit imposed by Railway; Redis default (10,000). |
| **Persistence** | Volume-backed storage. Data persists across deploys and restarts. |
| **Protocol** | Standard Redis. Internal networking between Railway services (no TLS needed). |
| **Regions** | US-West, US-East, EU-West. |
| **RQ compatibility** | Full Redis compatibility (runs standard Redis Docker image). |
| **Monitoring** | Basic logs and metrics in Railway dashboard. |
| **Limitations** | Limited observability. Redis runs as a Railway service consuming your plan's resources. No managed backups -- you manage persistence yourself. |

**Fit for this project**: Good if workers also run on Railway. Simplest setup -- Redis is just another service in the same project. Internal networking avoids public exposure.

---

### 5. Render Redis

| Attribute | Details |
|-----------|---------|
| **Pricing model** | Fixed tiers by memory. |
| **Free tier** | Free plan: 25 MB, single instance, no persistence, eviction on memory pressure, data cleared on restart. |
| **Paid costs** | Starter: $10/mo (256 MB, persistence). Standard: $45/mo (1 GB). Pro: $85/mo (5 GB). |
| **Connection limits** | Free: 50. Starter: 256. Standard: 1,000. |
| **Persistence** | Free: none (data lost on restart). Starter+: AOF persistence with daily backups. |
| **Protocol** | Standard Redis. Internal networking for Render services. External access available. |
| **Regions** | US (Oregon), EU (Frankfurt), Asia (Singapore). |
| **RQ compatibility** | Full Redis compatibility. |
| **Monitoring** | Dashboard with memory/connection metrics. Log streaming. |
| **Limitations** | Free tier has no persistence -- unacceptable for RQ (jobs would be lost on restart). Must pay $10/mo minimum for reliable operation. |

**Fit for this project**: The free tier is unsuitable due to no persistence. At $10/mo (Starter), it is a solid option, especially if workers also run on Render.

---

### 6. Fly.io Redis (Upstash Integration)

| Attribute | Details |
|-----------|---------|
| **Pricing model** | Fly.io offers Upstash Redis as a managed add-on. Same Upstash pricing but provisioned/managed through Fly CLI. |
| **Free tier** | Same as Upstash free tier: 10,000 commands/day, 256 MB. |
| **Paid costs** | Same as Upstash: $0.2/100K commands. Pro plans from $10/mo. |
| **Connection limits** | Same as Upstash. |
| **Persistence** | Same as Upstash (durable). |
| **Protocol** | Internal Fly.io private networking (`fly-redis.internal`) or public endpoint. |
| **RQ compatibility** | Same as Upstash -- works with standard redis-py. |
| **Monitoring** | Upstash dashboard + Fly.io metrics. |
| **Limitations** | Same as Upstash. Provisioning tied to Fly.io account. |

**Fit for this project**: Identical to Upstash, but more convenient if workers run on Fly.io due to internal networking.

---

### 7. Self-hosted Redis on VPS

| Attribute | Details |
|-----------|---------|
| **Pricing model** | Cost of VPS. Redis runs as a Docker container or systemd service alongside other workloads. |
| **Free tier** | Oracle Cloud free tier: 1 GB ARM instance (always free). Otherwise, VPS costs. |
| **Paid costs** | Hetzner: EUR 3.79/mo (2 GB). DigitalOcean: $4/mo (512 MB) or $6/mo (1 GB). Linode: $5/mo (1 GB). |
| **Connection limits** | Unlimited (configured by you). |
| **Persistence** | Full control: AOF, RDB, or both. You manage backups. |
| **Protocol** | Standard Redis. You manage TLS if needed. |
| **Regions** | Any VPS provider region. |
| **RQ compatibility** | Full compatibility. |
| **Monitoring** | You set up monitoring (Prometheus, Grafana, or simple health checks). |
| **Limitations** | You manage everything: updates, security patches, backups, monitoring, failover. Single point of failure unless you set up replication. |

**Fit for this project**: Cheapest option if a VPS is already in use for other components. Redis uses minimal resources and can share a VPS with workers. Requires operational discipline.

---

### Redis Options Comparison Table

| Provider | Free tier | Min paid | Persistence | RQ compat | Setup complexity | Best when... |
|----------|-----------|----------|-------------|-----------|------------------|--------------|
| **Upstash** | 10K cmd/day, 256 MB | ~$0.2/100K cmd | Durable | Full | Very low | You want zero-ops serverless Redis |
| **Redis Cloud** | 30 MB, 30 conn | $5/mo (250 MB) | RDB | Full | Low | You want managed Redis with more control |
| **AWS ElastiCache** | 12 mo free t3.micro | ~$12.50/mo | RDB/AOF | Full | High | Everything else is on AWS |
| **Railway** | $5 trial credit | ~$10/mo (512 MB) | Volume | Full | Very low | Workers also on Railway |
| **Render** | 25 MB, no persist | $10/mo (256 MB) | AOF (paid) | Full | Low | Workers also on Render |
| **Fly.io (Upstash)** | Same as Upstash | Same as Upstash | Durable | Full | Low | Workers also on Fly.io |
| **Self-hosted VPS** | Oracle free tier | ~$4/mo (shared) | Full control | Full | Medium | VPS already exists, budget-sensitive |

---

## Part 2: Worker Hosting Options

### 1. Railway (Always-on Worker)

| Attribute | Details |
|-----------|---------|
| **Pricing model** | Resource-based. Hobby: $5/mo + usage ($0.000231/min/GB RAM, $0.000463/min/vCPU). |
| **Free tier** | Trial: $5 one-time credit. No free tier for persistent services. |
| **Estimated monthly cost** | Worker (256 MB, 0.25 vCPU): ~$5-7/mo each. Two processes (worker + scheduler): ~$10-14/mo + $5 plan = $15-19/mo total. |
| **Docker support** | Native Dockerfile deployment. Auto-builds from repo. |
| **Scaling** | Manual scaling (add more service instances). Horizontal scaling supported. |
| **Process model** | Each service runs one process. Deploy worker and scheduler as separate services from same image with different start commands. |
| **Networking** | Internal networking between Railway services. Outbound HTTP unrestricted. |
| **Restart on crash** | Automatic restart with configurable health checks. |
| **Logs** | Real-time log streaming in dashboard. Log retention on paid plans. |
| **Deploy** | Git push or CLI deploy. Environment variables in dashboard. |
| **Limitations** | Hobby plan limited to 8 GB RAM, 8 vCPU per service. No cron/scheduled tasks natively (but our scheduler handles this). No SSH access. |

**Fit for this project**: Excellent. Simple Docker deployment, internal networking with Railway Redis, reasonable pricing for always-on workers.

---

### 2. Render (Background Workers)

| Attribute | Details |
|-----------|---------|
| **Pricing model** | Fixed tiers per service. Background worker is same pricing as web services. |
| **Free tier** | Free web services only (spin down after inactivity). No free background workers. |
| **Estimated monthly cost** | Starter: $7/mo per instance (512 MB, 0.5 CPU). Standard: $25/mo (2 GB, 1 CPU). Two instances: $14-50/mo. |
| **Docker support** | Native Dockerfile deployment. |
| **Scaling** | Manual or auto-scaling (paid plans). Horizontal scaling with multiple instances. |
| **Process model** | "Background Worker" service type -- always-on, no HTTP port. Perfect for RQ workers. |
| **Networking** | Internal networking (private service discovery). Outbound HTTP unrestricted. |
| **Restart on crash** | Automatic restart. Health checks configurable. |
| **Logs** | Real-time log streaming. Log retention varies by plan. |
| **Deploy** | Git push auto-deploy or Docker registry. Infrastructure-as-code with `render.yaml`. |
| **Limitations** | Starter instances have limited CPU burst. No SSH. Cold starts possible on free tier (not applicable to background workers). |

**Fit for this project**: Good. Render's "Background Worker" service type is purpose-built for this use case. Combined with Render Redis for simple internal networking.

---

### 3. Fly.io (Machines)

| Attribute | Details |
|-----------|---------|
| **Pricing model** | Per-machine hourly. Pay only when machine is running. |
| **Free tier** | Up to 3 shared-cpu-1x machines with 256 MB RAM (free allowance). 160 GB outbound transfer. |
| **Estimated monthly cost** | `shared-cpu-1x` (256 MB): ~$1.94/mo each. `shared-cpu-1x` (512 MB): ~$3.57/mo. Two machines: ~$4-7/mo. With free allowance: potentially $0 for first 3 machines. |
| **Docker support** | Native Dockerfile deployment via `fly deploy`. |
| **Scaling** | `fly scale count` for horizontal scaling. Auto-scaling available but designed for HTTP services. |
| **Process model** | Each "machine" runs one process. Deploy worker and scheduler as separate machines in same app (using process groups) or separate apps. |
| **Networking** | Internal private networking (`*.internal`). WireGuard for external access. Outbound HTTP unrestricted. |
| **Restart on crash** | Automatic restart policy configurable. Machines API allows fine-grained control. |
| **Logs** | `fly logs` CLI streaming. Integrations with external log providers. |
| **Deploy** | `fly deploy` from Dockerfile. `fly.toml` configuration. |
| **Limitations** | Process group configuration can be confusing. Machines API is powerful but has a learning curve. Volume storage for non-HTTP apps requires manual setup. Free allowance may change. |

**Fit for this project**: Excellent value. Free tier covers 3 machines, which is enough for 1 worker + 1 scheduler + 1 Redis (via Upstash). Cheapest paid option if free tier is exhausted.

---

### 4. AWS ECS/Fargate

| Attribute | Details |
|-----------|---------|
| **Pricing model** | Per-task hourly. Fargate: $0.04048/vCPU/hr + $0.004445/GB/hr. |
| **Free tier** | None for Fargate. EC2 launch type can use EC2 free tier (t2.micro for 12 mo). |
| **Estimated monthly cost** | 0.25 vCPU + 0.5 GB: ~$7.50/mo per task. Two tasks: ~$15/mo. Plus NAT Gateway if in private subnet: $32/mo. |
| **Docker support** | Native. Push to ECR, reference in task definition. |
| **Scaling** | Auto-scaling with CloudWatch alarms. Service auto-scaling for worker count. |
| **Process model** | Task definitions with container definitions. Run worker and scheduler as separate tasks in one service or separate services. |
| **Networking** | VPC networking. Can use public subnets (assign public IP) or private subnets (NAT Gateway required for outbound). |
| **Restart on crash** | ECS service maintains desired count. Failed tasks are automatically replaced. |
| **Logs** | CloudWatch Logs integration. Excellent search and alerting. |
| **Deploy** | CLI, CloudFormation, CDK, Terraform. Task definition JSON/YAML. |
| **Limitations** | High operational complexity: VPC, subnets, security groups, IAM roles, ECR, task definitions, services, clusters. NAT Gateway cost is a hidden expense. Overkill for small workloads. |

**Fit for this project**: Significant over-engineering for the current workload. Only justified if the entire platform runs on AWS and the team has AWS expertise. NAT Gateway alone costs more than the entire stack on simpler platforms.

---

### 5. Google Cloud Run Jobs

| Attribute | Details |
|-----------|---------|
| **Pricing model** | Per-second billing. 0.25 vCPU + 512 MB: ~$0.00002415/sec. Free tier: 180,000 vCPU-seconds/mo. |
| **Free tier** | 180,000 vCPU-seconds/mo (50 CPU-hours). Enough for periodic jobs but NOT always-on workers. |
| **Estimated monthly cost** | Always-on 0.25 vCPU + 512 MB: ~$5.20/mo per job. But Cloud Run Jobs are designed for batch, not always-on. For always-on: use Cloud Run Services with min instances = 1: ~$10/mo. |
| **Docker support** | Native. Push to Artifact Registry / GCR. |
| **Scaling** | Cloud Run Jobs: 0 to N tasks per execution. Cloud Run Services: min/max instances. |
| **Process model** | "Jobs" execute to completion. Not designed for long-running workers. Cloud Run "Services" can run always-on with `--no-cpu-throttling` and `--min-instances=1`. |
| **Networking** | VPC connectors for private networking. Outbound HTTP unrestricted. |
| **Restart on crash** | Jobs: retries configurable. Services: automatic restart on crash. |
| **Logs** | Cloud Logging integration. Structured logging support. |
| **Deploy** | `gcloud run deploy` or `gcloud run jobs create`. YAML config. |
| **Limitations** | **Critical**: Cloud Run Jobs are designed for batch workloads that run to completion, NOT long-running daemon processes. The RQ worker and scheduler are always-on daemons -- Cloud Run Jobs would terminate them. Cloud Run Services with min-instances=1 works but is more expensive and not the primary use case. Request timeout max 60 min (services), 24 hr (jobs). |

**Fit for this project**: Poor fit for always-on RQ workers. Cloud Run Jobs would kill the worker process. Cloud Run Services with min-instances hack works but is wasteful and awkward. Consider only if already deeply invested in GCP.

---

### 6. DigitalOcean App Platform (Workers)

| Attribute | Details |
|-----------|---------|
| **Pricing model** | Fixed tiers per component. |
| **Free tier** | Free for static sites only. No free workers. |
| **Estimated monthly cost** | Basic (512 MB, 1 vCPU): $5/mo per worker. Professional (1 GB, 1 vCPU): $12/mo. Two workers: $10-24/mo. |
| **Docker support** | Dockerfile deployment supported. Also supports buildpacks. |
| **Scaling** | Manual scaling (component count). Auto-scaling on Professional plans. |
| **Process model** | "Worker" component type -- always-on, no HTTP port. Deploy worker and scheduler as separate worker components in one app. |
| **Networking** | Internal networking between app components. Outbound HTTP unrestricted. |
| **Restart on crash** | Automatic restart. |
| **Logs** | Real-time log streaming. Runtime logs and build logs in dashboard. |
| **Deploy** | Git push auto-deploy or Docker registry. App spec YAML for infrastructure-as-code. |
| **Limitations** | Managed databases (including Redis) are separate products with their own pricing ($15/mo minimum for managed Redis). Worker components have limited configurability. |

**Fit for this project**: Good. Purpose-built worker component type. Straightforward pricing. But managed Redis is expensive ($15/mo minimum), so pair with Upstash or self-managed Redis.

---

### 7. Docker on VPS (systemd service)

| Attribute | Details |
|-----------|---------|
| **Pricing model** | VPS cost only. Run everything on one machine. |
| **Free tier** | Oracle Cloud: 1-4 ARM instances always free (24 GB RAM total). Otherwise no. |
| **Estimated monthly cost** | Hetzner CX22 (2 vCPU, 4 GB): EUR 3.79/mo. DigitalOcean (1 GB): $6/mo. Linode (2 GB): $12/mo. Can run Redis + worker + scheduler on same VPS. |
| **Docker support** | Install Docker, run `docker compose up -d`. |
| **Scaling** | Vertical: upgrade VPS. Horizontal: add more VPS instances (manual). |
| **Process model** | Docker Compose with multiple services, or systemd units. Full control. |
| **Networking** | Everything on localhost or Docker network. Outbound HTTP unrestricted. |
| **Restart on crash** | Docker restart policies (`unless-stopped`, `always`). systemd `Restart=always`. |
| **Logs** | `docker logs` or `journalctl`. Ship to external service if needed. |
| **Deploy** | SSH + git pull + docker compose up, or CI/CD pipeline with `docker compose` over SSH. |
| **Limitations** | You manage everything: OS updates, Docker updates, security, backups, monitoring, firewall. Single point of failure. No built-in CI/CD. |

**Fit for this project**: Best value -- run Redis + worker + scheduler on a single EUR 3.79/mo VPS. Total operational control. Ideal for early-stage with a small team willing to manage infrastructure.

---

### 8. Coolify (Self-hosted PaaS)

| Attribute | Details |
|-----------|---------|
| **Pricing model** | Open source (free self-hosted). Coolify Cloud: from $5/mo (managed instance). VPS cost is separate. |
| **Free tier** | Self-hosted: free (you provide the VPS). Coolify Cloud: 2 servers free, then $5/mo per additional. |
| **Estimated monthly cost** | VPS (Hetzner CX22): EUR 3.79/mo. Coolify itself: free. Total: ~EUR 4/mo for everything. |
| **Docker support** | Native Docker and Docker Compose deployment. Dockerfile auto-detection. |
| **Scaling** | Add more servers to Coolify. Deploy across multiple VPS instances. |
| **Process model** | Deploy Docker Compose stacks or individual containers. Supports worker processes without HTTP. |
| **Networking** | Docker networking between services. Traefik reverse proxy for HTTP services (not needed for workers). |
| **Restart on crash** | Docker restart policies. Coolify monitors and auto-restarts. |
| **Logs** | Real-time log viewer in Coolify UI. |
| **Deploy** | Git push webhooks, manual deploy button, or API. Environment variables in UI. |
| **Limitations** | Relatively new project -- less mature than established PaaS. Debugging can require SSH access to the VPS. Community support (GitHub issues, Discord). Documentation improving but not comprehensive. Requires a VPS to install on. |

**Fit for this project**: Strong option. Gives you a Railway/Render-like experience on your own VPS for the cost of the VPS alone. Good for teams that want a UI without paying PaaS markup.

---

### Worker Options Comparison Table

| Provider | Free tier | Min cost (2 procs) | Docker | Setup | Crash recovery | Best when... |
|----------|-----------|-------------------|--------|-------|----------------|--------------|
| **Railway** | $5 trial | ~$15-19/mo | Native | Very low | Auto-restart | You want simple PaaS with internal networking |
| **Render** | None for workers | ~$14/mo | Native | Low | Auto-restart | You want purpose-built background worker support |
| **Fly.io** | 3 free machines | ~$0-7/mo | Native | Low-medium | Configurable | You want cheapest possible always-on workers |
| **AWS ECS/Fargate** | None (Fargate) | ~$15/mo + NAT | Native | High | Auto-replace | Everything else is on AWS |
| **Cloud Run Jobs** | 50 CPU-hrs | ~$10-20/mo | Native | Medium | Retries | Batch jobs only (poor fit for always-on workers) |
| **DO App Platform** | None for workers | ~$10/mo | Native | Low | Auto-restart | You want DigitalOcean simplicity |
| **Docker on VPS** | Oracle free | ~$4-6/mo | Native | Medium | Docker restart | You want maximum control and lowest cost |
| **Coolify** | Self-hosted free | ~$4-6/mo (VPS) | Native | Medium | Docker restart | You want PaaS UI on your own infrastructure |

---

## Part 3: Combined Analysis

### Cost Comparison (Redis + Workers, monthly)

| Combination | Redis cost | Worker cost | Total | Notes |
|-------------|-----------|-------------|-------|-------|
| **Fly.io + Upstash** | $0 (free) | $0 (free tier) | **$0** | Free tier covers everything. Production risk: free tiers can change. |
| **VPS + self-hosted Redis** | $0 (same VPS) | $4-6 | **$4-6** | Everything on one cheap VPS (Hetzner/DO). |
| **Coolify + self-hosted Redis** | $0 (same VPS) | $4-6 | **$4-6** | Same as VPS but with a management UI. |
| **Railway (all-in)** | ~$5-10 | $10-14 + $5 plan | **$20-29** | Simple but adds up. |
| **Render (all-in)** | $10 (Starter) | $14 (2x Starter) | **$24** | Clean separation of concerns. |
| **DO App Platform + Upstash** | $0 (free) | $10 | **$10** | Mix providers for best value. |
| **AWS ECS + ElastiCache** | $12.50 | $15 + $32 NAT | **$59.50** | Enterprise-grade, enterprise-priced. |

### Architecture-Specific Considerations

**Redis connection from workers**: The worker connects to Redis using `REDIS_HOST` and `REDIS_PORT` environment variables. This means:
- Same-platform hosting (Railway Redis + Railway Worker) uses internal networking -- simplest.
- Cross-platform (e.g., Upstash Redis + Fly.io worker) uses TLS over the internet -- works but requires `rediss://` URL and may need minor code changes to pass connection URL instead of host/port separately.

**Worker code adaptation needed**: The current `worker.py` constructs the Redis connection from `REDIS_HOST` and `REDIS_PORT`. Most managed Redis services provide a connection URL (`redis://user:pass@host:port`). A small code change to support `REDIS_URL` as an alternative would improve compatibility:

```python
redis_url = os.getenv("REDIS_URL")
if redis_url:
    redis_conn = Redis.from_url(redis_url)
else:
    redis_conn = Redis(host=redis_host, port=redis_port)
```

This pattern should be applied in `worker.py`, `scheduler.py`, and `tasks.py`.

**Graceful shutdown**: The worker registers `SIGTERM`/`SIGINT` handlers for graceful shutdown. All listed platforms send `SIGTERM` before killing containers, so this is compatible everywhere.

**Job timeout**: Jobs have a 5-minute timeout with 3 retries. This is well within all platforms' limits (most allow 30+ minute tasks).

---

## Part 4: Recommendations by Priority

### Lowest cost (hobbyist/early stage)

**Fly.io machines + Upstash Redis**
- $0/mo on free tiers
- Upgrade path: ~$7/mo if free tier is exceeded
- Risk: free tiers may be reduced or removed

### Best balance of cost and simplicity

**Railway (Redis + Worker + Scheduler in one project)**
- ~$20/mo total
- Minimal setup, great developer experience
- Internal networking, shared environment variables
- Upgrade path: add more worker instances easily

### Lowest cost with full control

**Hetzner VPS + Docker Compose (or Coolify)**
- EUR 3.79/mo for everything (Redis + worker + scheduler)
- Full control over persistence, monitoring, scaling
- Add Coolify for free if you want a deployment UI
- Requires server management skills

### Enterprise/team environment

**Render (Background Workers + Redis)**
- ~$24/mo
- Purpose-built "Background Worker" service type
- Infrastructure-as-code with `render.yaml`
- Good monitoring and log access
- Clear scaling path

### Avoid for this workload

- **AWS ECS/Fargate**: Too complex and expensive for 2 lightweight Python processes
- **Google Cloud Run Jobs**: Architectural mismatch -- designed for batch, not always-on daemons
- **Managed Redis on DigitalOcean**: $15/mo minimum is overpriced for a simple RQ broker

---

## Part 5: Key Risks and Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| Redis data loss (no persistence) | Lost pending jobs, scheduler state reset | Always use persistence (AOF or durable storage). Avoid free tiers without persistence (Render free). |
| Worker crash mid-job | Job stuck in "started" state | RQ handles this: jobs timeout after 5 min and are retried (max 3). Worker auto-restarts. |
| Redis connection failure | Worker cannot dequeue jobs | RQ worker has built-in reconnection. Log and alert on repeated failures. |
| Free tier limits exceeded | Service degradation or suspension | Monitor usage. Set up billing alerts. Have a paid fallback plan. |
| Platform vendor lock-in | Migration difficulty | All options use standard Docker + Redis protocol. No proprietary APIs in worker code. Migration = redeploy Docker image + point at new Redis. |
| TLS requirement (Upstash) | Connection failure if not configured | Use `rediss://` URL scheme. Test connection before deploying. |

---

## Cross-Component Compatibility Analysis

This section analyzes how worker + Redis deployment choices interact with the other three components: frontend (Next.js), backend (FastAPI), and database (PostgreSQL). The analysis is based on findings from the parallel deployment research reports.

### Architecture Recap: How Workers Interact with Other Components

```
Frontend (Next.js)  -->  Backend API (FastAPI)  <--  RQ Worker
                              |                        |
                              v                        v
                         PostgreSQL               Redis (RQ broker)
                              ^                        ^
                              |                        |
                         RQ Scheduler -----------------+
```

Key interaction points:
- **Worker --> Backend API**: HTTP calls to `API_BASE_URL` for fetching pledges, user data, and updating pledge status. This is the primary cross-component dependency.
- **Worker --> Redis**: Standard Redis protocol for job queue operations.
- **Worker --> WHOOP API**: Outbound HTTPS calls to external WHOOP API (via backend proxy endpoints).
- **Frontend --> Workers**: No direct interaction. Frontend communicates only with the backend API.
- **Workers --> Database**: No direct connection. All database access goes through the backend API.

### 1. Worker-to-Backend API Connectivity

This is the most important compatibility factor. The evaluator's `tasks.py` makes HTTP calls to the backend API using `API_BASE_URL` (e.g., `http://localhost:8000/v1`). In production, this URL must resolve to the deployed backend.

#### Same-platform deployment (internal networking)

When workers and backend run on the same platform, they can communicate over private internal networking. This is faster (sub-millisecond latency), more secure (no public exposure), and avoids egress charges.

| Platform combination | Internal networking | How it works |
|---------------------|-------------------|--------------|
| **Railway (all-in)** | Yes | Services in the same project use `$RAILWAY_PRIVATE_DOMAIN` or service reference variables. Worker sets `API_BASE_URL=http://api.railway.internal:8000/v1`. |
| **Render (all-in)** | Yes | Private service discovery via `*.render.internal`. Worker sets `API_BASE_URL=http://api:8000/v1` (internal hostname). |
| **Fly.io (all-in)** | Yes | Private networking via `*.fly.dev` internal DNS or `*.internal` addresses. Worker sets `API_BASE_URL=http://api.internal:8000/v1`. |
| **Hetzner VPS (Docker Compose)** | Yes | Docker network. Worker sets `API_BASE_URL=http://api:8000/v1` (container name). Lowest possible latency. |
| **Coolify (same server)** | Yes | Docker network managed by Coolify. Same as Docker Compose pattern. |

#### Cross-platform deployment (public networking)

When workers and backend run on different platforms, the worker must call the backend's public URL. This works but has trade-offs.

| Scenario | Latency | Security | Cost |
|----------|---------|----------|------|
| Worker on Fly.io, backend on Railway | 10-50 ms (cross-provider) | Must use HTTPS; backend must be publicly exposed or use Tailscale/WireGuard | Egress charges on both sides (~$0.02-0.10/GB) |
| Worker on VPS, backend on Railway | 10-50 ms | Same -- public HTTPS required | Egress from Railway for responses |
| Worker on Railway, backend on Fly.io | 10-50 ms | Same | Egress from Fly.io |

**Verdict**: Same-platform deployment is strongly preferred for workers and backend. The worker makes many HTTP calls per evaluation cycle (list pledges, fetch user data, fetch WHOOP data, update status -- at least 4 calls per pledge). Internal networking eliminates latency, TLS overhead, and egress costs for all of these.

### 2. Redis Placement Relative to Workers

Redis must be reachable from both the RQ worker and the RQ scheduler. It does NOT need to be reachable from the backend or frontend.

| Redis placement | Worker placement | Compatibility | Notes |
|----------------|-----------------|---------------|-------|
| **Railway Redis** | Railway workers | Optimal | Same-project internal networking. `REDIS_URL` provided as environment variable. |
| **Upstash** | Any platform | Good | Public endpoint with TLS (`rediss://`). Adds ~5-20 ms per command, but RQ is not latency-sensitive. Requires code change to support `REDIS_URL`. |
| **Self-hosted on VPS** | Same VPS | Optimal | `localhost:6379`. Zero network overhead. Current `REDIS_HOST`/`REDIS_PORT` env vars work as-is. |
| **Render Redis** | Render workers | Good | Internal networking. Must use paid tier ($10/mo) for persistence. |
| **Fly.io Upstash** | Fly.io workers | Good | Internal networking via `fly-redis.internal`. |

**Verdict**: Redis should be co-located with workers. Since only workers and the scheduler connect to Redis, it does not need to be accessible from the backend or frontend. This simplifies placement -- just put Redis wherever the workers are.

### 3. Database Interaction Pattern

The database report notes that connection pooling is critical for FastAPI + RQ workers connecting to PostgreSQL. However, this project's architecture avoids that concern entirely:

- **Workers do NOT connect to PostgreSQL directly.** All data access goes through the backend API over HTTP.
- Only the FastAPI backend connects to PostgreSQL.
- Connection pooling is a backend-to-database concern, not a worker concern.

This architecture is a significant advantage for deployment flexibility. The database choice has zero direct impact on worker deployment, and vice versa. The only indirect interaction is:

- If the database has cold starts (Neon scale-to-zero), the backend API may respond slowly to the first worker request after idle. Since evaluations run on a schedule (every 1-15 minutes), the backend should already be warm. But if the backend ALSO scales to zero (Render free tier, Fly.io auto-stop), the chain of cold starts compounds: Worker wakes --> calls backend --> backend wakes --> queries database --> database wakes. This could add 2-5 seconds to the first evaluation batch.

**Verdict**: Database choice is orthogonal to worker deployment. The HTTP-only interaction pattern between workers and backend keeps these concerns cleanly separated.

### 4. Platform Alignment: Consolidated Deployment Scenarios

Combining findings from all four reports, here are the viable consolidated architectures ranked by overall fit.

#### Scenario A: Railway All-In

| Component | Platform | Estimated cost |
|-----------|----------|---------------|
| Frontend | Railway | $3-5/mo |
| Backend API | Railway | $5-10/mo |
| PostgreSQL | Railway | $10-18/mo |
| Redis | Railway | $5-10/mo |
| RQ Worker | Railway | $5-7/mo |
| RQ Scheduler | Railway | $3-5/mo |
| **Total** | | **$31-55/mo** |

- Pros: Single dashboard, internal networking everywhere, shared environment variables, git-push deploy for all services. Simplest operational model.
- Cons: Most expensive option. PostgreSQL on Railway lacks built-in connection pooling (needs PgBouncer sidecar). Single-vendor dependency. Railway Hobby plan's $5 credit does not cover all these services -- will need Pro plan ($20/mo base) or pay overages.
- Worker compatibility: Excellent. Internal networking means `API_BASE_URL` uses Railway private domain. Redis connection uses Railway-provided `REDIS_URL`.

#### Scenario B: Railway (Compute) + Neon (Database)

| Component | Platform | Estimated cost |
|-----------|----------|---------------|
| Frontend | Railway | $3-5/mo |
| Backend API | Railway | $5-10/mo |
| PostgreSQL | Neon Launch | $5-10/mo |
| Redis | Railway | $5-10/mo |
| RQ Worker | Railway | $5-7/mo |
| RQ Scheduler | Railway | $3-5/mo |
| **Total** | | **$26-47/mo** |

- Pros: Neon provides built-in connection pooling (PgBouncer) and PITR that Railway PG lacks. All compute on Railway retains internal networking for worker-to-backend. Slightly cheaper than all-Railway because Neon is more cost-effective for the database.
- Cons: Two vendors to manage. Neon cold starts if scale-to-zero is enabled (mitigated by always-on backend keeping it warm). Cross-provider database latency for backend (minor -- single-digit ms for Neon in same region).
- Worker compatibility: Excellent. Workers only care about Railway internal networking to the backend API and Redis. Database is invisible to workers.

#### Scenario C: Hetzner VPS + Coolify (Everything Self-Hosted)

| Component | Platform | Estimated cost |
|-----------|----------|---------------|
| Frontend | Coolify on Hetzner CX22 | (shared) |
| Backend API | Coolify on Hetzner CX22 | (shared) |
| PostgreSQL | Docker on same VPS | (shared) |
| Redis | Docker on same VPS | (shared) |
| RQ Worker | Docker on same VPS | (shared) |
| RQ Scheduler | Docker on same VPS | (shared) |
| **Total** | Hetzner CX22 (2 vCPU, 4 GB) | **~$4-6/mo** |

- Pros: Lowest possible cost. All communication over localhost/Docker network -- zero latency, zero egress. Coolify provides Railway-like UI for deployments. Current `docker-compose.yml` patterns translate directly. The evaluator's existing `docker-compose.yml` already defines Redis with AOF persistence.
- Cons: Single point of failure. You manage everything (OS, Docker, backups, SSL, monitoring). 4 GB RAM must be shared across all 6+ services (tight but feasible -- estimated total: Next.js ~200 MB + FastAPI ~200 MB + PostgreSQL ~500 MB + Redis ~50 MB + Worker ~200 MB + Scheduler ~100 MB = ~1.25 GB, leaving ~2.5 GB headroom). VPS upgrade to CX32 (8 GB, ~$7/mo) provides comfortable margin.
- Worker compatibility: Excellent. `API_BASE_URL=http://api:8000/v1` via Docker network. `REDIS_HOST=redis`, `REDIS_PORT=6379`. No code changes needed -- current env var pattern works perfectly.

#### Scenario D: Hetzner VPS + Neon (Managed Database Offloaded)

| Component | Platform | Estimated cost |
|-----------|----------|---------------|
| Frontend | Docker/Coolify on Hetzner | (shared) |
| Backend API | Docker/Coolify on Hetzner | (shared) |
| PostgreSQL | Neon Launch | $5-10/mo |
| Redis | Docker on same VPS | (shared) |
| RQ Worker | Docker on same VPS | (shared) |
| RQ Scheduler | Docker on same VPS | (shared) |
| **Total** | | **$9-16/mo** |

- Pros: Offloads the most critical stateful component (database) to a managed service with built-in pooling, backups, and PITR. VPS only runs stateless/ephemeral services (easy to rebuild). Significantly reduces operational risk compared to Scenario C.
- Cons: Cross-network database latency (backend to Neon, ~5-20 ms). Slightly more expensive than full self-hosting. Two providers to manage.
- Worker compatibility: Excellent. Same as Scenario C for workers -- they only see the local backend API and Redis.

#### Scenario E: Fly.io (Compute) + Upstash (Redis) + Neon (Database)

| Component | Platform | Estimated cost |
|-----------|----------|---------------|
| Frontend | Fly.io machine | $2-6/mo |
| Backend API | Fly.io machine | $2-6/mo |
| PostgreSQL | Neon Launch | $5-10/mo |
| Redis | Upstash (free) | $0/mo |
| RQ Worker | Fly.io machine | $2-4/mo |
| RQ Scheduler | Fly.io machine | $2-4/mo |
| **Total** | | **$13-30/mo** |

- Pros: Multi-region potential. Fly.io internal networking for worker-to-backend. Upstash Redis is durable and free-tier is likely sufficient. Good price/capability ratio.
- Cons: Three vendors. Fly.io has no free tier for new accounts (as noted in the frontend report). CLI-first workflow requires more DevOps knowledge. Worker must use `REDIS_URL` with TLS for Upstash -- requires the code change noted in Part 3 of this report. IPv4 address costs ($2/mo per app) add up across 4 apps.
- Worker compatibility: Good with minor code change. Internal networking to backend via `*.internal`. Redis over TLS to Upstash via `REDIS_URL`.

### 5. Specific Compatibility Issues to Address

#### 5a. Backend's APScheduler vs. RQ Scheduler

The backend report identifies APScheduler running in-process for token refresh. This is entirely separate from the RQ scheduler:

| Scheduler | Runs in | Purpose | Platform constraints |
|-----------|---------|---------|---------------------|
| APScheduler | Backend API process | WHOOP token refresh | Requires always-on backend (no scale-to-zero, no serverless) |
| RQ Scheduler | Separate evaluator process | Queue periodic pledge evaluations | Requires always-on scheduler process + Redis connection |

These two schedulers have no interaction. However, they share a platform constraint: both require always-on processes. This means:
- Render free tier is incompatible (spins down, killing both schedulers).
- Cloud Run without always-allocated CPU is incompatible.
- Any platform running workers and backend must keep both processes alive.

#### 5b. Redis URL Code Change

The current evaluator code uses `REDIS_HOST` and `REDIS_PORT`. Most managed Redis providers (Upstash, Railway, Render, Fly.io Upstash) provide a connection URL. The code change to support `REDIS_URL` should be applied in three files:

- `evaluator/worker.py` (lines 29-33)
- `evaluator/scheduler.py` (lines 29-30)
- `evaluator/tasks.py` (lines 288-291)

This is a minor change (~5 lines per file) but is necessary for any deployment scenario except self-hosted Redis where host/port are directly controllable.

#### 5c. Docker Build Context

The evaluator Dockerfile (`evaluator/Dockerfile`) copies `whoop-client/` and `pledge-client/` as local dependencies. The build context must be the repository root (not `evaluator/`). This is compatible with all platforms:
- Railway/Render/Fly.io: Set build context to repo root, Dockerfile path to `evaluator/Dockerfile`.
- Docker Compose / Coolify: Set `context: .` and `dockerfile: evaluator/Dockerfile` in compose file.

#### 5d. Cold Start Chain Risk

If using scale-to-zero platforms for both database and backend:

```
RQ Scheduler triggers job
  --> Worker picks up job from Redis
    --> Worker calls Backend API (cold start: 2-10s if scaled to zero)
      --> Backend queries Database (cold start: 500ms if Neon scaled to zero)
```

For the evaluator, this is acceptable because:
- Evaluations are periodic (every 1-15 minutes), not user-facing.
- A few seconds of cold-start delay does not affect user experience.
- The 5-minute job timeout provides ample margin.

However, if the backend is also serving frontend requests, it should NOT scale to zero regardless of the worker pattern.

### 6. Recommended Consolidated Architectures

Based on cross-component compatibility analysis:

#### Best overall (simplicity + cost balance): Railway compute + Neon database (Scenario B)

- All services on Railway with internal networking.
- Neon handles database with pooling and backups.
- Worker-to-backend communication is fast and private.
- Single deploy pipeline for all compute services.
- **$26-47/mo**

#### Best budget option: Hetzner VPS + Neon database (Scenario D)

- All compute on one VPS with Docker networking.
- Database offloaded to Neon for managed backups/pooling.
- Worker code works as-is (no `REDIS_URL` change needed -- Redis is localhost).
- **$9-16/mo**

#### Cheapest possible: Hetzner VPS + Coolify, everything self-hosted (Scenario C)

- Requires comfort with PostgreSQL operations (backups, monitoring).
- All services communicate over Docker network.
- **$4-6/mo**

#### Best for future growth: Railway compute + Neon database, with Upstash Redis option

- Start with Railway Redis for simplicity.
- If Redis costs become notable, swap to Upstash free tier (requires `REDIS_URL` code change).
- Neon scales automatically with usage.
- Railway workers scale horizontally by adding service replicas.

### 7. Compatibility Matrix Summary

| Deployment decision | Frontend impact | Backend impact | Database impact | Worker impact |
|--------------------|----------------|----------------|-----------------|---------------|
| Workers on same platform as backend | None | Internal networking (faster, cheaper) | None | Optimal -- private `API_BASE_URL` |
| Workers on different platform from backend | None | Must expose public API endpoint | None | Works but adds latency + egress |
| Redis co-located with workers | None | None | None | Optimal -- lowest latency |
| Redis on external service (Upstash) | None | None | None | Works -- needs `REDIS_URL` code change |
| Scale-to-zero backend | None (if frontend is separate) | Cold starts affect worker HTTP calls | Cold starts compound if DB also scales to zero | Acceptable for periodic evaluations |
| Self-hosted (all on VPS) | Requires reverse proxy setup | Shares VPS resources | Shares VPS resources | Simplest networking, tightest resources |
