# OPNsense policy for the ARTEX environment (design, 2026-12-03)

> **This is the design as it was staged before deployment.** The rule set that was applied is defined in
> [automation/opnsense/artex_rules.py](../../automation/opnsense/artex_rules.py) and summarised in
> [docs/08](../../docs/08-artex-research-environment.md#firewall-policy). The main differences:
>
> - The WAN address is 192.168.1.50.
> - There is no `LLM_API` rule, because the model runs locally in LXC 142 on the same bridge as ARTEX.
> - Targets' DNS is part of the `MAINT_TGT` toggle, not always on.
> - `MAINT_OLLAMA` was added.
> - Outbound NAT is explicit, not automatic.
> - hadron can also reach the GUI/API.

Default deny on every interface. Every rule below logs. Rules are evaluated top-down per
interface ("quick"). `<WAN_IP>` and `<MGMT_VM_IP>` are filled in at deployment.

## Interfaces

| OPNsense if | Proxmox | Address | Notes |
|---|---|---|---|
| WAN (vtnet0) | VM 101 net0 → vmbr0 | `<WAN_IP>`/24, gw 192.168.1.1 | Static, outside the router DHCP pool. "Block private networks" OFF, "Block bogons" ON |
| SOC (vtnet1) | net1 → vmbr20 | 10.10.20.1/24 | Reserved |
| AI (vtnet2) | net2 → vmbr40 | 10.10.40.1/24 | ARTEX |
| TARGETS (vtnet3) | net3 → vmbr50 | 10.10.50.1/24 | Targets |

IPv6: "None" on every interface. Static DHCP not used (static IPs via cloud-init); DHCP disabled on lab interfaces.

## Aliases

| Alias | Type | Content |
|---|---|---|
| `ARTEX_HOST` | host | 10.10.40.10 |
| `TARGET_HOST` | host | 10.10.50.10 |
| `TARGET_PORTS` | port | 3000, 8081, 5001, 5002, 8082 (confirmed in Phase 2) |
| `ELASTIC_HOST` | host | 192.168.1.60 |
| `ELASTIC_PORTS` | port | 8220, 9200 |
| `LLM_API` | host/FQDN | decided in Phase 4 (empty until then) |
| `MGMT_VM` | host | `<MGMT_VM_IP>` |
| `HOUSEHOLD` | network | 192.168.1.0/24 |
| `LAB_NETS` | network | 10.10.0.0/16 |
| `RFC1918` | network | 10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16 |

## Rules

### AI (vmbr40)
1. pass  `ARTEX_HOST` → AI address, UDP/TCP 53, UDP 123, ICMP echo
2. pass  `ARTEX_HOST` → `TARGET_HOST`:`TARGET_PORTS` — **`EXERCISE_ARTEX`, disabled by default**; enabled only for an approved run
3. pass  `ARTEX_HOST` → `LLM_API`:443 — added in Phase 4
4. pass  `ARTEX_HOST` → !`RFC1918` TCP 80/443 — **`MAINT_AI`, disabled by default**
5. block any → any (explicit, logged)

### TARGETS (vmbr50)
1. pass  `TARGET_HOST` → TARGETS address, UDP/TCP 53, UDP 123, ICMP echo
2. pass  `TARGET_HOST` → `ELASTIC_HOST`:`ELASTIC_PORTS` TCP
3. pass  `TARGET_HOST` → !`RFC1918` TCP 80/443 — **`MAINT_TGT`, disabled by default**
4. block any → any (explicit, logged)

### SOC (vmbr20)
1. block any → any

### WAN
1. pass  `MGMT_VM` → WAN address TCP 443, 22 (GUI/SSH)
2. pass  `MGMT_VM` → `TARGET_HOST` TCP 22 + `TARGET_PORTS`
3. pass  `MGMT_VM` → `ARTEX_HOST` TCP 22 (ARTEX UI via SSH tunnel to 127.0.0.1:8787)
4. block any → any (default)

### Outbound NAT
Automatic. Traffic from lab nets leaving WAN is translated to `<WAN_IP>`; therefore VM 102's
`soc_guard` must allow `<WAN_IP>` on 8220/9200 (separate approval).

### System
- Web GUI listens on WAN only (reachable only from `MGMT_VM` by rule); anti-lockout disabled
  only after the WAN rule is verified.
- Unbound: listen on AI and TARGETS; DNS over :53 to anything other than OPNsense is blocked by rule 5/4.
- Remote syslog → Elastic (Phase 3).
