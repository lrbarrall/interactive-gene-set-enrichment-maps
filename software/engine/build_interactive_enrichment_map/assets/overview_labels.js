/* Shared measured overview packing; retains every pathway label. */
function labelCollisionIndex(boxes,cellSize=256) {
  const columns=new Map();
  function add(box){
    for(let x=Math.floor((box.x-box.width/2)/cellSize);x<=Math.floor((box.x+box.width/2)/cellSize);x++){
      if(!columns.has(x))columns.set(x,new Map());const column=columns.get(x);
      for(let y=Math.floor((box.y-box.height/2)/cellSize);y<=Math.floor((box.y+box.height/2)/cellSize);y++){
        if(!column.has(y))column.set(y,[]);column.get(y).push(box);
      }
    }
  }
  function clear(point,width,height,padding){
    const x0=Math.floor((point.x-width/2-padding)/cellSize),x1=Math.floor((point.x+width/2+padding)/cellSize);
    const y0=Math.floor((point.y-height/2-padding)/cellSize),y1=Math.floor((point.y+height/2+padding)/cellSize);
    for(let x=x0;x<=x1;x++){
      const column=columns.get(x);if(!column)continue;
      for(let y=y0;y<=y1;y++)for(const other of column.get(y)||[]){
        if(Math.abs(point.x-other.x)<(width+other.width)/2+padding&&Math.abs(point.y-other.y)<(height+other.height)/2+padding)return false;
      }
    }
    return true;
  }
  boxes.forEach(add);return {add,clear};
}

function restoreOverviewLabels() {
  const modules=[...moduleLabelLayer.querySelectorAll('.module-label')];
  for(const label of modules){
    const module=moduleById.get(label.dataset.module);
    label.dataset.x=module.px;label.dataset.y=module.py;
    setLabelTransform(label,false);
    const leader=moduleLinkLayer.querySelector(`[data-module="${module.module}"]`);
    leader.setAttribute('x2',module.leader_x2);leader.setAttribute('y2',module.leader_y2);
  }
  const obstacles=payload.nodes.map(node=>({x:node.px,y:node.py,width:node.radius*textScale()*2+10,height:node.radius*textScale()*2+10}));
  const items=[...modules,...labelElements.values()].map(label=>{
    const rect=label.querySelector('rect').getBBox();
    return {label,rect,module:label.classList.contains('module-label'),
      x:Number(label.dataset.x)+rect.x+rect.width/2,
      y:Number(label.dataset.y)+rect.y+rect.height/2,
      width:rect.width+8,height:rect.height+8};
  }).sort((a,b)=>Number(b.module)-Number(a.module)||b.width*b.height-a.width*a.height);
  // Increase drawing space when larger text exceeds the fixed overview area.
  // Term membership, statistics and marker coordinates remain unchanged.
  const area=items.reduce((sum,item)=>sum+(item.width+12)*(item.height+12),0);
  const factor=Math.max(1,Math.sqrt(area/(2800*1800*.48)));
  viewBoxWidth=Math.max(2800,Math.ceil(2800*factor));
  viewBoxHeight=Math.max(1800,Math.ceil(1800*factor));
  svg.setAttribute('viewBox',`0 0 ${viewBoxWidth} ${viewBoxHeight}`);
  const placed=[],collisions=labelCollisionIndex(obstacles);
  const searchLimit=Math.max(6000,Math.ceil(Math.sqrt(area)*3));
  for(const item of items){
    const clear=p=>collisions.clear(p,item.width,item.height,4);
    let point={x:item.x,y:item.y};
    if(!clear(point)){
      point=null;
      // Search around this label's own anchor on all sides of the drawing.
      // Unbounded coordinates are fitted by the shared camera; this avoids
      // overflow rows with long leaders crossing the whole network.
      for(let radius=18;!point&&radius<searchLimit;radius+=24){
        const count=Math.max(16,Math.ceil(radius*Math.PI*2/36));
        for(let index=0;index<count;index++){
          const angle=index/count*Math.PI*2;
          const candidate={x:item.x+Math.cos(angle)*radius,y:item.y+Math.sin(angle)*radius};
          if(clear(candidate)){point=candidate;break;}
        }
      }
    }
    if(!point){
      const bottom=Math.max(...obstacles.concat(placed).map(box=>box.y+box.height/2));
      point={x:item.x,y:bottom+item.height/2+24};
    }
    placed.push({...item,...point});collisions.add({...point,width:item.width,height:item.height});
    const x=point.x-item.rect.x-item.rect.width/2,y=point.y-item.rect.y-item.rect.height/2;
    if(item.module){
      item.label.dataset.x=x;item.label.dataset.y=y;setLabelTransform(item.label,false);
      const module=moduleById.get(item.label.dataset.module);
      const leader=moduleLinkLayer.querySelector(`[data-module="${module.module}"]`);
      leader.setAttribute('x2',point.x);leader.setAttribute('y2',point.y);
    }else{
      const position={...nodePositions.get(item.label.dataset.id),labelX:x,labelY:y};
      applyNodeLayout(item.label.dataset.id,position);
    }
  }
  applyZoom(false);
  window.__enrichmentCamera?.layoutComplete();
}
