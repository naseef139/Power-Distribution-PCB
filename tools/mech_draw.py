import json, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyArrowPatch
d=json.load(open('/tmp/mech.json')); W,H=d['board']; OUT="/mnt/user-data/outputs/Power-PCB/mechanical/"
ink='#1f2933'; mute='#7b8794'; acc='#c2410c'; blu='#2563eb'; grn='#15803d'
fig=plt.figure(figsize=(16.5,11.7)); 
ax=fig.add_axes([0.04,0.30,0.62,0.66]); ax.set_aspect('equal'); ax.axis('off')
CZ=40
for (x0,y0,w,h) in ((-50,0,50,H),(W,0,CZ,H),(0,-CZ,W,CZ),(0,H,W,CZ)):
    ax.add_patch(Rectangle((x0,y0),w,h,fc='#fde68a',ec='none',alpha=0.35))
ax.text(-25,H/2,'battery cable +\nUSB-C / I²C\nzone 50 mm',ha='center',va='center',fontsize=8,color=mute,rotation=90)
ax.text(W+CZ/2,H/2+40,'XT30 plug +\ncable bend\n40 mm',ha='center',va='center',fontsize=8,color=mute,rotation=90)
ax.text(W/2,-CZ+6,'XT30 plug + cable bend zone 40 mm',ha='center',fontsize=8,color=mute)
ax.text(W/2,H+CZ-8,'XT30 plug + cable bend zone 40 mm',ha='center',fontsize=8,color=mute)
ax.add_patch(Rectangle((0,0),W,H,fc='#ecfdf5',ec=ink,lw=1.6))
for p in d['parts']:
    r,x0,y0,x1,y1,h,n=p
    if h>=6: ax.add_patch(Rectangle((x0,y0),x1-x0,y1-y0,fc='#d1d5db',ec=mute,lw=0.5)); ax.text((x0+x1)/2,(y0+y1)/2,'%s\n%.1f'%(r,h),ha='center',va='center',fontsize=5.5,color=ink)
for (x0,y0,x1,y1) in ((40,1,160,5),(50,H-5,130,H-1)):
    ax.add_patch(Rectangle((x0,y0),x1-x0,y1-y0,fc=blu,alpha=0.35,ec=blu,lw=0.6))
ax.text(W/2,H+CZ-15,'blue strips = support ribs under the board edge (no screw)',ha='center',fontsize=7,color=blu)

for r,x,y in d['lugs']:
    ax.add_patch(Circle((x,y),11,fc='none',ec='#a21caf',ls='--',lw=1)); ax.add_patch(Circle((x,y),2.65,fc='white',ec='#a21caf'))
    ax.text(x+12.5,y,'%s  M5 lug\nno metal R11 below'%r,fontsize=7,va='center',color='#a21caf')
for r,x,y in d['holes']:
    ax.add_patch(Circle((x,y),3.2,fc='#fef3c7',ec=acc,lw=1.2)); ax.add_patch(Circle((x,y),1.6,fc='white',ec=acc,lw=1))
    ax.text(x+(4 if x<W-20 else -4),y+(-8 if y>H-12 else 5),r,fontsize=8,color=acc,ha='left' if x<W-20 else 'right',weight='bold')
for r,lab,x,y,e in d['xt30']:
    ax.plot([x],[y],marker='s',ms=5,color=ink)
    dx,dy={'top':(0,9),'bottom':(0,-9),'right':(9,0),'left':(-9,0)}[e]
    ax.add_patch(FancyArrowPatch((x,y),(x+dx*1.6,y+dy*1.6),arrowstyle='-|>',mutation_scale=9,color=ink,lw=0.8))
    bot=sorted([q[2] for q in d['xt30'] if q[4]=='bottom']); st=(bot.index(x)%2)*11 if e=='bottom' else 0
    tx,ty=x+dx*2.4,y+dy*2.4-st
    ax.text(tx,ty,'%s %s\n%s=%.1f'%(r,lab.replace(' 5-24 V','').replace(' out',''),'X' if e in('top','bottom') else 'Y',x if e in('top','bottom') else y),fontsize=6.3,ha='center',va='center',rotation=0 if e in ('top','bottom') else 90)
for r,lab,x,y in d['usb']:
    ax.text(x+6,y,'%s %s'%(r,lab.split(' (')[0]),fontsize=6.5,va='center',color=ink); ax.add_patch(FancyArrowPatch((x,y),(x-14,y),arrowstyle='-|>',mutation_scale=8,color=ink,lw=0.8))
def dim(p0,p1,off,txt,vert=False):
    if vert:
        x=p0[0]+off; ax.annotate('',(x,p0[1]),(x,p1[1]),arrowprops=dict(arrowstyle='<->',lw=0.8,color=ink)); ax.text(x-3,(p0[1]+p1[1])/2,txt,rotation=90,ha='right',va='center',fontsize=9)
    else:
        y=p0[1]+off; ax.annotate('',(p0[0],y),(p1[0],y),arrowprops=dict(arrowstyle='<->',lw=0.8,color=ink)); ax.text((p0[0]+p1[0])/2,y-3,txt,ha='center',va='top',fontsize=9)
