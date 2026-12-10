// Choose a module shelf arrangement whose bounds match the visible map panel.
function packModuleTiles(tiles,aspect,gap=100){
  if(!tiles.length)return [];
  const maxWidth=Math.max(...tiles.map(t=>t.width)),sumWidth=tiles.reduce((s,t)=>s+t.width+gap,0);
  let best=null;
  for(let trial=0;trial<=80;trial++){
    const limit=maxWidth+(sumWidth-maxWidth)*trial/80;let x=0,y=0,rowHeight=0,width=0;const result=[];
    for(const tile of tiles){if(x&&x+tile.width>limit){x=0;y+=rowHeight+gap;rowHeight=0;}result.push({...tile,x,y});width=Math.max(width,x+tile.width);rowHeight=Math.max(rowHeight,tile.height);x+=tile.width+gap;}
    const height=y+rowHeight,area=tiles.reduce((s,t)=>s+t.width*t.height,0);
    const score=Math.abs(Math.log(width/height/aspect))+.12*(1-area/(width*height));
    if(!best||score<best.score)best={score,result,width,height};
  }
  return best.result;
}
(()=>{
  const root=document.getElementById('network'),panel=document.getElementById('network-viewport');if(!root||!panel)return;
  const adjacent=root.dataset.pathwayLabels==='adjacent';
  const originals=new Map(payload.nodes.map(n=>[n.id,{...n}]));
  let signature='',busy=false;
  function reflow(){
    if(busy||expandedPathwayId||selectedModuleId)return;busy=true;
    try{
      const aspect=Math.max(.4,panel.clientWidth/Math.max(1,panel.clientHeight)),scale=textScale();
      const key=Math.round(aspect*100)+'|'+scale;
      if(!adjacent&&key===signature)return;
      const labelBounds=new Map([...labelElements].map(([id,label])=>[id,label.querySelector('rect').getBBox()]));
      const captionBounds=new Map([...moduleLabelLayer.querySelectorAll('.module-label')].map(label=>[
        label.dataset.module,label.querySelector('rect').getBBox()
      ]));
      const measuredKey=adjacent?[key,...[...labelBounds.values(),...captionBounds.values()]
        .map(({x,y,width,height})=>`${x},${y},${width},${height}`)].join('|'):key;
      if(measuredKey===signature)return;signature=measuredKey;
      const groups=new Map();for(const n of originals.values()){const id=String(n.module);if(!groups.has(id))groups.set(id,[]);groups.get(id).push(n);}
      const spacing=adjacent?12:24;
      const tiles=[...groups].map(([id,nodes])=>{
        nodes.sort((a,b)=>a.py-b.py||a.px-b.px||a.id.localeCompare(b.id));
        const items=nodes.map(n=>{const rect=labelBounds.get(n.id);return{id:n.id,rect,labelWidth:rect.width,labelHeight:rect.height,radius:n.radius*(adjacent?scale:Math.sqrt(scale))+6};});
        const plan=moduleFocusCards(items,groups.size===1?aspect:1.5,spacing,scale),module=moduleById.get(id),caption=captionBounds.get(id);
        const header=caption?caption.height+spacing*2:spacing;
        return{id,nodes,plan,module,caption,header,width:Math.max(plan.width,(caption?.width||0)+spacing*2)+spacing*2,height:header+plan.height+spacing*2};
      }).sort((a,b)=>b.height-a.height||b.width-a.width||a.id.localeCompare(b.id));
      const packed=packModuleTiles(tiles,aspect,45);
      for(const tile of packed){
        const shiftX=tile.x+(tile.width-tile.plan.width)/2,shiftY=tile.y+tile.header,points=[];
        for(const card of tile.plan.cards){
          const n=nodeById.get(card.id);n.px=shiftX+card.x+card.radius+spacing;n.py=shiftY+card.y+card.height/2;
          n.label_x=shiftX+card.x+card.radius*2+spacing*2-card.rect.x;n.label_y=shiftY+card.y+(card.height-card.labelHeight)/2-card.rect.y;
          points.push({x:n.px,y:n.py});
        }
        const m=tile.module;
        if(m){const cx=tile.x+tile.width/2,cy=tile.y+tile.header+tile.plan.height/2;
          Object.assign(m,{px:cx-tile.caption.x-tile.caption.width/2,py:tile.y+spacing-tile.caption.y,centroid_px:cx,centroid_py:cy,leader_x1:cx,leader_y1:tile.y+spacing+tile.caption.height,leader_x2:cx,leader_y2:cy});
          const padded=points.flatMap(p=>[[-25,-25],[-25,25],[25,-25],[25,25]].map(([dx,dy])=>({x:p.x+dx,y:p.y+dy})));
          const outline=moduleHullPoints(padded,12).map(p=>`${p.x},${p.y}`).join(' '),current=payload.modulePolygons.find(p=>String(p.module)===tile.id);
          if(current)current.points=outline;root.querySelector(`.module-hull[data-module="${tile.id}"]`)?.setAttribute('points',outline);
        }
      }
      if(adjacent)root.dataset.overviewPaired='true';
    }finally{busy=false;}
  }
  if(adjacent){
    const restoreLabels=restoreOverviewLabels;
    // The cards already reserve space for the title, marker and measured label.
    restoreOverviewLabels=function(){
      if(!attachedPathwayOverview()){restoreLabels();return;}
      for(const label of moduleLabelLayer.querySelectorAll('.module-label')){
        const module=moduleById.get(label.dataset.module);
        label.dataset.x=module.px;label.dataset.y=module.py;
        setLabelTransform(label,false);
      }
      for(const hull of payload.modulePolygons){
        root.querySelector(`.module-hull[data-module="${hull.module}"]`)?.setAttribute('points',hull.points);
      }
    };
  }
  const restore=restoreOriginalPositions;
  restoreOriginalPositions=function(){reflow();restore();};
  let frame;
  function resize(){cancelAnimationFrame(frame);frame=requestAnimationFrame(()=>{if(root.classList.contains('has-hover'))return;if(selectedModuleId){layoutModuleFocus();return;}if(!expandedPathwayId&&!selectedModuleId){restoreOriginalPositions();window.__avoidTextCollisions?.();window.__enrichmentCamera?.layoutComplete();}});}
  new ResizeObserver(resize).observe(panel);window.addEventListener('resize',resize);document.fonts?.ready.then(resize);resize();
})();
