import re,sys,os,importlib
sys.path.insert(0,'.')
import kigen
rec={}
BOMREC=[]
orig=kigen.Sheet.part
def part(self,lib_id,ref,value,x,y,nets,**kw):
    for n,net in nets.items():
        if net=='NC': continue
        g = net if (net in self.globals or net in ('GND',)) else '/%s/%s'%(self.title,net)
        rec[(ref,n)]=g
    BOMREC.append((ref,value,kw.get('fp',''),self.title,lib_id))
    return orig(self,lib_id,ref,value,x,y,nets,**kw)
kigen.Sheet.part=part
import design
os.system('kicad-cli sch export netlist --format kicadsexpr -o /tmp/net.net /mnt/user-data/outputs/Power-PCB/manriix-power.kicad_sch >/dev/null 2>&1')
s=open('/tmp/net.net').read(); s=s[s.find('(nets'):]
got={};nets={}
for chunk in s.split('(net (code')[1:]:
    name=re.search(r'\(name "([^"]*)"',chunk).group(1)
    nodes=re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"',chunk)
    nets[name]=nodes
    for nd in nodes: got[nd]=name
bad=[(k,v,got.get(k)) for k,v in rec.items() if got.get(k)!=v]
print('pins checked',len(rec),'mismatches',len(bad), bad[:10])
print('single-pin nets',[(n,v) for n,v in nets.items() if len(v)<2 and not n.startswith('unconnected')])
print('unconnected',[n for n in nets if n.startswith('unconnected')])
import json
bom=[]
json.dump(BOMREC,open('/tmp/bomrec.json','w'))