dim((0,-CZ),(W,-CZ),-6,'%.1f mm board'%W); dim((-50,0),(-50,H),-6,'%.1f mm board'%H,vert=True)
ax.plot([0],[0],marker='+',ms=14,color=acc,mew=2); ax.text(1.5,-4,'origin (0,0) = board bottom-left',fontsize=7,color=acc)
ax.set_xlim(-62,W+CZ+4); ax.set_ylim(-CZ-14,H+CZ+4)
fig.text(0.04,0.965,'Manriix power board v4 — chassis mounting drawing (top view, all mm)',fontsize=16,weight='bold',color=ink)
fig.text(0.04,0.945,'Coordinates: origin = board bottom-left corner, X right, Y up (same as chassis_mount_template.dxf and manriix-power_envelope.step). Grey boxes = parts ≥ 6 mm tall (height shown).',fontsize=9,color=mute)
# side view
sx=fig.add_axes([0.04,0.04,0.62,0.22]); sx.axis('off'); sx.set_aspect('equal')
sx.add_patch(Rectangle((-10,-3),W+20,3,fc='#9ca3af')); sx.text(W+12,-1.5,'chassis plate',fontsize=8,va='center')
for x in (4.55,100.05,191.55): sx.add_patch(Rectangle((x-2.75,0),5.5,15,fc='#fef3c7',ec=acc))
sx.add_patch(Rectangle((0,15),W,1.6,fc='#15803d'))
sx.add_patch(Rectangle((20,16.6),10,10.8,fc='#d1d5db',ec=mute)); sx.text(25,28.5,'tallest part 10.8',ha='center',fontsize=7)
sx.add_patch(Rectangle((8,7),4,8,fc='#a21caf',alpha=0.6)); sx.text(13,6,'M5 lug nut 8.0 below',fontsize=7,color='#a21caf')
sx.add_patch(Rectangle((-6,16.6),12,9,fc='#fde68a',ec=mute)); 
for x in (4.55,191.55): sx.add_patch(Rectangle((x-2.75,16.6),5.5,20,fc='#e5e7eb',ec=mute))
sx.add_patch(Rectangle((40,36.6),120,3,fc='#93c5fd')); sx.add_patch(Rectangle((70,39.6),60,25,fc='#bfdbfe',ec=blu)); sx.text(100,52,'120 mm fan (blows down)',ha='center',fontsize=7)
sx.annotate('',(W+4,0),(W+4,15),arrowprops=dict(arrowstyle='<->',lw=0.8)); sx.text(W+6,7.5,'15 standoff',fontsize=7,va='center')
sx.annotate('',(W+4,16.6),(W+4,36.6),arrowprops=dict(arrowstyle='<->',lw=0.8)); sx.text(W+6,26,'20 fan standoff',fontsize=7,va='center')
sx.annotate('',(-14,0),(-14,74.6),arrowprops=dict(arrowstyle='<->',lw=0.8)); sx.text(-16,37,'≥ 75 mm free height\n(64.6 stack + 10 air)',fontsize=7,ha='right',va='center')
sx.set_xlim(-60,W+40); sx.set_ylim(-5,78); fig.text(0.04,0.265,'Side view (stack-up)',fontsize=11,weight='bold',color=ink)
# notes
nx=fig.add_axes([0.69,0.04,0.29,0.90]); nx.axis('off')
rows=[('Hole','X','Y')]+[(r,'%.2f'%x,'%.2f'%y) for r,x,y in d['holes']]
y=0.99; nx.text(0,y,'Mounting holes — M3, board hole Ø3.2, pad Ø6.4',fontsize=11,weight='bold'); y-=0.03
for i,row in enumerate(rows):
    for j,c in enumerate(row): nx.text([0,0.25,0.5][j],y,c,fontsize=9,weight='bold' if i==0 else 'normal',family='monospace')
    y-=0.020
y-=0.01
notes=['H1–H5 existed; H6–H11 are new (v4). Max distance from any',
'point to a support: 90 mm → 70 mm; the rest is carried by',
'the two edge ribs under the XT30 rows.',
'',
'HARDWARE (per hole)',
'• Board-to-chassis: M3 × 15 mm F-F hex standoff, 5.5 mm AF,',
'  NYLON (PA66) — the hole pads are GND.',
'• H1–H4: M3 × 20 mm M-F standoff on top (fan bracket),',
'  others: M3 × 6 mm screw + nylon washer.',
'• Chassis side: M3 screw + spring washer, or M3 rivnut.',
'• Torque M3 0.5 N·m. Thread-locker only on metal threads.',
'',
'GROUNDING',
'• Board floats on nylon. Bond chassis to battery −',
'  once, at the BMS/battery, never through the board.',
'',
'BATTERY LUGS J101/J102',
'• M5 nut + washers stick out 8.0 mm below the board:',
'  no metal within R11 under them (cut-out or 1 mm',
'  insulating sheet). 15 mm standoffs leave 7 mm air.',
'',
'HEIGHT',
'• Parts: ≤ 10.8 mm above the board (caps 10×10.5).',
'• With fan bracket: 64.6 mm chassis → fan top;',
'  allow ≥ 75 mm free height (air intake).',
'• Without fan: ≥ 35 mm free height.',
'',
'CABLES',
'• 40 mm free beyond top, right, bottom edges (XT30',
'  plug ~20 mm + bend); 50 mm on the left (battery,',
'  USB-C, I²C). Tie every cable to the chassis',
'  within 50 mm of its connector.',
'',
'EDGE RIBS',
'• 4 mm wide × 15 mm tall plastic ribs (blue): bottom edge',
'  X 40–160, top edge X 50–130, 1–5 mm in from the edge.',
'  Board rests on them (no screw);',
'  takes the 1.2–3.5 kg plug force. Keep 2 mm off pins.',
'',
'COOLING',
'• 120 mm 12 V fan on the existing bracket (H1–H4),',
'  blowing down; leave 30 mm open at the board sides.']
for t in notes:
    nx.text(0,y,t,fontsize=8.2,weight='bold' if t.isupper() and t else 'normal',color=ink); y-=0.0172
fig.savefig(OUT+'chassis_mounting_drawing.pdf'); fig.savefig('/tmp/deliv/chassis_mounting_drawing.png',dpi=110)
