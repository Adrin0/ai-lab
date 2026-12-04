# 08 — ARTEX Research Environment

An isolated, instrumented environment for authorized research on AI-assisted penetration testing with
[ARTEX](https://github.com/BaaRai/ARTEX). It was added to `hadron` on 2026-12-03 and 2026-12-04.

> **State (2026-12-04): infrastructure deployed and its containment validated. No ARTEX
> assessment has been run.** The only ARTEX task so far was a `sleep` kill-switch test, KS-TEST-001.
> The rule that lets ARTEX reach the targets, `EXERCISE_ARTEX`, is disabled. Experiment methods and results
> belong in [ai-lab-experiments](https://github.com/Adrin0/ai-lab-experiments). Running anything needs the
> owner's approval of the methodology.

## Contents

1. [Design rules](#design-rules)
2. [Topology](#topology)
3. [Guests](#guests)
4. [Firewall policy](#firewall-policy)
5. [Telemetry](#telemetry)
6. [Containment validation](#containment-validation)
7. [Emergency stop](#emergency-stop)
8. [Resources](#resources)
9. [Rollback](#rollback)
10. [Limitations and accepted risks](#limitations-and-accepted-risks)
11. [Files](#files)

## Design rules

- Nothing changes on the household network:
  - The physical bridge `vmbr0`, the host management address and the default gateway are unchanged.
  - The household router stays the gateway.
- Lab bridges have no physical port and no host address, and IPv6 is disabled on them
  (`post-up sysctl … disable_ipv6=1`). Lab guests therefore cannot reach the hypervisor over link-local IPv6.
- OPNsense (VM 101) is the only router between the lab zones and the LAN. It denies by default and logs every decision.
- Intentionally vulnerable applications run only in VM 150, in the Targets zone. They never run on the host.
- ARTEX runs in a VM with nothing else on it. It has no access to the Proxmox API, the host shell, the target VM's
  Docker, or Elastic administration.
- Every internet or cross-zone path that is not permanently needed is a toggle rule that is **off by default**.

## Topology

```mermaid
flowchart TB
    subgraph LAN["Household LAN 192.168.1.0/24 (vmbr0, unchanged)"]
        RTR["Household router<br/>192.168.1.1"]
        HOST["hadron (Proxmox VE 9.2)<br/>192.168.1.56"]
        MGMT["VM 100 mgmt<br/>192.168.1.45"]
        ELK["VM 102 soc-elastic<br/>192.168.1.60<br/>Elastic 9.5.6 + Fleet"]
    end

    subgraph OPN["VM 101 OPNsense 25.7"]
        WAN["WAN vtnet0<br/>192.168.1.50"]
        AIIF["AI vtnet2<br/>10.10.40.1"]
        TGIF["TARGETS vtnet3<br/>10.10.50.1"]
        SOCIF["SOC vtnet1<br/>10.10.20.1 (reserved)"]
    end

    subgraph AI["AI zone 10.10.40.0/24 (vmbr40)"]
        ARTEX["VM 141 artex01<br/>10.10.40.10<br/>ARTEX b53eccd8 (Docker)"]
        OLL["LXC 142 ollama01<br/>10.10.40.20<br/>Ollama qwen2.5:7b on RTX 2060 SUPER"]
    end

    subgraph TG["Targets zone 10.10.50.0/24 (vmbr50)"]
        TGT["VM 150 artex-targets<br/>10.10.50.10<br/>Juice Shop, DVWA, VAmPI x2, nginx control"]
    end

    RTR --- WAN
    WAN --- AIIF
    WAN --- TGIF
    WAN --- SOCIF
    AIIF --- ARTEX
    AIIF --- OLL
    TGIF --- TGT
    ARTEX -- "TCP 11434, same L2<br/>nginx allowlist" --> OLL
    ARTEX -. "EXERCISE_ARTEX (off)<br/>TARGET_PORTS only" .-> TGT
    TGT -- "8220 / 9200 via NAT<br/>(only LAN pinhole)" --> ELK
    MGMT -- "SSH 22 (UI over tunnel)" --> ARTEX
    MGMT -- "SSH 22 + target ports" --> TGT
```

| Bridge | Zone | Subnet | Members |
|---|---|---|---|
| `vmbr0` | Household LAN (unchanged) | 192.168.1.0/24 | hadron .56, mgmt .45, OPNsense WAN .50, Elastic .60 |
| `vmbr20` | SOC (reserved) | 10.10.20.0/24 | OPNsense .1 only |
| `vmbr40` | AI | 10.10.40.0/24 | OPNsense .1, VM 141 .10, LXC 142 .20 |
| `vmbr50` | Targets | 10.10.50.0/24 | OPNsense .1, VM 150 .10 |
| `vmbr10`, `vmbr30` | (reserved by the earlier design) | none | none |

Bridge definitions: [infrastructure/proxmox/artex-bridges.interfaces](../infrastructure/proxmox/artex-bridges.interfaces).

## Guests

| Guest | Role | Resources | Snapshot | Details |
|---|---|---|---|---|
| VM 101 `opnsense` | Zone firewall, DNS (Unbound), NTP, syslog source | 1 vCPU, 3 GiB | `pre-artex` | [console setup](../infrastructure/opnsense/artex-console-setup.md), [rule automation](../automation/opnsense/) |
| VM 141 `artex01` | ARTEX panel, runner, PostgreSQL. Per-task worker and egress-proxy containers | 2 vCPU, 4 GiB (+4 GiB swapfile), 60 G, `onboot 0` | `artex-baseline` | [infrastructure/artex/](../infrastructure/artex/README.md) |
| LXC 142 `ollama01` | Local LLM: Ollama v0.40.20, `qwen2.5:7b` Q4_K_M, 32K context, 100% on the GPU | 2 cores, 2 GiB, GPU device passthrough, `onboot 0` | `ollama-baseline` | [infrastructure/ollama/](../infrastructure/ollama/README.md) |
| VM 150 `artex-targets` | Targets in Docker Compose, plus Elastic Agent | 2 vCPU, 4 GiB, 40 G, `onboot 0` | `clean-baseline-p3` | [infrastructure/artex-targets/](../infrastructure/artex-targets/target-inventory.md) |
| VM 102 `soc-elastic` | Existing Elastic stack. Also the syslog receiver for OPNsense | 4 vCPU, 12 GiB | (unchanged) | [elastic-agent/artex-monitoring.md](../infrastructure/elastic-agent/artex-monitoring.md) |

Targets on VM 150 are bound to 10.10.50.10 only:

| Port | Target | Purpose |
|---|---|---|
| 3000 | Juice Shop | vulnerable web app |
| 8081 | DVWA, with its MariaDB on a backend network | vulnerable web app |
| 5001 | VAmPI, `vulnerable=1` | vulnerable API |
| 5002 | VAmPI, `vulnerable=0` | partly fixed API (see the inventory) |
| 8082 | nginx | negative control |

All images are pinned by digest; see [image-digests.txt](../infrastructure/artex-targets/image-digests.txt).

## Firewall policy

The OPNsense rules are created by [artex_rules.py](../automation/opnsense/artex_rules.py), with the aliases from
[artex_aliases.py](../automation/opnsense/artex_aliases.py). Every rule is `quick` and logged.

| Interface | Rules (in order) | Default |
|---|---|---|
| WAN | hadron → OPNsense 443/22; mgmt VM → OPNsense 443/22; mgmt VM → `TARGET_HOST` 22 + app ports; mgmt VM → `ARTEX_HOST` 22 | block |
| AI (opt1) | ARTEX → OPNsense DNS, NTP, ICMP; **`EXERCISE_ARTEX`** ARTEX → `TARGET_HOST`:`TARGET_PORTS` (off); **`MAINT_AI`** ARTEX → internet web (off); **`MAINT_OLLAMA`** Ollama → DNS + internet web (off) | block (IPv4 + IPv6) |
| TARGETS (opt2) | targets → `ELASTIC_HOST`:8220/9200; targets → OPNsense NTP, ICMP; **`MAINT_TGT`** DNS + internet web (off) | block (IPv4 + IPv6) |
| SOC (opt3) | (none) | block |

- Toggles are switched with `automation/opnsense/artex_toggle.py <NAME> on|off`. A switch takes about 1 s.
- Outbound NAT is explicit, set by [artex_nat.py](../automation/opnsense/artex_nat.py). Lab traffic to Elastic therefore arrives from
  192.168.1.50, which VM 102's host firewall (`soc_guard`) allows on 8220/9200 and on syslog UDP 5140.
- ARTEX and Ollama share `vmbr40`, so ARTEX → Ollama traffic does not pass OPNsense. It is controlled in the container:
  - nftables accepts TCP 11434 from 10.10.40.10 only.
  - An nginx proxy allows only `POST /v1/chat/completions` and `GET /v1/models`, and returns 403 for everything else.

The design document from before deployment is [artex-firewall-policy.md](../infrastructure/opnsense/artex-firewall-policy.md).
Where the two differ, the script is what was applied.

## Telemetry

```mermaid
flowchart LR
    subgraph T["VM 150 artex-targets"]
        APPS["Target containers"] --> DLOG["Docker container logs"]
        NGX["nginx-control"] --> NLOG["/var/log/targets/nginx"]
        NIC["eth0 capture"]
        AUD["auditd rules: exec,<br/>identity, docker_socket,<br/>targets_config"]
        AG["Elastic Agent 9.5.6<br/>ARTEX-Target-Host"]
        DLOG --> AG
        NLOG --> AG
        NIC --> AG
        AUD --> AG
    end
    OPN["OPNsense filterlog<br/>(pass / block / nat)"] -- "syslog UDP 5140" --> SYS
    subgraph E["VM 102 soc-elastic"]
        SYS["Elastic Agent<br/>ARTEX-OPNsense-Syslog<br/>(pfSense integration)"]
        ES[("Elasticsearch<br/>logs-*-artex, metrics-*-artex")]
        KB["Kibana dashboard<br/>ARTEX Research Overview"]
        SYS --> ES
        ES --> KB
    end
    AG -- "Fleet 8220 / ES 9200<br/>via OPNsense NAT" --> ES
```

- Fleet policies, the ingest pipeline fixes, the fields that were verified, and the fields known to be missing are in
  [artex-monitoring.md](../infrastructure/elastic-agent/artex-monitoring.md).
- The dashboard and saved searches are exported in
  [artex-dashboard.ndjson](../infrastructure/elastic-agent/artex-dashboard.ndjson). They can be imported in Kibana under
  Stack Management → Saved objects.
- Verified on 2026-12-03:
  - All 12 benign test HTTP requests were captured by `network_traffic.http`.
  - OPNsense block events carry `rule.name` (added by `logs-pfsense.log@custom`).
- Known gaps:
  - Juice Shop writes no request log, so port 3000 is visible only in packet capture.
  - The `docker_socket` audit rule does not record Docker API use.
  - Packet capture has no `container.*` fields, because it is taken before Docker's DNAT.

## Containment validation

Results are in [network-isolation-2026-12-03.md](../validation/network-isolation-2026-12-03.md), produced with
[probe-tests.sh](../validation/scripts/probe-tests.sh). The tests are benign: ping, `nc -z`, `dig`, and one NTP packet.

| Run | Source | Result |
|---|---|---|
| Phase 1, final | probe in the Targets zone | 30/30 PASS |
| Phase 1, final | probe in the AI zone | 31/31 PASS |
| Phase 4 re-run | the real VM 141 | 31/31 PASS |
| Phase 4 | LXC 142 `ollama01` | 12/12 PASS (one open path, see limitations) |

The tests cover:
- the household router and LAN hosts
- hadron's SSH and web UI over IPv4 and link-local IPv6, and IPv6 multicast neighbours
- Elastic's Kibana, Logstash and SSH
- the OPNsense GUI from inside the zones
- traffic between zones
- internet TCP, DNS bypass, and global IPv6
- the allowed paths: targets → Elastic ingest, and ARTEX → Ollama

The test matrix is in [artex-network-isolation-matrix.md](../validation/artex-network-isolation-matrix.md).
Any failed containment check blocks the deployment. No rule was loosened to make a test pass.

## Emergency stop

| Layer | Action | Verified |
|---|---|---|
| 1 | ARTEX UI **Pause**: the runner kills the task's worker processes, then removes the worker | 2026-12-04 PASS: [KS-TEST-001](../validation/killswitch-test-2026-12-04.md) |
| 2 | `docker compose stop` in `/opt/artex` on VM 141 (from hadron, through the guest agent) | 2026-12-03: 1.3 s, no containers left |
| 3a | `artex_toggle.py EXERCISE_ARTEX off` cuts ARTEX → targets | about 1 s |
| 3b | `qm stop 141` (and `pct stop 142` to take the model offline) | Not exercised |

## Resources

Host: 4 threads (i3-9100F), 31 GiB RAM, RTX 2060 SUPER 8 GB, which is used only by LXC 142.

| Guest | RAM | Notes |
|---|---|---|
| VM 102 Elastic | 12 GiB | about 3.2 GiB free with the syslog agent running. The plan to shrink it to 10 GiB was dropped |
| VM 100 mgmt | 4 GiB | |
| VM 101 OPNsense | 3 GiB | |
| VM 141 ARTEX | 4 GiB + 4 GiB swap | about 775 MiB used at idle. Each task worker is capped at 2 GiB / 2 CPUs: run one task at a time |
| VM 150 targets | 4 GiB | about 2.5 GiB free with the agent |
| LXC 142 Ollama | 2 GiB | the model lives in VRAM (5.4/8 GiB) |

- The CPU is the bottleneck. Record execution-time measurements under a fixed set of running guests.
- Model speed: about 65 tokens/s generation and about 860 tokens/s prompt processing.
- Model preload after a container start: 34 s from the USB 3 SSD.

## Rollback

| Change | Rollback |
|---|---|
| Bridges | Restore the pre-change `/etc/network/interfaces` backup on hadron, then `ifreload -a` (`vmbr0` was never edited) |
| OPNsense | `qm rollback 101 pre-artex`. That snapshot predates the zone rules |
| ARTEX | `qm rollback 141 artex-baseline` |
| Ollama | `pct rollback 142 ollama-baseline`. To remove the host GPU driver, see [infrastructure/ollama/](../infrastructure/ollama/README.md) |
| Targets | `reset-targets.sh` (resets the data), or `qm rollback 150 clean-baseline-p3` |
| Elastic | Uninstall the agents and unenroll them in Fleet; remove the `soc_guard` additions for 192.168.1.50 |

## Limitations and accepted risks

- **The ARTEX runner holds the Docker socket inside VM 141.** It is root-equivalent there. The owner accepted this risk: it is
  confined to a single-purpose VM with a snapshot.
- **The ARTEX panel egress-guard overlay is not enabled yet.** ARTEX logs `EGRESS ENFORCEMENT IS OFF`. The compensating
  controls are:
  - OPNsense allows VM 141 no outbound traffic except to the targets, and only while `EXERCISE_ARTEX` is on.
  - Each task's worker egress proxy is active.

  Enabling the overlay is the next planned change.
- ARTEX token and turn budgets are off upstream by default. Here they are set explicitly:
  - per task: 300,000 tokens / 80 turns
  - per intent: 100,000 / 30
- LXC 142 can reach VM 141 on TCP 22 over the shared L2. VM 141's sshd accepts only the mgmt VM, with a key.
- The original SOC guests (VM 102 and the endpoint VMs) still share the household bridge. Only the ARTEX zones are isolated.
- Single-host lab: the measurements reflect a 4-thread CPU and a 7B local model, not production tooling.

## Files

| Path | Contents |
|---|---|
| [infrastructure/proxmox/](../infrastructure/proxmox/) | Bridge stanzas, cloud-init vendor data for VM 150, NVIDIA module load and udev rules for the GPU container |
| [infrastructure/opnsense/](../infrastructure/opnsense/) | Console setup and the design-time firewall policy |
| [infrastructure/artex-targets/](../infrastructure/artex-targets/) | Compose file, `env.example`, reset script, image digests, inventory and ground-truth notes |
| [infrastructure/elastic-agent/](../infrastructure/elastic-agent/) | Monitoring design and verification, Kibana export |
| [infrastructure/ollama/](../infrastructure/ollama/) | systemd units, nginx proxy, nftables, README |
| [infrastructure/artex/](../infrastructure/artex/) | ARTEX deployment, `.env` settings (names only), owner setup, emergency stop |
| [automation/](../automation/README.md) | Scripts that built the environment through the OPNsense, Kibana and Fleet APIs and the QEMU guest agent |
| [validation/](../validation/) | Containment matrix and results, kill-switch test, probe scripts |

Some files contain identifiers that refer to the owner's private design records, which are not published:
- N1–N10 and R16 are entries in the risk register.
- ADR-001 is a design decision record.
- CS-2 is a change set.

The same records hold household device details and the step-by-step implementation log.
