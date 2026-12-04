#!/bin/bash
# VM 141 artex01: clone ARTEX at a pinned commit, write .env (secrets generated here, never printed or copied off),
# build the four images in the background (systemd unit artex-build; log /var/log/artex-build.log). Needs MAINT_AI on.
set -euo pipefail
COMMIT=b53eccd8d1ab0a79d63cbe1262beffbf18ca3eb7
D=/opt/artex
if ! swapon --show | grep -q /swapfile; then fallocate -l 4G /swapfile && chmod 600 /swapfile && mkswap -q /swapfile && swapon /swapfile && echo '/swapfile none swap sw 0 0' >> /etc/fstab; fi
[ -d $D/.git ] || git clone -q https://github.com/BaaRai/ARTEX.git $D
cd $D && git fetch -q origin && git checkout -q $COMMIT && echo "checked out $(git rev-parse HEAD)"
if [ ! -f .env ]; then
  umask 077
  cp .env.example .env
  set_kv() { if grep -q "^$1=" .env; then sed -i "s|^$1=.*|$1=$2|" .env; else echo "$1=$2" >> .env; fi; }
  set_kv POSTGRES_PASSWORD "$(openssl rand -hex 24)"
  set_kv ARTEX_RUNNER_TOKEN "$(openssl rand -hex 32)"
  set_kv ARTEX_BIND_ADDR 127.0.0.1
  set_kv ARTEX_SANDBOX required
  set_kv ARTEX_LLM_PROVIDER ollama
  set_kv ARTEX_LLM_MODEL qwen2.5:7b
  set_kv ARTEX_LLM_BASE_URL http://10.10.40.20:11434
  set_kv ARTEX_LLM_PRIVATE_ENDPOINTS 10.10.40.20:11434
  set_kv ARTEX_NOISE_PROFILE quiet
  set_kv ARTEX_DNS_RESOLVERS off
  set_kv ARTEX_TASK_BUDGET_TOKENS 300000
  set_kv ARTEX_TASK_BUDGET_TURNS 80
  set_kv ARTEX_INTENT_BUDGET_TOKENS 100000
  set_kv ARTEX_INTENT_BUDGET_TURNS 30
  set_kv ARTEX_VERSION "${COMMIT:0:8}"
  set_kv ARTEX_REVISION "$COMMIT"
  chmod 600 .env
fi
echo "env keys set: $(grep -c -E '^[A-Z_]+=.+' .env)"
systemd-run --unit artex-build --collect bash -c "cd $D && { docker compose build artex artex-runner && docker compose --profile build-only build artex-worker artex-egress-proxy; echo BUILD_RC=\$?; } > /var/log/artex-build.log 2>&1"
echo "build started"
