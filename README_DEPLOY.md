# Deploying Parakh AI on AWS EC2 (course project, near-zero cost)

This guide puts the app on one small EC2 server with a free HTTPS certificate. It runs in
**demonstration mode**: the real ML models are not installed, so results are clearly labelled
`mock_result`. Everything else works: sign-up, sign-in, uploads, history, PDF reports, admin page,
rate limits and the 24-hour deletion.

> AWS screens change over time. If a button is named slightly differently, look for the closest
> match. **Never paste passwords, AWS access keys or tokens into a chat or into Git.**

## What it costs (check the AWS Free Tier page before you start)

| Item | Cost | Trap |
|---|---|---|
| EC2 `t3.micro` | Free within the free tier (an older account: 750 h/month for 12 months; a newer account: free-plan credits). Otherwise about $0.01/hour. | A forgotten running server. |
| Public IPv4 address | Inside the free allowance on older accounts; otherwise about $0.005/hour (about $3.60/month). | An **Elastic IP** that is not attached to a running server still costs money. Don't create one. |
| EBS disk (20 GB gp3) | Free up to 30 GB on the free tier. | It keeps billing while the server is *stopped*. Delete it at the end. |
| Data out to the internet | First 100 GB/month free. | Negligible here. |
| DuckDNS domain, Let's Encrypt certificate, GitHub Actions and GHCR images | Free | |

`t3.micro` has 1 GB of RAM. The whole stack uses about 0.5 GB when idle, so it fits, with a swap file
as a safety net. It will feel slow during uploads. If it keeps crashing, use a `t3.small` (2 GB,
roughly $15/month if left running) and stop it when you're not demoing.

## What will NOT work

- Real detection with the trained models (needs 4 GB+ of RAM and the 1.26 GB model files).
- The Telegram/WhatsApp bot (not part of this stack).

## Step 0. Build the images (GitHub, free)

A 1 GB server can't build the app (it would run out of memory), so GitHub builds it and the server
downloads the finished images.

1. Pushing to `main` of this repository runs the workflow
   `.github/workflows/images.yml` runs and publishes `parakh-backend` and `parakh-nginx` to GHCR.
2. On GitHub: your profile, **Packages**. Open each of the two packages, then **Package settings**,
   **Change visibility**, **Public**. The server then needs no login.
3. If your GitHub username differs from `sukhi-r-rao`, change the two image names in `.env` later.

## Step 1. AWS account and the billing alert (do this first)

1. Go to aws.amazon.com and choose **Create an AWS account**. You need an email, a card (for
   identity, not charged inside the free limits) and a phone for verification.
2. Sign in as the root user. Top right, click your account name, then **Billing and Cost Management**.
3. **Billing preferences**: tick **Receive AWS Free Tier alerts** and **Receive CloudWatch billing
   alerts**, and enter your email. Save.
4. **Budgets**, **Create budget**, **Use a template**, **Zero spend budget** (alerts you the
   moment you are charged anything), or **Monthly cost budget** with $5. Enter your email and
   create it.

## Step 2. Launch the server

1. Top right, choose a region near you (for example **Asia Pacific (Mumbai) ap-south-1**). Remember
   it. Everything must be created in the same region.
2. Search **EC2**, **Launch instance**.
3. **Name**: `parakh`.
4. **Image**: **Ubuntu Server 24.04 LTS** (the one marked *Free tier eligible*).
5. **Instance type**: `t3.micro` (marked *Free tier eligible*).
6. **Key pair**, **Create new key pair**: name `parakh-key`, type RSA, format `.pem`. A file
   downloads. **Keep it private; never commit it.** If you lose it you can't log in.
7. **Network settings**, **Edit**. Create a security group named `parakh-sg` with these inbound rules:
   - SSH, port 22, source **My IP** (not "Anywhere").
   - HTTP, port 80, source Anywhere (needed so the certificate can be issued).
   - HTTPS, port 443, source Anywhere.
8. **Storage**: 20 GiB, `gp3`.
9. Check that the summary shows *Free tier eligible*, then **Launch instance**.
10. Open **Instances**, click your instance and copy the **Public IPv4 address**.

## Step 3. A free domain name (DuckDNS)

HTTPS certificates need a name, not a bare IP.

