# AI Lab: Infrastructure

How a single-host Proxmox VE security lab is deployed and configured. It has segmented network zones behind
OPNsense, an Elastic SIEM, a local LLM on the host GPU, and an isolated zone for vulnerable targets.

This repository covers infrastructure only. Detection engineering, AI-assisted pentest research and all
experiment results are in **[ai-lab-experiments](https://github.com/Adrin0/ai-lab-experiments)**.

## Contents

1. [Overview](#overview)
2. [Network](#network)
3. [Guests](#guests)
4. [Deployment](#deployment)
5. [Configuration](#configuration)
6. [Validation](#validation)
7. [Repository layout](#repository-layout)
8. [Related repository](#related-repository)

## Overview

```mermaid
flowchart TB
    subgraph LAN["Home LAN 192.168.1.0/24 (vmbr0)"]
        RTR["Router"]
        MGMT["VM 100 mgmt<br/>admin workstation"]
        ELK["VM 102 soc-elastic<br/>Elasticsearch, Kibana,<br/>Fleet, Logstash 9.5.6"]
        EP["SOC endpoints<br/>Linux + Windows<br/>Beats → Logstash"]
    end
    OPN["VM 101 OPNsense<br/>default-deny zone firewall"]
    subgraph AI["AI zone 10.10.40.0/24 (vmbr40)"]
        ARTEX["VM 141 ARTEX"]
        LLM["LXC 142 Ollama<br/>RTX 2060 SUPER"]
    end
    subgraph TG["Targets zone 10.10.50.0/24 (vmbr50)"]
        TGT["VM 150 vulnerable apps<br/>+ Elastic Agent"]
    end
    RTR --- OPN
    EP --> ELK
    OPN --- AI
    OPN --- TG
    ARTEX --> LLM
    ARTEX -. "off by default" .-> TGT
    TGT -- "telemetry only" --> ELK
    OPN -- "firewall logs" --> ELK
```

| Layer | Technology |
|---|---|
| Host | Proxmox VE 9.2: Intel i3-9100F (4 threads), 31 GiB RAM, NVIDIA RTX 2060 SUPER 8 GB |
| Network | Linux bridges, OPNsense 25.7 |
| SIEM | Elastic Stack 9.5.6 (Docker Compose), Fleet-managed Elastic Agent, Beats, Logstash |
| Endpoints | Ubuntu 24.04 with Filebeat; Windows 11 with Sysmon and Winlogbeat |
| AI | Ollama with `qwen2.5:7b`, in an unprivileged LXC with GPU passthrough; [ARTEX](https://github.com/BaaRai/ARTEX) on Docker |
| Targets | OWASP Juice Shop, DVWA, VAmPI, and an nginx control site, all digest-pinned in Docker Compose |


## Network

| Bridge | Zone | Subnet | Purpose |
|---|---|---|---|
| `vmbr0` | Home LAN | 192.168.1.0/24 | Proxmox management, mgmt VM, Elastic, SOC endpoints, OPNsense WAN |
| `vmbr40` | AI | 10.10.40.0/24 | ARTEX and the local LLM |
| `vmbr50` | Targets | 10.10.50.0/24 | Intentionally vulnerable applications |
| `vmbr20` | SOC | 10.10.20.0/24 | Reserved for moving the SOC endpoints behind OPNsense |

- The lab bridges have no physical port, no host IP address, and IPv6 disabled. Lab guests cannot reach the hypervisor.
- OPNsense is the only route out of the lab zones. It denies by default and logs every decision.
- The only path from the zones to the LAN carries target telemetry to Elastic.
- Internet access and ARTEX-to-target access are toggle rules, **off by default**.

## Guests

| Guest | Role | Network |
|---|---|---|
| VM 100 `mgmt` | Admin workstation. The only host allowed into the lab zones (SSH, target ports) | LAN |
| VM 101 `opnsense` | Zone firewall, DNS, NTP, syslog source | LAN (WAN side), AI, Targets, SOC |
| VM 102 `soc-elastic` | Elasticsearch, Kibana, Fleet Server, Logstash | LAN |
| SOC endpoints | Linux (Filebeat) and Windows 11 (Sysmon + Winlogbeat) telemetry sources, run on demand | LAN |
| VM 141 `artex01` | ARTEX panel and runner. Each task runs in a disposable sandboxed container | AI |
| LXC 142 `ollama01` | Local LLM, reached through an nginx allowlist proxy | AI |
| VM 150 `artex-targets` | Vulnerable applications bound to the zone address, plus Elastic Agent | Targets |

![Proxmox guest inventory](screenshots/architecture/01-proxmox-inventory.png)

The guests in the AI and Targets zones run only when needed (`onboot 0`). Each has a baseline snapshot for rollback.

## Deployment

Deploy in this order. Each step links to its configuration files and full instructions.

| # | Step | Files |
|---|---|---|
| 1 | **Elastic stack** on VM 102: Docker Compose with TLS and security enabled, then Logstash and the Filebeat templates | [infrastructure/elk/](infrastructure/elk/), [infrastructure/README.md](infrastructure/README.md) |
| 2 | **SOC endpoints**: Linux with Filebeat; Windows 11 built unattended, with Sysmon and Winlogbeat | [linux-endpoint/](infrastructure/linux-endpoint/), [windows-endpoint/](infrastructure/windows-endpoint/README.md) |
| 3 | **Lab bridges** on the Proxmox host (`vmbr0` is not touched) | [artex-bridges.interfaces](infrastructure/proxmox/artex-bridges.interfaces) |
| 4 | **OPNsense** interfaces and API access from the console, then aliases, rules, NAT and remote syslog through the API | [console setup](infrastructure/opnsense/artex-console-setup.md), [automation/opnsense/](automation/opnsense/) |
| 5 | **Targets VM**: Ubuntu cloud image, Docker, then the Compose stack | [artex-targets/](infrastructure/artex-targets/target-inventory.md), [install-docker.sh](automation/targets/install-docker.sh) |
| 6 | **Monitoring**: Fleet policies, Elastic Agent on the targets VM, OPNsense syslog receiver, ingest pipelines, Kibana dashboard | [elastic-agent/](infrastructure/elastic-agent/artex-monitoring.md), [automation/elastic/](automation/elastic/) |
| 7 | **GPU and local LLM**: NVIDIA driver on the host, device passthrough to the LXC, Ollama, nginx proxy, nftables | [proxmox/gpu/](infrastructure/proxmox/gpu/), [ollama/](infrastructure/ollama/README.md) |
| 8 | **ARTEX**: pinned commit, built from source, sandbox required, UI bound to localhost only | [artex/](infrastructure/artex/README.md), [automation/artex/](automation/artex/) |
| 9 | **Validate** containment and the emergency stop before any use | [validation/](#validation) |

The full design, firewall policy, rollback and known limitations of the isolated zones are in
[docs/08-artex-research-environment.md](docs/08-artex-research-environment.md). The SOC architecture and telemetry
pipeline are in [docs/01](docs/01-lab-architecture.md) and [docs/02](docs/02-telemetry-configuration.md).

## Configuration

**Firewall toggles** (OPNsense, all off by default). Switch them with `automation/opnsense/artex_toggle.py <NAME> on|off`:

| Toggle | Opens |
|---|---|
| `EXERCISE_ARTEX` | ARTEX → target application ports, for an approved run only |
| `MAINT_AI` / `MAINT_TGT` / `MAINT_OLLAMA` | Temporary internet access for updates to that zone or guest |

**Elastic ingress** (VM 102 host firewall, allowlist):

| Port | Service | Allowed from |
|---|---|---|
| 5601, 9200 | Kibana, Elasticsearch (HTTPS) | Admin hosts. Fleet agents also use 9200 |
| 8220 | Fleet Server | Fleet agents, including the Targets zone through OPNsense NAT |
| 5044 | Logstash Beats input | SOC endpoints |
| 5140/udp | Syslog receiver (Elastic Agent) | OPNsense |

**Access:**
- Admin access to the lab zones goes through the mgmt VM only. The ARTEX UI is reached over an SSH tunnel.
- Lab guests are managed from the Proxmox host through the QEMU guest agent. The host has no network path into the zones.

**Secrets:**
- No credentials are stored in this repository. Passwords and tokens are generated on each VM in `.env` files with mode 600.
- `*.example` files list variable names only.
- The automation scripts read API keys from a git-ignored `secrets/` directory.

## Validation

| Check | Result | Record |
|---|---|---|
| Containment from inside each zone: LAN, host, IPv6, cross-zone, internet, DNS bypass | Targets 30/30, AI 31/31, re-run from the ARTEX VM 31/31 | [network-isolation-2026-12-03.md](validation/network-isolation-2026-12-03.md) |
| Telemetry from the targets and OPNsense indexed with the expected fields | Verified 2026-12-03 | [artex-monitoring.md](infrastructure/elastic-agent/artex-monitoring.md) |
| ARTEX emergency stop | Pass | [killswitch-test-2026-12-04.md](validation/killswitch-test-2026-12-04.md) |
| SOC stack health and endpoint ingestion | See the verification table | [docs/01](docs/01-lab-architecture.md#verification-state) |

Probe script: [validation/scripts/probe-tests.sh](validation/scripts/probe-tests.sh). A failed containment check blocks use of the lab.
Open items are listed in [PROJECT_STATUS.md](PROJECT_STATUS.md), and changes in [CHANGELOG.md](CHANGELOG.md).

## Repository layout

| Path | Contents |
|---|---|
| [docs/](docs/) | Architecture (01), telemetry (02), isolated research zones (08), screenshot checklist |
| [infrastructure/](infrastructure/README.md) | Configuration files per component: Elastic, endpoints, Proxmox, OPNsense, targets, Elastic Agent, Ollama, ARTEX |
| [automation/](automation/README.md) | Scripts that applied the configuration through the OPNsense, Fleet and Kibana APIs and the QEMU guest agent |
| [validation/](validation/) | Containment matrix and results, emergency-stop test, probe scripts |
| [scripts/check_docs.py](scripts/check_docs.py) | Documentation checks: links, required README sections, JSON, likely secrets, screenshot inventory |

Run `python3 scripts/check_docs.py` before each commit. It must report OK.

## Related repository

[ai-lab-experiments](https://github.com/Adrin0/ai-lab-experiments) holds everything that runs on this lab:
- the detection-engineering track: KQL, EQL, alert tuning and investigations
- the ARTEX AI-assisted pentest research track

The detection-engineering material lived here until commit `d24e37f`, and its history remains in this repository's git log.
Experiment records name the ai-lab commit or tag of the environment they ran on.

License: not yet selected.
