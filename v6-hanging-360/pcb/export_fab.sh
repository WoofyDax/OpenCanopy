#!/bin/bash
# order files for the assembly house: gerbers as one zip, BOM and CPL lists, plus schematic and pictures
set -e; cd "$(dirname "$0")"; KB="${KICAD_BIN:-/c/Users/$USERNAME/AppData/Local/Programs/KiCad/10.0/bin}"; N=opencanopy_v6_hub; B=hub/$N; C="$KB/kicad-cli.exe"; rm -rf hub/gerbers; mkdir -p hub/gerbers
"$KB/python.exe" fab.py $B.kicad_pcb $1 2>/dev/null
"$C" pcb export gerbers --layers F.Cu,B.Cu,F.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts --subtract-soldermask -o hub/gerbers/ $B.kicad_pcb > /dev/null; "$C" pcb export drill --format excellon --excellon-separate-th -o hub/gerbers/ $B.kicad_pcb > /dev/null
python -c "import zipfile,glob,os; z=zipfile.ZipFile('hub/${N}_gerbers.zip','w',zipfile.ZIP_DEFLATED); [z.write(f,os.path.basename(f)) for f in sorted(glob.glob('hub/gerbers/*')) if not f.endswith('.gbrjob')]; print(len(z.namelist()),'files in the gerber zip')"; rm -rf hub/gerbers
"$C" sch export pdf -o hub/schematic.pdf $B.kicad_sch > /dev/null; for s in top bottom; do "$C" pcb render --side $s --quality high --width 1300 --height 1900 --zoom 0.95 -o hub/$s.png $B.kicad_pcb > /dev/null; done
"$C" pcb render --side top --quality high --perspective --rotate "-35,0,25" --width 1800 --height 1500 --zoom 0.9 -o hub/view.png $B.kicad_pcb > /dev/null; echo "order files written"
