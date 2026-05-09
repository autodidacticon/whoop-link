# PostgreSQL Hosting Options: Research & Comparison

> **Date**: March 2026
> **Context**: Wellness Pledge backend — FastAPI + SQLModel/SQLAlchemy 2.x, Atlas migrations, connection pooling required for FastAPI + RQ workers (evaluator service). Moderate initial scale (hundreds to low thousands of users).

---

## Quick Comparison Table

| Provider | Lowest Paid Cost | Free Tier | Connection Pooling | PITR | Max Storage (entry) | Managed Backups | Standard PG Compat | Lock-in Risk |
|---|---|---|---|---|---|---|---|---|
| **Supabase** | $25/mo (Pro) | 500 MB, pauses after 7d idle | Yes (Supavisor/PgBouncer, 200 pooler conns on Micro) | Pro+ only | 8 GB included, pay per GB | Yes (daily) | High (unmodified PG + extensions) | Low |
| **Neon** | ~$5/mo minimum (Launch) | 0.5 GB/project, 100 CU-hrs, scale-to-zero | Yes (PgBouncer, up to 10K conns) | Yes (6 hrs free, more on paid) | Pay per GB ($0.35/GB-mo) | Yes (continuous WAL) | High (some extension limits) | Low-Medium |
| **Railway** | ~$5/mo (Hobby) + usage | $5 credit included | No built-in (DIY PgBouncer) | No native PITR | Pay per GB (~$0.16/GB-mo) | Daily backups (add-on) | High (standard PG in Docker) | Low |
| **Render** | ~$7/mo (Starter DB) | 1 GB, expires after 30 days | No built-in (DIY) | Paid plans (3-7 day window) | Pay per GB ($0.30/GB-mo) | Yes (continuous on paid) | High (standard PG) | Low |
| **AWS RDS** | ~$15-22/mo (db.t4g.micro) | 12 months: 750 hrs/mo db.t3/t4g.micro + 20 GB | No built-in (use RDS Proxy add-on) | Yes (up to 35 days) | 20 GB free tier, then pay | Yes (automated + manual snapshots) | Highest (full PG) | Low-Medium |
| **DigitalOcean** | $15/mo (1 GB RAM) | None | Yes (built-in PgBouncer, up to 1K conns) | Yes (7-day window) | Varies by plan | Yes (daily + PITR) | High (selected extensions) | Low |
| **PlanetScale PG** | $5/mo (single node) | None | Yes (PSBouncer/PgBouncer built-in) | Yes | NVMe-based, pay per config | Yes | High (pure PG 17+) | Medium |
| **Fly.io** | $38/mo (Basic) | None | Yes (PgBouncer built-in) | Yes | Pay per GB ($0.28/GB-mo) | Yes (included all plans) | High (PG 16 + extensions) | Low |
| **Coolify + VPS** | ~$5-9/mo (VPS only) | Coolify is free/OSS | DIY (deploy PgBouncer) | DIY (WAL-G/pgBackRest) | VPS disk (40-160 GB typical) | DIY | Highest (you control everything) | None |
| **Hetzner + Docker** | ~$4-7/mo (CX22/CX32) | None | DIY (deploy PgBouncer) | DIY (WAL-G/pgBackRest) | VPS disk (40-80 GB included) | DIY | Highest (you control everything) | None |

---

## Detailed Analysis by Provider

### 1. Supabase

**Pricing:**
- **Free**: $0/mo. 500 MB database, 2 projects, 50K MAUs, 2 GB egress. Projects pause after 7 days of inactivity.
- **Pro**: $25/mo base. Includes 8 GB database storage, 100K MAUs, 100 GB file storage, $10 compute credit (covers Micro instance). Spend cap enabled by default.
- **Team**: $599/mo. SOC 2, SSO, 28-day log retention, priority support.
- **Enterprise**: Custom pricing. HIPAA, dedicated support.
- **Overages** (Pro): ~$0.125/GB-mo for database storage beyond 8 GB. Egress, auth MAUs, and storage billed separately.

**Scalability:**
- Micro compute: 2-core ARM, 1 GB RAM, 200 pooler connections.
- Can upgrade compute independently (Small: 2-core, 2 GB RAM; Medium: 2-core, 4 GB; up to 64 GB+).
- Read replicas available on Pro+ plans.
- No auto-scaling of compute — manual tier upgrade required.

**Ease of Use:**
- Excellent dashboard with SQL editor, table viewer, real-time logs.
- Built-in auth, storage, edge functions, and realtime subscriptions (extras you may not need).
- Atlas migrations work fine — standard PG connection string.
- Extensive documentation and community.

**Portability:**
- Runs unmodified PostgreSQL. Full pg_dump/pg_restore support.
- Standard connection strings work with any PG client.
- Lock-in risk is low for the database itself, but higher if you adopt Supabase Auth, Storage, Edge Functions.

