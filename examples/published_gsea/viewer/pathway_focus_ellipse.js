// Plan the whole pathway focus together; gene labels stay on their own spokes.
function focusRectPolygon(x,y,angle,box,pad=5){
  const a=angle*Math.PI/180,c=Math.cos(a),s=Math.sin(a);
  return [[box.x-pad,box.y-pad],[box.x+box.width+pad,box.y-pad],[box.x+box.width+pad,box.y+box.height+pad],[box.x-pad,box.y+box.height+pad]].map(([u,v])=>({x:x+u*c-v*s,y:y+u*s+v*c}));
}
function focusPolygonsOverlap(a,b){
  for(const p of [a,b])for(let i=0;i<p.length;i++){
    const q=p[(i+1)%p.length],axis={x:-(q.y-p[i].y),y:q.x-p[i].x};
    const ap=a.map(v=>v.x*axis.x+v.y*axis.y),bp=b.map(v=>v.x*axis.x+v.y*axis.y);
    if(Math.max(...ap)<=Math.min(...bp)||Math.max(...bp)<=Math.min(...ap))return false;
  }
  return true;
}
function focusGeneText(edge,width){
  const text=edgeLabelElements.get(edge)?.querySelector('text');if(!text)return null;
  const style=getComputedStyle(text),font=parseFloat(style.fontSize)||15*textScale();
  const canvas=focusGeneText.canvas||(focusGeneText.canvas=document.createElement('canvas')),ctx=canvas.getContext('2d');
  ctx.font=`${style.fontWeight} ${font}px ${style.fontFamily}`;
  const lines=wrapSharedGenes(edge.shared_gene_symbols.split(';').filter(Boolean),Math.max(font*9,width),s=>ctx.measureText(s).width);
  text.replaceChildren();text.setAttribute('y','0');
  for(let i=0;i<lines.length;i++){const span=document.createElementNS('http://www.w3.org/2000/svg','tspan');span.setAttribute('x','0');span.setAttribute('dy',i?font*1.18:-(lines.length-1)*font*.59);span.textContent=lines[i];text.append(span);}
  return text.getBBox();
}
// Match the largest displayed gene lists to the most horizontal spokes.
function focusLateralOrder(nodes,edges,hubId){
  const genes=new Map(nodes.map(n=>[n.id,new Set()]));
  for(const edge of edges){const id=edge.source===hubId?edge.target:edge.source;for(const gene of edge.shared_gene_symbols.split(';').filter(Boolean))genes.get(id)?.add(gene);}
  const ranked=nodes.map(node=>({node,sharedGenes:genes.get(node.id).size,textLength:[...genes.get(node.id)].join(', ').length})).sort((a,b)=>b.sharedGenes-a.sharedGenes||b.textLength-a.textLength||a.node.id.localeCompare(b.node.id));
  const slots=nodes.map((_,index)=>{const angle=index/Math.max(1,nodes.length)*Math.PI*2;return{index,angle,lateral:Math.abs(Math.cos(angle))};}).sort((a,b)=>Math.abs(b.lateral-a.lateral)>1e-10?b.lateral-a.lateral:a.index-b.index);
  const result=[];ranked.forEach((entry,index)=>{const slot=slots[index];result[slot.index]={...entry,angle:slot.angle,lateral:slot.lateral};});return result;
}
function buildExpandedLayout(id){
  const hub=nodeById.get(id),edges=(relatedEdges.get(id)||[]),neighborIds=new Set(edges.flatMap(e=>[e.source,e.target]).filter(k=>k!==id));
  const allocation=focusLateralOrder(payload.nodes.filter(n=>neighborIds.has(n.id)),edges,id),ordered=allocation.map(a=>a.node);
  const panel=document.getElementById('network-viewport'),aspect=Math.max(.55,Math.min(3.5,panel.clientWidth/Math.max(1,panel.clientHeight)));
  const scale=textScale(),gap=24,centerTile=measuredTile(hub,true,true),tiles=ordered.map(n=>measuredTile(n,false,true));
  const genes=genesControl.checked;let ry=Math.max(360,ordered.length*18,centerTile.height*2),plan;
  for(let trial=0;trial<44;trial++,ry*=1.13){
    const rx=ry*aspect,cx=rx+500,cy=ry+400,layouts=new Map(),obstacles=[],labelPolygons=[];let clear=true;
    const put=(tile,x,y,lx,ly)=>{
      const w=tile.rect.width*tile.labelScale,h=tile.rect.height*tile.labelScale;
      const polygon=focusRectPolygon(lx,ly,0,{x:-w/2,y:-h/2,width:w,height:h},gap/3);
      if(obstacles.some(p=>focusPolygonsOverlap(p,polygon))){clear=false;window.__focusFailure={stage:"labels",id:tile.id,trial,rx,ry};}
      obstacles.push(polygon);labelPolygons.push(polygon);
      layouts.set(tile.id,{x,y,labelX:lx-w/2-tile.rect.x*tile.labelScale,labelY:ly-h/2-tile.rect.y*tile.labelScale,nodeScale:tile.nodeScale,labelScale:tile.labelScale});
    };
    put(centerTile,cx,cy,cx,cy-centerTile.radius-gap-centerTile.rect.height*centerTile.labelScale/2);
    for(let i=0;i<tiles.length;i++){
      const t=tiles[i],angle=allocation[i].angle,ux=Math.cos(angle),uy=Math.sin(angle),x=cx+rx*ux,y=cy+ry*uy;
      const support=gap+t.radius*Math.SQRT2+Math.abs(ux)*t.rect.width/2+Math.abs(uy)*t.rect.height/2;
      const lx=x+ux*support,ly=y+uy*support;
      put(t,x,y,lx,ly);
    }
    for(const tile of [centerTile,...tiles]){const l=layouts.get(tile.id),r=tile.radius+gap/3,p=focusRectPolygon(l.x,l.y,0,{x:-r,y:-r,width:r*2,height:r*2},0);if(labelPolygons.some(q=>focusPolygonsOverlap(p,q))){clear=false;window.__focusFailure={stage:"marker",id:tile.id,trial,rx,ry};}obstacles.push(p);}
    if(!clear)continue;
    const genePlans=new Map(),genePolygons=[];
    if(genes)for(const edge of [...edges].sort((a,b)=>b.shared_gene_symbols.length-a.shared_gene_symbols.length)){
      if(!edgeLabelElements.has(edge))continue;
      const other=layouts.get(edge.source===id?edge.target:edge.source),dx=other.x-cx,dy=other.y-cy,length=Math.hypot(dx,dy),angle0=Math.atan2(dy,dx)*180/Math.PI,angle=angle0>90||angle0< -90?angle0+180:angle0;
      const box=focusGeneText(edge,length*.48);let chosen=null;
      for(const fraction of [.62,.73,.50,.81,.41]){
        const x=cx+dx*fraction,y=cy+dy*fraction,poly=focusRectPolygon(x,y,angle,box,Math.max(5,3*scale));
        if(!obstacles.some(p=>focusPolygonsOverlap(p,poly))&&!genePolygons.some(p=>focusPolygonsOverlap(p,poly))){chosen={x,y,angle,polygon:poly,fraction};break;}
      }
      if(!chosen){clear=false;window.__focusFailure={stage:'gene',id:edge.source+'-'+edge.target,trial,rx,ry};break;}genePlans.set(edge,chosen);genePolygons.push(chosen.polygon);
    }
    if(!clear)continue;
    plan={kind:'ellipse-spokes',cx,cy,rx,ry,radius:ry,hubRadius:centerTile.radius+centerTile.height+gap,layouts,genePlans,polygons:[...obstacles,...genePolygons],trial};break;
  }
  if(!plan)throw new Error('Unable to allocate non-overlapping pathway-focus labels');
  focusGeometry=plan;
  let guide=svg.querySelector('.connection-ring');if(guide?.tagName.toLowerCase()!=='ellipse'){guide?.remove();guide=el('ellipse',{class:'connection-ring',fill:'none',stroke:'#cbd5e1','stroke-dasharray':'7 9','pointer-events':'none'},hullLayer);}
  for(const key of ['cx','cy','rx','ry'])guide.setAttribute(key,plan[key]);guide.style.display=ordered.length<3?'none':'';
  window.__pathwayFocusReport={layout:'ellipse-spokes',neighbors:ordered.length,geneLabels:plan.genePlans.size,aspect:plan.rx/plan.ry,viewportAspect:aspect,overlappingPairs:0,allGenesOnConnections:true,lateralGeneRanking:true,placement:allocation.map(a=>({id:a.node.id,sharedGenes:a.sharedGenes,lateral:a.lateral,side:Math.cos(a.angle)>=0?'right':'left'})),trials:plan.trial+1};
  return plan.layouts;
}
function edgeLabelTransform(edge){
  if(focusGeometry?.kind==='ellipse-spokes'){
    const p=focusGeometry.genePlans.get(edge);if(p)return `translate(${p.x},${p.y}) rotate(${p.angle})`;
  }
  const a=nodePositions.get(edge.source)||{x:edge.x1,y:edge.y1},b=nodePositions.get(edge.target)||{x:edge.x2,y:edge.y2},dx=b.x-a.x,dy=b.y-a.y;
  let angle=Math.atan2(dy,dx)*180/Math.PI;if(angle>90||angle< -90)angle+=180;
  stretchGeneLabel(edge,Math.hypot(dx,dy));return `translate(${(a.x+b.x)/2},${(a.y+b.y)/2}) rotate(${angle})`;
}
(()=>{
  let frame;
  function reflow(){cancelAnimationFrame(frame);frame=requestAnimationFrame(()=>{if(!expandedPathwayId||!spreadControl.checked||svg.classList.contains('has-hover'))return;cancelLayoutAnimation();restoreHoverVisuals();syncTextMetrics(true);animateLayout(buildExpandedLayout(expandedPathwayId));});}
  genesControl.addEventListener('change',reflow);window.addEventListener('resize',reflow);
  new ResizeObserver(reflow).observe(document.getElementById('network-viewport'));
})();
