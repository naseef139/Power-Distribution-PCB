"""Rip a whole net (all tracks/vias) and write an MST 'unconnected' report for it (pairs nearest-first)."""
import pcbnew, sys, math
P='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; b=pcbnew.LoadBoard(P)
nets=sys.argv[1].split(','); out=[]
ALLP=[(f.GetReference(),p.GetNumber(),p.GetPosition().x/1e6,p.GetPosition().y/1e6, 'F.Cu' if p.IsOnLayer(pcbnew.F_Cu) else 'B.Cu', p.GetNetname()) for f in list(b.GetFootprints()) for p in f.Pads()]
TR=list(b.GetTracks())
for net in nets:
    dead=[t for t in TR if t.GetNetname()==net]
    for t in dead: b.Remove(t)
    pads=[p[:5] for p in ALLP if p[5]==net]
    done=[0]; rest=list(range(1,len(pads))); pairs=[]
    while rest:
        i,j=min(((i,j) for i in done for j in rest), key=lambda ij: math.dist(pads[ij[0]][2:4],pads[ij[1]][2:4]))
        pairs.append((pads[i],pads[j])); done.append(j); rest.remove(j)
    for a,c in pairs:
        out.append("[unconnected_items]: Missing connection between items\n    Local override; Severity: error\n"+"".join("    @(%.4f mm, %.4f mm): Pad %s [%s] of %s on %s\n"%(p[2],p[3],p[1],net,p[0],p[4]) for p in (a,c)))
    print(net, "ripped", len(dead), "pairs", len(pairs))
b.Save(P); open('/tmp/bus.rpt','w').write("\n".join(out))
