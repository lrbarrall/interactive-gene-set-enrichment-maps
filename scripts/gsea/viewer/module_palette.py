"""Distinct categorical colours for module annotations; evidence fills are unchanged."""
# Broad hue and lightness separation first; never recycle a colour within a view.
PALETTE = ['#0072B2','#E66100','#228833','#AA3377','#D1A000','#754B24','#555555',
           '#00A6B2','#CC3311','#785EF0','#669900','#E377C2','#003F5C','#8C6D00',
           '#7F0000','#008060','#B35C96','#A6A600','#4B0082','#8FA3B0']

def palette(count):
    import colorsys
    colours=list(PALETTE)
    candidates=['#%02X%02X%02X'%tuple(round(c*255) for c in colorsys.hls_to_rgb(h/36,l,s)) for h in range(36) for l in [.3,.45,.6] for s in [.55,.85]]
    def rgb(hex):return tuple(int(hex[i:i+2],16)/255 for i in (1,3,5))
    while len(colours)<count:
        available=[c for c in candidates if c not in colours]
        chosen=max(available,key=lambda c:min(sum((a-b)**2 for a,b in zip(rgb(c),rgb(x))) for x in colours))
        colours.append(chosen)
    return colours[:count]

def recolour_views(views):
    for payload in views.values():
        modules=payload.get('modules',[])
        selected=palette(len(modules))
        colours={str(m['module']):selected[i] for i,m in enumerate(modules)}
        for module in modules:module['color']=colours[str(module['module'])]
        for polygon in payload.get('modulePolygons',[]):
            if str(polygon['module']) in colours:polygon['color']=colours[str(polygon['module'])]
        payload['meta']['module_colour_scheme']='Distinct categorical palette; no repeated module colours within this view. Module colour identifies a display group, not statistical evidence.'
    return views
