# Hetzner Cloud Infrastructure: Terraform Plan

> **Date**: March 2026
> **Author**: Infrastructure Engineer
> **Context**: Provision base compute resources for Wellness Pledge on Hetzner Cloud with Coolify
> **Provider**: `hetznercloud/hcloud` v1.60.x (latest as of March 2026)
> **Prerequisite reading**: [Deployment Final Report](deployment-final-report.md) (Configuration #1: Hetzner + Coolify)

---

## Table of Contents

1. [Architecture Overview](#1-architecture-overview)
2. [Provider Setup and Authentication](#2-provider-setup-and-authentication)
3. [File Structure](#3-file-structure)
4. [SSH Key Management](#4-ssh-key-management)
5. [Firewall Configuration](#5-firewall-configuration)
6. [Server Provisioning](#6-server-provisioning)
7. [Volume for Persistent Data](#7-volume-for-persistent-data)
8. [Networking Considerations](#8-networking-considerations)
9. [DNS Strategy](#9-dns-strategy)
10. [Cloud-Init / User Data](#10-cloud-init--user-data)
11. [Output Values](#11-output-values)
12. [Staging Environment Strategy](#12-staging-environment-strategy)
13. [Cost Estimates](#13-cost-estimates)
14. [Terraform State Management](#14-terraform-state-management)
15. [Gotchas, Limitations, and Best Practices](#15-gotchas-limitations-and-best-practices)
16. [Implementation Checklist](#16-implementation-checklist)

---

## 1. Architecture Overview

```
                    ┌─────────────────────────────────────────────────┐
                    │              Cloudflare (DNS + CDN)             │
                    │         A record -> Hetzner server IP           │
                    └──────────────────┬──────────────────────────────┘
                                       │ HTTPS (443)
                    ┌──────────────────▼──────────────────────────────┐
                    │          hcloud_firewall "web-server"           │
                    │   IN: TCP 22 (SSH), TCP 80, TCP 443, ICMP      │
                    │   OUT: all                                      │
                    └──────────────────┬──────────────────────────────┘
                                       │
                    ┌──────────────────▼──────────────────────────────┐
                    │        hcloud_server "production" (CX22)        │
                    │        2 vCPU | 4 GB RAM | 40 GB SSD            │
                    │        Ubuntu 24.04 | Nuremberg (nbg1)          │
                    │                                                  │
                    │   ┌──────────────────────────────────────────┐  │
                    │   │              Coolify (PaaS)               │  │
                    │   │  ┌──────────┐  ┌──────────┐             │  │
                    │   │  │ Frontend │  │ Backend  │             │  │
                    │   │  │ Next.js  │  │ FastAPI  │             │  │
                    │   │  └──────────┘  └──────────┘             │  │
                    │   │  ┌──────────┐  ┌──────────┐             │  │
                    │   │  │ Postgres │  │  Redis   │             │  │
                    │   │  │  (vol)   │  │          │             │  │
                    │   │  └──────────┘  └──────────┘             │  │
                    │   │  ┌──────────┐  ┌──────────┐             │  │
                    │   │  │ RQ Worker│  │RQ Sched. │             │  │
                    │   │  └──────────┘  └──────────┘             │  │
                    │   └──────────────────────────────────────────┘  │
                    │                                                  │
                    │   ┌──────────────────────────────────────────┐  │
                    │   │     hcloud_volume "pg-data" (10 GB)      │  │
                    │   │     Mounted at /mnt/pg-data               │  │
                    │   └──────────────────────────────────────────┘  │
                    └─────────────────────────────────────────────────┘
```

**Key decisions**:
- Single server (CX22) runs all services via Coolify/Docker
- External volume for PostgreSQL data (survives server rebuild)
- Cloudflare handles DNS, CDN, and DDoS protection (free tier)
- Hetzner Firewall at the network edge (before traffic reaches the server)
- No private network needed for single-server setup
- cloud-init bootstraps Docker and Coolify prerequisites

---

## 2. Provider Setup and Authentication

### Hetzner Cloud API Token

Generate a token in the Hetzner Cloud Console under **Security > API Tokens**. Create a **Read & Write** token for the project.

### Provider Configuration

```hcl
terraform {
  required_version = ">= 1.5.0"

  required_providers {
    hcloud = {
      source  = "hetznercloud/hcloud"
      version = "~> 1.60"
    }
  }
}

variable "hcloud_token" {
  description = "Hetzner Cloud API token"
  type        = string
  sensitive   = true
}

provider "hcloud" {
  token = var.hcloud_token
}
```

**Authentication methods** (in order of preference):
1. `HCLOUD_TOKEN` environment variable (recommended for CI/CD)
2. `var.hcloud_token` passed via `-var` flag or `.tfvars` file
3. Never hardcode the token in `.tf` files

### Provider Arguments Reference

| Argument | Required | Default | Description |
|----------|----------|---------|-------------|
| `token` | Yes | - | API token. Also: `HCLOUD_TOKEN` env var |
| `endpoint` | No | `https://api.hetzner.cloud/v1` | Override Cloud API endpoint |
| `endpoint_hetzner` | No | `https://api.hetzner.com/v1` | Override Hetzner API endpoint (DNS) |
| `poll_interval` | No | `500ms` | Action polling frequency. Increase if hitting rate limits |
| `poll_function` | No | `exponential` | `constant` or `exponential` polling strategy |

---

## 3. File Structure

```
infrastructure/
├── main.tf              # Provider config + core resources
├── variables.tf         # All input variables
├── outputs.tf           # Output values for SRE
├── firewall.tf          # Firewall rules
├── server.tf            # Server + volume resources
├── dns.tf               # DNS zone + records (if using Hetzner DNS)
├── cloud-init.yaml      # User data template for server bootstrap
├── terraform.tfvars     # Variable values (GITIGNORED)
├── .gitignore           # Ignore .tfvars, .tfstate, .terraform/
├── environments/
│   ├── production.tfvars
│   └── staging.tfvars   # (optional)
└── README.md            # Runbook for the SRE
```

**`.gitignore`** must include:
```
*.tfvars
*.tfstate
*.tfstate.backup
.terraform/
.terraform.lock.hcl  # Optional: some teams commit this for reproducibility
```

---

## 4. SSH Key Management

### Resource: `hcloud_ssh_key`

Register your SSH public key with Hetzner so it gets injected into new servers.

```hcl
variable "ssh_public_key_path" {
  description = "Path to SSH public key file"
  type        = string
  default     = "~/.ssh/id_ed25519.pub"
}

resource "hcloud_ssh_key" "deployer" {
  name       = "deployer-key"
  public_key = file(var.ssh_public_key_path)
}
```

**Attributes exported**:
- `id` - SSH key ID (used in `hcloud_server.ssh_keys`)
- `fingerprint` - Key fingerprint

**Best practices**:
- Use Ed25519 keys (smaller, faster, more secure than RSA)
- You can register multiple keys (one per team member) and pass all IDs to the server
- For CI/CD, generate a dedicated deploy key separate from personal keys
- Coolify will also inject its own SSH key into the server during setup

### Multiple Keys Example

```hcl
variable "ssh_keys" {
  description = "Map of SSH key names to public key file paths"
  type        = map(string)
  default = {
    "deployer"  = "~/.ssh/id_ed25519.pub"
    "team-lead" = "keys/team-lead.pub"
  }
}

resource "hcloud_ssh_key" "keys" {
  for_each   = var.ssh_keys
  name       = each.key
  public_key = file(each.value)
}
```

---

## 5. Firewall Configuration

### Resource: `hcloud_firewall`

Hetzner firewalls operate at the network edge (before the server's NIC), making them more efficient than iptables. They are **free** and have no performance penalty.

**Key behavior**:
- Inbound: default **deny** (only explicitly allowed traffic passes)
- Outbound: default **allow** (unless you add outbound rules, which then become deny-all-except)
- Rules support TCP, UDP, ICMP, GRE, and ESP protocols

```hcl
resource "hcloud_firewall" "web_server" {
  name = "web-server"

  # --- Inbound Rules ---

  rule {
    description = "Allow SSH"
    direction   = "in"
    protocol    = "tcp"
    port        = "22"
    source_ips  = [
      "0.0.0.0/0",
      "::/0"
    ]
  }

  rule {
    description = "Allow HTTP"
    direction   = "in"
    protocol    = "tcp"
    port        = "80"
    source_ips  = [
      "0.0.0.0/0",
      "::/0"
    ]
  }

  rule {
    description = "Allow HTTPS"
    direction   = "in"
    protocol    = "tcp"
    port        = "443"
    source_ips  = [
      "0.0.0.0/0",
      "::/0"
    ]
  }

  rule {
    description = "Allow ICMP (ping)"
    direction   = "in"
    protocol    = "icmp"
    source_ips  = [
      "0.0.0.0/0",
      "::/0"
    ]
  }

  # NOTE: No outbound rules defined.
  # When no outbound rules exist, all outbound traffic is allowed.
  # Adding even one outbound rule switches to deny-all-except mode.
}
```

### Firewall Attachment

Attach the firewall to the server. Use `apply_to` inline or a separate `hcloud_firewall_attachment` resource. The attachment resource is preferred when the server and firewall are in different modules.

```hcl
# Option A: Inline apply_to (simplest)
resource "hcloud_firewall" "web_server" {
  name = "web-server"
  # ... rules ...

  apply_to {
    server = hcloud_server.production.id
  }
}

# Option B: Separate attachment resource
resource "hcloud_firewall_attachment" "web_server" {
  firewall_id = hcloud_firewall.web_server.id
  server_ids  = [hcloud_server.production.id]
}
```

**Important**: Only ONE `hcloud_firewall_attachment` per firewall is allowed. All servers must be listed in a single attachment resource.

### SSH Hardening Considerations

For production, consider restricting SSH to known IPs:

```hcl
variable "admin_ips" {
  description = "CIDR blocks allowed to SSH"
  type        = list(string)
  default     = ["0.0.0.0/0", "::/0"]  # Open by default, tighten for production
}

rule {
  description = "Allow SSH from admin IPs"
  direction   = "in"
  protocol    = "tcp"
  port        = "22"
  source_ips  = var.admin_ips
}
```

### Coolify Port (8000)

Coolify's web UI runs on port 8000 by default. You have two options:

1. **Open port 8000 in the firewall** (simpler, less secure):
   ```hcl
   rule {
     description = "Allow Coolify UI"
     direction   = "in"
     protocol    = "tcp"
     port        = "8000"
     source_ips  = var.admin_ips  # Restrict to admin IPs only
   }
   ```

2. **SSH tunnel** (more secure, no firewall change needed):
   ```bash
   ssh -L 8000:localhost:8000 root@<server-ip>
   # Then access http://localhost:8000 in your browser
   ```

**Recommendation**: Use SSH tunnel for Coolify access. Do not expose port 8000 to the internet.

---

## 6. Server Provisioning

### Resource: `hcloud_server`

```hcl
variable "server_type" {
  description = "Hetzner server type"
  type        = string
  default     = "cx22"
}

variable "server_location" {
  description = "Hetzner datacenter location"
  type        = string
  default     = "nbg1"  # Nuremberg, Germany
}

variable "server_image" {
  description = "OS image for the server"
  type        = string
  default     = "ubuntu-24.04"
}

resource "hcloud_server" "production" {
  name        = "wp-production"
  server_type = var.server_type
  image       = var.server_image
  location    = var.server_location

  ssh_keys = [hcloud_ssh_key.deployer.id]

  user_data = file("cloud-init.yaml")

  labels = {
    environment = "production"
    project     = "wellness-pledge"
    managed_by  = "terraform"
  }

  # Attach firewall at creation time (before first boot)
  firewall_ids = [hcloud_firewall.web_server.id]

  # Allow downgrading server type later (keeps disk size unchanged on upgrade)
  keep_disk = true

  # Graceful shutdown before Terraform destroys the server
  shutdown_before_deletion = true

  # Prevent accidental deletion via API/UI (Terraform can still destroy)
  delete_protection  = false  # Set to true after initial setup
  rebuild_protection = false  # Set to true after initial setup
}
```

### Server Type Reference

| Type | vCPU | RAM | Disk | Monthly (EUR) | Notes |
|------|------|-----|------|---------------|-------|
| CX22 | 2 | 4 GB | 40 GB | ~3.99 | **Our target** |
| CX32 | 4 | 8 GB | 80 GB | ~7.49 | Upgrade path |
| CX42 | 8 | 16 GB | 160 GB | ~14.99 | If scaling significantly |

All CX-series are shared vCPU (Intel/AMD). For dedicated CPU, use CCX-series (2-3x the price).

### Location Options

| Location | Code | Region |
|----------|------|--------|
| Nuremberg | `nbg1` | EU Central (Germany) |
| Falkenstein | `fsn1` | EU Central (Germany) |
| Helsinki | `hel1` | EU North (Finland) |
| Ashburn | `ash` | US East |
| Hillsboro | `hil` | US West |
| Singapore | `sin` | Asia Pacific |

**Recommendation**: `nbg1` (Nuremberg) for European users. The WHOOP API is US-based, but the ~100ms transatlantic latency is irrelevant for background worker polling. Choose based on where your users are.

### Key `hcloud_server` Arguments Reference

| Argument | Required | Description |
|----------|----------|-------------|
| `name` | Yes | Server name (unique per project, valid hostname) |
| `server_type` | Yes | Server type (e.g., `cx22`) |
| `image` | Yes | OS image name or ID |
| `location` | No | Location code (prefer over deprecated `datacenter`) |
| `ssh_keys` | No | List of SSH key IDs/names to inject |
| `user_data` | No | Cloud-init user data (max 32 KB) |
| `labels` | No | Key-value metadata |
| `firewall_ids` | No | Firewall IDs to attach at creation |
| `keep_disk` | No | Keep disk size on upgrade (allows downgrade later) |
| `backups` | No | Enable automatic backups (20% of server price) |
| `placement_group_id` | No | Spread group for HA (not needed for single server) |
| `delete_protection` | No | Prevent accidental deletion via API |
| `rebuild_protection` | No | Prevent accidental rebuild via API |
| `shutdown_before_deletion` | No | Graceful shutdown before destroy |
| `network` | No | Private network attachment block |
| `public_net` | No | IPv4/IPv6 configuration block |

### Key Exported Attributes

| Attribute | Description |
|-----------|-------------|
| `id` | Server ID |
| `ipv4_address` | Public IPv4 address |
| `ipv6_address` | Public IPv6 address |
| `ipv6_network` | IPv6 /64 network |
| `status` | Server status (running, off, etc.) |
| `primary_disk_size` | Primary disk size in GB |

### Backups

Automatic backups cost 20% of the server price (~0.80 EUR/mo for CX22). They create daily snapshots retained for ~7 days. Enable with `backups = true`.

**Recommendation**: Enable backups for production. They are cheap insurance. However, for PostgreSQL data specifically, a proper `pg_dump` + object storage backup is more reliable than snapshot-based backups (which may capture the database mid-transaction).

---

## 7. Volume for Persistent Data

### Why a Separate Volume?

The server's 40 GB root disk is tied to the server instance. If you rebuild or replace the server (via Terraform or manually), the root disk is destroyed. A separate volume:

- **Survives server rebuilds** - detach, rebuild server, reattach
- **Can be resized independently** - grow from 10 GB to 100 GB without changing server type
- **Can be moved** between servers in the same location
- **Enables proper backups** - snapshot the volume independently

### Resource: `hcloud_volume`

```hcl
variable "pg_volume_size" {
  description = "PostgreSQL data volume size in GB"
  type        = number
  default     = 10
}

resource "hcloud_volume" "pg_data" {
  name     = "wp-pg-data"
  size     = var.pg_volume_size
  location = var.server_location
  format   = "ext4"

  labels = {
    environment = "production"
    project     = "wellness-pledge"
    purpose     = "postgresql-data"
    managed_by  = "terraform"
  }

  # Do not set server_id here; use hcloud_volume_attachment instead
  # This allows Terraform to manage attachment lifecycle properly
}

resource "hcloud_volume_attachment" "pg_data" {
  volume_id = hcloud_volume.pg_data.id
  server_id = hcloud_server.production.id
  automount = true
}
```

### Volume Sizing

| Scenario | Recommended Size | Monthly Cost |
|----------|-----------------|--------------|
| MVP / early stage | 10 GB | ~0.48 EUR |
| Growing dataset | 20 GB | ~0.96 EUR |
| Mature application | 50 GB | ~2.40 EUR |

Volumes are billed at **0.048 EUR/GB/month** (~0.052 USD/GB/month). They can only be increased in size, never decreased.

### Volume Mount in Docker Compose

After Terraform creates and attaches the volume, it will appear as a block device (typically `/dev/disk/by-id/scsi-0HC_Volume_<id>`). The cloud-init script (Section 10) handles formatting and mounting. Then in your Coolify/Docker setup, bind-mount the volume path:

```yaml
# In Coolify, configure the PostgreSQL service volume as:
# /mnt/pg-data/pgdata:/var/lib/postgresql/data
```

### Important Volume Notes

- `automount = true` requires `server_id` or `hcloud_volume_attachment` to be set
- The `format` argument only takes effect at creation time; changing it forces recreation
- The `linux_device` exported attribute gives the device path for scripting
- Use `hcloud_volume_attachment` (separate resource) rather than `server_id` on the volume when the server and volume may have different lifecycle management
- Volumes can only be attached to servers in the **same location**

---

## 8. Networking Considerations

### Public IP (Default)

Every Hetzner server gets a public IPv4 and IPv6 address automatically. For a single-server Coolify setup, this is sufficient. All services communicate over Docker's internal network on the same machine.

**Primary IP management**: By default, Hetzner creates a primary IP with the server. If the server is destroyed, the IP is released. To keep a stable IP across server rebuilds:

```hcl
resource "hcloud_primary_ip" "production_ipv4" {
  name          = "wp-production-ipv4"
  type          = "ipv4"
  assignee_type = "server"
  location      = var.server_location
  auto_delete   = false  # Keep IP even if server is destroyed

  labels = {
    environment = "production"
    project     = "wellness-pledge"
  }
}

resource "hcloud_server" "production" {
  name        = "wp-production"
  server_type = var.server_type
  image       = var.server_image
  location    = var.server_location

  public_net {
    ipv4_enabled = true
    ipv4         = hcloud_primary_ip.production_ipv4.id
    ipv6_enabled = true
  }

  # ... other arguments ...
}
```

**Cost**: Primary IPv4 is included with a server (free while assigned). An unassigned primary IPv4 costs ~0.50 EUR/month.

### Private Network

**Not required for single-server setup.** Private networks become relevant when:
- You add a second server (staging, dedicated database, etc.)
- You want server-to-server communication without traversing the public internet

If needed later:

```hcl
resource "hcloud_network" "internal" {
  name     = "wp-internal"
  ip_range = "10.0.0.0/16"
}

resource "hcloud_network_subnet" "servers" {
  network_id   = hcloud_network.internal.id
  type         = "cloud"
  network_zone = "eu-central"
  ip_range     = "10.0.1.0/24"
}

# Add to server resource:
resource "hcloud_server" "production" {
  # ... other config ...
  network {
    network_id = hcloud_network.internal.id
    ip         = "10.0.1.2"
  }
}
```

**Cost**: Private networks are **free**. No bandwidth charges for intra-network traffic.

### Reverse DNS

Set a meaningful rDNS entry for the server's IP. This helps with email deliverability and looks professional in traceroutes.

```hcl
resource "hcloud_rdns" "production_ipv4" {
  server_id  = hcloud_server.production.id
  ip_address = hcloud_server.production.ipv4_address
  dns_ptr    = "wp.yourdomain.com"
}
```

---

## 9. DNS Strategy

### Option A: Cloudflare DNS (Recommended)

The deployment report recommends Cloudflare for CDN + DDoS protection (free tier). In this case, DNS is managed in Cloudflare, not Hetzner.

**Terraform approach**: Use the [Cloudflare Terraform provider](https://registry.terraform.io/providers/cloudflare/cloudflare/latest) alongside the Hetzner provider.

```hcl
# In a separate dns.tf or via the Cloudflare provider
# This is illustrative - actual implementation uses the cloudflare provider

# cloudflare_record "app" {
#   zone_id = var.cloudflare_zone_id
#   name    = "app"
#   type    = "A"
#   content = hcloud_server.production.ipv4_address
#   proxied = true  # Enable Cloudflare CDN + DDoS protection
# }
```

**What you configure in Cloudflare manually or via Terraform**:
- `A` record: `app.yourdomain.com` -> Hetzner server IPv4
- `AAAA` record: `app.yourdomain.com` -> Hetzner server IPv6
- SSL mode: **Full (Strict)** (Coolify/Traefik provides Let's Encrypt certs on the origin)
- Proxied: Yes (orange cloud) for CDN and DDoS protection

### Option B: Hetzner DNS (Alternative)

If you prefer to keep everything in Hetzner, the provider now supports DNS natively (GA since v1.56.0). Hetzner DNS is **free** for all customers.

```hcl
resource "hcloud_zone" "primary" {
  name = "yourdomain.com"
  mode = "primary"
  ttl  = 3600
}

resource "hcloud_zone_rrset" "app_a" {
  zone = hcloud_zone.primary.id
  name = "app"
  type = "A"
  ttl  = 300

  records {
    value = hcloud_server.production.ipv4_address
  }
}

resource "hcloud_zone_rrset" "app_aaaa" {
  zone = hcloud_zone.primary.id
  name = "app"
  type = "AAAA"
  ttl  = 300

  records {
    value = hcloud_server.production.ipv6_address
  }
}

# Wildcard for Coolify subdomains (if using subdomain-based routing)
resource "hcloud_zone_rrset" "wildcard" {
  zone = hcloud_zone.primary.id
  name = "*"
  type = "A"
  ttl  = 300

  records {
    value = hcloud_server.production.ipv4_address
  }
}
```

**Trade-off**: Hetzner DNS is free and simpler (one provider), but you lose Cloudflare's CDN, DDoS protection, and WAF. For a small project, the CDN benefits are minimal, but the DDoS protection is valuable.

### Recommendation

**Use Cloudflare DNS** with the Cloudflare Terraform provider. Reference `hcloud_server.production.ipv4_address` in Cloudflare records to keep everything in code. This gives you:
- Free CDN with edge caching for static assets
- Free DDoS protection
- Free SSL termination at the edge
- DNS propagation in seconds (vs minutes for other providers)

---

## 10. Cloud-Init / User Data

The `user_data` argument on `hcloud_server` accepts a cloud-init configuration (max 32 KB). This runs on first boot only and sets up the server before Coolify installation.

### cloud-init.yaml

```yaml
#cloud-config

# Set the hostname
hostname: wp-production

# System packages
package_update: true
package_upgrade: true
packages:
  - curl
  - wget
  - git
  - jq
  - openssl
  - ufw
  - fail2ban
  - unattended-upgrades

# Configure automatic security updates
write_files:
  - path: /etc/apt/apt.conf.d/50unattended-upgrades
    content: |
      Unattended-Upgrade::Allowed-Origins {
        "${distro_id}:${distro_codename}-security";
      };
      Unattended-Upgrade::AutoFixInterruptedDpkg "true";
      Unattended-Upgrade::MinimalSteps "true";
      Unattended-Upgrade::Remove-Unused-Dependencies "true";
      Unattended-Upgrade::Automatic-Reboot "false";

  - path: /etc/fail2ban/jail.local
    content: |
      [sshd]
      enabled = true
      port = 22
      filter = sshd
      logpath = /var/log/auth.log
      maxretry = 5
      bantime = 3600

  # Script to mount the Hetzner volume and prepare PostgreSQL data directory
  - path: /opt/setup-volume.sh
    permissions: '0755'
    content: |
      #!/bin/bash
      set -euo pipefail

      # Wait for volume to be attached (cloud-init may run before volume attachment)
      VOLUME_PATH=""
      for i in $(seq 1 30); do
        VOLUME_PATH=$(ls /dev/disk/by-id/scsi-0HC_Volume_* 2>/dev/null | head -1) && break
        echo "Waiting for volume... ($i/30)"
        sleep 5
      done

      if [ -z "$VOLUME_PATH" ]; then
        echo "ERROR: No Hetzner volume found after 150s"
        exit 1
      fi

      # Create mount point
      mkdir -p /mnt/pg-data

      # Check if already formatted
      if ! blkid "$VOLUME_PATH" | grep -q ext4; then
        mkfs.ext4 "$VOLUME_PATH"
      fi

      # Add to fstab if not already present
      if ! grep -q "/mnt/pg-data" /etc/fstab; then
        echo "$VOLUME_PATH /mnt/pg-data ext4 defaults,nofail 0 2" >> /etc/fstab
      fi

      # Mount
      mount -a

      # Create PostgreSQL data subdirectory with correct ownership
      mkdir -p /mnt/pg-data/pgdata
      # PostgreSQL in Docker uses UID 999
      chown -R 999:999 /mnt/pg-data/pgdata

      echo "Volume setup complete: $(df -h /mnt/pg-data | tail -1)"

# Run commands after packages are installed
runcmd:
  # Enable and start fail2ban
  - systemctl enable fail2ban
  - systemctl start fail2ban

  # Enable automatic security updates
  - systemctl enable unattended-upgrades
  - systemctl start unattended-upgrades

  # Set up the volume
  - /opt/setup-volume.sh

  # Install Docker (official method)
  - curl -fsSL https://get.docker.com | sh

  # Configure Docker daemon
  - |
    mkdir -p /etc/docker
    cat > /etc/docker/daemon.json << 'DOCKER_EOF'
    {
      "log-driver": "json-file",
      "log-opts": {
        "max-size": "10m",
        "max-file": "3"
      },
      "default-address-pools": [
        {
          "base": "10.0.0.0/8",
          "size": 24
        }
      ]
    }
    DOCKER_EOF
  - systemctl restart docker

  # Set timezone (adjust as needed)
  - timedatectl set-timezone UTC

  # Leave a marker file so we know cloud-init completed
  - touch /opt/.cloud-init-complete
  - echo "Cloud-init complete. Server is ready for Coolify installation." >> /var/log/cloud-init-output.log
```

### What the Cloud-Init Does NOT Do

The cloud-init intentionally **does not** install Coolify. Coolify installation should be done manually by the SRE after Terraform provisions the server, because:

1. Coolify's install script is interactive (sets initial admin password)
2. Coolify manages its own Docker Compose stack and may conflict with pre-installed configurations
3. The SRE needs to configure Coolify settings (domain, SSL, Git sources) interactively

**Post-Terraform Coolify installation** (manual step for the SRE):
```bash
ssh root@<server-ip>
# Verify cloud-init completed
cat /var/log/cloud-init-output.log

# Install Coolify
curl -fsSL https://cdn.coollabs.io/coolify/install.sh | bash

# Coolify will be available at http://<server-ip>:8000
```

### Template Variables in Cloud-Init

If you need to inject Terraform values into the cloud-init, use `templatefile()`:

```hcl
resource "hcloud_server" "production" {
  # ...
  user_data = templatefile("cloud-init.yaml", {
    hostname    = "wp-production"
    volume_name = hcloud_volume.pg_data.name
  })
}
```

---

## 11. Output Values

These outputs provide the SRE with everything needed to complete Coolify setup.

```hcl
output "server_ipv4" {
  description = "Production server public IPv4 address"
  value       = hcloud_server.production.ipv4_address
}

output "server_ipv6" {
  description = "Production server public IPv6 address"
  value       = hcloud_server.production.ipv6_address
}

output "server_id" {
  description = "Hetzner server ID"
  value       = hcloud_server.production.id
}

output "server_status" {
  description = "Server status"
  value       = hcloud_server.production.status
}

output "volume_id" {
  description = "PostgreSQL data volume ID"
  value       = hcloud_volume.pg_data.id
}

output "volume_linux_device" {
  description = "Volume device path on the server"
  value       = hcloud_volume.pg_data.linux_device
}

output "volume_size_gb" {
  description = "Volume size in GB"
  value       = hcloud_volume.pg_data.size
}

output "ssh_command" {
  description = "SSH command to connect to the server"
  value       = "ssh root@${hcloud_server.production.ipv4_address}"
}

output "coolify_url" {
  description = "Coolify web UI URL (access via SSH tunnel recommended)"
  value       = "http://${hcloud_server.production.ipv4_address}:8000"
}

output "firewall_id" {
  description = "Firewall ID"
  value       = hcloud_firewall.web_server.id
}

output "post_provision_instructions" {
  description = "Steps to complete after terraform apply"
  value       = <<-EOT
    1. Wait ~2 minutes for cloud-init to complete
    2. SSH into the server: ssh root@${hcloud_server.production.ipv4_address}
    3. Verify cloud-init: cat /var/log/cloud-init-output.log
    4. Verify volume: df -h /mnt/pg-data
    5. Install Coolify: curl -fsSL https://cdn.coollabs.io/coolify/install.sh | bash
    6. Access Coolify: http://${hcloud_server.production.ipv4_address}:8000
    7. Configure Coolify: domain, SSL, Git source, environment variables
    8. Set up PostgreSQL volume mount: /mnt/pg-data/pgdata:/var/lib/postgresql/data
    9. Point DNS (Cloudflare) A record to ${hcloud_server.production.ipv4_address}
  EOT
}
```

---

## 12. Staging Environment Strategy

### Option A: Separate Server (Recommended)

A second CX22 server (~3.99 EUR/month) dedicated to staging. This is the cleanest approach:

- Complete isolation from production
- Can be destroyed and recreated freely
- Test infrastructure changes (cloud-init, firewall rules) without risk
- Coolify supports managing multiple servers from a single instance

```hcl
variable "enable_staging" {
  description = "Whether to create a staging environment"
  type        = bool
  default     = false
}

resource "hcloud_server" "staging" {
  count = var.enable_staging ? 1 : 0

  name        = "wp-staging"
  server_type = "cx22"
  image       = var.server_image
  location    = var.server_location

  ssh_keys     = [hcloud_ssh_key.deployer.id]
  user_data    = file("cloud-init.yaml")
  firewall_ids = [hcloud_firewall.web_server.id]
  keep_disk    = true

  labels = {
    environment = "staging"
    project     = "wellness-pledge"
    managed_by  = "terraform"
  }
}

# Staging does not need a persistent volume (data is ephemeral)
# PostgreSQL uses Docker volume on the root disk
```

**Staging DNS**: `staging.yourdomain.com` -> staging server IP (also via Cloudflare, but not proxied if you want direct access for debugging).

### Option B: Same Server, Docker Namespacing (Budget Option)

Run staging alongside production on the same CX22. Coolify supports this via separate "environments" or projects.

**How it works**:
- Coolify deploys staging containers with different names/ports
- Use Traefik routing: `staging.yourdomain.com` -> staging containers
- Shared server resources (CPU, RAM, disk)

**Trade-offs**:
- Free (no additional server cost)
- Risk: staging workloads could starve production of resources
- Risk: a bad staging deploy could crash Docker/Coolify and affect production
- More complex Coolify configuration

**Recommendation**: Start with Option B (same server) for cost savings. Move to Option A (separate server) when staging workloads become heavier or when multiple team members need isolated testing.

### Option C: Terraform Workspaces

Use Terraform workspaces to manage production and staging from the same configuration:

```bash
# Create workspaces
terraform workspace new production
terraform workspace new staging

# Deploy production
terraform workspace select production
terraform apply -var-file=environments/production.tfvars

# Deploy staging
terraform workspace select staging
terraform apply -var-file=environments/staging.tfvars
```

```hcl
# In variables, derive names from workspace
locals {
  environment = terraform.workspace
  server_name = "wp-${local.environment}"
}
```

This approach works well with Option A (separate servers) but is overkill for Option B (same server).

---

## 13. Cost Estimates

### Production (Minimum Viable Infrastructure)

| Resource | Type | Monthly EUR | Monthly USD (approx) |
|----------|------|-------------|---------------------|
| Server | CX22 (2 vCPU, 4 GB, 40 GB SSD) | 3.99 | ~4.35 |
| Volume | 10 GB ext4 | 0.48 | ~0.52 |
| Backups | 20% of server price | 0.80 | ~0.87 |
| Primary IPv4 | Included with server | 0.00 | 0.00 |
| Firewall | Free | 0.00 | 0.00 |
| Private Network | Free (if used) | 0.00 | 0.00 |
| DNS | Free (Hetzner) / Free (Cloudflare) | 0.00 | 0.00 |
| Traffic | 20 TB included | 0.00 | 0.00 |
| Snapshots | 0.012 EUR/GB/mo (on-demand) | ~0.48 (for 40 GB) | ~0.52 |
| **Total (without snapshots)** | | **5.27** | **~5.74** |
| **Total (with monthly snapshot)** | | **~5.75** | **~6.26** |

### Production + Staging (Separate Servers)

| Resource | Monthly EUR |
|----------|-------------|
| Production server (CX22) | 3.99 |
| Production volume (10 GB) | 0.48 |
| Production backups | 0.80 |
| Staging server (CX22) | 3.99 |
| **Total** | **~9.26** |

Note: Staging does not need a separate volume or backups.

### Upgrade Path

| Trigger | Action | New Cost |
|---------|--------|----------|
| RAM pressure (>80% sustained) | Upgrade to CX32 | +3.50 EUR/mo |
| Disk pressure on volume | Resize volume to 20 GB | +0.48 EUR/mo |
| Need HA / zero-downtime deploys | Add second production server + load balancer | +10 EUR/mo |
| Database needs dedicated resources | Separate DB server (CX22) with volume | +4.47 EUR/mo |

### Traffic Costs

Hetzner includes **20 TB** of outbound traffic per month with CX-series servers. Overage is billed at ~1.19 EUR/TB. For a fitness app with a small user base, you will never approach this limit.

---

## 14. Terraform State Management

### Local State (MVP)

For a single developer or small team, local state works fine:

```bash
# State file lives at terraform.tfstate in the infrastructure/ directory
# Back it up manually or commit to a PRIVATE repository
```

**Important**: The state file contains sensitive data (server IPs, resource IDs). Never commit it to a public repository.

### Remote State (Recommended for Teams)

Use an S3-compatible backend. Hetzner does not offer a managed state backend, but you can use:

1. **Hetzner Object Storage** (S3-compatible, if available in your region)
2. **Cloudflare R2** (free egress, S3-compatible)
3. **Terraform Cloud** (free for up to 5 users)

```hcl
terraform {
  backend "s3" {
    bucket                      = "wellness-pledge-tfstate"
    key                         = "production/terraform.tfstate"
    region                      = "eu-central-1"           # Adjust for your provider
    endpoint                    = "https://s3.example.com" # Hetzner/R2 endpoint
    skip_credentials_validation = true
    skip_metadata_api_check     = true
    skip_region_validation      = true
  }
}
```

### State Locking

If using S3 backend without DynamoDB (no native locking), use Terraform Cloud or implement advisory locking. For a single operator this is not a concern.

---

## 15. Gotchas, Limitations, and Best Practices

### Hetzner-Specific Gotchas

1. **`datacenter` is deprecated** - Use `location` instead on `hcloud_server` and `hcloud_primary_ip`. The `datacenter` argument will be removed after July 2026.

2. **Firewall attachment before boot** - Use `firewall_ids` on the server resource (not a separate `hcloud_firewall_attachment`) to ensure the firewall is active before the server accepts its first packet. A separate attachment may leave a brief window where the server is unprotected.

3. **Volume `automount` behavior** - `automount = true` only works at initial attachment. If you detach and reattach, you must handle mounting yourself (via fstab or a script).

4. **Volume location must match server** - A volume in `nbg1` cannot be attached to a server in `fsn1`. Plan your location consistently.

5. **`keep_disk = true` is essential** - Without this, upgrading the server type also resizes the disk, which **prevents future downgrades**. Always set this.

6. **`delete_protection` does not protect from Terraform** - It prevents accidental deletion via the Hetzner API or console, but `terraform destroy` will still remove the resource. Use Terraform's `prevent_destroy` lifecycle for full protection:
   ```hcl
   resource "hcloud_volume" "pg_data" {
     # ...
     lifecycle {
       prevent_destroy = true
     }
   }
   ```

7. **Cloud-init runs only on first boot** - Changing `user_data` will not re-run cloud-init on an existing server. You must rebuild (destroy + recreate) the server. Use `terraform taint` or a `null_resource` with remote-exec for post-creation configuration changes.

8. **Rate limiting** - The Hetzner API has rate limits. If you hit them (e.g., managing many resources), increase `poll_interval` in the provider config:
   ```hcl
   provider "hcloud" {
     token         = var.hcloud_token
     poll_interval = "1s"  # Default is 500ms
   }
   ```

9. **DNS zone must be delegated** - If using Hetzner DNS (`hcloud_zone`), you must update your domain registrar's nameservers to point to Hetzner's authoritative nameservers (shown in the zone's `authoritative_nameservers` attribute).

10. **Primary IP costs when unassigned** - A primary IPv4 that is not assigned to any server costs ~0.50 EUR/month. Assign it or delete it.

### Terraform Best Practices

1. **Pin the provider version** - Use `version = "~> 1.60"` to allow patch updates but prevent breaking changes.

2. **Use `terraform plan` before `apply`** - Always review the plan, especially for server rebuilds which destroy data.

3. **Tag everything with labels** - Use consistent labels (`environment`, `project`, `managed_by`) for filtering and cost tracking.

4. **Protect stateful resources** - Use `lifecycle { prevent_destroy = true }` on volumes, primary IPs, and DNS zones.

5. **Store secrets in environment variables** - Pass `HCLOUD_TOKEN` via env var, not in `.tfvars` files that might be accidentally committed.

6. **Use `terraform import`** for existing resources - If you've already created resources manually in the Hetzner console, import them rather than recreating:
   ```bash
   terraform import hcloud_server.production "$SERVER_ID"
   terraform import hcloud_volume.pg_data "$VOLUME_ID"
   ```

7. **Separate long-lived and short-lived resources** - Consider putting the volume and primary IP in a separate Terraform configuration (or use `terraform_remote_state` data source) so they survive even if you tear down and rebuild the server config.

### Security Best Practices

1. **SSH key auth only** - Hetzner images disable password auth by default when SSH keys are provided. Verify this is the case.

2. **fail2ban** - The cloud-init installs and configures fail2ban for SSH brute-force protection.

3. **Automatic security updates** - `unattended-upgrades` handles OS security patches.

4. **Principle of least privilege** - Create a read-only API token for CI/CD plans, read-write only for applies.

5. **Firewall-first approach** - Hetzner firewalls operate at the hypervisor level (not on the server's OS). They cannot be bypassed even if the server is compromised.

---

## 16. Implementation Checklist

### Prerequisites

- [ ] Hetzner Cloud account created
- [ ] Hetzner Cloud project created
- [ ] API token generated (Read & Write)
- [ ] SSH key pair generated locally (`ssh-keygen -t ed25519`)
- [ ] Terraform >= 1.5.0 installed
- [ ] Domain purchased and accessible (for DNS configuration)
- [ ] Cloudflare account created (if using Cloudflare DNS)

### Terraform Implementation Order

1. [ ] Create `infrastructure/` directory with file structure (Section 3)
2. [ ] Write `variables.tf` with all input variables
3. [ ] Write `main.tf` with provider configuration
4. [ ] Write SSH key resource
5. [ ] Write firewall resource with rules
6. [ ] Write `cloud-init.yaml`
7. [ ] Write server resource
8. [ ] Write volume + volume attachment resources
9. [ ] Write primary IP resource (optional, for IP persistence)
10. [ ] Write `outputs.tf`
11. [ ] Write DNS resources (Hetzner) or note Cloudflare records to create
12. [ ] `terraform init`
13. [ ] `terraform plan` - review carefully
14. [ ] `terraform apply`

### Post-Terraform (SRE Manual Steps)

15. [ ] Wait for cloud-init to complete (~2-3 minutes)
16. [ ] SSH into server, verify cloud-init log
17. [ ] Verify volume is mounted at `/mnt/pg-data`
18. [ ] Install Coolify: `curl -fsSL https://cdn.coollabs.io/coolify/install.sh | bash`
19. [ ] Access Coolify UI (via SSH tunnel to port 8000)
20. [ ] Configure Coolify: domain, SSL provider (Let's Encrypt), Git source
21. [ ] Deploy application services via Coolify
22. [ ] Configure PostgreSQL to use `/mnt/pg-data/pgdata` as data directory
23. [ ] Point DNS records to server IP
24. [ ] Verify HTTPS is working
25. [ ] Set up backup strategy (pg_dump cron + Hetzner snapshots)
26. [ ] Enable `delete_protection` on server and volume via Terraform

---

## Appendix: Complete Resource Reference

All resources available in `hetznercloud/hcloud` v1.60.x:

### Compute
| Resource | Description | Used in Plan? |
|----------|-------------|:---:|
| `hcloud_server` | Cloud server | Yes |
| `hcloud_primary_ip` | Static IPv4/IPv6 address | Optional |
| `hcloud_ssh_key` | SSH public key | Yes |
| `hcloud_placement_group` | Spread servers across hosts | No |
| `hcloud_snapshot` | Server snapshot (image) | No (manual) |

### Networking
| Resource | Description | Used in Plan? |
|----------|-------------|:---:|
| `hcloud_firewall` | Network firewall rules | Yes |
| `hcloud_firewall_attachment` | Attach firewall to servers | Optional |
| `hcloud_network` | Private network (VPC) | No (single server) |
| `hcloud_network_subnet` | Subnet in private network | No |
| `hcloud_network_route` | Custom route in private network | No |
| `hcloud_floating_ip` | Reassignable IP (legacy) | No |
| `hcloud_floating_ip_assignment` | Assign floating IP | No |
| `hcloud_rdns` | Reverse DNS entry | Optional |
| `hcloud_load_balancer` | L4/L7 load balancer | No |
| `hcloud_load_balancer_service` | LB service (port/protocol) | No |
| `hcloud_load_balancer_target` | LB backend target | No |
| `hcloud_load_balancer_network` | LB private network attachment | No |

### Storage
| Resource | Description | Used in Plan? |
|----------|-------------|:---:|
| `hcloud_volume` | Block storage volume | Yes |
| `hcloud_volume_attachment` | Attach volume to server | Yes |
| `hcloud_storage_box` | Hetzner Storage Box (NFS/FTP) | No |
| `hcloud_storage_box_snapshot` | Storage Box snapshot | No |
| `hcloud_storage_box_subaccount` | Storage Box subaccount | No |

### DNS
| Resource | Description | Used in Plan? |
|----------|-------------|:---:|
| `hcloud_zone` | DNS zone | Optional |
| `hcloud_zone_rrset` | DNS record set (preferred) | Optional |
| `hcloud_zone_record` | Individual DNS record | No (use rrset) |

### Certificates
| Resource | Description | Used in Plan? |
|----------|-------------|:---:|
| `hcloud_managed_certificate` | Hetzner-managed TLS cert | No (Coolify handles) |
| `hcloud_uploaded_certificate` | Custom TLS certificate | No |

---

## Appendix: Quick-Start Commands

```bash
# One-time setup
cd infrastructure/
terraform init

# Preview changes
export HCLOUD_TOKEN="your-token-here"
terraform plan

# Apply changes
terraform apply

# Show outputs (server IP, SSH command, etc.)
terraform output

# SSH into server
$(terraform output -raw ssh_command)

# Destroy staging (if using workspaces)
terraform workspace select staging
terraform destroy

# Import existing resources
terraform import hcloud_server.production "12345678"
terraform import hcloud_volume.pg_data "87654321"
```
