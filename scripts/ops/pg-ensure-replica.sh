#!/bin/bash
# If one Postgres guest is writable and the other is not streaming, rebuild
# the other guest as the replica. Run on prox1. Does not promote.
set -euo pipefail

LOG="${LOG:-/var/log/pg-ensure-replica.log}"
LOCK=/run/pg-ensure-replica.lock

log() { echo "$(date -u '+%Y-%m-%dT%H:%M:%SZ') $*" | tee -a "$LOG"; }

exec 9>"$LOCK"
if ! flock -n 9; then
  log "SKIP already running"
  exit 0
fi

if [[ -f /etc/patch-cadence/HOLD ]]; then
  log "SKIP patch-cadence HOLD is set"
  exit 0
fi
if pgrep -f '/usr/local/sbin/patch-cadence.sh postgres-' >/dev/null 2>&1; then
  log "SKIP patch-cadence postgres window is running"
  exit 0
fi

guest_node() {
  local id="$1"
  pvesh get /cluster/resources --type vm --output-format json \
    | python3 -c 'import json,sys
want=int(sys.argv[1])
for r in json.load(sys.stdin):
    if r.get("type")=="lxc" and int(r.get("vmid",-1))==want:
        print(r.get("node",""))
        break
' "$id"
}

sql() {
  local node="$1" id="$2" q="$3"
  ssh -n -o BatchMode=yes -o ConnectTimeout=8 "$node" \
    "pct exec $id -- su - postgres -c \"psql -tAc \\\"$q\\\"\"" \
    | python3 -c 'import sys,re
s=re.sub(r"\x1b\[[0-9;]*[A-Za-z]","",sys.stdin.read())
lines=[ln.strip() for ln in s.splitlines() if ln.strip() in ("t","f") or ln.strip().replace(".","").isdigit() or ln.strip() in ("streaming","catchup","startup","stopping","backup")]
print(lines[-1] if lines else "")'
}

N131="$(guest_node 131)"
N151="$(guest_node 151)"
R131="$(sql "$N131" 131 "SELECT pg_is_in_recovery();" || true)"
R151="$(sql "$N151" 151 "SELECT pg_is_in_recovery();" || true)"

if [[ "$R131" == "f" && "$R151" == "t" ]]; then
  P_NODE="$N131"; P_ID=131; P_IP=10.92.3.21
  R_NODE="$N151"; R_ID=151; R_IP=10.92.3.31
elif [[ "$R151" == "f" && "$R131" == "t" ]]; then
  P_NODE="$N151"; P_ID=151; P_IP=10.92.3.31
  R_NODE="$N131"; R_ID=131; R_IP=10.92.3.21
elif [[ "$R131" == "f" && "$R151" == "f" ]]; then
  log "ABORT both nodes report primary"
  exit 1
else
  log "SKIP roles not ready CT131=${R131:-down} CT151=${R151:-down}"
  exit 0
fi

STATE="$(ssh -n -o BatchMode=yes "$P_NODE" \
  "pct exec $P_ID -- su - postgres -c \"psql -tAc \\\"SELECT state FROM pg_stat_replication WHERE client_addr='${R_IP}';\\\"\"" \
  | awk '/^(streaming|catchup|startup|stopping|backup)$/{v=$1} END{print v}')"

if [[ "$STATE" == "streaming" ]]; then
  log "OK replica CT${R_ID} streaming from CT${P_ID}"
  exit 0
fi

log "REBUILD replica CT${R_ID} from CT${P_ID} state=${STATE:-none}"
SLOT="replica_${R_ID}"

PASS=""
for spec in "$R_NODE $R_ID" "$P_NODE $P_ID"; do
  set -- $spec
  scp -q -o BatchMode=yes /usr/local/sbin/pg-repl-pass.py "$1:/root/pg-repl-pass.py"
  ssh -n -o BatchMode=yes "$1" "pct push $2 /root/pg-repl-pass.py /root/pg-repl-pass.py && pct exec $2 -- bash -c 'python3 /root/pg-repl-pass.py > /root/repl.pass && chmod 600 /root/repl.pass'" >/dev/null || continue
  ssh -n -o BatchMode=yes "$1" "pct pull $2 /root/repl.pass /root/pg-ensure.pass && chmod 600 /root/pg-ensure.pass" >/dev/null || continue
  PASS="$(ssh -n -o BatchMode=yes "$1" "cat /root/pg-ensure.pass; rm -f /root/pg-ensure.pass")"
  ssh -n -o BatchMode=yes "$1" "pct exec $2 -- rm -f /root/repl.pass" >/dev/null || true
  [[ -n "$PASS" ]] && break
done
if [[ -z "$PASS" ]]; then
  log "ABORT replicator password missing"
  exit 1
fi

ssh -n -o BatchMode=yes "$R_NODE" "pct exec $R_ID -- systemctl stop postgresql" || true
ACTIVE="$(sql "$P_NODE" "$P_ID" "SELECT active FROM pg_replication_slots WHERE slot_name='${SLOT}';" || true)"
if [[ "$ACTIVE" == "t" ]]; then
  log "ABORT slot ${SLOT} still active"
  exit 1
fi
if [[ "$ACTIVE" == "f" ]]; then
  ssh -n -o BatchMode=yes "$P_NODE" "pct exec $P_ID -- su - postgres -c \"psql -c \\\"SELECT pg_drop_replication_slot('${SLOT}');\\\"\"" >/dev/null
fi

printf '%s' "$PASS" | ssh -o BatchMode=yes "$R_NODE" "pct exec $R_ID -- tee /root/repl.pass >/dev/null"
unset PASS

ssh -o BatchMode=yes "$R_NODE" "pct exec $R_ID -- bash -c 'set -euo pipefail
chmod 600 /root/repl.pass
rm -rf /var/lib/postgresql/17/main
install -d -o postgres -g postgres -m 700 /var/lib/postgresql/17/main
export PGPASSWORD=\$(cat /root/repl.pass)
sudo -u postgres -E pg_basebackup -h ${P_IP} -U replicator -D /var/lib/postgresql/17/main -R -X stream -C -S ${SLOT}
python3 - <<\"PY\"
import pathlib
pw = pathlib.Path(\"/root/repl.pass\").read_text().strip()
p = pathlib.Path(\"/var/lib/postgresql/17/main/postgresql.auto.conf\")
t = p.read_text() if p.exists() else \"\"
if pw and \"password=\" not in t and \"host=\" in t:
    p.write_text(t.replace(\"host=\", \"password=%s host=\" % pw.replace(chr(39), chr(39)*2), 1))
PY
rm -f /root/repl.pass
chown -R postgres:postgres /var/lib/postgresql/17/main
systemctl start postgresql
'"

for i in $(seq 1 40); do
  STATE="$(ssh -n -o BatchMode=yes "$P_NODE" \
    "pct exec $P_ID -- su - postgres -c \"psql -tAc \\\"SELECT state FROM pg_stat_replication WHERE client_addr='${R_IP}';\\\"\"" \
    | awk '/^(streaming|catchup|startup|stopping|backup)$/{v=$1} END{print v}')"
  if [[ "$STATE" == "streaming" ]]; then
    log "SUCCESS CT${R_ID} streaming"
    exit 0
  fi
  sleep 3
done

log "ABORT CT${R_ID} did not stream after rebuild"
exit 1
