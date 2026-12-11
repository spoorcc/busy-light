# SPDX-License-Identifier: Apache-2.0
# Remove vias that only one layer uses (signal nets). Usage: prune.py <in.kicad_pcb> <out.kicad_pcb>
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gen"))
import pcbnew
import simplify
b = pcbnew.LoadBoard(sys.argv[1])
n = simplify.prune_vias(b)
pcbnew.SaveBoard(sys.argv[2], b)
print("pruned", n)
sys.stdout.flush()
os._exit(0)
