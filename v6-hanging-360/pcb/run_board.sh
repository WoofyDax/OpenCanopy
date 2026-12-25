#!/bin/bash
# generate -> turn the parts -> power tracks by hand -> signals with Freerouting -> ground areas -> KiCad rule check
# KICAD_BIN = KiCad's bin folder (found by itself for a normal Windows install); FREEROUTING = the freerouting jar, 2.5.0 was used
set -e; cd "$(dirname "$0")"; T=tools; KB="${KICAD_BIN:-/c/Users/$USERNAME/AppData/Local/Programs/KiCad/10.0/bin}"; export KICAD_BIN="$(cygpath -m "$KB" 2>/dev/null || echo "$KB")"; N=opencanopy_v6_hub; B=hub/$N; K="$KB/python.exe"
python gen_hub.py; "$K" "$T/apply_rot.py" $B.kicad_pcb hub/rotations.json; "$K" prewire.py $B.kicad_pcb
python "$T/finalize_pro.py" hub $N route; cp $B.kicad_pcb $B.unrouted.kicad_pcb; cp $B.kicad_pro $B.unrouted.kicad_pro; cp $B.kicad_pro $B.unrouted.kicad_pcb.tmp.kicad_pro
"$K" nozone_dsn.py $B.unrouted.kicad_pcb $B.dsn
java -Xmx4g -Djava.awt.headless=true -jar "$FREEROUTING" -de $B.dsn -do $B.ses -mp 60 --gui.enabled=false 2>&1 | grep -E "incomplete connections" | tail -1
"$K" "$T/ses_import.py" $B.unrouted.kicad_pcb $B.ses $B.kicad_pcb; "$K" prewire.py $B.kicad_pcb again; "$K" "$T/fix_widths.py" $B.kicad_pcb 0.2; "$K" "$T/silk_clean.py" $B.kicad_pcb; "$K" stitch.py $B.kicad_pcb
python "$T/finalize_pro.py" hub $N; "$KB/kicad-cli.exe" sch erc --severity-all --format json -o hub/erc.json $B.kicad_sch | tail -2; "$KB/kicad-cli.exe" pcb drc --severity-all --schematic-parity --format json -o hub/drc.json $B.kicad_pcb | tail -3
rm -f $B.unrouted.* hub/*.dsn hub/*.ses
