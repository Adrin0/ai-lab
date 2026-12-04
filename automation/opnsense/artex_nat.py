"""Explicit outbound NAT on WAN for the lab zones (independent of the WAN gateway field). Idempotent by description."""
from opnapi import call
RULES = [
    {"enabled": "1", "sequence": "10", "interface": "wan", "ipprotocol": "inet", "protocol": "any",
     "source_net": "opt1", "destination_net": "any", "target": "wanip", "log": "1",
     "description": "ARTEX: NAT AI zone to WAN address"},
    {"enabled": "1", "sequence": "11", "interface": "wan", "ipprotocol": "inet", "protocol": "any",
     "source_net": "opt2", "destination_net": "any", "target": "wanip", "log": "1",
     "description": "ARTEX: NAT targets zone to WAN address"},
]
existing = {r["description"] for r in call("firewall/source_nat/searchRule?rowCount=200").get("rows", [])}
for r in RULES:
    if r["description"] in existing:
        print("exists ", r["description"]); continue
    res = call("firewall/source_nat/addRule", {"rule": r})
    print("add    ", r["description"], res.get("result"), res.get("validations", ""))
print("apply:", call("firewall/source_nat/apply", {}).get("status", "").strip())
