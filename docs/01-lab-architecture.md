# 01 — Lab Architecture

> **Status: stack deployed 2026-11-15.** The SOC endpoint VMs 103 (`soc-linux-ep`) and 104
> (`soc-win-ep`) are no longer on the host (checked 2026-12-05), so no Beats source currently
> ships to Logstash. Their build files are kept in `infrastructure/` for a rebuild.
> The ARTEX zones are described in [08](08-artex-research-environment.md).
> Deployment files and procedures: [infrastructure/](../infrastructure/README.md).

## Components

| Component | Role | Where it runs |
|---|---|---|
| Proxmox VE 9.2 (`hadron`) | Virtualization host | Single physical host |
| Elasticsearch, Kibana, Fleet Server 9.5.6 | Storage, SIEM UI, agent management | VM 102 `soc-elastic`, Docker Compose in `/opt/elastic` |
| Logstash 9.5.6 | Beats input and index routing | VM 102, same Compose project (`docker-compose.override.yml`) |
| Management VM | Admin access to Kibana and Elasticsearch | VM 100 `mgmt` |
| OPNsense 25.7 | Firewall for the ARTEX AI and Targets zones (since 2026-12-03); WAN 192.168.1.50 | VM 101 `opnsense` |
| ARTEX | AI-assisted pentest research platform, isolated AI zone | VM 141 `artex01`, 10.10.40.10, see [08](08-artex-research-environment.md) |
| Ollama (qwen2.5:7b) | Local LLM for ARTEX on the host GPU | LXC 142 `ollama01`, 10.10.40.20 |
| Research targets | Juice Shop, DVWA, VAmPI, nginx control; Elastic Agent 9.5.6 | VM 150 `artex-targets`, 10.10.50.10 |

## Differences from the original project brief

