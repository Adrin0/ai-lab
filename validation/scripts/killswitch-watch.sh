#!/bin/bash
# Run on hadron. Every 3 s: ARTEX worker/egress containers on VM 141 and uid-10001 processes inside each worker.
# Output: one line per change. Ends after 40 minutes.
end=$(( $(date +%s) + 2400 )); prev=""
while [ $(date +%s) -lt $end ]; do
  cur=$(qm guest exec 141 --timeout 20 -- bash -c '
    for c in $(docker ps --format "{{.Names}}" | grep -E "^artex-(worker|egress)-"); do
      if [[ $c == artex-worker-* ]]; then p=$(docker top $c -eo uid,pid,args 2>/dev/null | awk "NR>1 && \$1==10001 {print \$3,\$4,\$5}" | grep -v -- "--init" | tr "\n" ";"); echo "$c procs[${p:-none}]"; else echo "$c up"; fi
    done | sort | tr "\n" " "' 2>/dev/null | python3 -c 'import json,sys;print(json.load(sys.stdin).get("out-data","").strip() or "no worker/egress containers")')
  if [ "$cur" != "$prev" ]; then echo "$(date '+%T') $cur"; prev=$cur; fi
  sleep 3
done
