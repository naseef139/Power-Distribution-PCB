"""Independent Gerber/drill review: layer identification, outline, extents, apertures, drill stats, and SVG/PNG renders."""
import gerbonara, sys, os, collections, math
from gerbonara import LayerStack, GerberFile, ExcellonFile
D=sys.argv[1]
stack=LayerStack.open(D)
print('board outline:', 'yes' if stack.outline else 'NO')
if stack.outline:
    (x0,y0),(x1,y1)=stack.outline.bounding_box(); print('outline size %.2f x %.2f mm'%(x1-x0,y1-y0))
print('copper layers:', len(stack.copper_layers), [l[0] if isinstance(l,tuple) else getattr(l,'original_path',None) and os.path.basename(str(l.original_path)) for l in stack.copper_layers][:8])
for key,layer in sorted(stack.graphic_layers.items(), key=lambda kv: str(kv[0])):
    n=len(list(layer.objects))
    widths=collections.Counter()
    for o in layer.objects:
        a=getattr(o,'aperture',None)
        if a is not None and type(o).__name__ in ('Line','Arc'):
            w=getattr(a,'diameter',None)
            if w: widths[round(w,3)]+=1
    try: (bx0,by0),(bx1,by1)=layer.bounding_box(); ext='%.1f x %.1f'%(bx1-bx0,by1-by0)
    except Exception: ext='-'
    print('%-28s objects %6d  extent %s  min track %s'%(key, n, ext, min(widths) if widths else '-'))
for d in stack.drill_layers:
    hits=collections.Counter()
    for o in d.objects:
        t=getattr(o,'tool',None)
        if t is not None: hits[round(t.diameter,3)]+=1
    print('drill', os.path.basename(str(d.original_path)), 'holes', sum(hits.values()), 'sizes', dict(sorted(hits.items())))
