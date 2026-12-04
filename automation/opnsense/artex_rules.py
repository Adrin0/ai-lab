"""Create ARTEX automation filter rules (idempotent by description) and apply them via savepoint.
All rules log. Disabled rules are the toggles (EXERCISE_ARTEX, MAINT_*)."""
import sys, time
from opnapi import call

def R(seq, iface, action, proto, src, dst, port, descr, enabled=True, ipp="inet", wan=False):
    r = {"enabled": "1" if enabled else "0", "sequence": str(seq), "action": action, "quick": "1",
         "interface": iface, "direction": "in", "ipprotocol": ipp, "protocol": proto,
         "source_net": src, "destination_net": dst, "destination_port": port,
         "log": "1", "description": descr}
    if wan: r["disablereplyto"] = "1"   # same-subnet admin hosts: reply directly, not via 192.168.1.1
    return r

RULES = [
  # WAN: narrow admin access (replaces the broad GUI rules, which the owner deletes afterwards)
  R(10, "wan", "pass", "TCP", "PVE_HOST", "(self)", "443", "ARTEX: hadron -> OPNsense GUI/API", wan=True),
  R(11, "wan", "pass", "TCP", "PVE_HOST", "(self)", "22",  "ARTEX: hadron -> OPNsense SSH", wan=True),
  R(12, "wan", "pass", "TCP", "MGMT_VM", "(self)", "443",  "ARTEX: mgmt -> OPNsense GUI", wan=True),
  R(13, "wan", "pass", "TCP", "MGMT_VM", "(self)", "22",   "ARTEX: mgmt -> OPNsense SSH", wan=True),
  R(14, "wan", "pass", "TCP", "MGMT_VM", "TARGET_HOST", "TARGET_MGMT_PORTS", "ARTEX: mgmt -> target VM ssh+apps", wan=True),
  R(15, "wan", "pass", "TCP", "MGMT_VM", "ARTEX_HOST", "22", "ARTEX: mgmt -> ARTEX VM ssh", wan=True),
  # OPT1 = AI / ARTEX (vmbr40)
  R(100, "opt1", "pass", "TCP/UDP", "ARTEX_HOST", "opt1ip", "53",  "ARTEX: AI DNS to OPNsense"),
  R(101, "opt1", "pass", "UDP",     "ARTEX_HOST", "opt1ip", "123", "ARTEX: AI NTP to OPNsense"),
  R(102, "opt1", "pass", "ICMP",    "ARTEX_HOST", "opt1ip", "",    "ARTEX: AI ping OPNsense"),
  R(110, "opt1", "pass", "TCP",     "ARTEX_HOST", "TARGET_HOST", "TARGET_PORTS", "ARTEX: EXERCISE_ARTEX (enable per approved run)", enabled=False),
  R(120, "opt1", "pass", "TCP",     "ARTEX_HOST", "RFC1918", "WEB_PORTS", "ARTEX: MAINT_AI internet web (toggle)", enabled=False),
  R(121, "opt1", "pass", "TCP/UDP", "OLLAMA_HOST", "opt1ip", "53", "ARTEX: MAINT_OLLAMA DNS (toggle)", enabled=False),
  R(122, "opt1", "pass", "TCP",     "OLLAMA_HOST", "RFC1918", "WEB_PORTS", "ARTEX: MAINT_OLLAMA internet web (toggle)", enabled=False),
  R(199, "opt1", "block", "any",    "any", "any", "", "ARTEX: AI default deny", ipp="inet46"),
  # OPT2 = Targets (vmbr50)
  R(200, "opt2", "pass", "TCP",     "TARGET_HOST", "ELASTIC_HOST", "ELASTIC_PORTS", "ARTEX: targets -> Fleet/ES ingest"),
  R(201, "opt2", "pass", "UDP",     "TARGET_HOST", "opt2ip", "123", "ARTEX: targets NTP to OPNsense"),
  R(202, "opt2", "pass", "ICMP",    "TARGET_HOST", "opt2ip", "",    "ARTEX: targets ping OPNsense"),
  R(210, "opt2", "pass", "TCP/UDP", "TARGET_HOST", "opt2ip", "53",  "ARTEX: MAINT_TGT DNS (toggle)", enabled=False),
  R(211, "opt2", "pass", "TCP",     "TARGET_HOST", "RFC1918", "WEB_PORTS", "ARTEX: MAINT_TGT internet web (toggle)", enabled=False),
  R(299, "opt2", "block", "any",    "any", "any", "", "ARTEX: targets default deny", ipp="inet46"),
]
# MAINT_* web rules must exclude private destinations: destination_not on the RFC1918 alias
for r in RULES:
    if r["destination_net"] == "RFC1918": r["destination_not"] = "1"

# searchRule filters by interface in 25.7, so query each interface explicitly
existing = {r["description"]: r["uuid"] for i in ("wan", "lan", "opt1", "opt2")
            for r in call(f"firewall/filter/searchRule?interface={i}&rowCount=500").get("rows", [])}
for r in RULES:
    if r["description"] in existing:
        print("exists ", r["description"]); continue
    res = call("firewall/filter/addRule", {"rule": r})
    print("add    ", r["description"], res.get("result"), res.get("validations", ""))
    if res.get("result") != "saved": sys.exit("validation failed; nothing applied")

# Plain apply (savepoint/cancelRollback did not confirm on 25.7 on 2026-12-03 and the change rolled back).
# These rules cannot lock out hadron: WAN rules only add passes; blocks apply to lab interfaces only.
print("apply:", call("firewall/filter/apply", {}))
