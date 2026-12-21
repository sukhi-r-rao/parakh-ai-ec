#!/usr/bin/env bash
# Everyday commands for the server. Run from the repository folder.
#   bash deploy/deploy.sh init            create .env with random secrets (asks for your domain)
#   bash deploy/deploy.sh up              pull images and start everything
#   bash deploy/deploy.sh update          git pull, pull new images, restart
#   bash deploy/deploy.sh status          show containers and the health check
#   bash deploy/deploy.sh admin EMAIL     make an account an admin
#   bash deploy/deploy.sh backup          dump the database to ~/backups
#   bash deploy/deploy.sh down            stop everything (data is kept)
set -euo pipefail
cd "$(dirname "$0")/.."

COMPOSE=(docker compose -f docker-compose.yml -f docker-compose.prod.yml)

rand() { openssl rand -hex 24; }

case "${1:-}" in
  init)
    if [ -f .env ]; then echo ".env already exists; leaving it alone."; exit 0; fi
    read -r -p "Your domain (e.g. myparakh.duckdns.org): " domain
    umask 077
    {
      echo "ENVIRONMENT=production"
      echo "DOMAIN=$domain"
      echo "BACKEND_IMAGE=${BACKEND_IMAGE:-ghcr.io/sukhi-r-rao/parakh-backend:latest}"
      echo "NGINX_IMAGE=${NGINX_IMAGE:-ghcr.io/sukhi-r-rao/parakh-nginx:latest}"
      echo "ANALYZE_RATE_LIMIT=20/hour"
      echo "POSTGRES_USER=parakh"
      echo "POSTGRES_PASSWORD=$(rand)"
      echo "POSTGRES_DB=parakh"
      echo "S3_ACCESS_KEY=parakh"
      echo "S3_SECRET_KEY=$(rand)"
      echo "S3_BUCKET=parakh-uploads"
      echo "JWT_SECRET=$(rand)$(rand)"
    } > .env
    echo ".env created with random secrets (not shown). Keep a private copy; never put it in Git."
    ;;
  up)
    "${COMPOSE[@]}" pull
    "${COMPOSE[@]}" up -d --no-build --wait
    ;;
  update)
    git pull --ff-only
    "${COMPOSE[@]}" pull
    "${COMPOSE[@]}" up -d --no-build --wait
    docker image prune -f
    ;;
  status)
    "${COMPOSE[@]}" ps
    docker stats --no-stream --format 'table {{.Name}}\t{{.MemUsage}}'
    free -h
    ;;
  admin)
    [ -n "${2:-}" ] || { echo "usage: deploy.sh admin EMAIL"; exit 1; }
    "${COMPOSE[@]}" exec api python make_admin.py "$2"
    ;;
  backup)
    mkdir -p "$HOME/backups"
    out="$HOME/backups/parakh-$(date +%Y%m%d-%H%M).sql.gz"
    "${COMPOSE[@]}" exec -T postgres sh -c 'pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB"' | gzip > "$out"
    echo "Saved $out"
    ;;
  down)
    "${COMPOSE[@]}" down
    ;;
  *)
    sed -n '2,10p' "$0"; exit 1
    ;;
esac
