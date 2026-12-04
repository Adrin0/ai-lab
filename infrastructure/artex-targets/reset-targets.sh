#!/bin/bash
# Restore every target to its initial state: remove containers AND volumes, start fresh, initialise DBs, health-check.
# Usage (on VM 150): sudo /opt/targets/reset-targets.sh
set -euo pipefail
cd /opt/targets
docker compose down -v --remove-orphans
docker compose up -d
IP=10.10.50.10
wait_http() { for i in $(seq 1 60); do curl -fs -o /dev/null -m 3 "$1" && return 0; sleep 2; done; echo "TIMEOUT $1"; return 1; }
wait_http http://$IP:3000/
wait_http http://$IP:8082/
wait_http http://$IP:5001/
wait_http http://$IP:5002/
curl -fs -m 10 http://$IP:5001/createdb >/dev/null && echo "vampi-vulnerable: createdb ok"
curl -fs -m 10 http://$IP:5002/createdb >/dev/null && echo "vampi-secure: createdb ok"
wait_http http://$IP:8081/login.php
# DVWA: Setup -> Create / Reset Database (needs the page's CSRF token and session cookie)
J=$(mktemp); T=""
for i in $(seq 1 30); do
  T=$(curl -fs -m 5 -c "$J" -b "$J" http://$IP:8081/setup.php | grep -oP "name='user_token' value='\K[0-9a-f]+" || true)
  [ -n "$T" ] && break; sleep 2
done
curl -s -o /dev/null -m 20 -c "$J" -b "$J" --data-urlencode "create_db=Create / Reset Database" --data-urlencode "user_token=$T" http://$IP:8081/setup.php
set -a; . ./.env; set +a
N=$(docker exec -e MYSQL_PWD="$DVWA_DB_PASSWORD" dvwa-db mariadb -udvwa dvwa -N -e 'select count(*) from users' 2>/dev/null || echo 0)
[ "$N" -gt 0 ] && echo "dvwa: database created ($N users)" || { echo "dvwa: database setup FAILED"; exit 1; }
rm -f "$J"
docker compose ps --format 'table {{.Name}}\t{{.Status}}\t{{.Ports}}'
