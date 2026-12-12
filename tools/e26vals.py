"""E-26: value changes on the board (no geometry): C104 470 nF, 20 x BSC028N06LS3 -> CSD18540Q5B, R409 102R, R509 121R."""
import pcbnew
P='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; b=pcbnew.LoadBoard(P); n=0
for f in b.GetFootprints():
    v=f.GetValue(); r=f.GetReference()
    if v.startswith('BSC028N06LS3'): f.SetValue(v.replace('BSC028N06LS3','CSD18540Q5B')); n+=1
    if r=='C104': f.SetValue('470nF 25V X7R'); n+=1
    if r=='R409': f.SetValue('102R 1% (RILIM)'); n+=1
    if r=='R509': f.SetValue('121R 1% (RILIM)'); n+=1
b.Save(P); print('changed',n)
