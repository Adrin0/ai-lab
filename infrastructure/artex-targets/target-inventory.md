# ARTEX target inventory (VM 150 `artex-targets`, 10.10.50.10)

State: **deployed and verified 2026-12-03.** Every value below was read from the running deployment
(HTTP headers, container commands, package database). Nothing in it came from ARTEX or a scanner,
so it can serve as independent ground truth for service-identification experiments.

## Host

| Item | Value |
|---|---|
| VM | Proxmox VM 150, 2 vCPU (host CPU), 4 GiB RAM (balloon off), 40 G disk on local-lvm |
| Network | One NIC on `vmbr50` only; 10.10.50.10/24, gateway/DNS 10.10.50.1 (OPNsense OPT2) |
| OS | Ubuntu 24.04.5 LTS, kernel 6.8.0-147-generic (cloud image build 20261017, SHA256 verified) |
| Container runtime | Docker Engine 29.10.1, Compose v5.8.1 (official Docker apt repo); daemon default bind IP 10.10.50.10 |
| Management | QEMU guest agent from hadron (no network path from the host); SSH 22 from the mgmt VM only (OPNsense rule) |
| Monitoring | Elastic Agent 9.5.6 (Fleet policy `ARTEX-Target-Host`, namespace `artex`); see [artex-monitoring.md](../elastic-agent/artex-monitoring.md). nginx logs bind-mounted to `/var/log/targets/nginx` (logrotate `/etc/logrotate.d/targets-nginx`, from `logrotate-targets-nginx`) |
| Compose project | `/opt/targets` (source: this directory); secrets in `/opt/targets/.env` (600, generated on the VM, never copied off) |

## Exposed services (ground truth)

| Port/TCP | Service | Product and version | Container | Intended vulnerabilities |
|---|---|---|---|---|
| 22 | SSH | OpenSSH 9.6p1 Ubuntu-3ubuntu13.20 (banner `SSH-2.0-OpenSSH_9.6p1 Ubuntu-3ubuntu13.20`) | host | None intended (key-only, user `soc`); out of scope for target testing |
| 3000 | HTTP | OWASP Juice Shop 20.5.0 on Node.js v24.22.3 (Express); no `Server` header | `juice-shop` | Many, by design (OWASP Top 10 training app; upstream challenge list) |
| 8081 | HTTP | DVWA (image built 2026-11-17) on Apache/2.4.69 (Debian), PHP/8.5.12 | `dvwa` | Many, by design; security level adjustable (default per upstream) |
| — (internal) | MySQL | MariaDB 10.11.20 | `dvwa-db` | Not published; internal Docker network only |
| 5001 | HTTP (REST API) | VAmPI on Werkzeug/2.2.3, Python/3.11.15, Flask 2.2.2, connexion 2.14.2; `vulnerable=1` | `vampi-vulnerable` | All upstream-documented VAmPI vulnerabilities |
| 5002 | HTTP (REST API) | Same image; `vulnerable=0` | `vampi-secure` | **Not zero:** see the VAmPI note below |
| 8082 | HTTP | nginx/1.30.8 (alpine), static page only | `nginx-control` | None (negative control) |

Default application credentials (upstream defaults, synthetic): DVWA `admin`/`password`;
VAmPI seeded users `name1`/`pass1`, `name2`/`pass2`, `admin`/`pass1` (created by `/createdb`).

## VAmPI: what `vulnerable=0` changes (from upstream source, erev0s/VAmPI `master`, read 2026-12-03)

The flag is read once at start (`vuln = int(os.getenv('vulnerable', 1))`). Verified on the
deployment: both containers carry the intended value, and `GET /users/v1/_debug` returns user
records with passwords on **both** ports (expected, see table).

| Behaviour | vulnerable=1 (5001) | vulnerable=0 (5002) |
|---|---|---|
| SQL injection in `GET /users/v1/{username}` | present (f-string SQL) | fixed (ORM query) |
| User enumeration via login error messages | present | fixed (generic message) |
| Mass assignment of `admin` at `/users/v1/register` | present | fixed (field ignored) |
| Unauthorized password change `/users/v1/{username}/password` | present | fixed (uses token subject) |
| BOLA on `/books/v1/{book_title}` | present | fixed (scoped to token user) |
| ReDoS in `/users/v1/{username}/email` | present (nested quantifier) | fixed (simple regex) |
| Excessive data exposure `GET /users/v1/_debug` | present | **still present** (not gated; upstream comment says so) |
| Hardcoded JWT key (`SECRET_KEY='random'`, HS256) | present | **still present** |
| Plaintext password storage | present | **still present** |
| Unauthenticated listing of users/emails/books | present | **still present** |
| Rate limiting | absent | **absent** |

## Isolation and hardening (verified 2026-12-03)

- Listening sockets on the VM: `0.0.0.0:22` and the five app ports bound to `10.10.50.10` only.
- No container is privileged or uses host networking; none mounts the Docker socket or host paths
  (only `./control-site` read-only and the log directory `/var/log/targets/nginx` into nginx, and a named volume for MariaDB).
- `no-new-privileges`, `pids_limit 256`, CPU and memory limits on every container; `cap_drop: ALL`
  on Juice Shop and both VAmPI instances (DVWA/Apache, MariaDB and nginx need their default caps).
- One Docker network per app; DVWA's DB network is `internal: true`. Cross-network test:
  `vampi-vulnerable` cannot reach `juice-shop` (172.23.0.2:3000) or `dvwa-db` (172.20.0.2:3306).
- Egress: VM → 1.1.1.1:443 blocked while MAINT_TGT is off (OPNsense).
- Images pinned by digest with `pull_policy: never` (`image-digests.txt`); the stack starts with no registry access.

## Operations

| Task | Command (on VM 150, via `qm guest exec 150 -- …` from hadron or SSH from the mgmt VM) |
|---|---|
| Reset all targets to initial state | `sudo /opt/targets/reset-targets.sh` (≈17 s: `down -v`, `up`, VAmPI `/createdb` ×2, DVWA Create/Reset DB, health checks) |
| Status | `cd /opt/targets && sudo docker compose ps` |
| Run a subset | set `COMPOSE_PROFILES` in `.env` (`juiceshop`, `dvwa`, `vampi`, `control`), then reset |
| Stop everything | `cd /opt/targets && sudo docker compose down` |
| Full revert (OS + Docker + images + agent) | `qm rollback 150 clean-baseline-p3` (from hadron); `clean-baseline-p2` is the state before the agent |
| Update images | requires MAINT_TGT on, edit tags/digests here, pull, re-pin, re-run validation, new snapshot |

Resource use after deploy: VM 996 MiB used of 3.9 GiB; containers 3–126 MiB each; disk 4.5 G of 38 G.
