#!/bin/bash
# Isolated Playwright/Chromium probe for INF-QA-001.
# Run inside a disposable Debian 13 guest. Never contacts CT115, qa-01 gates,
# DevAscent, mail, or production URLs. Uses only a local synthetic page.
#
# Every expected Node/Playwright pair must produce a version-matched headless
# launch and synthetic-page assertion. Skip, missing, duplicate, or failed rows
# make the probe exit nonzero.
#
# Usage:
#   qa01-debian13-browser-probe.sh
#   qa01-debian13-browser-probe.sh --validate-only
# Env:
#   QA_PROBE_ROOT                 work directory (default /tmp/inf-qa-001-pw)
#   QA_PROBE_TIMEOUT_SEC          per-launch bound (default 30)
#   QA_PROBE_NPM_TIMEOUT_SEC      npm install bound (default 180)
#   QA_PROBE_INSTALL_TIMEOUT_SEC  Chromium install bound (default 180)
#   QA_PROBE_NODES                optional node version list
#   QA_PROBE_VERSIONS             optional Playwright version list

set -euo pipefail

QA_PROBE_ROOT=${QA_PROBE_ROOT:-/tmp/inf-qa-001-pw}
QA_PROBE_TIMEOUT_SEC=${QA_PROBE_TIMEOUT_SEC:-30}
QA_PROBE_NPM_TIMEOUT_SEC=${QA_PROBE_NPM_TIMEOUT_SEC:-180}
QA_PROBE_INSTALL_TIMEOUT_SEC=${QA_PROBE_INSTALL_TIMEOUT_SEC:-180}
RESULT_LOG=${QA_PROBE_ROOT}/results.tsv
SUMMARY=${QA_PROBE_ROOT}/summary.txt

VERSIONS=${QA_PROBE_VERSIONS:-"1.57.0 1.58.1 1.58.2 1.60.0 1.62.0 1.64.1 1.65.1 1.66.1"}
NODES=${QA_PROBE_NODES:-"20.20.2 26.15.1"}

PASS=0
FAIL=0
SKIP=0

need_cmd() {
  command -v "$1" >/dev/null 2>&1 || {
    echo "HARD FAIL: missing $1" >&2
    exit 1
  }
}

record_row() {
  local node_ver=$1 pw_ver=$2 chromium=$3 launch=$4 assert=$5 ms=$6 detail=$7
  echo -e "${node_ver}\t${pw_ver}\t${chromium}\t${launch}\t${assert}\t${ms}\t${detail}" >> "$RESULT_LOG"
}

validate_matrix() {
  local expected=0
  local seen=""
  local node_ver pw_ver chromium launch assert detail
  local missing=0 duplicate=0 bad=0
  PASS=0
  FAIL=0
  SKIP=0

  for node_ver in $NODES; do
    for pw_ver in $VERSIONS; do
      expected=$((expected + 1))
    done
  done

  if [ ! -f "$RESULT_LOG" ]; then
    echo "HARD FAIL: missing results $RESULT_LOG" >&2
    return 1
  fi

  while IFS=$'\t' read -r node_ver pw_ver chromium launch assert _ms detail; do
    [ "$node_ver" = "node" ] && continue
    [ -z "${node_ver:-}" ] && continue
    key="${node_ver}|${pw_ver}"
    case " $seen " in
      *" $key "*)
        echo "DUPLICATE row node=$node_ver playwright=$pw_ver"
        duplicate=$((duplicate + 1))
        ;;
    esac
    seen="$seen $key"
    if [ "$chromium" = "SKIP" ] || [ "$launch" = "SKIP" ] || [ "$assert" = "SKIP" ]; then
      echo "SKIP row node=$node_ver playwright=$pw_ver detail=$detail"
      SKIP=$((SKIP + 1))
      bad=$((bad + 1))
      continue
    fi
    if [ "$chromium" = "OK" ] && [ "$launch" = "OK" ] && [ "$assert" = "OK" ]; then
      PASS=$((PASS + 1))
    else
      echo "FAIL row node=$node_ver playwright=$pw_ver chromium=$chromium launch=$launch assert=$assert detail=$detail"
      FAIL=$((FAIL + 1))
      bad=$((bad + 1))
    fi
  done < "$RESULT_LOG"

  for node_ver in $NODES; do
    for pw_ver in $VERSIONS; do
      key="${node_ver}|${pw_ver}"
      case " $seen " in
        *" $key "*) ;;
        *)
          echo "MISSING row node=$node_ver playwright=$pw_ver"
          missing=$((missing + 1))
          ;;
      esac
    done
  done

  {
    echo "HOST=$(hostname)"
    echo "OS=$(. /etc/os-release 2>/dev/null; echo "${PRETTY_NAME:-unknown}")"
    echo "PASS=$PASS"
    echo "FAIL=$FAIL"
    echo "SKIP=$SKIP"
    echo "MISSING=$missing"
    echo "DUPLICATE=$duplicate"
    echo "EXPECTED=$expected"
    echo "VERSIONS=$VERSIONS"
    echo "NODES=$NODES"
  } | tee "$SUMMARY"

  echo "RESULT pass=$PASS fail=$FAIL skip=$SKIP missing=$missing duplicate=$duplicate expected=$expected"
  if [ "$PASS" -eq "$expected" ] && [ "$FAIL" -eq 0 ] && [ "$SKIP" -eq 0 ] && [ "$missing" -eq 0 ] && [ "$duplicate" -eq 0 ]; then
    return 0
  fi
  return 1
}

