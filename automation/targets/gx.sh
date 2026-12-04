#!/bin/bash
# gx.sh — VM 150 helpers over the QEMU guest agent (hadron has no network path into the lab).
#   gx.sh push <local-file> <remote-path> [mode]   copy a file (base64 via guest exec)
#   gx.sh run  <local-script> [timeout]            run a bash script as root, print exit/out/err
VMID=${VMID:-150}
fmt() { python3 -c 'import json,sys;d=json.load(sys.stdin);print("exit",d.get("exitcode"));sys.stdout.write(d.get("out-data",""));e=d.get("err-data","");e and sys.stdout.write("--stderr--\n"+e)'; }
case "$1" in
  push) b=$(base64 -w0 "$2"); qm guest exec $VMID -- bash -c "install -d \"\$(dirname '$3')\" && echo $b | base64 -d > '$3' && chmod ${4:-644} '$3' && sha256sum '$3'" | fmt ;;
  run)  b=$(base64 -w0 "$2"); qm guest exec $VMID --timeout ${3:-300} -- bash -c "echo $b | base64 -d | bash" | fmt ;;
  *) echo "usage: $0 push|run ..." >&2; exit 2 ;;
esac