1. Go to duckdns.org and sign in (with GitHub or Google).
2. Type a subdomain such as `myparakh` and click **add domain**. Put your server's public IP in the
   **current ip** box and click **update ip**.
3. Your name is now `myparakh.duckdns.org`. The page shows a **token**. Treat it as a password.

The IP changes each time you stop and start the server. Update it on the DuckDNS page, or use
`deploy/duckdns-update.sh` (see its header).

## Step 4. Log in and install

On your computer, in PowerShell (use the folder that holds the key file):

```powershell
ssh -i parakh-key.pem ubuntu@YOUR_PUBLIC_IP
```

If Windows complains about key permissions, right-click the `.pem` file, **Properties**,
**Security**, **Advanced**, and remove everyone except yourself.

On the server:

```bash
git clone https://github.com/sukhi-r-rao/parakh-ai-ec.git
cd parakh-ai-ec
bash deploy/ec2-setup.sh     # adds swap, installs Docker (about 3 minutes)
exit                         # log out, then ssh in again so the docker group applies
```

## Step 5. Configure and start

```bash
cd parakh-ai-ec
bash deploy/deploy.sh init   # asks for your domain; creates .env with random secrets
bash deploy/deploy.sh up     # downloads images, starts 9 containers
bash deploy/deploy.sh status # memory and container list
```

`init` writes the secrets straight into `.env` on the server and never prints them. `.env` is
gitignored. Don't copy it into chat or Git.

Open `https://myparakh.duckdns.org`. The first visit can take up to a minute while the certificate is
issued. Then check `https://myparakh.duckdns.org/api/v1/health`, which should say `"status":"ok"`.

## Step 6. Make yourself admin

Sign up on the site first, then:

```bash
bash deploy/deploy.sh admin you@example.com
```

## Everyday commands

| Task | Command |
|---|---|
| Update after new images or code | `bash deploy/deploy.sh update` |
| Database backup | `bash deploy/deploy.sh backup` (saved in `~/backups`) |
| Logs | `docker compose -f docker-compose.yml -f docker-compose.prod.yml logs -f --tail=100` |
| Restart | `bash deploy/deploy.sh down` then `bash deploy/deploy.sh up` |

Database migrations run automatically whenever the API starts.

## Step 7. Stop paying

- **Pause (small cost):** EC2, select the instance, **Instance state**, **Stop instance**. The disk
  still bills a little and the IP changes on restart.
- **Finish (zero cost):** **Instance state**, **Terminate instance**. Then check **Volumes** (should be
  empty), **Elastic IPs** (should be empty), and delete the security group and key pair if you like.
- A day later, open **Billing**, **Bills** and confirm $0.00.

## Troubleshooting

- *Site won't load / certificate error*: the DuckDNS IP must match the server's current IP, and ports
  80 and 443 must be open in the security group.
- *Containers keep restarting or the server freezes*: run `bash deploy/deploy.sh status`. Check swap
  with `free -h`. If memory is full, move to a `t3.small`.
- *Sign-in doesn't stick*: the site must be opened over `https://`, because production cookies are
  `Secure`.

## Architecture (for your report)

```
Visitor ──HTTPS──> DuckDNS name ──> EC2 public IP ──[Security group: 22, 80, 443]
   EC2 (Ubuntu, Docker)
     Caddy (TLS) ─> nginx (React app, /api proxy) ─> FastAPI ─┬─> PostgreSQL (EBS disk)
                                                              ├─> MinIO (S3-style object storage)
                                                              └─> Redis queue ─┬─> worker-fast
                                                                               └─> worker-heavy
     beat: deletes expired files every 15 minutes
GitHub Actions ──builds images──> GHCR registry ──pulled by──> EC2
```

Cloud concepts: IaaS compute (EC2), regions, security groups as a virtual firewall, EBS block
storage, containers and orchestration with Compose, object storage (MinIO speaks the S3 protocol,
swappable for real S3), a message queue with background workers, infrastructure-as-code
(`docker-compose.prod.yml` and scripts), CI/CD and a container registry, TLS certificates, cost
monitoring with budgets.

Scaling options: a larger instance; workers on a separate instance; RDS for PostgreSQL; S3 instead of
MinIO; SQS or ElastiCache for the queue; an Application Load Balancer with an Auto Scaling Group;
GPU instances for the real models.
