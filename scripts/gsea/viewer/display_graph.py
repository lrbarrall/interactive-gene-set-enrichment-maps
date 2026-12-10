"""Display graph rules; does not modify complete enrichment statistics."""
from collections import deque


def connected_core(nodes,edges,minimum=2):
    adjacent={n['id']:set() for n in nodes}
    for e in edges:
        a,b=e['source'],e['target']
        if a!=b and a in adjacent and b in adjacent:
            adjacent[a].add(b);adjacent[b].add(a)
    remove=deque(k for k,v in adjacent.items() if len(v)<minimum)
    while remove:
        key=remove.popleft()
        if key not in adjacent:continue
        for neighbor in adjacent.pop(key):
            adjacent[neighbor].discard(key)
            if len(adjacent[neighbor])<minimum:remove.append(neighbor)
    ids=set(adjacent)
    return [n for n in nodes if n['id'] in ids],[e for e in edges if e['source'] in ids and e['target'] in ids]


def add_background_reset(template):
    if 'sobp-background-reset-v1' in template:return template
    script='''<script id="sobp-background-reset-v1">
(()=>{
 const viewport=document.getElementById('network-viewport');
 if(!viewport)return;
 let start=null;
 viewport.addEventListener('pointerdown',e=>{start={x:e.clientX,y:e.clientY};},true);
 viewport.addEventListener('click',e=>{
   if(e.target.closest('.label-group,.node-marker,button,input,a'))return;
   if(e.target.closest('.module-hull')&&!expandedPathwayId&&!selectedModuleId)return;
   if(e.detail>0&&start&&Math.hypot(e.clientX-start.x,e.clientY-start.y)>5)return;
   e.preventDefault();e.stopImmediatePropagation();window.resetAll();window.__enrichmentCamera?.fit();
 },true);
})();
</script>'''
    head,tail=template.rsplit('</body>',1)
    return head+script+'</body>'+tail
