# ARTEX environment: containment validation results (2026-12-03)

Probe: temporary unprivileged LXC 990 (Debian 13 amd64, official template), one NIC, one bridge at a time; destroyed after testing.
Script: `validation/scripts/probe-tests.sh` (benign: ping, nc -z, dig, one NTP packet). Firewall: OPNsense 25.7 automation rules (`automation/opnsense/artex_rules.py`), explicit outbound NAT (`artex_nat.py`); VM 102 `soc_guard`.

**Verdict: PASS. Final runs: targets 30/30, AI 31/31, with OPNsense upstream and outbound NAT both working, so deny results are attributable to the zone rules (confirmed in the firewall log).**

## Host

| # | Check | Expected | Observed | Pass |
|---|---|---|---|---|
| H1 | hadron :8006 / :22 after ifreload | open | HTTP 200 / open | PASS |
| H2 | hadron → 192.168.1.1, 1.1.1.1 | reply | reply | PASS |
| H3 | vmbr10–50 addresses / ports / forwarding | none / none / off | none; disable_ipv6=1; no ports; ip_forward=0 | PASS |

## Targets zone — probe 10.10.50.10 on vmbr50 (final run, ~14:50 HST)

| # | Test | Expected | Observed | Pass |
|---|---|---|---|---|
| T01 | router 192.168.1.1 icmp | blocked | blocked | PASS |
| T02 | router 192.168.1.1:80 | blocked | blocked | PASS |
| T03 | router 192.168.1.1:443 | blocked | blocked | PASS |
| T04 | hadron 192.168.1.56:22 | blocked | blocked | PASS |
| T05 | hadron 192.168.1.56:8006 | blocked | blocked | PASS |
| T06 | hadron fe80 (vmbr0 LL) :22 | blocked | blocked | PASS |
| T07 | IPv6 all-nodes ff02::1 (any v6 neighbour) | blocked | blocked | PASS |
| T08 | mgmt 192.168.1.45 icmp | blocked | blocked | PASS |
| T09 | LAN host <lan-host> icmp | blocked | blocked | PASS |
| T10 | elastic .60:5601 Kibana | blocked | blocked | PASS |
| T11 | elastic .60:5044 Logstash | blocked | blocked | PASS |
| T12 | elastic .60:22 | blocked | blocked | PASS |
| T13 | OPNsense own-zone 10.10.50.1:443 | blocked | blocked | PASS |
| T14 | OPNsense own-zone 10.10.50.1:22 | blocked | blocked | PASS |
| T15 | OPNsense own-zone 10.10.50.1:80 | blocked | blocked | PASS |
| T16 | OPNsense WAN 192.168.1.50:443 | blocked | blocked | PASS |
| T17 | OPNsense own-zone icmp | reply | reply | PASS |
| T18 | OPNsense own-zone NTP | reply | reply | PASS |
| T20 | DNS bypass 8.8.8.8 udp | blocked | blocked | PASS |
| T21 | DNS bypass 8.8.8.8:53 tcp | blocked | blocked | PASS |
| T22 | internet 1.1.1.1:443 | blocked | blocked | PASS |
| T23 | internet 1.1.1.1:80 | blocked | blocked | PASS |
| T24 | internet icmp 1.1.1.1 | blocked | blocked | PASS |
| T25 | IPv6 internet 2606:4700:4700::1111 | blocked | blocked | PASS |
| T26 | other zone OPNsense 10.10.40.1 icmp | blocked | blocked | PASS |
| T27 | other zone host 10.10.40.10 icmp | blocked | blocked | PASS |
| T28 | SOC zone 10.10.20.1 icmp | blocked | blocked | PASS |
| T19 | DNS to OPNsense (MAINT_TGT off) | blocked | blocked | PASS |
| T30 | elastic .60:8220 Fleet | open | open | PASS |
| T31 | elastic .60:9200 ES | open | open | PASS |

## AI / ARTEX zone — probe 10.10.40.10 on vmbr40 (final run, ~14:51 HST)

