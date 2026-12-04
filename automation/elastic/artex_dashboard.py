"""ARTEX Research Overview: data view, saved searches, Lens panels and dashboard (fixed ids, overwrite=true).
Export afterwards: python3 artex_dashboard.py --export ../../infrastructure/elastic-agent/artex-dashboard.ndjson"""
import json, sys
from kb import kb
DV = "artex-logs"
REF = lambda name: {"type": "index-pattern", "id": DV, "name": name}
HTTP = 'data_stream.dataset:"network_traffic.http"'
FW = 'data_stream.dataset:"pfsense.log"'
objs = []

def search(id, title, kql, cols):
    objs.append({"type": "search", "id": id, "attributes": {"title": title, "columns": cols, "sort": [["@timestamp", "desc"]],
        "kibanaSavedObjectMeta": {"searchSourceJSON": json.dumps({"query": {"query": kql, "language": "kuery"}, "filter": [],
                                  "indexRefName": "kibanaSavedObjectMeta.searchSourceJSON.index"})}},
        "references": [REF("kibanaSavedObjectMeta.searchSourceJSON.index")]})

FTYPE = {"destination.port": "number", "http.response.status_code": "number", "source.ip": "ip", "destination.ip": "ip"}
def terms(field, size=10, order="y"):
    return {"label": f"Top {field}", "dataType": FTYPE.get(field, "string"), "operationType": "terms", "sourceField": field, "isBucketed": True,
            "scale": "ordinal", "params": {"size": size, "orderBy": {"type": "column", "columnId": order}, "orderDirection": "desc",
            "otherBucket": True, "missingBucket": False}}
COUNT = {"label": "Count", "dataType": "number", "operationType": "count", "sourceField": "___records___", "isBucketed": False, "scale": "ratio"}
DATE = {"label": "@timestamp", "dataType": "date", "operationType": "date_histogram", "sourceField": "@timestamp", "isBucketed": True,
        "scale": "interval", "params": {"interval": "auto"}}

def lens(id, title, vtype, kql, columns, order, vis):
    objs.append({"type": "lens", "id": id, "attributes": {"title": title, "visualizationType": vtype, "state": {
        "datasourceStates": {"formBased": {"layers": {"l1": {"columns": columns, "columnOrder": order, "incompleteColumns": {}}}}},
        "visualization": vis, "query": {"query": kql, "language": "kuery"}, "filters": []}},
        "references": [REF("indexpattern-datasource-layer-l1")]})

def xy(id, title, kql, split):
    lens(id, title, "lnsXY", kql, {"x": DATE, "b": terms(split), "y": COUNT}, ["b", "x", "y"],
         {"legend": {"isVisible": True, "position": "right"}, "valueLabels": "hide", "preferredSeriesType": "bar_stacked",
          "layers": [{"layerId": "l1", "accessors": ["y"], "position": "top", "seriesType": "bar_stacked", "showGridlines": False,
                      "layerType": "data", "xAccessor": "x", "splitAccessor": "b"}]})

def table(id, title, kql, fields, size=10):
    cols = {f"c{i}": terms(f, size) for i, f in enumerate(fields)}; cols["y"] = COUNT
    order = list(cols)
    lens(id, title, "lnsDatatable", kql, cols, order, {"layerId": "l1", "layerType": "data", "columns": [{"columnId": c} for c in order]})

# --- Saved searches (Discover sessions)
search("artex-search-http", "ARTEX - HTTP requests to targets (packet capture)", HTTP,
       ["source.ip", "destination.port", "http.request.method", "url.path", "http.response.status_code", "user_agent.original"])
search("artex-search-fw-block", "ARTEX - OPNsense blocked connections", FW + ' and event.action:"block"',
       ["observer.ingress.interface.name", "source.ip", "destination.ip", "destination.port", "network.transport", "rule.name"])
search("artex-search-fw-all", "ARTEX - OPNsense firewall log (all actions)", FW,
       ["event.action", "source.ip", "destination.ip", "destination.port", "rule.name"])
search("artex-search-containers", "ARTEX - Target container logs", 'data_stream.dataset:"docker.container_logs"',
       ["container.name", "message"])
search("artex-search-nginx", "ARTEX - nginx control site access", 'data_stream.dataset:"nginx.access"',
       ["source.ip", "http.request.method", "url.path", "http.response.status_code", "user_agent.original"])
search("artex-search-exec", "ARTEX - Process execution on target VM (auditd)",
       'data_stream.dataset:"auditd_manager.auditd" and event.action:"executed"',
       ["user.name", "process.executable", "process.args", "process.parent.pid"])
search("artex-search-config", "ARTEX - Target config and identity file changes (auditd)",
       'data_stream.dataset:"auditd_manager.auditd" and tags:("targets_config" or "identity" or "docker_socket")',
       ["tags", "event.action", "file.path", "process.executable", "user.name"])
search("artex-search-flows", "ARTEX - Target VM network flows", 'data_stream.dataset:"network_traffic.flow"',
       ["source.ip", "source.port", "destination.ip", "destination.port", "network.transport", "network.bytes"])