**Reliability:**
- 99.9% SLA on Enterprise plans only.
- Daily backups on all paid plans. PITR on Pro+ (varies by compute tier).
- No uptime SLA on Free or Pro plans.

**Limitations:**
- Free tier pauses after 7 days of inactivity — unsuitable for always-on production.
- Connection pool size tied to compute tier (200 on Micro, not configurable without upgrading).
- Some extensions excluded from SLA.
- Bundled features (auth, storage, realtime) add complexity if unused.

**Sources:**
- [Supabase Pricing](https://supabase.com/pricing)
- [Supabase Compute and Disk](https://supabase.com/docs/guides/platform/compute-and-disk)
- [Supabase SLA](https://supabase.com/sla)
- [Supabase Connection Management](https://supabase.com/docs/guides/database/connection-management)

---

### 2. Neon (Serverless PostgreSQL)

**Pricing:**
- **Free**: $0/mo. 0.5 GB per project (5 GB across 10 projects), 100 CU-hours/mo, auto-scale to 2 CU, scale-to-zero after 5 min idle, 6 hrs PITR. No credit card required.
- **Launch**: Usage-based, ~$5/mo minimum. $0.106/CU-hour compute, $0.35/GB-mo storage, $0.20/GB-mo WAL history. Up to 16 vCPU / 64 GB RAM.
- **Scale**: Usage-based, ~$5/mo minimum. $0.222/CU-hour compute (higher tier hardware), $0.35/GB-mo storage. Up to 56 vCPU / 224 GB RAM. Includes SOC 2, SLA, Private Link, HIPAA eligibility.
- **Enterprise**: Custom pricing.

**Scalability:**
- True serverless: scale-to-zero and auto-scale up based on load.
- Up to 10,000 concurrent connections via built-in PgBouncer.
- Database branching for dev/test workflows (instant copy-on-write).
- Read replicas available on paid plans.

**Ease of Use:**
- Clean dashboard with SQL editor and branching UI.
- Instant database provisioning.
- Standard PG connection string — works with Atlas, SQLAlchemy, any PG tool.
- Cold start latency of ~500ms when scaling from zero (may affect first request after idle).

**Portability:**
- Standard PostgreSQL (currently PG 14-17).
- Full pg_dump/pg_restore compatibility.
- Standard connection strings. Low lock-in.
- Branching is Neon-specific but optional.

**Reliability:**
- SLA on Scale plan (99.95% uptime).
- Continuous WAL-based backups with PITR (6 hrs free, 7-30 days on paid).
- Acquired by Databricks in May 2025 — strong financial backing.

**Limitations:**
- Scale-to-zero means cold starts (~500ms) after idle periods — evaluator/RQ workers connecting after idle may see brief latency.
- Some PG extensions not supported due to autoscaling/scale-to-zero architecture.
- Storage separation architecture means local disk extensions may not work.
- Relatively new managed service (less battle-tested than AWS RDS).

**Sources:**
- [Neon Pricing](https://neon.com/pricing)
- [Neon Plans](https://neon.com/docs/introduction/plans)
- [Neon Connection Pooling](https://neon.com/docs/connect/connection-pooling)
- [Neon Compatibility](https://neon.com/docs/reference/compatibility)

---

### 3. Railway

**Pricing:**
- **Hobby**: $5/mo subscription includes $5 usage credit. PostgreSQL runs as a standard service consuming compute/memory/storage.
- **Pro**: $20/mo subscription includes $20 usage credit.
- **Overage rates**: Memory ~$10.01/GB-mo, CPU ~$20.02/vCPU-mo, persistent volumes ~$0.16/GB-mo.
- **Realistic cost**: A PostgreSQL database typically costs ~$10-18/mo on Hobby due to memory consumption.

**Scalability:**
- Default 100 PG connections (configurable via ALTER SYSTEM).
- Hobby: up to 48 GB RAM. Pro: up to 50 replicas per service.
- No built-in read replicas for PostgreSQL specifically.
- Vertical scaling by adjusting resource limits.

**Ease of Use:**
- One-click PostgreSQL deployment from template.
- Good dashboard with logs, metrics, and environment variable management.
- Standard PG connection string — Atlas and SQLAlchemy work normally.
- No built-in DB management UI (use external tools like pgAdmin).

**Portability:**
- Standard PostgreSQL in Docker container. Full compatibility.
- pg_dump/pg_restore works. Standard connection strings.
- Very low lock-in — it's just PostgreSQL in a container.

**Reliability:**
- No formal uptime SLA published.
- Daily backups available (native feature + community add-on for S3).
- No built-in PITR — would need custom WAL archiving setup.
- Single-region deployment.

**Limitations:**
- No built-in connection pooling — must deploy PgBouncer separately.
- No native PITR.
- Hobby plan resource limits may be tight for production.
- Backup solution less mature than dedicated DB providers.

**Sources:**
- [Railway Pricing](https://railway.com/pricing)
- [Railway PostgreSQL Docs](https://docs.railway.com/databases/postgresql)
- [Railway Backups](https://docs.railway.com/reference/backups)

---

### 4. Render

**Pricing:**
- **Free**: 1 GB PostgreSQL, expires after 30 days. Not suitable for any persistent use.
- **Starter**: ~$7/mo (512 MB RAM, 0.5 vCPU). Storage billed separately at $0.30/GB-mo.
- **Standard**: ~$25/mo (2 GB RAM, 1 vCPU).
- **Pro**: ~$85/mo (4 GB RAM, 2 vCPU).
- Higher tiers available (Accelerated series up to 64 GB RAM).
- New pricing model separates compute and storage — pay for each independently.

**Scalability:**
- Vertical scaling by changing instance type.
- Read replicas available on higher plans.
- No built-in connection pooling — must run PgBouncer separately or use application-level pooling.
- Storage scales independently from compute.

**Ease of Use:**
- Simple dashboard, easy PostgreSQL provisioning.
- Standard PG connection string.
- Integrated with Render's web service deployment (convenient if hosting API there too).
- Basic monitoring in dashboard.

**Portability:**
- Standard PostgreSQL. Full pg_dump/pg_restore.
- Standard connection strings. Low lock-in.
- Easy to migrate away — just a regular PG database.

**Reliability:**
- PITR on all paid databases (3-day window on Hobby workspace, 7-day on higher).
- Continuous WAL-based backups on paid plans.
- No published uptime SLA percentage.
- Single-region deployment.

**Limitations:**
- Free tier expires after 30 days — effectively useless for production.
- No built-in connection pooling.
- Starter tier (512 MB RAM) may be tight for production PG.
- Less mature database offering compared to dedicated providers.

**Sources:**
- [Render PostgreSQL Plans](https://render.com/docs/postgresql-refresh)
- [Render Pricing](https://render.com/pricing)
- [Render PostgreSQL Backups](https://render.com/docs/postgresql-backups)

---

### 5. AWS RDS (PostgreSQL)

**Pricing:**
- **Free Tier** (12 months): 750 hrs/mo of db.t3.micro or db.t4g.micro, 20 GB gp2 storage, 20 GB backup. Accounts created after July 15, 2025 get $100 credits instead.
- **db.t4g.micro** (2 vCPU, 1 GB RAM): ~$0.016-0.03/hr = ~$12-22/mo on-demand (varies by region).
- **db.t4g.small** (2 vCPU, 2 GB RAM): ~$0.032/hr = ~$23/mo.
- **Storage**: gp3 at ~$0.08/GB-mo + IOPS/throughput charges. gp2 at ~$0.115/GB-mo.
- **Backups**: Free up to total DB size, then ~$0.095/GB-mo for additional.
- **Multi-AZ**: Doubles instance cost for high availability.
- **RDS Proxy** (connection pooling): Additional ~$0.015/vCPU-hr.
- **Reserved Instances**: 25-50% savings with 1-3 year commitments.

**Scalability:**
- Full range from db.t4g.micro (1 GB RAM) to db.r6g.16xlarge (512 GB RAM).
- Read replicas (up to 15 per instance).
- Multi-AZ for automatic failover.
- Storage auto-scaling up to 64 TB.
- RDS Proxy for managed connection pooling.

**Ease of Use:**
- AWS Console is powerful but complex.
- Extensive monitoring via CloudWatch.
- Automated backups, patching, and maintenance windows.
- More operational overhead than simpler platforms.
- Atlas migrations work with standard PG connection string.

**Portability:**
- Standard PostgreSQL (versions 13-17+). Full extension support.
- pg_dump/pg_restore. Standard connection strings.
- Low database lock-in, but AWS ecosystem lock-in can grow (VPC, IAM, CloudWatch, etc.).

**Reliability:**
- 99.95% SLA (Multi-AZ).
- Automated backups with PITR up to 35 days.
- Automated failover with Multi-AZ.
- Most battle-tested option on this list.

**Limitations:**
- No permanently free tier (12-month limit).
- Connection pooling (RDS Proxy) is an additional cost.
- Complex pricing model — easy to accidentally spend more than expected.
- Operational complexity: VPC configuration, security groups, IAM roles.
- Overkill for small projects; cost-effective only at scale.

**Sources:**
- [AWS RDS PostgreSQL Pricing](https://aws.amazon.com/rds/postgresql/pricing/)
- [AWS RDS Free Tier](https://aws.amazon.com/rds/free/)
- [db.t4g.micro Pricing](https://instances.vantage.sh/aws/rds/db.t4g.micro)

---

### 6. DigitalOcean Managed Databases

**Pricing:**
- **No free tier.**
- **1 GB RAM / 1 vCPU**: $15/mo (single node). Includes 10 GB storage.
- **2 GB RAM / 1 vCPU**: $30/mo.
- **4 GB RAM / 2 vCPU**: $60/mo.
- **High Availability** (2+ nodes): Roughly 2x single-node price.
- **Read-only nodes**: Additional cost per node.
- Storage included in plan; can add more.
- Flat pricing across all data centers — no regional variation.

**Scalability:**
- Up to 3 nodes per cluster (primary + standby + read replica).
- Built-in PgBouncer connection pooling (up to 21 pools, 1,000 connections).
- Vertical scaling without downtime.
- Read replicas available.

**Ease of Use:**
- Clean, simple management UI.
- One-click provisioning with connection details provided immediately.
- Built-in connection pooling configuration in dashboard.
- Monitoring and alerting in dashboard.
- Trusted Sources (IP allowlisting) for security.

**Portability:**
- Standard PostgreSQL (v13-18). Good extension support (curated list).
- pg_dump/pg_restore. Standard connection strings.
- Very low lock-in.

**Reliability:**
- 99.99% SLA on HA clusters.
- Daily automated backups with PITR (7-day window).
- Automatic failover on HA clusters.
- When restoring, must restore to a new node.

**Limitations:**
- No free tier — $15/mo minimum.
- Limited to 3 nodes per cluster.
- Only selected PostgreSQL extensions (not all).
- Cannot SSH into database nodes.
- Limited configuration options compared to self-managed.

**Sources:**
- [DigitalOcean PostgreSQL Pricing](https://docs.digitalocean.com/products/databases/postgresql/details/pricing/)
- [DigitalOcean PostgreSQL Limits](https://docs.digitalocean.com/products/databases/postgresql/details/limits/)
- [DigitalOcean Managed Databases](https://www.digitalocean.com/products/managed-databases-postgresql)

---

### 7. PlanetScale (PostgreSQL)

**Pricing:**
- **No free tier** (Hobby plan was retired in 2024).
- **Single Node**: Starting at $5/mo (limited specs).
- **Managed Plans**: Starting at $39/mo for production-grade clusters.
- **Enterprise**: Custom pricing.
- Usage-based billing on top of base plan for storage and compute.

**Scalability:**
- Built-in connection pooling via PSBouncer (proprietary PgBouncer layer).
- Automatic failovers and query buffering.
- NVMe SSD-backed storage with high IOPS.
- Online schema changes (their MySQL heritage — availability for PG TBD).

**Ease of Use:**
- Excellent developer experience (PlanetScale's strength from MySQL side).
- Dashboard with query insights and schema management.
- Standard PG connection string.
- Relatively new PG offering (GA since September 2025) — less community content specific to PG.

**Portability:**
- Pure PostgreSQL (v17+, v18 available). No proprietary modifications.
- Standard pg_dump/pg_restore.
- Low lock-in for database itself.

**Reliability:**
- High availability with automatic failover included.
- Backup and restore capabilities.
- Built on PlanetScale Metal (bare-metal infrastructure) — strong performance claims.
- Company is well-funded and established (from Vitess/MySQL background).

**Limitations:**
- PostgreSQL support is relatively new (GA September 2025) — less battle-tested than their MySQL offering.
- No free tier at all.
- Extension support may be limited compared to self-managed PG (community-maintained compatibility list at ps-extensions.io).
- Pricing details for PG-specific tiers are less transparent than competitors.

**Sources:**
- [PlanetScale Postgres](https://planetscale.com/postgres)
- [PlanetScale Pricing](https://planetscale.com/pricing)
- [PlanetScale Postgres Pricing Docs](https://planetscale.com/docs/postgres/pricing)
- [PlanetScale for Postgres Announcement](https://planetscale.com/blog/planetscale-for-postgres)

---

### 8. Fly.io Postgres

**Pricing:**
- **No free tier for managed Postgres.**
- **Basic**: $38/mo (shared 2x CPU, 1 GB RAM).
- **Starter**: $72/mo (shared 2x CPU, 2 GB RAM).
- **Launch**: $282/mo (dedicated CPU, higher specs).
- **Scale**: $962/mo.
- **Performance**: $1,922/mo.
- **Storage**: $0.28/GB-mo provisioned.
- All plans include HA, backups, and connection pooling.

**Scalability:**
- Built-in PgBouncer connection pooling (session and transaction modes).
- High availability included on all plans.
- Multiple regions available.
- Vertical scaling by changing plan tier.

**Ease of Use:**
- CLI-driven management (flyctl).
- Less polished dashboard compared to Supabase/Neon/DigitalOcean.
- Standard PG connection string — works with Atlas and SQLAlchemy.
- Good integration if already deploying apps on Fly.io.

**Portability:**
- Standard PostgreSQL 16 with bundled extensions.
- pg_dump/pg_restore. Standard connection strings.
- Low lock-in.

**Reliability:**
- HA included on all managed plans.
- Backups included on all plans.
- Configurable pool modes for different workload patterns.

**Limitations:**
- Expensive for the entry tier ($38/mo for 1 GB RAM).
- Not all bundled extensions can be enabled yet.
- PostGIS must be enabled at cluster creation time.
- Relatively new managed offering (previously ran unmanaged PG via Fly Machines).
- Previous Supabase-managed Fly Postgres was deprecated in April 2025.

**Sources:**
- [Fly.io Managed Postgres](https://fly.io/docs/mpg/)
- [Fly.io Pricing](https://fly.io/docs/about/pricing/)
- [Fly.io Managed Postgres Extensions](https://fly.io/docs/mpg/extensions/)

---

### 9. Coolify + Self-Managed PostgreSQL on VPS

**Pricing:**
- **Coolify**: Free and open-source (self-hosted). Cloud-managed option starts at $5/mo.
- **VPS**: Depends on provider. Typical costs:
  - Hetzner CX22: ~$4/mo (2 vCPU, 4 GB RAM, 40 GB SSD)
  - DigitalOcean Droplet: ~$6/mo (1 vCPU, 1 GB RAM)
  - Linode/Akamai: ~$5/mo (1 vCPU, 1 GB RAM)
- **Total realistic cost**: $4-12/mo for a small production setup.

**Scalability:**
- Limited by VPS specs — vertical scaling by upgrading VPS plan.
- DIY PgBouncer deployment for connection pooling.
- DIY read replicas with PG streaming replication.
- Can deploy multiple VPS nodes for HA (manual configuration).

**Ease of Use:**
- Coolify provides a web UI for deploying Docker containers (including PostgreSQL).
- One-click PostgreSQL deployment via Coolify templates.
- Built-in monitoring and log viewing.
- Must manage PG configuration, updates, and security yourself.
- Backups are your responsibility (can automate with scripts/cron + S3).

**Portability:**
- Complete PostgreSQL compatibility — you control everything.
- Zero lock-in. Standard Docker deployment.
- Full access to all extensions, configurations, and tuning.

**Reliability:**
- No SLA — depends entirely on your VPS provider and configuration.
- DIY backups: WAL-G, pgBackRest, or pg_dump + cron + S3/object storage.
- DIY PITR: WAL archiving to object storage.
- DIY HA: PG streaming replication + Patroni/Stolon (complex).
- Single-point-of-failure unless you set up replication.

**Limitations:**
- You are the DBA. Patching, security, monitoring, backups are all on you.
- No automatic failover unless you build it.
- Backup and PITR require significant setup effort.
- VPS disk failure can mean data loss without off-site backups.
- Time investment is the real cost.

**Sources:**
- [Coolify Pricing](https://coolify.io/pricing)
- [Self-hosted PostgreSQL with Coolify](https://webdock.io/en/docs/how-guides/app-installation-and-setup/selfhosted-postgresql-5-bucks-coolify)
- [Coolify Installation](https://coolify.io/docs/get-started/installation)

---

### 10. Hetzner VPS + Docker PostgreSQL

**Pricing:**
- **CX22**: 2 vCPU, 4 GB RAM, 40 GB SSD — EUR 3.79/mo (~$4.10/mo).
- **CX32**: 4 vCPU, 8 GB RAM, 80 GB SSD — EUR 6.80/mo (~$7.40/mo).
- **CX42**: 8 vCPU, 16 GB RAM, 160 GB SSD — EUR 15.90/mo (~$17.20/mo).
- All plans include 20 TB traffic, 1 IPv4, DDoS protection.
- **Volumes** (additional storage): EUR 0.044/GB-mo.
- **Snapshots**: EUR 0.012/GB-mo.

**Scalability:**
- Vertical scaling by upgrading VPS plan (minutes of downtime).
- DIY PgBouncer for connection pooling.
- DIY read replicas with PG streaming replication.
- Additional volumes for storage expansion.
- Hetzner Cloud Load Balancer available for multi-node setups.

**Ease of Use:**
- Clean Hetzner Cloud console for VPS management.
- Must set up Docker, PostgreSQL, networking, firewalls manually.
- Terraform and Ansible support for infrastructure-as-code.
- No built-in database management UI — use pgAdmin, DBeaver, etc.
- Full SSH access for configuration and troubleshooting.

**Portability:**
- Complete PostgreSQL compatibility — full control.
- Zero lock-in. Standard Docker Compose deployment.
- All extensions available. Full tuning control.
- Can replicate setup on any VPS provider.

**Reliability:**
- Hetzner Cloud SLA: 99.9% for Cloud Servers.
- DIY backups: WAL-G/pgBackRest + Hetzner Object Storage or S3.
- DIY PITR: WAL archiving.
- DIY HA: Streaming replication + failover manager.
- Hetzner snapshots available as basic backup.

**Limitations:**
- Same as Coolify: you are the DBA.
- No managed backups, monitoring, or alerts — all DIY.
- Hetzner data centers in EU (Germany, Finland) and US (Ashburn, Hillsboro) only.
- EU-based company — may be a consideration for US-focused compliance.
- Single-point-of-failure without manual HA setup.

**Sources:**
- [Hetzner Cloud Pricing](https://www.hetzner.com/cloud)
- [Hetzner New CX Plans](https://www.hetzner.com/news/new-cx-plans/)
- [Self-host PostgreSQL on Hetzner](https://saulodriscoll.com/blog/cheap-postgres-on-hetzner-vps-with-docker-terraform/)

---

## Cost Projection: Wellness Pledge at Launch Scale

Assuming: ~1 GB database storage, low-moderate traffic, need for connection pooling (FastAPI + RQ workers), daily backups minimum.

| Provider | Estimated Monthly Cost | Notes |
|---|---|---|
| **Neon (Launch)** | $5-10/mo | Scale-to-zero saves cost during low traffic. Cold starts are the trade-off. |
| **Railway (Hobby)** | $10-18/mo | PG memory usage drives cost above $5 credit. No pooling included. |
| **Supabase (Pro)** | $25/mo | Fixed base with generous included resources. Pooling included. |
| **Render (Starter)** | $10-15/mo | $7 compute + storage. No pooling included. |
| **DigitalOcean** | $15/mo | Flat pricing. Pooling + PITR included. Predictable. |
| **AWS RDS** | $0 (yr 1) / $15-25/mo | Free tier covers year 1. Add RDS Proxy for pooling = more cost. |
| **PlanetScale PG** | $5-39/mo | $5 single node for dev, $39+ for managed production. |
| **Fly.io** | $38/mo | Expensive entry point, but HA + pooling included. |
| **Coolify + VPS** | $4-7/mo | Cheapest managed infra cost, but DIY operations. |
| **Hetzner + Docker** | $4-7/mo | Cheapest option. Full DIY operations required. |

---

## Analysis by Use-Case Priority

### Best for "Just Ship It" (Minimal Ops, Fast Setup)

1. **Supabase Pro** ($25/mo) — One-click setup, built-in pooling, good dashboard, generous included storage. Overpays slightly but eliminates operational burden.
2. **Neon Launch** ($5-10/mo) — Cheapest managed option with pooling and PITR. Scale-to-zero is ideal for early stage. Cold starts are the main concern for always-on workers.
3. **DigitalOcean** ($15/mo) — Simple, predictable pricing. Built-in pooling and PITR. No surprises.

### Best for Cost Optimization

1. **Hetzner + Docker** ($4-7/mo) — Lowest absolute cost. Best price/performance ratio. Requires ops skills.
2. **Coolify + VPS** ($4-7/mo) — Same cost as Hetzner but with a deployment UI. Still requires DB operations knowledge.
3. **Neon Free Tier** ($0) — Viable for development/staging. Scale-to-zero and 0.5 GB limit make it unsuitable for production.

### Best for Production Reliability

1. **AWS RDS** ($15-25/mo) — Gold standard for managed PostgreSQL. 35-day PITR, Multi-AZ, battle-tested.
2. **DigitalOcean HA** (~$30/mo) — 99.99% SLA, automatic failover, 7-day PITR. Simpler than AWS.
3. **Supabase Pro** ($25/mo) — Good reliability with less operational overhead than AWS.

### Best for the Evaluator Service (RQ Workers)

Connection pooling is critical since both FastAPI and RQ workers connect to the same database.

1. **Neon** — Built-in PgBouncer with up to 10K connections. But scale-to-zero could cause issues if workers connect during cold start.
2. **Supabase** — 200 pooler connections on Micro. Adequate for moderate worker count.
3. **DigitalOcean** — Built-in PgBouncer, up to 1K connections. Solid for worker pools.
4. **Self-managed (Hetzner/Coolify)** — Deploy PgBouncer alongside PG. Full control over pool configuration.

### Recommendation for Wellness Pledge

For a project at early/moderate scale with both a FastAPI backend and RQ workers:

**Primary recommendation: Neon Launch ($5-10/mo)** if cold starts are acceptable (evaluator runs on a schedule, not real-time), or **DigitalOcean ($15/mo)** if you want always-on with built-in pooling and zero cold-start risk.

**Budget alternative: Hetzner CX22 + Docker PG + PgBouncer ($4/mo)** if the team is comfortable with basic PostgreSQL operations (automated backups via cron + S3 should be set up).

**Growth path: Supabase Pro ($25/mo)** or **AWS RDS** when the project needs more robust infrastructure, compliance, or team collaboration features.

---

## Cross-Component Compatibility Analysis

This section evaluates how each database option integrates with the other deployment components, based on findings from the frontend, backend, and workers+Redis research teams.

### Architecture Recap: What Actually Connects to the Database?

After reviewing the codebase (`api/database.py`, `evaluator/tasks.py`, `evaluator/worker.py`):

- **Only the FastAPI backend connects directly to PostgreSQL.** It uses SQLAlchemy's built-in connection pool (`pool_size=10`, `max_overflow=20`, configurable via env vars).
- **The evaluator/RQ workers do NOT connect to PostgreSQL directly.** They communicate exclusively via the backend's REST API using HTTP calls (`aiohttp` + generated `pledge_api` client). Workers connect to **Redis** for task queuing, not to PostgreSQL.
- **The frontend connects to the backend API only** (no direct DB access, confirmed by frontend research).

This means connection pooling requirements are simpler than initially assessed in the main report above. The database only needs to handle connections from a single FastAPI process (or a small number of replicas). The 10+20 overflow pool from SQLAlchemy is the ceiling per backend instance.

### Connection Pooling: Revised Assessment

| Scenario | Max DB Connections Needed |
|---|---|
| Single FastAPI instance | 10 base + 20 overflow = 30 max |
| 2 FastAPI replicas | 60 max |
| 3 FastAPI replicas (growth) | 90 max |

**Implication**: Built-in connection pooling from managed providers (Supabase's 200, Neon's 10K, DigitalOcean's 1K) is more than adequate. Even self-managed PostgreSQL without PgBouncer handles this load. External connection pooling is a nice-to-have, not a requirement at this scale.

However, if the architecture evolves so that workers connect directly to the database (bypassing the API), then a managed pooler becomes more valuable. For now, SQLAlchemy's pool is sufficient.

### Latency: Cross-Region Considerations

The backend researcher identified **Railway, Hetzner VPS, Fly.io, and Coolify** as the top backend hosting picks. The workers researcher identified **Fly.io, Railway, and Hetzner VPS** as top worker picks. Cross-region latency matters only for the backend-to-database connection:

| Backend Host | Best Database Pairing | Latency Risk |
|---|---|---|
| **Railway** (US-West/US-East) | Railway PostgreSQL (same project, same region) | None -- same private network |
| | Neon (AWS regions, US-East/US-West available) | Low -- same region possible, ~1-5ms |
| | Supabase (AWS US-East-1 default) | Low if same region; ~30-70ms cross-region |
| **Hetzner VPS** (EU: Germany/Finland, US: Ashburn/Hillsboro) | Hetzner Docker PostgreSQL (same VPS) | None -- localhost connection |
| | Neon (AWS EU/US regions available) | Low if same region cluster; ~5-20ms cross-cloud |
| | DigitalOcean (multiple US/EU regions) | Low-Medium -- ~5-20ms cross-provider |
| **Fly.io** (multi-region) | Fly.io Managed Postgres (same region) | None -- same private network |
| | Neon (select matching region) | Low -- ~5-10ms cross-provider in same metro |
| | Supabase | Low if region-matched; higher otherwise |
| **Coolify on VPS** (any VPS provider) | Docker PostgreSQL on same VPS | None -- localhost connection |
| | Any external managed DB | Varies -- depends on VPS and DB region proximity |

**Key takeaway**: The lowest-latency option is always to co-locate the database with the backend. This naturally favors either (a) same-provider database (Railway PG with Railway backend, Fly.io PG with Fly.io backend) or (b) self-managed PG on the same VPS as the backend.

### Natural Pairings: Database + Backend + Workers

Based on cross-referencing all four research reports, these are the deployment stacks that pair most naturally:

#### Stack A: Railway All-in-One (Simplest)

| Component | Service | Est. Cost |
|---|---|---|
| Frontend | Railway (static or Next.js) | $5-10/mo |
| Backend | Railway (Docker) | $5-15/mo |
| Database | Railway PostgreSQL | $10-18/mo |
| Workers | Railway (Docker) | $5-10/mo |
| Redis | Railway Redis | $5-10/mo |
| **Total** | | **$30-63/mo** |

- All components share private networking. Zero cross-region latency.
- No connection pooling built in, but SQLAlchemy's pool is sufficient since only the backend connects.
- No PITR. Basic daily backups only.
- Simple deployment: single `railway.toml` or dashboard config for everything.

#### Stack B: Hetzner VPS + Docker Compose (Cheapest)

| Component | Service | Est. Cost |
|---|---|---|
| Frontend | Same VPS (Docker) or Vercel free | $0-4/mo |
| Backend | Hetzner CX22 Docker | included |
| Database | Docker PostgreSQL on same VPS | included |
| Workers | Docker on same VPS | included |
| Redis | Docker on same VPS | included |
| **Total** | | **$4-8/mo** |

- Everything on one box. Localhost connections everywhere. Zero latency.
- Most cost-effective option by far.
- Requires DIY: backups, monitoring, security hardening, Docker Compose orchestration.
- Single point of failure. No HA without additional VPS.
- PgBouncer not needed -- all connections are local from one backend process.
- Coolify can be layered on top for a deployment UI at no extra cost.

#### Stack C: Fly.io Backend + Neon Database (Best Managed Serverless)

| Component | Service | Est. Cost |
|---|---|---|
| Frontend | Vercel free or Fly.io | $0-5/mo |
| Backend | Fly.io Machine | $5-15/mo |
| Database | Neon Launch | $5-10/mo |
| Workers | Fly.io Machine | $3-8/mo |
| Redis | Upstash free tier | $0 |
| **Total** | | **$13-38/mo** |

- Neon's scale-to-zero is not an issue here: the FastAPI backend maintains persistent connections via SQLAlchemy's pool, keeping the database warm during active periods.
- Neon's built-in PgBouncer handles connection pooling if multiple backend replicas are added later.
- Workers connect to backend API (HTTP), not to the database, so Neon cold starts are irrelevant for the evaluator.
- PITR included on Neon. Good backup story.
- Cross-provider latency (Fly.io to Neon/AWS) is ~5-10ms in the same metro -- acceptable for a backend-to-DB connection.

#### Stack D: Hetzner VPS Backend + DigitalOcean Database (Managed DB, Budget Backend)

| Component | Service | Est. Cost |
|---|---|---|
| Frontend | Vercel free or VPS | $0-4/mo |
| Backend | Hetzner CX22 Docker | $4/mo |
| Database | DigitalOcean Managed PG | $15/mo |
| Workers | Same Hetzner VPS Docker | included |
| Redis | Same Hetzner VPS Docker | included |
| **Total** | | **$19-23/mo** |

- Separates the database from the compute layer for better reliability.
- DigitalOcean provides managed backups, PITR, built-in PgBouncer, and 99.99% SLA on HA plans.
- Cross-provider latency between Hetzner US (Ashburn) and DigitalOcean NYC is ~5-15ms -- acceptable.
- Good middle ground: cheap compute + reliable managed database.

### Compatibility Issues to Watch

1. **Neon scale-to-zero + APScheduler**: The backend research notes that APScheduler runs in-process, meaning the FastAPI backend is always-on. Since the backend maintains a SQLAlchemy connection pool, Neon's database will stay warm as long as the backend is running. **No issue** for normal operation. However, if the backend restarts or the pool is idle for extended periods, the first query will incur ~500ms cold-start latency from Neon.

2. **Railway PostgreSQL + Atlas migrations**: Railway runs standard PostgreSQL in Docker. Atlas migrations work via standard `DATABASE_URL` connection string. **No compatibility issue.** The same applies to all options on this list -- Atlas just needs a PostgreSQL connection string.

3. **Supabase extras vs. simplicity**: Supabase bundles auth, storage, edge functions, and realtime. The Wellness Pledge backend already has its own auth (JWT + WHOOP OAuth) and does not need these extras. Paying $25/mo for Supabase when only using the database is overpaying for features that go unused. **Supabase is only worth it if the project adopts more of its platform.**

4. **Self-managed backups on VPS stacks**: Both Stack B (Hetzner all-in-one) and any Coolify setup require manual backup configuration. At minimum: `pg_dump` cron job to object storage (Hetzner Object Storage, Backblaze B2, or S3). For PITR: WAL-G or pgBackRest with continuous archiving. This is non-trivial ops work that the managed options handle automatically.

5. **In-memory rate limiting + database scaling**: The backend uses in-memory rate limiting (works on single instance only). If the backend scales to multiple instances, the rate limiter breaks and would need to move to Redis-backed limiting. This does not directly affect database choice but constrains backend to single-instance for now, which in turn means the database only handles one connection pool (30 max connections).

### Revised Recommendation (Cross-Component Aware)

**For launch / MVP**: **Stack B (Hetzner CX22 + Docker Compose, $4-8/mo)** if the team can handle basic ops, or **Stack C (Fly.io + Neon, $13-38/mo)** if managed services are preferred. Both are well-suited to the single-backend-instance, API-mediated architecture.

**Best overall balance**: **Stack C (Fly.io + Neon)** provides managed infrastructure for both compute and database, built-in connection pooling for future scaling, PITR backups, and reasonable cost. The cross-provider latency is negligible in practice.

**If already committed to Railway for backend**: Use **Railway PostgreSQL** for zero-latency co-location, accepting the lack of PITR and connection pooling (neither is critical at this scale given the architecture).

**Avoid**: Fly.io Managed Postgres ($38/mo minimum) when Neon Launch ($5-10/mo) provides equivalent functionality for this workload. Supabase Pro ($25/mo) unless adopting its full platform. AWS RDS unless compliance requirements demand it.
