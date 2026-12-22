import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
for z in list(b.Zones()):
    if not z.GetIsRuleArea(): b.Remove(z)
pcbnew.SaveBoard(sys.argv[1] + ".tmp.kicad_pcb", b); b = pcbnew.LoadBoard(sys.argv[1] + ".tmp.kicad_pcb")
print("dsn", pcbnew.ExportSpecctraDSN(b, sys.argv[2]))
