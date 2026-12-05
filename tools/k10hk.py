"""KiCad 10 parity housekeeping: board-only mounting holes, BOM flag on the lugs, Datasheet fields, 'unconnected-(...)' nets on NC pads."""
import pcbnew,re,glob,collections
P='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; b=pcbnew.LoadBoard(P)
ds={}
for f in glob.glob('/mnt/user-data/outputs/Power-PCB/*.kicad_sch'):
    s=open(f).read()
    for blk in re.split(r'\(symbol \(lib_id',s)[1:]:
        r=re.search(r'\(property "Reference" "([^"]+)"',blk); d=re.search(r'\(property "Datasheet" "([^"]*)"',blk)
        if r and d and d.group(1) and d.group(1)!='~': ds[r.group(1)]=d.group(1)
net=open('/tmp/net.net').read(); nc={}
for m in re.finditer(r'\(net \(code "?\d+"?\) \(name "(unconnected-[^"]+)"\)(.*?)\)\s*\)',net,re.S):
    for n in re.finditer(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"',m.group(2)): nc[(n.group(1),n.group(2))]=m.group(1)
cnt=collections.Counter()
STACK={(l.split('.')[0],l.split('.')[1]) for l in open('/tmp/nc_k10.txt').read().split()}
for f in b.GetFootprints():
    r=f.GetReference()
    if r.startswith('H'): f.SetAttributes(f.GetAttributes()|pcbnew.FP_BOARD_ONLY); cnt['board_only']+=1
    if r in ('J101','J102'): f.SetAttributes(f.GetAttributes()|pcbnew.FP_EXCLUDE_FROM_BOM); cnt['bom']+=1
    if r in ds:
        try: f.SetProperty('Datasheet',ds[r])
        except Exception: f.SetField('Datasheet',ds[r])
        cnt['ds']+=1
    for p in f.Pads():
        k=(r,p.GetNumber())
        if p.GetNetCode()==0 and k in nc:
            ni=b.FindNet(nc[k])
            if ni is None or ni.GetNetCode()==0:
                ni=pcbnew.NETINFO_ITEM(b,nc[k]); b.Add(ni)
            p.SetNet(ni); cnt['nc']+=1
    ncn=[p.GetNetname() for p in f.Pads() if '-NC-' in p.GetNetname()]
    for p in f.Pads():
        if p.GetNetCode()==0 and ncn and (r,p.GetNumber()) in STACK: p.SetNet(b.FindNet(ncn[0])); cnt['nc_stack']+=1
b.Save(P); print(dict(cnt), 'datasheets known',len(ds),'nc nodes',len(nc))