install_node() {
  local version=$1
  local dest="$QA_PROBE_ROOT/node-v${version}"
  if [ -x "$dest/bin/node" ] && "$dest/bin/node" -v >/dev/null 2>&1; then
    echo "NODE_CACHED $version"
    return 0
  fi
  local tar="node-v${version}-linux-x64.tar.xz"
  timeout 120 curl -fsSL --max-time 120 -o "$QA_PROBE_ROOT/$tar" "https://nodejs.org/dist/v${version}/${tar}"
  mkdir -p "$dest"
  tar -xJf "$QA_PROBE_ROOT/$tar" -C "$dest" --strip-components=1
  if ! "$dest/bin/node" -v >/dev/null 2>&1; then
    echo "HARD FAIL: Node $version cannot start" >&2
    "$dest/bin/node" -v || true
    exit 1
  fi
  echo "NODE_INSTALLED $version $($dest/bin/node -v)"
}

run_one() {
  local node_ver=$1
  local pw_ver=$2
  local prefix="$QA_PROBE_ROOT/node-v${node_ver}"
  local dir="$QA_PROBE_ROOT/n${node_ver}-pw-${pw_ver}"
  local start end elapsed installed chrome_path rc
  mkdir -p "$dir"
  export PATH="$prefix/bin:$PATH"
  cd "$dir"
  if [ ! -f package.json ]; then
    if ! timeout 30 npm init -y >/dev/null; then
      record_row "$node_ver" "$pw_ver" FAIL FAIL FAIL 0 npm_install_fail
      echo "FAIL node=$node_ver playwright=$pw_ver npm_install_fail"
      return 0
    fi
  fi
  if ! timeout "$QA_PROBE_NPM_TIMEOUT_SEC" npm install --no-fund --no-audit --silent "playwright@${pw_ver}"; then
    record_row "$node_ver" "$pw_ver" FAIL FAIL FAIL 0 npm_install_fail
    echo "FAIL node=$node_ver playwright=$pw_ver npm_install_fail"
    return 0
  fi
  installed=$(node -p "require('./node_modules/playwright/package.json').version")
  if [ "$installed" != "$pw_ver" ]; then
    record_row "$node_ver" "$pw_ver" FAIL FAIL FAIL 0 "version_mismatch:$installed"
    echo "FAIL node=$node_ver playwright=$pw_ver installed=$installed"
    return 0
  fi
  if ! timeout "$QA_PROBE_INSTALL_TIMEOUT_SEC" npx playwright install --with-deps chromium; then
    record_row "$node_ver" "$pw_ver" FAIL FAIL FAIL 0 chromium_install_fail
    echo "FAIL node=$node_ver playwright=$pw_ver chromium_install_fail"
    return 0
  fi
  chrome_path=$(node -e "const {chromium}=require('playwright'); console.log(chromium.executablePath())")
  start=$(date +%s%3N)
  set +e
  timeout "$QA_PROBE_TIMEOUT_SEC" node <<'NODE'
const { chromium } = require('playwright');
(async () => {
  const browser = await chromium.launch({ headless: true, timeout: 20000 });
  const page = await browser.newPage();
  page.setDefaultTimeout(10000);
  await page.setContent('<!doctype html><html><body><h1 id="probe">inf-qa-001-synthetic</h1></body></html>');
  const text = await page.textContent('#probe');
  await browser.close();
  if (text !== 'inf-qa-001-synthetic') {
    console.error('ASSERT_FAIL', text);
    process.exit(2);
  }
  console.log('ASSERT_OK');
})().catch((err) => {
  console.error(err && err.stack ? err.stack : err);
  process.exit(1);
});
NODE
  rc=$?
  set -e
  end=$(date +%s%3N)
  elapsed=$((end - start))
  if [ "$rc" -eq 0 ]; then
    record_row "$node_ver" "$pw_ver" OK OK OK "$elapsed" "$chrome_path"
    echo "PASS node=$node_ver playwright=$pw_ver chromium=$chrome_path ms=$elapsed"
  else
    record_row "$node_ver" "$pw_ver" OK FAIL FAIL "$elapsed" "launch_rc=$rc"
    echo "FAIL node=$node_ver playwright=$pw_ver launch_rc=$rc ms=$elapsed"
  fi
}

if [ "${1:-}" = "--validate-only" ]; then
  mkdir -p "$QA_PROBE_ROOT"
  validate_matrix
  exit $?
fi

need_cmd curl
need_cmd tar
need_cmd timeout

mkdir -p "$QA_PROBE_ROOT"
: > "$RESULT_LOG"
echo -e "node\tplaywright\tchromium\tlaunch\tassert\tms\tdetail" >> "$RESULT_LOG"

echo "HOST=$(hostname)"
echo "OS=$(. /etc/os-release; echo "$PRETTY_NAME")"
echo "ARCH=$(uname -m)"
echo "PROBE_ROOT=$QA_PROBE_ROOT"
echo "TIMEOUT_SEC=$QA_PROBE_TIMEOUT_SEC"
echo "NPM_TIMEOUT_SEC=$QA_PROBE_NPM_TIMEOUT_SEC"
echo "INSTALL_TIMEOUT_SEC=$QA_PROBE_INSTALL_TIMEOUT_SEC"

if [ "${QA_PROBE_SKIP_APT:-0}" != "1" ] && command -v apt-get >/dev/null 2>&1; then
  export DEBIAN_FRONTEND=noninteractive
  timeout 180 apt-get install -y -qq libatomic1 >/dev/null
fi

for n in $NODES; do
  install_node "$n"
done

export PATH="$QA_PROBE_ROOT/node-v${NODES%% *}/bin:$PATH"
if ! command -v node >/dev/null 2>&1; then
  echo "HARD FAIL: Node helper missing" >&2
  exit 1
fi

for n in $NODES; do
  for v in $VERSIONS; do
    run_one "$n" "$v"
  done
done

validate_matrix