| Brief | Actual lab | Effect on this project |
|---|---|---|
| Elastic Agent + Fleet | Beats (Winlogbeat, Filebeat) through Logstash for the SOC endpoints; since 2026-12-03 Fleet manages two Elastic Agents for the ARTEX environment ([08](08-artex-research-environment.md#telemetry)) | ECS fields come from the Beats ingest pipelines, see [02](02-telemetry-configuration.md) |
| Windows 11 and Ubuntu endpoint VMs | Built as VMs 104 and 103, then removed (gone by 2026-12-05) | No SOC telemetry source until they are rebuilt from `infrastructure/` |
| Isolated lab network | SOC guests share the `vmbr0` LAN bridge; VM 102 has a host allowlist (`soc_guard`). The ARTEX zones (`vmbr40`, `vmbr50`) are isolated behind OPNsense since 2026-12-03 | SOC guests are **not** network-isolated; ARTEX zones are ([08](08-artex-research-environment.md#containment-validation)) |
| Current Elastic Stack | Elastic 9.5.6 with security and TLS on | Detection engine prerequisites are met |

The stack on VM 102 was built on 2026-11-02 for an earlier phase of the lab and was reused
unchanged. This project added Logstash, a `logstash_writer` user, a `soc_analyst` login,
and the Filebeat index template and pipelines.

## Data flow

```mermaid
flowchart LR
    GW["Home router<br/>192.168.1.1"]
    subgraph PVE["Proxmox VE 9.2 host hadron - 192.168.1.56"]
        subgraph BR["vmbr0 bridge - 192.168.1.0/24, shared with the home LAN"]
            subgraph ELK["VM 102 soc-elastic - 192.168.1.60<br/>Docker Compose, Elastic 9.5.6, nftables soc_guard"]
                LS["Logstash :5044<br/>no current sources"] --> ES[("Elasticsearch :9200")]
                FS["Fleet Server :8220"] --> ES
                SYS["Syslog receiver :5140/udp"] --> ES
                ES --> KB["Kibana / Elastic Security :5601"]
            end
            MGMT["VM 100 mgmt - 192.168.1.45<br/>admin access"]
        end
        OPN["VM 101 opnsense - WAN 192.168.1.50<br/>AI, Targets and SOC zones, see 08"]
        TGT["VM 150 artex-targets - 10.10.50.10<br/>Elastic Agent"]
    end
    MGMT -->|"HTTPS :5601 / :9200"| KB
    BR --- GW
    OPN --- BR
    TGT -->|"8220 / 9200 via OPNsense NAT"| FS
    OPN -->|"firewall logs"| SYS
    KB --> DR["Detection rules<br/>KQL / EQL / threshold"]
    DR --> AN["Analyst investigation"]
```

The only telemetry sources today are the ARTEX targets VM (Elastic Agent, through Fleet) and OPNsense
(syslog). VM 102 is on the home LAN bridge and relies on its `soc_guard` allowlist; the `vmbr20` SOC zone
behind OPNsense is reserved for future SOC guests. Details of the ARTEX telemetry path are in
[08](08-artex-research-environment.md#telemetry).

If SOC endpoints are rebuilt, they ship through Logstash as follows. Every Beat ships to Logstash, never directly to Elasticsearch, so index routing is applied in
one place. The Logstash pipeline has a single default output for every Beat (with a branch
that selects the Winlogbeat routing pipeline), so no Beat can be dropped by a missing branch.

## Network

| Item | Value | State |
|---|---|---|
| Bridge | `vmbr0`, shared with the home LAN | Verified (`/etc/network/interfaces`) |
| Addressing | Static: VM 100 192.168.1.45, VM 101 WAN 192.168.1.50, VM 102 192.168.1.60 | Verified (2026-12-05, `qm config`) |
| VM 102 host firewall | nftables table `inet soc_guard` (`/etc/soc-guard.nft`): 9200, 5601 and 8220 from listed admin hosts; 5044 from the `beats` set (192.168.1.61, 192.168.1.62) | Configured |
| Isolation between lab guests and LAN | VM 100 and VM 102 share the home LAN (vmbr20 / 10.10.20.0/24 is reserved). ARTEX zones: OPNsense default deny | ARTEX zones verified 2026-12-03 ([08](08-artex-research-environment.md#containment-validation)) |

## Verification state

| Claim | Evidence | State |
|---|---|---|
| Guest inventory is VMs 100, 101, 102, 141, 150 and LXC 142 | `qm list`, `pct list` (2026-12-05) | Verified |
| Elasticsearch 9.5.6 is up | `GET /` returns 9.5.6; `_cluster/health` green, 1 node (2026-11-15) | Verified |
| Kibana, Fleet Server, Logstash are healthy | `docker compose ps`: all healthy (2026-11-15) | Verified |
| Logstash listens on 5044 and authenticates to ES | Logstash log: "Elasticsearch version determined (9.5.6)", "Starting input listener 0.0.0.0:5044" | Verified |
| Elastic Security detection engine is usable | `POST /api/detection_engine/index` acknowledged; privileges API reports `has_encryption_key: true` | Verified |
| Filebeat template maps `source.ip` as `ip` | `_simulate_index/filebeat-9.5.6` | Verified |
| ARTEX zones are contained | Probe runs: targets 30/30, AI 31/31; re-run from VM 141 31/31 (2026-12-03) | Verified ([results](../validation/network-isolation-2026-12-03.md)) |
| ARTEX target telemetry reaches Elastic | 12/12 test HTTP requests in `network_traffic.http`; OPNsense blocks indexed with `rule.name` (2026-12-03) | Verified ([monitoring](../infrastructure/elastic-agent/artex-monitoring.md)) |
| ARTEX emergency stop (UI Pause) works | KS-TEST-001 (2026-12-04) | Verified ([test](../validation/killswitch-test-2026-12-04.md)) |

## Screenshot

![Proxmox guest inventory](../screenshots/architecture/01-proxmox-inventory.png)

See the [screenshot checklist](screenshot-checklist.md).
