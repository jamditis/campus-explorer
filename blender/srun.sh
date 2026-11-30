# Subset render launcher for the main file: `source blender/srun.sh`, then
#   srun CULL CAM NAME FILE DIR [CHAIN]
# CULL = xmin,xmax,ymin,ymax (as subrend212/subrend234 read it); CAM = cx,cy,cz,tx,ty,tz,fov; FILE relative to the
# montclair-state folder; the render goes to renders/DIR/<date>_NAME.jpg. Returns non-zero unless Blender exits 0 and
# writes it. Env: SUBR (render script), SAMP, PCT, GATE (MB free before start), WDM (watchdog MB).
# Waits until no Blender process renders or exports and GATE MB are free. The gate reads each Blender process's own
# arguments (pgrep -x blender, /proc/<pid>/cmdline), so a shell or agent tool whose command text names a render script
# never holds it.
blender_busy() {  # any Blender process whose own arguments match $1 (an extended regex)
  local p
  for p in $(pgrep -x blender); do
    tr '\0' ' ' < /proc/$p/cmdline 2>/dev/null | grep -qE "$1" && return 0
  done
  return 1
}
mem_free_mb() { awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo; }
srun() {
  cd /workspace/nj-scenes/montclair-state || return 1
  until ! blender_busy 'export_web\.py|subrend|cutrend|render' && [ "$(mem_free_mb)" -ge "${GATE:-4000}" ]; do sleep 2; done
  local T; T=$(date +%Y%m%d-%H%M); echo "$(date +%T) $3 $(mem_free_mb)"
  local out=$PWD/renders/$5/${T}_$3.jpg log rc; log=$(mktemp)
  FILE=$PWD/$4 CHAIN="${6:-}" CAM="$2" CULL="$1" OUTF=$out SAMP=${SAMP:-12} PCT=${PCT:-55} WD_MIN=${WDM:-1500} \
    bash scripts/ws33/wd.sh /workspace/opt/blender/blender -b --factory-startup --python-exit-code 1 \
    --python "${SUBR:-scripts/ws212/subrend212.py}" > "$log" 2>&1
  rc=$?
  grep -E "WROTE|SUB205|SUB226|CROP259|Trace|rror|WATCH|xception" "$log"; rm -f "$log"
  # a render counts only when Blender exited 0 and the picture is there (the watchdog kills Blender on low memory)
  if [ $rc -ne 0 ] || [ ! -s "$out" ]; then echo "SRUN FAILED $3 (exit $rc)"; return 1; fi
}
