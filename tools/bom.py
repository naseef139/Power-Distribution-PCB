"""Engineering BOM (grouped by value + footprint) from check.py's /tmp/bomrec.json; keeps the notes column."""
import json, csv, re, collections
OUT = "/mnt/user-data/outputs/Power-PCB/"
rec = json.load(open("/tmp/bomrec.json"))
old = {}
try:
    for r in json.load(open("/tmp/bomrows.json")): old[r[2]] = r[5]
except Exception: pass
NOTES = {"XT30": "AMASS XT30PW-F, female board-mount, 15 A continuous; check + mark matches the silkscreen"}
g = collections.OrderedDict()
key = lambda r: (re.sub(r"\d", "", r[0]), r[1], r[2])
for ref, val, fp, sheet, lib in rec:
    if ref.startswith("J") and "XT30" in fp: val = "XT30PW-F (" + val + ")" if not val.startswith("XT30") else val
    k = (val if not ("XT30" in fp) else "XT30PW-F", fp.split(":")[-1])
    g.setdefault(k, []).append(ref)
srt = lambda r: (re.sub(r"\d", "", r), int(re.sub(r"\D", "", r) or 0))
rows = []
for (val, fp), refs in sorted(g.items(), key=lambda kv: srt(sorted(kv[1], key=srt)[0])):
    refs = sorted(refs, key=srt)
    note = NOTES["XT30"] if "XT30" in fp else old.get(val, "")
    rows.append([", ".join(refs), len(refs), val, fp, "", note])
with open(OUT + "manriix-power_BOM_draft.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["References", "Qty", "Value / part", "Footprint", "LCSC #", "Notes"]); w.writerows(rows)
json.dump(rows, open("/tmp/bomrows.json", "w"))
print(len(rows), "lines,", sum(r[1] for r in rows), "parts")
