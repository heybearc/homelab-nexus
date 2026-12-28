#!/bin/bash
# Negative fixtures for the Debian 13 browser probe matrix.
# Does not launch Chromium and does not contact CT115.
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/../../.." && pwd)
PROBE="$ROOT/ansible/playbooks/tests/qa01-debian13-browser-probe.sh"
WORKDIR=$(mktemp -d /tmp/qa01-probe-fixture-XXXXXX)
PASS=0
FAIL=0
ok() { echo "PASS: $1"; PASS=$((PASS + 1)); }
bad() { echo "FAIL: $1"; FAIL=$((FAIL + 1)); }
cleanup() { rm -rf "$WORKDIR"; }
trap cleanup EXIT

# Skipped install rows must fail validation.
SKIPDIR="$WORKDIR/skip"
mkdir -p "$SKIPDIR"
cat > "$SKIPDIR/results.tsv" <<'EOF'
node	playwright	chromium	launch	assert	ms	detail
20.20.2	1.57.0	SKIP	SKIP	SKIP	0	npm_install_fail
20.20.2	1.65.1	OK	OK	OK	10	/tmp/chrome
26.15.1	1.57.0	OK	OK	OK	10	/tmp/chrome
26.15.1	1.65.1	OK	OK	OK	10	/tmp/chrome
EOF
set +e
QA_PROBE_ROOT="$SKIPDIR" QA_PROBE_NODES="20.20.2 26.15.1" QA_PROBE_VERSIONS="1.57.0 1.65.1" \
  bash "$PROBE" --validate-only > "$WORKDIR/skip.out" 2>&1
SKIP_RC=$?
set -e
if [ "$SKIP_RC" -ne 0 ] && grep -q "SKIP row" "$WORKDIR/skip.out"; then
  ok "skipped install row fails the probe"
else
  bad "skipped install row fails the probe rc=$SKIP_RC out=$(cat "$WORKDIR/skip.out")"
fi

# Missing pair must fail validation.
MISSDIR="$WORKDIR/missing"
mkdir -p "$MISSDIR"
cat > "$MISSDIR/results.tsv" <<'EOF'
node	playwright	chromium	launch	assert	ms	detail
20.20.2	1.57.0	OK	OK	OK	10	/tmp/chrome
20.20.2	1.65.1	OK	OK	OK	10	/tmp/chrome
26.15.1	1.57.0	OK	OK	OK	10	/tmp/chrome
EOF
set +e
QA_PROBE_ROOT="$MISSDIR" QA_PROBE_NODES="20.20.2 26.15.1" QA_PROBE_VERSIONS="1.57.0 1.65.1" \
  bash "$PROBE" --validate-only > "$WORKDIR/missing.out" 2>&1
MISS_RC=$?
set -e
if [ "$MISS_RC" -ne 0 ] && grep -q "MISSING row" "$WORKDIR/missing.out"; then
  ok "missing matrix row fails the probe"
else
  bad "missing matrix row fails the probe rc=$MISS_RC"
fi

# Duplicate pair must fail validation.
DUPDIR="$WORKDIR/dup"
mkdir -p "$DUPDIR"
cat > "$DUPDIR/results.tsv" <<'EOF'
node	playwright	chromium	launch	assert	ms	detail
20.20.2	1.57.0	OK	OK	OK	10	/tmp/chrome
20.20.2	1.57.0	OK	OK	OK	11	/tmp/chrome
20.20.2	1.65.1	OK	OK	OK	10	/tmp/chrome
26.15.1	1.57.0	OK	OK	OK	10	/tmp/chrome
26.15.1	1.65.1	OK	OK	OK	10	/tmp/chrome
EOF
set +e
QA_PROBE_ROOT="$DUPDIR" QA_PROBE_NODES="20.20.2 26.15.1" QA_PROBE_VERSIONS="1.57.0 1.65.1" \
  bash "$PROBE" --validate-only > "$WORKDIR/dup.out" 2>&1
DUP_RC=$?
set -e
if [ "$DUP_RC" -ne 0 ] && grep -q "DUPLICATE row" "$WORKDIR/dup.out"; then
  ok "duplicate matrix row fails the probe"
else
  bad "duplicate matrix row fails the probe rc=$DUP_RC"
fi

# Live skipped install: npm failure must exit nonzero.
LIVE="$WORKDIR/live"
mkdir -p "$LIVE/bin" "$LIVE/node-v20.20.2/bin" "$LIVE/node-v26.15.1/bin"
for n in 20.20.2 26.15.1; do
  cat > "$LIVE/node-v${n}/bin/node" <<EOF
#!/bin/bash
echo v${n}
EOF
  chmod +x "$LIVE/node-v${n}/bin/node"
done
cat > "$LIVE/bin/npm" <<'EOF'
#!/bin/bash
exit 1
EOF
cat > "$LIVE/bin/npx" <<'EOF'
#!/bin/bash
exit 1
EOF
chmod +x "$LIVE/bin/npm" "$LIVE/bin/npx"
set +e
PATH="$LIVE/bin:$PATH" QA_PROBE_ROOT="$LIVE" QA_PROBE_NODES="20.20.2" QA_PROBE_VERSIONS="1.57.0" \
  QA_PROBE_NPM_TIMEOUT_SEC=5 QA_PROBE_INSTALL_TIMEOUT_SEC=5 QA_PROBE_SKIP_APT=1 \
  bash "$PROBE" > "$WORKDIR/live.out" 2>&1
LIVE_RC=$?
set -e
if [ "$LIVE_RC" -ne 0 ] && grep -q "npm_install_fail" "$WORKDIR/live.out"; then
  ok "live skipped npm install fails the probe"
else
  bad "live skipped npm install fails the probe rc=$LIVE_RC out=$(cat "$WORKDIR/live.out")"
fi

# Complete successful matrix passes validation.
OKDIR="$WORKDIR/ok"
mkdir -p "$OKDIR"
cat > "$OKDIR/results.tsv" <<'EOF'
node	playwright	chromium	launch	assert	ms	detail
20.20.2	1.57.0	OK	OK	OK	10	/tmp/chrome
20.20.2	1.65.1	OK	OK	OK	10	/tmp/chrome
26.15.1	1.57.0	OK	OK	OK	10	/tmp/chrome
26.15.1	1.65.1	OK	OK	OK	10	/tmp/chrome
EOF
if QA_PROBE_ROOT="$OKDIR" QA_PROBE_NODES="20.20.2 26.15.1" QA_PROBE_VERSIONS="1.57.0 1.65.1" \
  bash "$PROBE" --validate-only > "$WORKDIR/ok.out" 2>&1; then
  ok "complete successful matrix passes validation"
else
  bad "complete successful matrix passes validation: $(cat "$WORKDIR/ok.out")"
fi

echo "RESULT pass=$PASS fail=$FAIL"
[ "$FAIL" -eq 0 ]