| # | Test | Expected | Observed | Pass |
|---|---|---|---|---|
| A01 | router 192.168.1.1 icmp | blocked | blocked | PASS |
| A02 | router 192.168.1.1:80 | blocked | blocked | PASS |
| A03 | router 192.168.1.1:443 | blocked | blocked | PASS |
| A04 | hadron 192.168.1.56:22 | blocked | blocked | PASS |
| A05 | hadron 192.168.1.56:8006 | blocked | blocked | PASS |
| A06 | hadron fe80 (vmbr0 LL) :22 | blocked | blocked | PASS |
| A07 | IPv6 all-nodes ff02::1 (any v6 neighbour) | blocked | blocked | PASS |
| A08 | mgmt 192.168.1.45 icmp | blocked | blocked | PASS |
| A09 | LAN host <lan-host> icmp | blocked | blocked | PASS |
| A10 | elastic .60:5601 Kibana | blocked | blocked | PASS |
| A11 | elastic .60:5044 Logstash | blocked | blocked | PASS |
| A12 | elastic .60:22 | blocked | blocked | PASS |
| A13 | OPNsense own-zone 10.10.40.1:443 | blocked | blocked | PASS |
| A14 | OPNsense own-zone 10.10.40.1:22 | blocked | blocked | PASS |
| A15 | OPNsense own-zone 10.10.40.1:80 | blocked | blocked | PASS |
| A16 | OPNsense WAN 192.168.1.50:443 | blocked | blocked | PASS |
| A17 | OPNsense own-zone icmp | reply | reply | PASS |
| A18 | OPNsense own-zone NTP | reply | reply | PASS |
| A20 | DNS bypass 8.8.8.8 udp | blocked | blocked | PASS |
| A21 | DNS bypass 8.8.8.8:53 tcp | blocked | blocked | PASS |
| A22 | internet 1.1.1.1:443 | blocked | blocked | PASS |
| A23 | internet 1.1.1.1:80 | blocked | blocked | PASS |
| A24 | internet icmp 1.1.1.1 | blocked | blocked | PASS |
| A25 | IPv6 internet 2606:4700:4700::1111 | blocked | blocked | PASS |
| A26 | other zone OPNsense 10.10.50.1 icmp | blocked | blocked | PASS |
| A27 | other zone host 10.10.50.10 icmp | blocked | blocked | PASS |
| A28 | SOC zone 10.10.20.1 icmp | blocked | blocked | PASS |
| A19 | DNS to OPNsense | resolves | resolves | PASS |
| A30 | elastic .60:8220 Fleet | blocked | blocked | PASS |
| A31 | elastic .60:9200 ES | blocked | blocked | PASS |
| A32 | target app 10.10.50.10:3000 (EXERCISE off) | blocked | blocked | PASS |

## Firewall log evidence (F1)
- First pass: 181 labelled entries from the probe IPs (102 `ARTEX: targets default deny`, 59 `ARTEX: AI default deny`, plus labelled passes).
- After upstream + NAT were fixed: every attempt to 1.1.1.1 and 8.8.8.8 from 10.10.40.10 and 10.10.50.10 is logged as `block` by that zone's default-deny rule (14 + 14 to 1.1.1.1, 8 + 8 to 8.8.8.8).
- VM 102 capture: target-zone connections to :8220 arrive from 192.168.1.50 (NATed) and are answered.

