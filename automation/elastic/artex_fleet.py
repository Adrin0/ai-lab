"""Package policies for ARTEX-Target-Host and ARTEX-OPNsense-Syslog (idempotent by name)."""
from kb import kb
pol = {p["name"]: p["id"] for p in kb("/api/fleet/agent_policies?perPage=100")["items"]}
T, O = pol["ARTEX-Target-Host"], pol["ARTEX-OPNsense-Syslog"]
off = {"enabled": False}
APP_PORTS = [3000, 8081, 5001, 5002, 8082]
AUDIT_RULES = "\n".join([
    "-a always,exit -F arch=b64 -S execve,execveat -k exec",
    "-a always,exit -F arch=b32 -S execve,execveat -k exec",
    "-w /etc/passwd -p wa -k identity",
    "-w /etc/shadow -p wa -k identity",
    "-w /var/run/docker.sock -p rwa -k docker_socket",
    "-w /opt/targets -p wa -k targets_config",
])
# The nginx ingest pipeline derives container.id from the file name ("access.log"); that value is removed by the
# logs-nginx.{access,error}@custom pipelines (artex_pipelines.py). Here we add the real container name.
NGINX_PROC = """- add_fields:
    target: container
    fields:
      name: nginx-control
"""
NT_OFF = ["amqp", "cassandra", "dhcpv4", "memcached", "mongodb", "mysql", "nfs", "pgsql", "redis", "sip", "thrift", "tls"]
POLICIES = [
  {"name": "artex-system", "policy_ids": [T], "package": {"name": "system", "version": "3.5.0"},
   "inputs": {"system-logfile": {"enabled": True}, "system-journald": off, "system-winlog": off,
              "system-system/metrics": {"enabled": True}}},
  {"name": "artex-docker", "policy_ids": [T], "package": {"name": "docker", "version": "2.16.1"},
   "inputs": {"docker-docker/metrics": {"enabled": True}, "docker-filestream": {"enabled": True}}},
  {"name": "artex-auditd", "policy_ids": [T], "package": {"name": "auditd_manager", "version": "1.21.1"},
   "inputs": {"auditd-audit/auditd": {"enabled": True, "streams": {"auditd_manager.auditd": {"enabled": True,
              "vars": {"audit_rules": AUDIT_RULES, "resolve_ids": True}}}}}},
  {"name": "artex-network-traffic", "policy_ids": [T], "package": {"name": "network_traffic", "version": "2.0.0"},
   "inputs": {"network-packet": {"enabled": True, "vars": {"interface": "eth0"},
              "streams": {**{f"network_traffic.{p}": off for p in NT_OFF},
                          "network_traffic.http": {"enabled": True, "vars": {"port": APP_PORTS, "hide_keywords": ["pass", "password", "passwd", "token"], "send_headers": ["User-Agent", "Host", "Content-Type"]}},
                          "network_traffic.dns": {"enabled": True}, "network_traffic.icmp": {"enabled": True},
                          "network_traffic.flow": {"enabled": True}}}}},
  {"name": "artex-nginx-control", "policy_ids": [T], "package": {"name": "nginx", "version": "3.2.3"},
   "inputs": {"nginx-logfile": {"enabled": True, "streams": {
                 "nginx.access": {"enabled": True, "vars": {"paths": ["/var/log/targets/nginx/access.log*"], "processors": NGINX_PROC}},
                 "nginx.error": {"enabled": True, "vars": {"paths": ["/var/log/targets/nginx/error.log*"], "processors": NGINX_PROC}}}},
              "nginx-nginx/metrics": off}},
  {"name": "artex-opnsense", "policy_ids": [O], "package": {"name": "pfsense", "version": "1.25.4"},
   "inputs": {"pfsense-udp": {"enabled": True, "streams": {"pfsense.log": {"enabled": True,
              "vars": {"syslog_host": "0.0.0.0", "syslog_port": 5140, "tz_offset": "UTC",
                       "internal_networks": ["private"]}}}},
              "pfsense-tcp": off}},
]
existing = {p["name"]: p["id"] for p in kb("/api/fleet/package_policies?perPage=200")["items"]}
for p in POLICIES:
    p["namespace"] = "artex"
    if p["name"] in existing:
        r = kb(f"/api/fleet/package_policies/{existing[p['name']]}", p, method="PUT"); print("updated", p["name"])
    else:
        r = kb("/api/fleet/package_policies", p); print("created", p["name"], r["item"]["id"])
