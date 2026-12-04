# ARTEX environment: Elastic monitoring (Phase 3)

State: **deployed and verified 2026-12-03.** Every claim marked "Verified" below was checked against
documents in Elasticsearch, produced by benign test traffic from a temporary probe container
(LXC 991, 10.10.50.20, since destroyed). No screenshots were taken by Claude. The dashboard has been
created but has not yet been looked at in a browser: the owner captures screenshots.

## Data flow

```text
VM 150 artex-targets (10.10.50.10)                         VM 101 OPNsense (WAN 192.168.1.50)
  Elastic Agent 9.5.6, policy ARTEX-Target-Host              remote syslog, UDP, BSD format
  system · docker · auditd_manager · network_traffic · nginx        │
        │ TCP 8220 (Fleet) / 9200 (ES)                              │ UDP 5140
        │ via OPNsense rule 200 (opt2 → ELASTIC_HOST:ELASTIC_PORTS), │
        │ source-NAT to 192.168.1.50                                │
        ▼                                                           ▼
VM 102 soc-elastic (192.168.1.60): soc_guard set `agents` (8220/9200) and set `syslog_sources` (UDP 5140)
  Elastic Agent 9.5.6 on the VM host, policy ARTEX-OPNsense-Syslog (pfSense integration, listens 0.0.0.0:5140)
  → Elasticsearch data streams `logs-*-artex`, `metrics-*-artex`
```

## Fleet policies (namespace `artex`)

| Agent policy | Host | Integration (package version) | Configuration |
|---|---|---|---|
| ARTEX-Target-Host | VM 150 | system 3.5.0 | log files (syslog, auth) and metrics; journald and winlog off |
| | | docker 2.16.1 | container metrics + container logs (`/var/lib/docker/containers`, socket `unix:///var/run/docker.sock`, read by the agent as root, not by any target) |
| | | auditd_manager 1.21.1 | rules: execve/execveat (`exec`), `/etc/passwd` and `/etc/shadow` writes (`identity`), `/var/run/docker.sock` (`docker_socket`), `/opt/targets` writes (`targets_config`) |
| | | network_traffic 2.0.0 | capture on `eth0`; HTTP on 3000, 8081, 5001, 5002, 8082 (`hide_keywords` pass/password/passwd/token; headers User-Agent, Host, Content-Type); DNS, ICMP, flows; other protocols off |
| | | nginx 3.2.3 | `/var/log/targets/nginx/{access,error}.log*` (bind mount from `nginx-control`); processor adds `container.name: nginx-control`; stub status off |
| ARTEX-OPNsense-Syslog | VM 102 (host, outside Docker) | pfsense 1.25.4 | UDP input `0.0.0.0:5140`, `tz_offset` UTC (OPNsense runs on UTC), internal networks `private`; TCP input off |

Created by `automation/elastic/artex_fleet.py` (idempotent: it updates the policy when one with that name already exists). Both agents enrolled with
`--certificate-authorities=/etc/ssl/soc-elastic/ca.crt` (the stack CA certificate, `config/certs/ca/ca.crt` in the [Elastic stack](../elk/docker-compose.yml)).
Enrollment tokens were written to mode-600 files, used once, then shredded. They were never printed.

### Ingest pipeline fixes (`automation/elastic/artex_pipelines.py`)

| Pipeline | Why |
|---|---|
| `logs-nginx.access@custom`, `logs-nginx.error@custom` | The nginx package pipeline sets `container.id` to the log file name (`access.log`). The custom pipeline removes a `container.id` that ends in `.log` |
| `logs-pfsense.log@custom` | OPNsense filterlog carries only the rule UUID (`rule.id`). The custom pipeline adds `rule.name` from a UUID → description map of the 19 `ARTEX:` automation rules. **Re-run the script after any rule change** (the map is static) |

## OPNsense remote logging

`automation/opnsense/artex_syslog.py` creates the destination "ARTEX: syslog to Elastic Agent (VM 102)":
UDP4 → 192.168.1.60:5140, all applications and levels, RFC 3164 (BSD) format. Lines that match none of
the integration's parsers are dropped in its pipeline. The ARTEX zone rules have logging on, so both pass and block decisions
for the lab zones are indexed (verified: 33 block, 17 pass, 3 nat events in the first 15 minutes).

