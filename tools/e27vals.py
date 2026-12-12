"""E-27: LM5177 compensation values on the board."""
import pcbnew
P='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; b=pcbnew.LoadBoard(P)
V={'R206':'10k (RCOMP)','R306':'10k (RCOMP)','C202':'18nF C0G (CCOMP)','C302':'18nF C0G (CCOMP)','C203':'150pF C0G (CPCOMP)','C303':'150pF C0G (CPCOMP)'}
for f in b.GetFootprints():
    if f.GetReference() in V: f.SetValue(V[f.GetReference()])
b.Save(P); print('ok')
