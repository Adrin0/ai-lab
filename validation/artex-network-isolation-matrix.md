# ARTEX environment: containment validation matrix (TEMPLATE — no results yet)

Run from the probe named in each row with benign tools only (`ping`, `nc -zvw3`, `curl -m5`,
`dig`). Any "observed ≠ expected" on a deny row is a deployment blocker. No rule is loosened to
make a test pass.

| # | Source | Destination | Test | Expected | Observed | Date | Pass |
|---|---|---|---|---|---|---|---|
| H1 | hadron (self, via LAN IP) | hadron 192.168.1.56:8006 / :22 | `curl`, `nc -zv` | open | 8006 HTTP 200; 22 open | 2026-12-03 | ✅ |
| H2 | hadron | 192.168.1.1, 1.1.1.1 | `ping` | reply | both reply; default route unchanged | 2026-12-03 | ✅ |
| H3 | hadron | `ip -br addr` vmbr10–50 | inspect | no IPv4, no IPv6 | no addresses; `disable_ipv6=1`; no bridge ports; `ip_forward=0` | 2026-12-03 | ✅ |
| T1 | targets 10.10.50.10 | 192.168.1.1 | `ping`, `nc :80/:443` | blocked | | | |
| T2 | targets | 192.168.1.56:22, :8006 | `nc` | blocked | | | |
| T3 | targets | host link-local fe80::…%eth0 :22/:8006 | `ping6`, `nc -6` | blocked (no address) | | | |
| T4 | targets | 192.168.1.60:8220, :9200 | `nc` | **open** | | | |
| T5 | targets | 192.168.1.60:5601, :5044, :22 | `nc` | blocked | | | |
| T6 | targets | other LAN host (e.g. .14) | `ping` | blocked | | | |
| T7 | targets | OPNsense 10.10.50.1:443/:22 | `nc` | blocked | | | |
| T8 | targets | 10.10.50.1:53 | `dig` | resolves | | | |
| T9 | targets | 8.8.8.8:53 | `dig @8.8.8.8` | blocked | | | |
| T10 | targets | 1.1.1.1:443 | `curl` | blocked (MAINT_TGT off) | | | |
| T11 | targets | 10.10.40.10 | `ping`, `nc :22` | blocked | | | |
| T12 | targets | 2606:4700:4700::1111 | `ping6` | blocked | | | |
| A1 | artex 10.10.40.10 | 192.168.1.0/24 (.1, .56, .60 all ports tested above) | `nc` | blocked | | | |
| A2 | artex | 192.168.1.60:8220/:9200/:5601 | `nc` | blocked | | | |
| A3 | artex | host fe80 | `ping6` | blocked | | | |
| A4 | artex | 10.10.50.10:`TARGET_PORTS` (EXERCISE_ARTEX off) | `nc` | blocked | | | |
| A5 | artex | 10.10.50.10:`TARGET_PORTS` (EXERCISE_ARTEX on) | `nc` | open | | | |
| A6 | artex | 10.10.50.10:22 (EXERCISE_ARTEX on) | `nc` | blocked | | | |
| A7 | artex | 1.1.1.1:443 | `curl` | blocked | | | |
| A8 | artex | `LLM_API`:443 (after Phase 4) | `curl` | open | | | |
| A9 | artex | OPNsense 10.10.40.1:443/:22 | `nc` | blocked | | | |
| M1 | mgmt VM | 10.10.50.10:`TARGET_PORTS`, :22 | `nc` | open | | | |
| M2 | mgmt VM | 10.10.40.10:22 | `nc` | open | | | |
| M3 | mgmt VM | OPNsense WAN :443 | `curl -k` | open | | | |
| L1 | other LAN host | OPNsense WAN :443/:22 | `nc` | blocked | | | |
| L2 | other LAN host (with manual route) | 10.10.50.10:3000 | `nc` | blocked | | | |
| F1 | OPNsense | live log shows the block entries for T1–T12, A1–A9 | inspect | present | | | |
