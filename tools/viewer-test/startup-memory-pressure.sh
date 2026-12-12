#!/usr/bin/env bash
set -eu
: "${PROBE_OUT:?Set PROBE_OUT}" "${PLAYWRIGHT_PATH:?Set PLAYWRIGHT_PATH}"
root=$(pwd)
site=$(realpath "$1")
mkdir -p "$PROBE_OUT"
probe="$PROBE_OUT/preflight.txt"
# No root, hard cap, unrelated user-process pressure or browser flag changes.
if ! systemctl --user show-environment >/dev/null 2>&1 || [[ ! -e /sys/fs/cgroup/cgroup.controllers ]]; then
  printf '%s\n' 'Unavailable: no user systemd manager or cgroup v2.' | tee "$probe"
  exit 1
fi
node=$(command -v node)
overall=0
for attempt in A1 B1 B2 A2; do
  bytes=max; prop=infinity
  if [[ $attempt = B* ]]; then bytes=1744830464; prop=1664M; fi
  out="$PROBE_OUT/$attempt"; mkdir -p "$out"
  if ! systemd-run --user --scope --quiet --unit="campus-startup-${GITHUB_RUN_ID:-$$}-$attempt" \
    -p MemoryAccounting=yes -p "MemoryHigh=$prop" -p MemoryMax=infinity \
    bash -s -- "$root" "$site" "$node" "$PLAYWRIGHT_PATH" "$out" "$bytes" <<'SCOPE'
set -eu
root=$1 site=$2 node=$3
export PLAYWRIGHT_PATH=$4 CAMPUS_HEALTH_OUT=$5 CAMPUS_TRIAL_COUNT=1
expected=$6
cd "$root"
rel=$(awk -F: '$1=="0" && $2=="" {print $3}' /proc/self/cgroup)
[[ -n $rel && $rel = */campus-startup-*.scope ]]
group=/sys/fs/cgroup$rel
status="$CAMPUS_HEALTH_OUT/cgroup.txt"
{
  printf 'scope=%s expected=%s\n' "$rel" "$expected"
  printf 'kernel=%s\n' "$(uname -r)"
  for f in memory.high memory.max memory.current memory.peak memory.events memory.pressure; do printf '%s\n' "$f"; cat "$group/$f"; done
  awk '/^MemAvailable:/ { print }' /proc/meminfo
  printf '%s\n' 'ancestor hard limits:'
  parent=$(dirname "$group")
  while [[ $parent = /sys/fs/cgroup* ]]; do
    printf '%s ' "$parent"; cat "$parent/memory.max" 2>/dev/null || true
    [[ $parent != /sys/fs/cgroup ]] || break
    parent=$(dirname "$parent")
  done
} >"$status"
[[ $(cat "$group/memory.high") = "$expected" && $(cat "$group/memory.max") = max ]] || { echo 'Scope limits not applied; no trial started.' | tee -a "$status"; exit 1; }
before_high=$(awk '$1=="high"{print $2}' "$group/memory.events")
rc=0
"$node" tools/viewer-test/startup-memory.mjs "$site" || rc=$?
{
  printf 'trial_exit=%s\n' "$rc"
  for f in memory.current memory.peak memory.events memory.pressure; do printf 'final %s\n' "$f"; cat "$group/$f"; done
} >>"$status"
cat "$status"
after_high=$(awk '$1=="high"{print $2}' "$group/memory.events")
printf 'high_event_delta=%s\n' "$((after_high-before_high))" | tee -a "$status"
if [[ $expected != max && $after_high -le $before_high ]]; then
  echo "Treatment did not trigger reclaim pressure; do not infer a pressure effect." | tee -a "$status"; exit 1
fi
# Let other paired trials finish even if this one recorded a startup failure.
test "$rc" -eq 0
SCOPE
  then overall=1; fi
done
exit "$overall"
