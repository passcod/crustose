"""Take the copper off a board, leaving what the router starts from: strip.py board.kicad_pcb placed.kicad_pcb"""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
for x in list(b.GetTracks()) + list(b.Zones()): b.Delete(x)
pcbnew.SaveBoard(sys.argv[2], b)
