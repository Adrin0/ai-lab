"""Field-presence check for ARTEX telemetry. Usage: field_check.py <gte ISO> <lte ISO> [marker]"""
import sys
from kb import es
F=["@timestamp","host.name","container.name","container.id","source.ip","source.port","destination.ip","destination.port",
   "event.category","event.action","url.path","http.response.status_code","user_agent.original","process.executable","observer.type"]
def get(d,k):
    if isinstance(d,dict) and k in d: return d[k]
    h,_,t=k.partition(".")
    return get(d[h],t) if t and isinstance(d,dict) and h in d else None
gte,lte=sys.argv[1],sys.argv[2]; marker=sys.argv[3] if len(sys.argv)>3 else "ARTEX-P3"
DS=sys.argv[4].split(",") if len(sys.argv)>4 else ["network_traffic.http","network_traffic.flow","nginx.access","docker.container_logs","auditd_manager.auditd","system.syslog","system.auth"]
for ds in DS:
    q={"size":500,"query":{"bool":{"filter":[{"range":{"@timestamp":{"gte":gte,"lte":lte}}},{"term":{"data_stream.dataset":ds}}]}},"sort":[{"@timestamp":"asc"}]}
    r=es(f"/logs-{ds}-*/_search",q); hits=r["hits"]["hits"]
    print(f"== {ds}: {r['hits']['total']['value']} docs")
    if not hits: continue
    print("   present:", {k:sum(get(h["_source"],k) is not None for h in hits) for k in F if any(get(h["_source"],k) is not None for h in hits)}, "of", len(hits))
    m=[h["_source"] for h in hits if marker in str(h["_source"])]
    print(f"   docs containing marker: {len(m)}")
    s=(m or [hits[0]["_source"]])[0]
    print("   sample:", {k:get(s,k) for k in F if get(s,k) is not None})
