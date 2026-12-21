#!/usr/bin/env bash
# One-time server preparation for Ubuntu 24.04: swap file + Docker. Run as the normal user:
#   bash deploy/ec2-setup.sh
set -euo pipefail

SWAP_GB="${SWAP_GB:-2}"

if ! swapon --show | grep -q /swapfile; then
  echo ">> Creating a ${SWAP_GB} GB swap file (extra 'memory' on disk, so a 1 GB server does not crash)"
  sudo fallocate -l "${SWAP_GB}G" /swapfile
  sudo chmod 600 /swapfile
  sudo mkswap /swapfile
  sudo swapon /swapfile
  echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab >/dev/null
  echo 'vm.swappiness=20' | sudo tee /etc/sysctl.d/99-swap.conf >/dev/null
  sudo sysctl --system >/dev/null
fi

if ! command -v docker >/dev/null; then
  echo ">> Installing Docker from Docker's official apt repository"
  sudo apt-get update
  sudo apt-get install -y ca-certificates curl git
  sudo install -m 0755 -d /etc/apt/keyrings
  sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
  sudo chmod a+r /etc/apt/keyrings/docker.asc
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
    | sudo tee /etc/apt/sources.list.d/docker.list >/dev/null
  sudo apt-get update
  sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
  sudo usermod -aG docker "$USER"
  # Keep container logs from filling the small disk.
  echo '{"log-driver":"json-file","log-opts":{"max-size":"10m","max-file":"3"}}' | sudo tee /etc/docker/daemon.json >/dev/null
  sudo systemctl restart docker
fi

echo
echo "Done. Log out and back in (so the docker group applies), then run:  bash deploy/deploy.sh init"
free -h
