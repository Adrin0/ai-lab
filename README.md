# AI Lab: Infrastructure and Deployment

Infrastructure and deployment documentation for a Proxmox VE home lab used for security research:
virtualization, network zones, Elastic telemetry, and the configuration and validation records behind them.

> **Scope (2026-12-04):** this repository covers how the lab is built and verified. Exercises, detections,
> experiments and their results are in [ai-lab-experiments](https://github.com/Adrin0/ai-lab-experiments).
> Current status and blockers: [PROJECT_STATUS.md](PROJECT_STATUS.md).
>
> **New in v1.1.0:** the isolated [ARTEX research environment](docs/08-artex-research-environment.md):
> - AI and Targets zones behind OPNsense
> - a local LLM on the host GPU
> - vulnerable targets monitored by Elastic Agent
> - containment validated
>
> No ARTEX assessment has been run.

## Contents

1. [Purpose](#purpose)
2. [Architecture](#architecture)
3. [Technology stack](#technology-stack)
4. [Lab setup](#lab-setup)
5. [Repository layout](#repository-layout)
6. [Relationship to ai-lab-experiments](#relationship-to-ai-lab-experiments)
7. [Documentation checks](#documentation-checks)

## Purpose

The lab gives research work a reproducible environment whose telemetry has been checked. This repository records:

- what is deployed: guests, versions, addresses and configuration files
- how it was deployed
- what has been verified, with the evidence and its date

Working rules:
- A component is only described as working when it says "Verified", with its evidence.
- Screenshots are only authentic captures from the lab.
- No credentials, keys or enrollment tokens are committed.

## Architecture

**Deployed 2026-11-15; Windows endpoint moved into Proxmox as VM 104 on 2026-11-17.** The
Elastic 9.5.6 stack (VM 102) and the Linux endpoint (VM 103) are running and verified; Windows
telemetry from VM 104 is not verified yet. Details and the verification table are
in [docs/01-lab-architecture.md](docs/01-lab-architecture.md); deployment files are in
[infrastructure/](infrastructure/README.md).

```mermaid
flowchart LR
    subgraph PVE["Proxmox VE host hadron - vmbr0, 192.168.1.0/24"]
        subgraph ELK["VM 102 soc-elastic - 192.168.1.60, Elastic 9.5.6"]
            LS["Logstash :5044"] --> ES[("Elasticsearch")]
            ES --> KB["Kibana / Elastic Security"]
        end
        LNX["VM 103 Linux endpoint - .61<br/>Filebeat"]
        WIN["VM 104 Windows 11 endpoint - .62<br/>Sysmon + Winlogbeat"]
    end
    WIN --> LS
    LNX --> LS
    KB --> DR["Detection rules<br/>KQL / EQL / threshold"]
    DR --> AN["Analyst investigation"]
```

The original plan called for Elastic Agent. The lab ships with Beats (Winlogbeat on Windows,
Filebeat on Linux) through Logstash; a Fleet Server also runs but has no enrolled agents.
The lab guests share the home LAN bridge and are not network-isolated; VM 102 has a host
allowlist, and isolation on a dedicated bridge is a planned change.

![Proxmox guest inventory](screenshots/architecture/01-proxmox-inventory.png)

### ARTEX research environment

Since 2026-12-03 the lab also has two isolated zones behind OPNsense (VM 101):
- an AI zone: VM 141 ARTEX, and LXC 142 Ollama on the RTX 2060 SUPER
- a Targets zone: VM 150 with Juice Shop, DVWA, VAmPI and an nginx control

The only path from the zones to the LAN is target telemetry to Elastic. Topology, policy, telemetry,
containment results and rollback are in [docs/08-artex-research-environment.md](docs/08-artex-research-environment.md).

## Technology stack

| Technology | Purpose |
|---|---|
| Proxmox VE | Virtualization |
| Windows 11 | Endpoint telemetry |
| Ubuntu 24.04 VM | Linux telemetry |
| Sysmon | Windows process monitoring |
| Winlogbeat / Filebeat 9.5.6 (Elastic Agent planned) | Event collection |
| Logstash | Event routing |
| Elasticsearch | Event storage and search |
| Kibana | Investigation interface |
| Elastic Security | SIEM and detection rules |

## Lab setup

Steps in the order they are performed. "Verified" means checked directly, with the evidence
in [docs/01-lab-architecture.md](docs/01-lab-architecture.md#verification-state). Everything
else is not yet confirmed for this project.

| # | Step | How | State |
|---|---|---|---|
| 1 | Create the guests | VM 102 `soc-elastic` (stack), VM 103 `soc-linux-ep` (Linux endpoint); Windows 11 endpoint on the LAN (replaced by VM 104 `soc-win-ep` on 2026-11-17) | **Verified** 2026-11-15 |
| 2 | Configure network isolation | Move lab guests to a dedicated bridge or VLAN with no route to the home LAN | **Not done.** Guests share the LAN bridge; VM 102 has a host allowlist |
| 3 | Install Elastic components | Elasticsearch, Kibana, Fleet Server, Logstash 9.5.6 via Docker Compose on VM 102 | **Verified** 2026-11-15, all healthy |
| 4 | Enroll endpoint shippers | Filebeat 9.5.6 on VM 103; Winlogbeat 9.5.6 on Windows ([manual steps](infrastructure/windows-endpoint/README.md)) | Linux: configured, **blocked** by VM 102 firewall on 5044. Windows: 7.17.26 must be upgraded |
| 5 | Configure Sysmon | `sysmon64.exe -accepteula -i sysmonconfig.xml` (SwiftOnSecurity config) | Service running (Verified) |
| 6 | Validate Windows event ingestion | `GET winlogbeat-*/_count`, then inspect a Sysmon Event ID 1 document | Pending |
| 7 | Validate Linux event ingestion | Discover on `filebeat-*`: `event.dataset: "system.auth"` | Pending |
| 8 | Access Kibana Discover | `https://192.168.1.60:5601` as `soc_analyst`, create `winlogbeat-*` and `filebeat-*` data views | Kibana reachable; data views pending |

Telemetry configuration, the gaps found in it, and the validation checklist are in
[docs/02-telemetry-configuration.md](docs/02-telemetry-configuration.md).

**Detection engine:** Elastic Security rules need Elasticsearch security and a Kibana
saved-objects encryption key. The 9.5.6 stack has both; the detection engine index was
created and the privileges API reports an encryption key (2026-11-15).

Infrastructure screenshots pending: `02-elastic-dashboard.png`, `03-agent-enrollment.png`, `04-windows-logs.png`.

Creating detection rules and verifying alerts are exercise steps. They are documented in the
[detection-engineering track](https://github.com/Adrin0/ai-lab-experiments/tree/main/tracks/detection-engineering).

## Repository layout

| Path | Contents |
|---|---|
| [docs/01-lab-architecture.md](docs/01-lab-architecture.md) | Guests, network, and the verification-state table |
| [docs/02-telemetry-configuration.md](docs/02-telemetry-configuration.md) | Telemetry pipeline, the gaps found in it, and the validation checklist |
| [docs/08-artex-research-environment.md](docs/08-artex-research-environment.md) | ARTEX zones: topology, firewall policy, telemetry, containment, emergency stop, rollback |
| [docs/screenshot-checklist.md](docs/screenshot-checklist.md) | Infrastructure screenshot inventory |
| [infrastructure/](infrastructure/README.md) | Elastic Compose stack, Logstash pipeline, endpoint shipper configs and setup scripts; ARTEX bridges, OPNsense, targets, Elastic Agent, Ollama and ARTEX configs |
| [automation/](automation/README.md) | OPNsense, Fleet and Kibana API scripts and guest-agent helpers that built the ARTEX environment |
| [validation/](validation/) | Containment results, kill-switch test, probe scripts |
| [scripts/check_docs.py](scripts/check_docs.py) | Documentation checks |
| `screenshots/` | Authentic lab captures (architecture, Elastic setup) |
| [CHANGELOG.md](CHANGELOG.md) | Notable changes |

## Relationship to ai-lab-experiments

- [ai-lab-experiments](https://github.com/Adrin0/ai-lab-experiments) holds the research content that runs on this lab:
  - the detection-engineering track (KQL, EQL, alert tuning, investigations)
  - the ARTEX AI-assisted assessment track, which is planned
- The detection-engineering material was in this repository until commit `d24e37f` and was moved
  unchanged. Its earlier history is in this repository's git log; `git show d24e37f` shows the tree before the split.
- Experiment records name the ai-lab commit or tag of the environment they ran on.

## Documentation checks

Python 3 standard library only.

```
python scripts/check_docs.py
```

`check_docs.py` checks:
- relative links and image references
- the required README sections
- JSON files
- likely secrets
- the screenshot inventory against the files on disk

## License

Not yet selected.