## Field verification (2026-12-03, probe 10.10.50.20 → 10.10.50.10, user agent `ARTEX-P3-telemetry-check`)

| Data stream | Verified fields | Not present (do not assume) |
|---|---|---|
| `network_traffic.http` | all 12 test requests; `@timestamp`, `host.name`, `source.ip/port`, `destination.ip/port`, `event.category: network`, `url.path`, `http.response.status_code`, `user_agent.original` | `container.*` (the capture is on the host NIC, before Docker DNAT) |
| `network_traffic.flow` | `source/destination.ip/port`, `event.action: network_flow`, `host.name` | `container.*` |
| `nginx.access` | `source.ip`, `url.path`, status, user agent, `event.category: web`, `container.name: nginx-control` (after fix) | `container.id` (removed on purpose) |
| `docker.container_logs` | `container.name`, `container.id`, `host.name`. DVWA (Apache combined log, includes the user agent), VAmPI (Werkzeug: client IP, method, path, status; no user agent) | Juice Shop: **writes no request log**, so for port 3000 use `network_traffic.http` |
| `auditd_manager.auditd` | `event.action: executed`, `process.executable`, `tags` = rule key (`exec`, `targets_config` verified with a file create in `/opt/targets`) | **Docker API use is not captured by `docker_socket`:** clients use `connect()` on the socket, which a file watch does not record. The `docker` CLI shows up as an `exec` event only |
| `pfsense.log` | `event.action` (block/pass/nat), `source/destination.ip/port`, `network.transport`, `observer.ingress.interface.name` (vtnet3 = targets, vtnet2 = AI), `rule.id`, `rule.name` (after fix). Verified blocks: 1.1.1.1:443, 192.168.1.56:8006, 192.168.1.60:5601, all `ARTEX: targets default deny` | No grok failures in the window |

Ingest delay observed: 5–60 s from event to searchable.

## Kibana objects (`artex-dashboard.ndjson`, exported with references)

- Data view `artex-logs` = `logs-*-artex`.
- Dashboard **ARTEX Research Overview** (`artex-research-overview`, default range: last 24 h). Panels:
  - a header note
  - HTTP requests by port
  - OPNsense events by action
  - HTTP status by port
  - HTTP clients
  - top executed binaries
  - blocked connections with the rule name
  - container log volume
  - three Discover panels
- Saved searches (`artex-search-*`):
  - HTTP requests
  - OPNsense blocks
  - OPNsense all actions
  - container logs
  - nginx access
  - auditd exec
  - config and identity changes
  - network flows

Rebuild: `python3 automation/elastic/artex_dashboard.py`. Export: `... --export infrastructure/elastic-agent/artex-dashboard.ndjson`.
Import elsewhere: Stack Management → Saved objects → Import.

## Resource impact

| Host | Elastic Agent RSS | Memory after install |
|---|---|---|
| VM 150 (4 GiB) | ≈ 870 MiB | 2.5 GiB available |
| VM 102 (12 GiB) | ≈ 870 MiB | 3.2 GiB available (ES, Kibana, Fleet, Logstash also run here) |

The A6 plan to shrink VM 102 to 10 GiB is **not** compatible with the syslog agent unless something else
is reduced. Keep 12 GiB, or move syslog reception to the Logstash path.

## Operations and rollback

- Agent status: `qm guest exec 150 -- elastic-agent status`, or `ssh soc@192.168.1.60 sudo elastic-agent status`. Fleet UI → Agents.
- Remove the agents: `elastic-agent uninstall --force` on the VM, then unenroll in Fleet.
- Close the syslog path: remove `syslog_sources` and its rule from VM 102's `soc_guard` nftables allowlist (kept out of this repository because it lists household devices) and disable the OPNsense destination.
- VM 150 snapshots:
  - `clean-baseline-p3` (with the agent)
  - `clean-baseline-p2` (without it). Rolling back to p2 leaves a stale agent entry in Fleet: unenroll it there.
- Upgrading the agent on VM 150 needs a MAINT_TGT window for the download (≈ 433 MB), or a Fleet-managed upgrade from an artifact source the target zone can reach (none at present).
