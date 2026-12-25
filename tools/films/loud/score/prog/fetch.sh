#!/bin/bash
# Fetch the samples named by the patterns below, at fixed commits, into SRC (data only, nothing is run).
#   fetch.sh SRC    (SRC/trees/<repo>.txt hold the file lists of the three commits)
set -u
SRC=$1; cd "$SRC"; UA="reference-check/1.0"
get() { # repo-path commit listfile pattern
  local dir=$(basename "$1")
  grep -E "$4" "trees/$dir.txt" | while read -r f; do
    [ -s "$dir/$f" ] && continue
    mkdir -p "$dir/$(dirname "$f")"
    u=$(python3 -I -c 'import sys,urllib.parse as p;print(p.quote(sys.argv[1]))' "$f")
    printf 'url = "https://raw.githubusercontent.com/%s/%s/%s"\noutput = "%s"\n' "$1" "$2" "$u" "$dir/$f"
  done > "list_$dir.cfg"
  [ -s "list_$dir.cfg" ] && curl -s -f -A $UA --parallel --parallel-max 8 --retry 3 -K "list_$dir.cfg"
  rm -f "list_$dir.cfg"
}
V='^(Brass/Tenor Trombone/(stac|sus)/|Brass/Trumpet/(stac|sus)/.*_v3|Brass/F Horn/(stac|sus)/.*_v[23]|Brass/Tuba/stac/.*_v2_rr[12]|VSCO 1 Percussion/drums/(snare/drum3_marching|tenor/)|VSCO 1 Percussion/drums/bass/bdrum_(f|ff|fff|muted_ff|muted_fff|mp)_|Percussion/BDrumNewhit_v[567]|VSCO 1 Percussion/varMetal/Cymbals/clash/.*(ff|mp).*wav|Percussion/gongHit_(f|fff)|Percussion/susCymb1-cresc|Percussion/BrakeDrum1|Percussion/TB_hit_(F5|C5))'
get sgossner/VSCO-2-CE 440300901dfe9275fd84e0b7763af1f8443ae62e x "$V"
get sgossner/VCSL c1ea7bcc3c7309650ab0da9d15c9cd1fbc4a4c7e x '^Idiophones/Struck Idiophones/Clash Cymbals [12]/.*(ff|short|_f1|mf)'
K='^(Samples/tom_(14|15|18|22)/(center|mallet)/(cl|oh)/.*vl[4-7]|Samples/snare_14/(trimshot|tcenter|primshot)/(top|btm|oh)/.*vl[3-7]|Samples/china_18/cn/oh/.*vl[45]|Samples/crash_17/(cr/oh/.*vl[45]|choke/oh)|Samples/kick_24/kick/(kick|oh)/.*vl[567]|Samples/tom_18/center/cl/.*vl8|license|LICENSE|.*pdf$)'
get sfzinstruments/karoryfer.big-rusty-drums f07ce00df34a46b6b08375be56fe116cf15782bc x "$K"
du -sh "$SRC"/*
mkdir -p usc; [ -s usc/thunder_clap.flac ] || echo "usc/thunder_clap.flac: 'R30-28 Classic Thunder Clap' from https://archive.org/details/Red_Library_Nature_Rain (CC0)"
