function attachedPathwayOverview(){
  return svg.dataset.overviewPaired==='true'&&!selectedModuleId&&!expandedPathwayId;
}

// In focus views, reserve connection text before placing pathway names.
function arrangeModuleLabels(attempt=0){
  const protectedLabels=new Set(),bounds=new WeakMap();
  const intersects=(a,b)=>{
    const box=p=>{let r=bounds.get(p);if(!r){r={left:Math.min(...p.map(q=>q.x)),right:Math.max(...p.map(q=>q.x)),top:Math.min(...p.map(q=>q.y)),bottom:Math.max(...p.map(q=>q.y))};bounds.set(p,r);}return r;};
    const x=box(a),y=box(b);return x.left<y.right&&x.right>y.left&&x.top<y.bottom&&x.bottom>y.top&&focusPolygonsOverlap(a,b);
  };
  if(expandedPathwayId||typeof focusRectPolygon!=='function')return protectedLabels;
  const visible=g=>{const s=getComputedStyle(g);return s.display!=='none'&&s.visibility!=='hidden'&&(g.classList.contains('edge-gene-label')?genesControl.checked:+s.opacity>.001);};
  const polygons=[],markerPolygons=[],modules=new Map(),gap=12*Math.sqrt(textScale());
  for(const node of payload.nodes){
    const label=labelElements.get(node.id),marker=markerElements.get(node.id),p=nodePositions.get(node.id);
    if(!p||!label||!visible(label)||!visible(marker))continue;
    const id=String(node.module);if(!modules.has(id))modules.set(id,[]);modules.get(id).push({node,label,p});
    const r=node.radius*(p.nodeScale||1)*Math.sqrt(textScale())+gap;
    markerPolygons.push(focusRectPolygon(p.x,p.y,0,{x:-r,y:-r,width:r*2,height:r*2},0));
  }
  const adjacent=attachedPathwayOverview();
  const fixedLabels=[...moduleLabelLayer.querySelectorAll('.module-label')];
  if(adjacent)fixedLabels.push(...labelElements.values());
  const titlePolygons=fixedLabels.filter(visible).map(g=>{
    const b=g.querySelector('rect').getBBox(),m=svg.getCTM().inverse().multiply(g.getCTM());
    return [[b.x,b.y],[b.x+b.width,b.y],[b.x+b.width,b.y+b.height],[b.x,b.y+b.height]].map(([x,y])=>({x:m.a*x+m.c*y+m.e,y:m.b*x+m.d*y+m.f}));
  });
  let geneConflicts=0;const geneOptions=[];
  const genes=[...edgeLabelElements].filter(([e,g])=>visible(g)).sort((a,b)=>b[0].shared_gene_symbols.length-a[0].shared_gene_symbols.length);
  for(const [edge,group] of genes){
    const a=nodePositions.get(edge.source),b=nodePositions.get(edge.target);if(!a||!b)continue;
    const dx=b.x-a.x,dy=b.y-a.y,length=Math.hypot(dx,dy);if(!length)continue;
    let angle=Math.atan2(dy,dx)*180/Math.PI;if(angle>90||angle< -90)angle+=180;
    const box=focusGeneText(edge,length*.46);let best=null;const options=[];
    for(const fraction of [.5,.35,.65,.23,.77,.42,.58,.17,.83,.12,.88]){
      const x=a.x+dx*fraction,y=a.y+dy*fraction,polygon=focusRectPolygon(x,y,angle,box,gap/2);
      const fixedCollisions=[...markerPolygons,...titlePolygons].filter(p=>intersects(p,polygon)).length;
      if(!fixedCollisions)options.push({x,y,angle,polygon,collisions:0});
      const collisions=[...markerPolygons,...titlePolygons,...polygons].filter(p=>intersects(p,polygon)).length;
      if(!best||collisions<best.collisions)best={x,y,angle,polygon,collisions};
    }
    geneOptions.push({group,options});
    group.setAttribute('transform',`translate(${best.x},${best.y}) rotate(${best.angle})`);
    group.dataset.connectionAnchored='true';protectedLabels.add(group);polygons.push(best.polygon);geneConflicts+=best.collisions;
  }
  // Small modules can jointly allocate every list, avoiding a greedy crossing.
  if(geneConflicts&&geneOptions.length<=15){
    let visits=0;const solution=[];
    function solve(index){if(++visits>30000)return false;if(index===geneOptions.length)return true;
      for(const option of geneOptions[index].options){if(solution.some(p=>intersects(p.polygon,option.polygon)))continue;solution.push(option);if(solve(index+1))return true;solution.pop();}return false;}
    if(solve(0)){polygons.length=0;solution.forEach((p,i)=>{geneOptions[i].group.setAttribute('transform',`translate(${p.x},${p.y}) rotate(${p.angle})`);polygons.push(p.polygon);});geneConflicts=0;}
  }
  if(geneConflicts&&selectedModuleId&&geneOptions.length<=15&&attempt<8){
    const members=modules.get(String(selectedModuleId))||[];
    const cx=members.reduce((s,m)=>s+m.p.x,0)/members.length,cy=members.reduce((s,m)=>s+m.p.y,0)/members.length,points=[];
    for(const {node,p} of members){const next={...p,x:cx+(p.x-cx)*1.3,y:cy+(p.y-cy)*1.3};applyNodeLayout(node.id,next);points.push(next);}
    svg.querySelector(`.module-hull[data-module="${selectedModuleId}"]`)?.setAttribute('points',moduleHullPoints(points,30).map(p=>`${p.x},${p.y}`).join(' '));
    for(const edge of payload.edges)updateEdgePosition(edge);
    return arrangeModuleLabels(attempt+1);
  }
  if(adjacent){
    for(const label of fixedLabels)protectedLabels.add(label);
    return protectedLabels;
  }
  const pathwayPolygons=[],placements=[];
  for(const [id,members] of modules){
    const cx=members.reduce((s,m)=>s+m.p.x,0)/members.length,cy=members.reduce((s,m)=>s+m.p.y,0)/members.length;
    const hull=svg.querySelector(`.module-hull[data-module="${id}"]`);
    const points=hull?.getAttribute('points')?.trim().split(/\s+/).map(p=>{const [x,y]=p.split(',').map(Number);return{x,y};})||members.map(m=>m.p);
    members.sort((a,b)=>Math.atan2(a.p.y-cy,a.p.x-cx)-Math.atan2(b.p.y-cy,b.p.x-cx)||a.node.id.localeCompare(b.node.id));
    for(const {node,label,p} of members){
      const rect=label.querySelector('rect').getBBox();let ux=p.x-cx,uy=p.y-cy,len=Math.hypot(ux,uy);
      if(len<1){ux=1;uy=0;len=1;}ux/=len;uy/=len;
      // A supporting half-plane keeps the entire name box beyond the hull.
      const boundary=Math.max(...points.map(q=>(q.x-cx)*ux+(q.y-cy)*uy));
      const support=Math.abs(ux)*rect.width/2+Math.abs(uy)*rect.height/2;
      let distance=boundary+support+gap*2,chosen;
      for(let trial=0;trial<2000;trial++){
        const x=cx+ux*distance,y=cy+uy*distance,polygon=focusRectPolygon(x,y,0,{x:-rect.width/2,y:-rect.height/2,width:rect.width,height:rect.height},gap/2);
        if(![...polygons,...markerPolygons,...titlePolygons,...pathwayPolygons].some(q=>intersects(q,polygon))){chosen={x,y,polygon};break;}
        distance+=Math.max(gap,Math.min(rect.width,rect.height)/3);
      }
      if(!chosen)throw Error('Unable to repel pathway label '+node.id);
      const labelX=chosen.x-rect.x-rect.width/2,labelY=chosen.y-rect.y-rect.height/2;
      setLabelPosition(node,{...p,labelX,labelY,labelScale:1});
      label.dataset.outsideModule='true';protectedLabels.add(label);pathwayPolygons.push(chosen.polygon);
      placements.push({id:node.id,module:id,clearance:distance-support-boundary});
    }
  }
  window.__moduleLabelReport={pathways:placements.length,geneLabels:genes.length,genesOnConnections:true,geneConflicts,placements};
  return protectedLabels;
}
