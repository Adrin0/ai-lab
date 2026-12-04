"""Create ARTEX aliases (idempotent: skips names that already exist)."""
from opnapi import call
ALIASES = [
    ("ARTEX_HOST", "host", "10.10.40.10", "ARTEX VM 141"),
    ("OLLAMA_HOST", "host", "10.10.40.20", "Ollama LXC 142 (GPU), same subnet as ARTEX"),
    ("TARGET_HOST", "host", "10.10.50.10", "Target VM 150"),
    ("TARGET_PORTS", "port", "3000\n8081\n5001\n5002\n8082", "Target app ports (confirm in Phase 2)"),
    ("TARGET_MGMT_PORTS", "port", "22\n3000\n8081\n5001\n5002\n8082", "mgmt VM to target VM"),
    ("ELASTIC_HOST", "host", "192.168.1.60", "VM 102 soc-elastic"),
    ("ELASTIC_PORTS", "port", "8220\n9200", "Fleet Server, Elasticsearch ingest"),
    ("MGMT_VM", "host", "192.168.1.45", "VM 100 mgmt"),
    ("PVE_HOST", "host", "192.168.1.56", "hadron (deployment access)"),
    ("RFC1918", "network", "10.0.0.0/8\n172.16.0.0/12\n192.168.0.0/16", "Private IPv4"),
    ("WEB_PORTS", "port", "80\n443", "HTTP/HTTPS for maintenance"),
]
existing = {r["name"] for r in call("firewall/alias/searchItem?rowCount=500").get("rows", [])}
for name, typ, content, descr in ALIASES:
    if name in existing:
        print("exists ", name); continue
    r = call("firewall/alias/addItem", {"alias": {"enabled": "1", "name": name, "type": typ,
                                                  "content": content, "description": descr}})
    print("add    ", name, r.get("result"), r.get("validations", ""))
print("reconfigure:", call("firewall/alias/reconfigure", {}).get("status"))
