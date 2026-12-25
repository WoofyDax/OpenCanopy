import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
print("import ses:", pcbnew.ImportSpecctraSES(b, sys.argv[2]))
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[3], b)