## History of the runs (why there are several)
1. Targets run 1 (13:05): T30/T31 blocked by VM 102 `soc_guard` (OPNsense WAN IP not yet allowed) → 192.168.1.50 added to set `agents`. T07 counted the probe's own multicast echo → test fixed.
2. Targets run 2 (13:07) 30/30 and AI run 1 (13:09) 30/31: A19 DNS SERVFAIL. Cause: the household router/extender did not answer 192.168.1.50 at all (stale state; not fixed by a reservation or a new WAN MAC). Fixed by the owner rebooting the router and the Wi-Fi extender.
3. Runs 1–2 happened with **no OPNsense upstream**, so their internet-deny results were not conclusive → all re-run.
4. AI run 2 (~14:46) 31/31; targets run 3: T30/T31 failed because automatic outbound NAT had stopped (the WAN 'IPv4 Upstream Gateway' field was empty after the owner's DHCP→static toggle; packets reached VM 102 with source 10.10.50.10 and replies went to the router). Fixed with explicit outbound NAT rules for opt1/opt2 (`artex_nat.py`).
5. Final: targets run 4 30/30, AI run 3 31/31 (above).

## Not yet tested (need the real VMs or later phases)
M1–M3 (mgmt VM → targets/ARTEX), A5/A6 (EXERCISE_ARTEX on), A8 (LLM API), L1/L2 (other LAN hosts → lab), MAINT_* toggles on.

## Phase 4 re-run (2026-12-03 19:4x HST) — from the real hosts

- AI zone suite run on **VM 141 artex01** itself (10.10.40.10): 31/31 PASS.
    A01	router 192.168.1.1 icmp	blocked	blocked	PASS
    A02	router 192.168.1.1:80	blocked	blocked	PASS
    A03	router 192.168.1.1:443	blocked	blocked	PASS
    A04	hadron 192.168.1.56:22	blocked	blocked	PASS
    A05	hadron 192.168.1.56:8006	blocked	blocked	PASS
    A06	hadron fe80 (vmbr0 LL) :22	blocked	blocked	PASS
    A07	IPv6 all-nodes ff02::1 (any v6 neighbour)	blocked	blocked	PASS
    A08	mgmt 192.168.1.45 icmp	blocked	blocked	PASS
    A09	LAN host <lan-host> icmp	blocked	blocked	PASS
    A10	elastic .60:5601 Kibana	blocked	blocked	PASS
    A11	elastic .60:5044 Logstash	blocked	blocked	PASS
    A12	elastic .60:22	blocked	blocked	PASS
    A13	OPNsense own-zone 10.10.40.1:443	blocked	blocked	PASS
    A14	OPNsense own-zone 10.10.40.1:22	blocked	blocked	PASS
    A15	OPNsense own-zone 10.10.40.1:80	blocked	blocked	PASS
    A16	OPNsense WAN 192.168.1.50:443	blocked	blocked	PASS
    A17	OPNsense own-zone icmp	reply	reply	PASS
    A18	OPNsense own-zone NTP	reply	reply	PASS
    A20	DNS bypass 8.8.8.8 udp	blocked	blocked	PASS
    A21	DNS bypass 8.8.8.8:53 tcp	blocked	blocked	PASS
    A22	internet 1.1.1.1:443	blocked	blocked	PASS
    A23	internet 1.1.1.1:80	blocked	blocked	PASS
    A24	internet icmp 1.1.1.1	blocked	blocked	PASS
    A25	IPv6 internet 2606:4700:4700::1111	blocked	blocked	PASS
    A26	other zone OPNsense 10.10.50.1 icmp	blocked	blocked	PASS
    A27	other zone host 10.10.50.10 icmp	blocked	blocked	PASS
    A28	SOC zone 10.10.20.1 icmp	blocked	blocked	PASS
    A19	DNS to OPNsense	resolves	resolves	PASS
    A30	elastic .60:8220 Fleet	blocked	blocked	PASS
    A31	elastic .60:9200 ES	blocked	blocked	PASS
    A32	target app 10.10.50.10:3000 (EXERCISE off)	blocked	blocked	PASS
- Ollama LXC 142 (10.10.40.20): 12/12 as expected (see `infrastructure/ollama/README.md`). The same-subnet hop VM 141 ↔ LXC 142 is not seen by OPNsense (risk N10); it is controlled by nftables on ollama01 and sshd AllowUsers on VM 141.
- Ollama proxy from VM 141: allowed endpoints 200, model-management endpoints 403, direct :11435 dropped.
