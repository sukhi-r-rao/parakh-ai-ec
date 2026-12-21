#!/usr/bin/env bash
# Keeps your DuckDNS name pointed at this server's current public IP (it changes every time the
# instance is stopped and started). Put your two values in ~/.duckdns, typed by you on the server:
#   SUBDOMAIN=myparakh        (without .duckdns.org)
#   TOKEN=your-duckdns-token
# then: chmod 600 ~/.duckdns, and add to cron:  @reboot bash /home/ubuntu/parakh-ai-ec/deploy/duckdns-update.sh
set -euo pipefail
# shellcheck disable=SC1090
source "$HOME/.duckdns"
curl -fsS "https://www.duckdns.org/update?domains=${SUBDOMAIN}&token=${TOKEN}&ip=" && echo
