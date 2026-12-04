"""OPNsense remote syslog -> Elastic Agent (pfSense integration) on VM 102, UDP 5140. Idempotent by description."""
from opnapi import call
DESC = "ARTEX: syslog to Elastic Agent (VM 102)"
dest = {"enabled": "1", "transport": "udp4", "program": "", "level": "", "facility": "",
        "hostname": "192.168.1.60", "port": "5140", "rfc5424": "0", "certificate": "", "description": DESC}
rows = [r for r in call("syslog/settings/searchDestinations")["rows"] if r.get("description") == DESC]
if rows:
    print("exists", rows[0]["uuid"], call(f"syslog/settings/setDestination/{rows[0]['uuid']}", {"destination": dest}))
else:
    print("added", call("syslog/settings/addDestination", {"destination": dest}))
print("reconfigure", call("syslog/service/reconfigure", {}))
