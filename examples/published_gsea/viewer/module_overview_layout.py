"""Separate frozen display modules spatially without recomputing communities or tests."""
import math
from collections import defaultdict
import random

def spring_positions(ids,edges,radius):
    rng=random.Random(149);positions={i:[rng.uniform(-1,1),rng.uniform(-1,1)] for i in sorted(ids)}
    if len(ids)==1:return {ids[0]:(0,0)}
    k=math.sqrt(4/len(ids))
    for iteration in range(90):
        force={i:[0.,0.] for i in ids}
        for j,a in enumerate(ids):
            for b in ids[j+1:]:
                dx=positions[a][0]-positions[b][0];dy=positions[a][1]-positions[b][1];d=max(.01,math.hypot(dx,dy));f=k*k/d
                for axis,value in enumerate((dx/d*f,dy/d*f)):force[a][axis]+=value;force[b][axis]-=value
        for a,b,weight in edges:
            dx=positions[a][0]-positions[b][0];dy=positions[a][1]-positions[b][1];d=max(.01,math.hypot(dx,dy));f=d*d/k*weight
            for axis,value in enumerate((dx/d*f,dy/d*f)):force[a][axis]-=value;force[b][axis]+=value
        temperature=.15*(1-iteration/90)
        for i in ids:
            f=force[i];length=max(.001,math.hypot(*f));positions[i][0]+=f[0]/length*min(length,temperature);positions[i][1]+=f[1]/length*min(length,temperature)
    center=[sum(p[a] for p in positions.values())/len(ids) for a in (0,1)]
    scale=max(max(abs(p[a]-center[a]) for a in (0,1)) for p in positions.values()) or 1
    return {i:tuple((p[a]-center[a])/scale*radius for a in (0,1)) for i,p in positions.items()}

def layout_modules(payload):
    groups=defaultdict(list)
    for node in payload['nodes']:groups[str(node['module'])].append(node)
    if not groups:return
    # Pack disjoint module tiles; their spacing includes heading and label margins.
    tiles=[]
    for key,nodes in sorted(groups.items(),key=lambda item:(-len(item[1]),item[0])):
        radius=max(110,60*math.sqrt(len(nodes)))
        tiles.append((key,nodes,radius,2*radius+660,2*radius+430))
    target=max(max(t[3] for t in tiles),math.sqrt(sum(t[3]*t[4] for t in tiles)*1.6))
    x=y=120;rowheight=0
    for key,nodes,radius,width,height in tiles:
        if x>120 and x+width>target+120:x=120;y+=rowheight+180;rowheight=0
        cx=x+width/2;cy=y+height/2+40
        ids=sorted(n['id'] for n in nodes);idset=set(ids)
        edges=[(e['source'],e['target'],float(e.get('similarity',e.get('jaccard',e.get('weight',1))))) for e in payload['edges'] if e['source'] in idset and e['target'] in idset]
        positions=spring_positions(ids,edges,radius)
        for n in nodes:
            dx,dy=positions[n['id']];n['px']=round(cx+float(dx),3);n['py']=round(cy+float(dy),3)
            # Place labels near their own marker; runtime collision avoidance refines them.
            n['label_x']=n['px']+(25 if dx>=0 else -25-float(n['label_width']))
            n['label_y']=n['py']-float(n['label_height'])/2
        module=next((m for m in payload['modules'] if str(m['module'])==key),None)
        if module:
            module.update(px=cx-float(module['label_width'])/2,py=y+30,centroid_px=cx,centroid_py=cy,leader_x1=cx,leader_y1=y+30+float(module['label_height']),leader_x2=cx,leader_y2=cy)
        x+=width+180;rowheight=max(rowheight,height)
    # Hulls are recalculated only from member coordinates, never from other modules.
    def hull(points):
        points=sorted(set(points));cross=lambda o,a,b:(a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
        def half(seq):
            result=[]
            for p in seq:
                while len(result)>1 and cross(result[-2],result[-1],p)<=0:result.pop()
                result.append(p)
            return result
        return half(points)[:-1]+half(list(reversed(points)))[:-1]
    payload['modulePolygons']=[dict(module=m['module'],color=m['color'],points=' '.join(f'{a:.3f},{b:.3f}' for a,b in hull([(n['px']+dx,n['py']+dy) for n in groups[str(m['module'])] for dx,dy in [(-40,-40),(-40,40),(40,-40),(40,40)]]))) for m in payload['modules']]
    payload['meta']['layout']='Separated module tiles; deterministic within-module spring coordinates (seed 149); frozen memberships and statistics'

    nodebyid={n['id']:n for n in payload['nodes']}
    for edge in payload['edges']:
        a=nodebyid[edge['source']];b=nodebyid[edge['target']]
        edge.update(x1=a['px'],y1=a['py'],x2=b['px'],y2=b['py'])
