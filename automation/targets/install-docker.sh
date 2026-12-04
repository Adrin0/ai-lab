#!/bin/bash
# Docker Engine + Compose plugin from Docker's official apt repo (docs.docker.com/engine/install/ubuntu).
# Needs the VM's maintenance toggle on (MAINT_TGT / MAINT_AI). DOCKER_BIND_IP = default address for published ports
# (VM 150: 10.10.50.10; VM 141 artex01: 127.0.0.1).
set -euo pipefail
DOCKER_BIND_IP=${DOCKER_BIND_IP:-10.10.50.10}
export DEBIAN_FRONTEND=noninteractive
apt-get update -q
apt-get install -y -q ca-certificates curl
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
chmod a+r /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" > /etc/apt/sources.list.d/docker.list
mkdir -p /etc/docker
cat > /etc/docker/daemon.json <<JSON
{
  "ip": "${DOCKER_BIND_IP}",
  "log-driver": "json-file",
  "log-opts": { "max-size": "20m", "max-file": "5" },
  "live-restore": true
}
JSON
apt-get update -q
apt-get install -y -q docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
systemctl enable --now docker
docker version --format 'engine {{.Server.Version}}'; docker compose version
