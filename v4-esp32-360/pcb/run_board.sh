#!/bin/bash
# generate -> rotate -> autoroute with Freerouting (ground routed as a real net) -> pour + stitch -> DRC -> fab files
# OC_TOOLS = the OpenCanopy hardware/tools folder with the KiCad helper scripts and freerouting jar
set -e; cd "$(dirname "$0")"; T="$(cygpath -u "$OC_TOOLS")"; KB="/c/Users/$USERNAME/AppData/Local/Programs/KiCad/10.0/bin"; N=opencanopy_v4_carrier; B=carrier/$N
python gen_carrier.py; "$KB/python.exe" "$T/apply_rot.py" $B.kicad_pcb carrier/rotations.json
python "$T/finalize_pro.py" carrier $N route; cp $B.kicad_pcb $B.unrouted.kicad_pcb; cp $B.kicad_pro $B.unrouted.kicad_pro; cp $B.kicad_pro $B.unrouted.kicad_pcb.tmp.kicad_pro
"$KB/python.exe" nozone_dsn.py $B.unrouted.kicad_pcb $B.dsn
java -Xmx6g -Djava.awt.headless=true -jar "$T/freerouting/freerouting-2.5.0.jar" -de $B.dsn -do $B.ses -mp 80 --gui.enabled=false 2>&1 | grep -E "incomplete connections" | tail -1
"$KB/python.exe" "$T/ses_import.py" $B.unrouted.kicad_pcb $B.ses $B.kicad_pcb; "$KB/python.exe" "$T/fix_widths.py" $B.kicad_pcb 0.25; "$KB/python.exe" "$T/silk_clean.py" $B.kicad_pcb; "$KB/python.exe" stitch.py $B.kicad_pcb
python "$T/finalize_pro.py" carrier $N; "$KB/kicad-cli.exe" pcb drc --severity-all --schematic-parity --format json -o carrier/drc.json $B.kicad_pcb | tail -3
rm -f $B.unrouted.* carrier/*.dsn carrier/*.ses
