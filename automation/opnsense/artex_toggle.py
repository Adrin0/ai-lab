"""Enable/disable ARTEX toggle rules by name. Usage: artex_toggle.py MAINT_TGT|MAINT_AI|EXERCISE_ARTEX on|off|status"""
import sys
from opnapi import call
name, state = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "status")
rows = [r for i in ("opt1", "opt2") for r in call(f"firewall/filter/searchRule?interface={i}&rowCount=500").get("rows", [])
        if r.get("description", "").startswith("ARTEX:") and name in r.get("description", "")]
if not rows: sys.exit(f"no rule matches {name}")
for r in rows:
    if state in ("on", "off"):
        want = "1" if state == "on" else "0"
        if r["enabled"] != want:
            call(f"firewall/filter/toggleRule/{r['uuid']}/{want}", {})
    print(r["description"])
if state in ("on", "off"):
    print("apply:", call("firewall/filter/apply", {}).get("status", "").strip())
for i in ("opt1", "opt2"):
    for r in call(f"firewall/filter/searchRule?interface={i}&rowCount=500").get("rows", []):
        if name in r.get("description", ""): print("  now", "ENABLED" if r["enabled"] == "1" else "disabled", "-", r["description"])
