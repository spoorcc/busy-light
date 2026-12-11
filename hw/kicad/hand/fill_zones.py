# SPDX-License-Identifier: Apache-2.0
# Fill the zones of a saved board (fresh load, fresh connectivity). Usage: fill_zones.py <in.kicad_pcb> <out.kicad_pcb>
import sys
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[2], b)
