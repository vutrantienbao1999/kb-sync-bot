# Deploy: DigitalOcean Droplet

## Prerequisites

- Docker installed on a DO Droplet
- DigitalOcean Spaces bucket created
- `.env` file with all required variables

## Steps

### 1. Provision Droplet

Create a DO Droplet (Ubuntu 22.04, Basic, 1 GB RAM is sufficient).

### 2. Install Docker

```bash
curl -fsSL https://get.docker.com | sh
```

### 3. Clone repo and configure

```bash
git clone <repo-url> /opt/kb-sync-bot
cd /opt/kb-sync-bot
cp .env.sample .env
# fill in all values
nano .env
```

### 4. Build image

```bash
docker build -t kb-sync-bot /opt/kb-sync-bot
```

### 5. Test run

```bash
docker run --rm --env-file /opt/kb-sync-bot/.env kb-sync-bot
```

First run prints `VECTOR_STORE_ID` and `ASSISTANT_ID` — copy these into `.env`.

### 6. Set up cron

```bash
mkdir -p /var/log/kb-sync-bot
crontab -e
```

Add:

```
0 3 * * * docker run --rm --env-file /opt/kb-sync-bot/.env kb-sync-bot >> /var/log/kb-sync-bot/run-$(date +\%F).log 2>&1
```

### 7. Last run artifact

`last_run.json` is saved to DO Spaces with `public-read` ACL.

Public URL: `https://<SPACES_BUCKET>.<SPACES_REGION>.digitaloceanspaces.com/last_run.json`
