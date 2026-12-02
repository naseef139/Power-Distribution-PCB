import re, sys, os, json, collections
sys.path.insert(0, '.')
import kigen
NC, FLAGGED, PARTS = set(), set(), []
_part, _flag = kigen.Sheet.part, kigen.Sheet.flag
def part(self, lib_id, ref, value, x, y, nets, fp="", ds="", extra=None):
    block, pins = self.libs[lib_id]
    types = {}
    for m in re.finditer(r'\(pin (\w+) \w+ \(at [^)]*\).*?\(number "([^"]*)"', block, re.S):
        types.setdefault(m.group(2), m.group(1))
    fpf = fp or (re.search(r'property "Footprint" "([^"]*)"', block).group(1))
    PARTS.append((ref, lib_id, fpf, self.title, {n: (net, types.get(n)) for n, net in nets.items()}))
    for n, net in nets.items():
        if net == "NC": NC.add((ref, n))
    return _part(self, lib_id, ref, value, x, y, nets, fp=fp, ds=ds, extra=extra)
def flag(self, net, x, y):
    FLAGGED.add(net if net in self.globals or net == "GND" else "/%s/%s" % (self.title, net))
    return _flag(self, net, x, y)
kigen.Sheet.part, kigen.Sheet.flag = part, flag
import design
os.system('kicad-cli sch export netlist --format kicadsexpr -o /tmp/net.net /mnt/user-data/outputs/Power-PCB/manriix-power.kicad_sch >/dev/null 2>&1')
s = open('/tmp/net.net').read(); s = s[s.find('(nets'):]
nets = {}
for chunk in s.split('(net (code')[1:]:
    name = re.search(r'\(name "([^"]*)"', chunk).group(1)
    nets[name] = re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)(?: \(pinfunction "[^"]*"\))? \(pintype "([^"]+)"', chunk)
errs = collections.defaultdict(list)
refs = collections.Counter(p[0] for p in PARTS)
errs["duplicate references"] = [r for r, c in refs.items() if c > 1]
for name, nodes in nets.items():
    if name.startswith('unconnected-'):
        for r, p, t in nodes:
            if (r, p) not in NC and not any((r, q) in NC for q in [p]):
                errs["pin left unconnected without a no-connect flag"].append("%s pin %s" % (r, p))
        continue
    types = [t.split('+')[0] for r, p, t in nodes]
    if len(nodes) < 2: errs["net with a single pin"].append(name)
    if any(t == 'power_in' for t in types) and not any(t == 'power_out' for t in types) and name not in FLAGGED:
        errs["power input not driven (needs power output or PWR_FLAG)"].append(name)
    outs = [n for n in nodes if n[2] in ('output', 'power_out')]
    if len(outs) > 1: errs["two outputs driving one net"].append("%s: %s" % (name, outs))
# footprints exist
import pcbnew
LIBDIRS = {"manriix": "/mnt/user-data/outputs/Power-PCB/manriix.pretty"}
for ref, lib, fp, sheet, _ in PARTS:
    if not fp or ":" not in fp:
        errs["no footprint"].append(ref); continue
    l, n = fp.split(":", 1)
    d = LIBDIRS.get(l, "/usr/share/kicad/footprints/%s.pretty" % l)
    if not os.path.exists(os.path.join(d, n + ".kicad_mod")):
        errs["footprint not found in library"].append("%s %s" % (ref, fp)); continue
    f = pcbnew.FootprintLoad(d, n)
    padnums = set(p.GetNumber() for p in f.Pads())
    pins = set(PARTS[[q[0] for q in PARTS].index(ref)][4].keys())
    missing = [p for p in pins if p not in padnums]
    if missing: errs["symbol pin has no footprint pad"].append("%s %s %s" % (ref, n, missing))
print("parts", len(PARTS), "nets", len(nets))
for k in ["duplicate references", "pin left unconnected without a no-connect flag", "net with a single pin",
          "power input not driven (needs power output or PWR_FLAG)", "two outputs driving one net", "no footprint",
          "footprint not found in library", "symbol pin has no footprint pad"]:
    print("%-58s %d %s" % (k, len(errs[k]), errs[k][:6]))
json.dump({k: v for k, v in errs.items()}, open('/tmp/erc.json', 'w'))