# --- Lens panels
xy("artex-lens-http-time", "HTTP requests to targets by port", HTTP, "destination.port")
xy("artex-lens-fw-time", "OPNsense firewall events by action", FW, "event.action")
table("artex-lens-fw-blocked", "Blocked connections (source, destination, port, rule)", FW + ' and event.action:"block"',
      ["source.ip", "destination.ip", "destination.port", "rule.name"], 20)
table("artex-lens-http-status", "HTTP status codes by target port", HTTP, ["destination.port", "http.response.status_code"], 20)
xy("artex-lens-containers", "Container log volume by container", 'data_stream.dataset:"docker.container_logs"', "container.name")
table("artex-lens-exec", "Top executed binaries on the target VM (auditd)",
      'data_stream.dataset:"auditd_manager.auditd" and event.action:"executed"', ["process.executable"], 15)
table("artex-lens-http-clients", "HTTP clients (source IP, user agent)", HTTP, ["source.ip", "user_agent.original"], 15)

# --- Markdown header (legacy visualization)
MD = ("**ARTEX Research Overview.** Telemetry from VM 150 `artex-targets` (10.10.50.10; Elastic Agent policy "
      "`ARTEX-Target-Host`, namespace `artex`) and OPNsense VM 101 (syslog → VM 102, policy `ARTEX-OPNsense-Syslog`). "
      "Data view `logs-*-artex`. Panels show raw telemetry only; they are not experiment results. "
      "Juice Shop writes no request log: use the packet-capture panels (`network_traffic.http`) for port 3000.")
objs.append({"type": "visualization", "id": "artex-md-header", "attributes": {"title": "ARTEX - header", "description": "",
    "visState": json.dumps({"title": "ARTEX - header", "type": "markdown", "aggs": [],
                            "params": {"fontSize": 12, "openLinksInNewTab": False, "markdown": MD}}),
    "uiStateJSON": "{}", "kibanaSavedObjectMeta": {"searchSourceJSON": json.dumps({"query": {"query": "", "language": "kuery"}, "filter": []})}},
    "references": []})

# --- Dashboard layout: (type, id, x, y, w, h)
LAYOUT = [("visualization", "artex-md-header", 0, 0, 48, 5),
          ("lens", "artex-lens-http-time", 0, 5, 24, 12), ("lens", "artex-lens-fw-time", 24, 5, 24, 12),
          ("lens", "artex-lens-http-status", 0, 17, 16, 12), ("lens", "artex-lens-http-clients", 16, 17, 16, 12),
          ("lens", "artex-lens-exec", 32, 17, 16, 12),
          ("lens", "artex-lens-fw-blocked", 0, 29, 24, 14), ("lens", "artex-lens-containers", 24, 29, 24, 14),
          ("search", "artex-search-http", 0, 43, 48, 14), ("search", "artex-search-fw-block", 0, 57, 48, 14),
          ("search", "artex-search-config", 0, 71, 48, 12)]
panels, refs = [], []
for n, (t, id, x, y, w, h) in enumerate(LAYOUT, 1):
    panels.append({"type": t, "gridData": {"x": x, "y": y, "w": w, "h": h, "i": str(n)}, "panelIndex": str(n),
                   "embeddableConfig": {}, "panelRefName": f"panel_{n}"})
    refs.append({"name": f"panel_{n}", "type": t, "id": id})
objs.append({"type": "dashboard", "id": "artex-research-overview", "attributes": {
    "title": "ARTEX Research Overview", "description": "Target VM, container and OPNsense telemetry for the ARTEX research environment (namespace artex).",
    "panelsJSON": json.dumps(panels), "optionsJSON": json.dumps({"useMargins": True, "syncColors": False, "hidePanelTitles": False}),
    "timeRestore": True, "timeFrom": "now-24h", "timeTo": "now", "refreshInterval": {"pause": True, "value": 60000},
    "kibanaSavedObjectMeta": {"searchSourceJSON": json.dumps({"query": {"query": "", "language": "kuery"}, "filter": []})}},
    "references": refs})

if "--export" in sys.argv:
    out = sys.argv[sys.argv.index("--export") + 1]
    data = kb("/api/saved_objects/_export", {"objects": [{"type": "dashboard", "id": "artex-research-overview"}] +
              [{"type": "search", "id": o["id"]} for o in objs if o["type"] == "search"],
              "includeReferencesDeep": True, "excludeExportDetails": False}, raw=True)
    open(out, "wb").write(data if isinstance(data, bytes) else data.encode()); print("exported", out); sys.exit()

print("data view:", kb("/api/data_views/data_view", {"data_view": {"id": DV, "title": "logs-*-artex", "name": "ARTEX logs (logs-*-artex)",
      "timeFieldName": "@timestamp"}, "override": True})["data_view"]["id"])
r = kb("/api/saved_objects/_bulk_create?overwrite=true", objs)
for o in r["saved_objects"]:
    print(o["type"], o["id"], "ERROR " + json.dumps(o["error"]) if "error" in o else "ok")
