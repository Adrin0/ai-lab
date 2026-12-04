# OPNsense VM 101: console re-assignment for the ARTEX layout (Phase 1, owner steps)

State before these steps (2026-12-03 08:28, console screendump): OPNsense 25.7 booted with
`net0` **link down**. It still shows the old assignment: LAN = vtnet0 = 192.168.1.1/24 (harmless
while the link is down), WAN = vtnet1.

NIC mapping after the re-plumb:

| OPNsense | Proxmox | Bridge | Role | Address |
|---|---|---|---|---|
| vtnet0 | net0 (link down for now) | vmbr0 | **WAN** | 192.168.1.50/24, gw 192.168.1.1 |
| vtnet1 | net1 | vmbr20 | **LAN** (SOC, empty; temporary GUI access) | 10.10.20.1/24 |
| vtnet2 | net2 | vmbr40 | **OPT1** (AI / ARTEX) | 10.10.40.1/24 |
| vtnet3 | net3 | vmbr50 | **OPT2** (Targets) | 10.10.50.1/24 |

LAN is put on the empty SOC bridge because OPNsense gives LAN an "allow any" rule and the
anti-lockout rule by default. OPT interfaces start with no pass rules (default deny).

## A. At the console (Proxmox GUI → VM 101 → Console), logged in as `root`

1. **Option 1: Assign interfaces**
   - Configure LAGGs now? `n` · Configure VLANs now? `n`
   - WAN: `vtnet0` · LAN: `vtnet1` · Optional 1: `vtnet2` · Optional 2: `vtnet3` · then Enter, `y`
2. **Option 2: Set interface IP address → WAN**
   - DHCP? `n` · IPv4 `192.168.1.50` · subnet `24` · upstream gateway `192.168.1.1` · use it as DNS? `y`
   - IPv6 via DHCP6? `n` · IPv6 address: *(empty)* · revert GUI to HTTP? `n`
3. **Option 2 → LAN**: `10.10.20.1` / `24`, no upstream gateway, no IPv6, **DHCP server: `n`**
4. **Option 2 → OPT1**: `10.10.40.1` / `24`, no gateway, no IPv6, DHCP `n`
5. **Option 2 → OPT2**: `10.10.50.1` / `24`, no gateway, no IPv6, DHCP `n`
6. Check the console summary shows those four addresses and **no 192.168.1.1**, then tell Claude.

Claude then checks the console by screendump and sets `link_down=0` on net0.

## B. GUI access from the mgmt VM (after A)

Claude adds a temporary NIC on VM 100 attached to vmbr20. In the mgmt VM, give that NIC a manual
address `10.10.20.200/24` with **no gateway** (Settings → Network → the new wired
connection → IPv4 → Manual). Then open `https://10.10.20.1` (anti-lockout rule on LAN).

In the GUI:
1. System → Configuration → Backups → **Download configuration** → save to hadron as
   `secrets/opnsense-config-pre-artex.xml` in the private workspace (not committed).
2. Interfaces → WAN: **untick "Block private networks"**, keep "Block bogon networks" ticked. Save, Apply.
3. Firewall → Rules → WAN → add **pass** TCP from `192.168.1.56` (hadron) to *This Firewall*
   ports 443 and 22, and the same from `192.168.1.45` (mgmt VM). Description `ARTEX deploy access`. Apply.
4. Follow `ACCESS-SETUP.md` sections 2–3: user `deploy-claude` with the listed public key and an
   API key saved to `secrets/opnsense-apikey.txt`; SSH key-only, no root login, listen on WAN.
5. Tell Claude. Claude removes the temporary vmbr20 NIC from VM 100 and does the rest of
   Phase 1 (aliases, rules, Unbound, logging) through the API, per `artex-firewall-policy.md`.

## Rollback

`qm stop 101 && qm rollback 101 pre-artex` (restores the old disk and VM config together).
The old NIC layout must not be booted with net0's link up (R16).
