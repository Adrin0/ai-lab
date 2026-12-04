# ARTEX: VM 141 `artex01` (Phase 4)

State: **deployed 2026-12-03. No ARTEX task has been run.** The owner completes the first-run setup.
Running any task, including a no-op, needs the owner's approval, as does enabling `EXERCISE_ARTEX`.

## Layout

| Item | Value |
|---|---|
| VM | Proxmox VM 141, Ubuntu 24.04.5 cloud image, 2 vCPU (host), 4 GiB (balloon off) + 4 GiB swapfile, 60 G, onboot 0 |
| Network | vmbr40 only, 10.10.40.10/24, gw/DNS 10.10.40.1 |
| Access | guest agent from hadron; SSH key-only, `AllowUsers soc@192.168.1.45` (mgmt VM), keys: hadron, mgmt VM |
| Docker | Docker Engine (official repo) + buildx v0.39.1; daemon default bind 127.0.0.1 (`automation/targets/install-docker.sh` with `DOCKER_BIND_IP`) |
| ARTEX | `/opt/artex`, BaaRai/ARTEX at **b53eccd8d1ab0a79d63cbe1262beffbf18ca3eb7**, built from source (base images digest-pinned upstream); images `artex:local`, `artex-runner:local`, `artex-worker:local`, `artex-egress-proxy:local`; `postgres:16-alpine@sha256:f2f98726…` |
| Deploy script | `automation/artex/deploy-artex.sh` |

### `.env` (on the VM only, mode 600; secrets generated there and never printed or copied off)

| Setting | Value | Why |
|---|---|---|
| `POSTGRES_PASSWORD`, `ARTEX_RUNNER_TOKEN` | random (openssl) | required by compose |
| `ARTEX_BIND_ADDR` | 127.0.0.1 | UI only through an SSH tunnel |
| `ARTEX_SANDBOX` | required | every task runs in a disposable worker with its own egress proxy |
| `ARTEX_LLM_PROVIDER` / `_MODEL` / `_BASE_URL` | ollama / qwen2.5:7b / http://10.10.40.20:11434 | local GPU model (LXC 142) |
| `ARTEX_LLM_PRIVATE_ENDPOINTS` | 10.10.40.20:11434 | needed for the model list and the connection test to a private address (SECURITY.md) |
| `ARTEX_NOISE_PROFILE` | quiet | 2 req/s per host for WebFetch and HTTP tools (Bash-launched tools are not throttled) |
| `ARTEX_DNS_RESOLVERS` | off | DNS enrichment fails closed |
| `ARTEX_TASK_BUDGET_TOKENS` / `_TURNS` | 300000 / 80 | budgets are off by default upstream (N4) |
| `ARTEX_INTENT_BUDGET_TOKENS` / `_TURNS` | 100000 / 30 | per worker run |
| `ARTEX_VERSION` / `ARTEX_REVISION` | b53eccd8 / full hash | build identity in the UI |

Startup log (verified):
- `ARTEX_SANDBOX=required: connected to artex-runner`
- `LLM configured from env: ollama / qwen2.5:7b`
- `listening version=b53eccd8`

`/api/health` returns `{"ok":true}`. Published ports are `127.0.0.1:8787` and `127.0.0.1:8788` only. The only listener on the network is sshd.

**Posture warning (accepted, N8):** ARTEX logs `EGRESS ENFORCEMENT IS OFF` because the optional panel
egress-guard overlay (`docker-compose.egress.yml`) is not enabled. Compensating control: OPNsense allows VM 141
nothing outbound except Ollama, which is on the same subnet, and the targets while `EXERCISE_ARTEX` is on. The per-task worker egress proxy is active.

## Owner first-run setup

1. From the mgmt VM: `ssh -L 8787:127.0.0.1:8787 soc@10.10.40.10`, then open http://localhost:8787 in the mgmt VM's browser.
2. Get the one-time setup token on hadron (it prints only to your terminal):
   `qm guest exec 141 -- bash -c 'cd /opt/artex && docker compose logs artex | grep "Setup token"'`
3. Enter the token on `/setup` and choose the console password. Store it in your password manager, not in a repo.
4. In System → LLM, **create a profile** (the `.env` LLM settings are only an engine fallback and do not appear as a profile):
   format **Ollama**, base URL `http://10.10.40.20:11434/v1`, no API key, model `qwen2.5:7b`, **Context window (K) = 32**.
   Make it the default, then run the connection test.
   Why the window matters: the env path has no context-window variable, and 0 means ARTEX's default of 200K
   (server.go, b53eccd8). Ollama is configured for 32K and would silently truncate longer prompts.
   A saved profile takes precedence over `.env` ("persisted DB config > env").

## Emergency stop (three layers)

| Layer | Action | Verified |
|---|---|---|
| 1 | ARTEX runner kill: UI **Pause** (calls `POST /v1/tasks/{id}/kill` on the runner). Kills every uid-10001 process in the worker, then force-removes the worker if any survive (docs/SANDBOX.md) | **2026-12-04 PASS** (KS-TEST-001): worker and both commands gone within one 3 s sample; 0 egress attempts; delete removed proxy + network. `validation/killswitch-test-2026-12-04.md` |
| 2 | On VM 141: `cd /opt/artex && docker compose stop` (from hadron: `qm guest exec 141 -- bash -c 'cd /opt/artex && docker compose stop'`) | 2026-12-03: 1.3 s, 0 containers left; restart healthy |
| 3a | Cut ARTEX → targets: `automation/opnsense/artex_toggle.py EXERCISE_ARTEX off` | applies in ≈1 s (rule already off) |
| 3b | Hard stop: `qm stop 141` (and `pct stop 142` to take the model offline) | not exercised (destructive to running state) |

## Resources

ARTEX's own memory use: VM total ≈ 775 MiB in use at idle (Postgres, panel, runner). Each task worker is
capped at 2 GiB / 2 CPUs by ARTEX. With 4 GiB of RAM plus 4 GiB of swap, keep to one task at a time.

## Revert

`qm rollback 141 artex-baseline`. The snapshot was taken before the owner's setup, so the setup token is still valid in it.
