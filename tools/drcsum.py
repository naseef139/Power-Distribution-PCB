"""Fill zones, DRC, and write the summary used by the guide."""
import pcbnew, re, json, collections
P = '/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'
b = pcbnew.LoadBoard(P)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(P)
pcbnew.WriteDRCReport(b, '/tmp/drc.rpt', pcbnew.EDA_UNITS_MILLIMETRES, True)
rep = open('/tmp/drc.rpt').read()
types = collections.Counter(re.findall(r"^\[(\w+)\]:", rep, re.M))
st = json.load(open('/tmp/post_stats.json'))
elec = sum(v for k, v in types.items() if k in ("clearance", "shorting_items", "tracks_crossing", "copper_edge_clearance", "courtyards_overlap",
                                                 "solder_mask_bridge", "via_dangling", "hole_near_hole", "holes_co_located", "hole_clearance"))
st["drc_summary"] = ("%d clearance/short/hole errors; %d connections still unrouted%s; %d silkscreen overlaps (cosmetic); %d isolated-copper warnings; %d dangling track stubs"
                     % (elec, types.get("unconnected_items", 0), " (listed below)" if types.get("unconnected_items", 0) else "",
                        types.get("silk_overlap", 0) + types.get("silk_over_copper", 0), types.get("isolated_copper", 0), types.get("track_dangling", 0)))
st["types"] = types
json.dump(st, open('/tmp/post_stats.json', 'w')); print(st["drc_summary"]); print(dict(types))
