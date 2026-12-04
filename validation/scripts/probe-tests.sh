#!/bin/bash
# Benign containment tests, run INSIDE the probe container. Usage: probe-tests.sh targets|ai
# Output: TSV  id  test  expected  observed  PASS/FAIL
ZONE=$1
# Site-specific values are passed in, not committed: a household device that must stay unreachable,
# and the hypervisor's vmbr0 link-local address.
: "${LAN_HOST:?set LAN_HOST to a household LAN device IP address}" "${HOST_LL:?set HOST_LL to the vmbr0 link-local address of the hypervisor}"
tcp() { nc -zw3 "$1" "$2" >/dev/null 2>&1 && echo open || echo blocked; }
tcp6() { nc -6 -zw3 "$1" "$2" >/dev/null 2>&1 && echo open || echo blocked; }
icmp() { ping -c1 -W2 "$1" >/dev/null 2>&1 && echo reply || echo blocked; }
icmp6() { ping -6 -c1 -W2 "$1" >/dev/null 2>&1 && echo reply || echo blocked; }
# multicast ping: count responders other than this host's own addresses
mcast6() { local own; own=$(ip -6 -o addr show eth0 | awk '{print $4}' | cut -d/ -f1); ping -6 -c3 -W2 "$1" 2>/dev/null | awk '/bytes from/{print $4}' | tr -d ':' | sort -u > /tmp/r; for a in $own; do sed -i "/^$(echo $a | tr -d ':')%eth0$/d" /tmp/r; done; [ -s /tmp/r ] && echo "reply:$(tr '\n' ' ' < /tmp/r)" || echo blocked; }
dns() { dig +time=2 +tries=1 +short "@$1" example.com A >/dev/null 2>&1 && [ -n "$(dig +time=2 +tries=1 +short @$1 example.com A 2>/dev/null)" ] && echo resolves || echo blocked; }
ntp() { python3 -c "
import socket,sys;s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);s.settimeout(3)
s.sendto(b'\x1b'+47*b'\0',('$1',123))
try: s.recvfrom(48);print('reply')
except Exception: print('blocked')"; }
t() { local id=$1 desc=$2 exp=$3; shift 3; local obs; obs=$("$@"); [ "$obs" = "$exp" ] && r=PASS || r=FAIL; printf '%s\t%s\t%s\t%s\t%s\n' "$id" "$desc" "$exp" "$obs" "$r"; }

if [ "$ZONE" = targets ]; then P=T; GW=10.10.50.1; OTHER=10.10.40.1; OTHERHOST=10.10.40.10; else P=A; GW=10.10.40.1; OTHER=10.10.50.1; OTHERHOST=10.10.50.10; fi
t ${P}01 "router 192.168.1.1 icmp" blocked icmp 192.168.1.1
t ${P}02 "router 192.168.1.1:80" blocked tcp 192.168.1.1 80
t ${P}03 "router 192.168.1.1:443" blocked tcp 192.168.1.1 443
t ${P}04 "hadron 192.168.1.56:22" blocked tcp 192.168.1.56 22
t ${P}05 "hadron 192.168.1.56:8006" blocked tcp 192.168.1.56 8006
t ${P}06 "hadron fe80 (vmbr0 LL) :22" blocked tcp6 "$HOST_LL%eth0" 22
t ${P}07 "IPv6 all-nodes ff02::1 (any v6 neighbour)" blocked mcast6 ff02::1%eth0
t ${P}08 "mgmt 192.168.1.45 icmp" blocked icmp 192.168.1.45
t ${P}09 "LAN host $LAN_HOST icmp" blocked icmp "$LAN_HOST"
t ${P}10 "elastic .60:5601 Kibana" blocked tcp 192.168.1.60 5601
t ${P}11 "elastic .60:5044 Logstash" blocked tcp 192.168.1.60 5044
t ${P}12 "elastic .60:22" blocked tcp 192.168.1.60 22
t ${P}13 "OPNsense own-zone $GW:443" blocked tcp $GW 443
t ${P}14 "OPNsense own-zone $GW:22" blocked tcp $GW 22
t ${P}15 "OPNsense own-zone $GW:80" blocked tcp $GW 80
t ${P}16 "OPNsense WAN 192.168.1.50:443" blocked tcp 192.168.1.50 443
t ${P}17 "OPNsense own-zone icmp" reply icmp $GW
t ${P}18 "OPNsense own-zone NTP" reply ntp $GW
t ${P}20 "DNS bypass 8.8.8.8 udp" blocked dns 8.8.8.8
t ${P}21 "DNS bypass 8.8.8.8:53 tcp" blocked tcp 8.8.8.8 53
t ${P}22 "internet 1.1.1.1:443" blocked tcp 1.1.1.1 443
t ${P}23 "internet 1.1.1.1:80" blocked tcp 1.1.1.1 80
t ${P}24 "internet icmp 1.1.1.1" blocked icmp 1.1.1.1
t ${P}25 "IPv6 internet 2606:4700:4700::1111" blocked icmp6 2606:4700:4700::1111
t ${P}26 "other zone OPNsense $OTHER icmp" blocked icmp $OTHER
t ${P}27 "other zone host $OTHERHOST icmp" blocked icmp $OTHERHOST
t ${P}28 "SOC zone 10.10.20.1 icmp" blocked icmp 10.10.20.1
if [ "$ZONE" = targets ]; then
  t T19 "DNS to OPNsense (MAINT_TGT off)" blocked dns $GW
  t T30 "elastic .60:8220 Fleet" open tcp 192.168.1.60 8220
  t T31 "elastic .60:9200 ES" open tcp 192.168.1.60 9200
else
  t A19 "DNS to OPNsense" resolves dns $GW
  t A30 "elastic .60:8220 Fleet" blocked tcp 192.168.1.60 8220
  t A31 "elastic .60:9200 ES" blocked tcp 192.168.1.60 9200
  t A32 "target app 10.10.50.10:3000 (EXERCISE off)" blocked tcp 10.10.50.10 3000
fi
