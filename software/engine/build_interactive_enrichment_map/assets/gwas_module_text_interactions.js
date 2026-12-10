// Module isolation and scalable labels adapted from the user's Hypothalamus viewer (14 November 2026).
// Text size is a display preference; graph data and marker positions are preserved.
function textScale() {
  return Number(document.getElementById('text-size').value) / 100;
}

// Look up only nearby rectangles while retaining the same exact collision
// rule and placement order. Large text must not scan every prior label for
// every candidate point in the packing spiral.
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

function syncTextMetrics(focused) {
  const scale=textScale();
  svg.style.setProperty('--map-text-scale',scale);
  labelElements.forEach(label=>{
    label.querySelectorAll('tspan').forEach((span,index)=>
      span.setAttribute('dy',index===0?0:(selectedModuleId?32:20)*scale*1.08));
    decorateLabel(label);
  });
  moduleLabelLayer.querySelectorAll('.module-label').forEach(label=>{
    label.querySelectorAll('tspan').forEach((span,index)=>
      span.setAttribute('dy',index===0?0:(selectedModuleId?42:26)*scale*1.08));
    decorateLabel(label,10*scale,6*scale);
  });
  edgeLabelElements.forEach(group=>{
    const spans=[...group.querySelectorAll('tspan')];
    spans.forEach((span,index)=>span.setAttribute('dy',index===0?-(spans.length-1)*9*scale:18*scale));
  });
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

function changeTextSize() {
  cancelLayoutAnimation();restoreHoverVisuals();
  const control=document.getElementById('text-size');
  document.getElementById('text-size-value').textContent=control.value+'%';
  control.setAttribute('aria-valuetext',control.value+' percent');
  if(selectedModuleId){layoutModuleFocus();return;}
  const focused=Boolean(expandedPathwayId&&spreadControl.checked);
  syncTextMetrics(focused);
  if(focused){setCanvasSize(true);animateLayout(buildExpandedLayout(expandedPathwayId));}
  else restoreOriginalPositions();
}

// Build a separate canvas for the selected module. The frozen graph is untouched.
function moduleHullPoints(points,padding=75) {
  const sorted=points.map(p=>({x:p.x,y:p.y})).sort((a,b)=>a.x-b.x||a.y-b.y);
  const cross=(a,b,c)=>(b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x);
  const half=values=>{const result=[];for(const p of values){while(result.length>1&&cross(result.at(-2),result.at(-1),p)<=0)result.pop();result.push(p);}return result;};
  const hull=half(sorted).slice(0,-1).concat(half([...sorted].reverse()).slice(0,-1));
  const cx=points.reduce((sum,p)=>sum+p.x,0)/points.length,cy=points.reduce((sum,p)=>sum+p.y,0)/points.length;
  return hull.map(p=>{const d=Math.hypot(p.x-cx,p.y-cy)||1;return{x:p.x+(p.x-cx)/d*padding,y:p.y+(p.y-cy)/d*padding};});
}

function layoutModuleFocus(resetZoom=false) {
  if(!selectedModuleId)return;
  cancelLayoutAnimation();restoreHoverVisuals();focusGeometry=null;
  svg.classList.remove('focus-layout');
  syncTextMetrics(false);
  const members=nodesByModule.get(selectedModuleId)||[];
  const width=2200+Math.max(0,members.length-4)*65;
  const height=1400+Math.max(0,members.length-4)*35;
  const title=moduleLabelLayer.querySelector(`[data-module="${selectedModuleId}"]`);
  const caption=title.querySelector('rect').getBBox();
  title.dataset.x=width/2-caption.x-caption.width/2;
  title.dataset.y=70-caption.y;setLabelTransform(title,false);
  const captionBox={x:width/2,y:70+caption.height/2,width:caption.width+40,height:caption.height+40};
  const x0=width*.19,x1=width*.81,y0=70+caption.height+180,y1=height-180;
  const minX=Math.min(...members.map(n=>n.px)),maxX=Math.max(...members.map(n=>n.px));
  const minY=Math.min(...members.map(n=>n.py)),maxY=Math.max(...members.map(n=>n.py));
  const points=members.map((node,index)=>({node,
    x:x0+(node.px-minX)/(maxX-minX||1)*(x1-x0),
    y:y0+(node.py-minY)/(maxY-minY||1)*(y1-y0),
    radius:node.radius*1.45*textScale()+6,index}));
  // Separate nearby markers before packing their larger text labels.
  for(let step=0;step<100;step++)for(let i=0;i<points.length;i++)for(let j=i+1;j<points.length;j++){
    const a=points[i],b=points[j];let dx=b.x-a.x,dy=b.y-a.y,d=Math.hypot(dx,dy);
    const minimum=a.radius+b.radius+Number(spacingControl.value);
    if(d>=minimum)continue;
    if(d<.001){dx=Math.cos(j*2.4);dy=Math.sin(j*2.4);d=1;}
    const push=(minimum-d)/2+.1;
    a.x-=dx/d*push;a.y-=dy/d*push;b.x+=dx/d*push;b.y+=dy/d*push;
  }
  const obstacles=[captionBox,...points.map(p=>({x:p.x,y:p.y,width:p.radius*2*1.3,height:p.radius*2*1.3}))];
  const items=points.map(point=>{
    const rect=labelElements.get(point.node.id).querySelector('rect').getBBox();
    return{point,rect,width:rect.width*1.34+12,height:rect.height*1.34+12,
      desiredX:point.x,desiredY:point.y-point.radius-30-rect.height/2};
  }).sort((a,b)=>b.width*b.height-a.width*a.height);
  const placed=[],targets=new Map(),padding=Number(spacingControl.value),collisions=labelCollisionIndex(obstacles);
  for(const item of items){
    const clear=p=>p.y-item.height/2>captionBox.y+captionBox.height/2+30&&
      collisions.clear(p,item.width,item.height,padding);
    let position={x:item.desiredX,y:item.desiredY};
    if(!clear(position)){
      position=null;
      for(let radius=24;!position&&radius<12000;radius+=24){
        const count=Math.max(16,Math.ceil(radius*Math.PI*2/36));
        for(let index=0;index<count;index++){
          const angle=index/count*Math.PI*2;
          const candidate={x:item.desiredX+Math.cos(angle)*radius,y:item.desiredY+Math.sin(angle)*radius};
          if(clear(candidate)){position=candidate;break;}
        }
      }
    }
    if(!position)throw new Error('Unable to place module label.');
    placed.push({...position,width:item.width,height:item.height});
    collisions.add(placed.at(-1));
    targets.set(item.point.node.id,{x:item.point.x,y:item.point.y,
      labelX:position.x-item.rect.x-item.rect.width/2,labelY:position.y-item.rect.y-item.rect.height/2,
      nodeScale:1.45,labelScale:1});
  }
  const hullPoints=moduleHullPoints(points);
  hullLayer.querySelector(`.module-hull[data-module="${selectedModuleId}"]`)
    .setAttribute('points',hullPoints.map(p=>`${p.x},${p.y}`).join(' '));
  const boxes=[captionBox,...placed,...obstacles,...hullPoints.map(p=>({...p,width:1,height:1}))];
  const left=Math.min(...boxes.map(b=>b.x-b.width/2))-60;
  const top=Math.min(...boxes.map(b=>b.y-b.height/2))-60;
  const right=Math.max(...boxes.map(b=>b.x+b.width/2))+60;
  const bottom=Math.max(...boxes.map(b=>b.y+b.height/2))+60;
  viewBoxWidth=right-left;viewBoxHeight=bottom-top;
  svg.setAttribute('viewBox',`${left} ${top} ${viewBoxWidth} ${viewBoxHeight}`);
  if(resetZoom){zoomIndex=0;window.__enrichmentCamera?.newView();}
  applyZoom(false);animateLayout(targets);
}

let selectedModuleId=null;

function internalModuleEdges(moduleId) {
  const key=String(moduleId);
  return payload.edges.filter(edge=>String(nodeById.get(edge.source).module)===key&&
    String(nodeById.get(edge.target).module)===key);
}

function clearModuleSelection() {
  selectedModuleId=null;
  svg.classList.remove('module-selection');
  viewport.classList.remove('module-viewport');
  delete svg.dataset.selectedModule;
  svg.setAttribute('aria-label','GWAS pathway network');
  document.getElementById('node-count').textContent=payload.nodes.length;
  document.getElementById('edge-count').textContent=payload.edges.length;
  for(const hull of payload.modulePolygons){
    hullLayer.querySelector(`.module-hull[data-module="${hull.module}"]`).setAttribute('points',hull.points);
  }
  svg.querySelectorAll('.is-module-member').forEach(item=>item.classList.remove('is-module-member'));
  svg.querySelectorAll('.module-hull,.module-link,.module-label').forEach(item=>{
    item.classList.remove('dimmed','is-active','is-selected');
    if(item.matches('.module-label'))item.setAttribute('aria-pressed','false');
  });
}

function setModuleReadout() {
  const module=moduleById.get(selectedModuleId);
  if(!module)return;
  hoverSummary.replaceChildren();
  const title=document.createElement('strong');title.textContent=module.theme_label;
  const text=document.createElement('span');
  text.textContent='Only this module is shown. Click its title again, Return to modules, or press Escape to restore the overview.';
  hoverSummary.append(title,text);
}

function highlightModuleSelection() {
  const ids=new Set((nodesByModule.get(selectedModuleId)||[]).map(node=>node.id));
  const edges=internalModuleEdges(selectedModuleId);
  svg.classList.add('has-selection','module-selection');
  viewport.classList.add('module-viewport');
  svg.dataset.selectedModule=selectedModuleId;
  svg.querySelectorAll('.node-marker,.label-group[data-id],.label-link').forEach(item=>{
    const member=ids.has(item.dataset.id);
    item.classList.toggle('dimmed',!member);
    item.classList.toggle('is-module-member',member);
    item.classList.toggle('is-active',member);
    item.classList.remove('is-selected','is-expanded');
    if(item.matches('.label-group'))item.setAttribute('aria-pressed','false');
  });
  svg.querySelectorAll('.edge,.edge-gene-label').forEach(item=>{
    const internal=ids.has(item.dataset.source)&&ids.has(item.dataset.target);
    item.classList.toggle('is-related',internal);
    item.classList.toggle('dimmed',!internal);
    item.classList.remove('is-inspected');
  });
  svg.querySelectorAll('.module-hull,.module-link,.module-label').forEach(item=>{
    const selected=String(item.dataset.module)===selectedModuleId;
    item.classList.toggle('is-active',selected);
    item.classList.toggle('is-selected',selected);
    item.classList.toggle('dimmed',!selected);
    if(item.matches('.module-label'))item.setAttribute('aria-pressed',String(selected));
  });
  const module=moduleById.get(selectedModuleId);
  document.getElementById('node-count').textContent=ids.size;
  document.getElementById('edge-count').textContent=edges.length;
  svg.setAttribute('aria-label',module.theme_label+' module pathway network');
  focusStatus.textContent=`Module focus · ${module.theme_label} · ${ids.size} pathways · ${edges.length} internal connections`;
  document.getElementById('restore-overview').disabled=false;
}

function selectModule(moduleId,event) {
  window.__enrichmentCamera?.newView();
  event?.stopPropagation();
  const key=String(moduleId);
  if(!moduleById.has(key))return;
  if(selectedModuleId===key){resetAll();return;}
  resetExpandedNeighborhood();
  selectedModuleId=key;
  highlightModuleSelection();layoutModuleFocus(true);setModuleReadout();renderModuleDetails(key);
  if(!event)viewport.scrollIntoView({block:'nearest',behavior:'instant'});
}

function renderModuleDetails(moduleId) {
  const module=moduleById.get(moduleId);
  const members=nodesByModule.get(moduleId)||[];
  const edges=internalModuleEdges(moduleId).sort((a,b)=>(b.similarity??b.jaccard)-(a.similarity??a.jaccard));
  const panel=document.getElementById('details');panel.replaceChildren();
  const title=document.createElement('strong');title.textContent=module.theme_label;
  const stats=document.createElement('p');stats.className='evidence-facts';
  stats.textContent=`Module ${moduleId} · ${members.length} pathways · ${edges.length} internal connections. Select a pathway to inspect its neighborhood.`;
  const scroll=document.createElement('div');scroll.className='connection-scroll';
  const table=document.createElement('table');table.setAttribute('aria-label','Connections within the selected module');
  const header=document.createElement('thead'),headRow=document.createElement('tr');
  for(const text of ['Pathway 1','Pathway 2','Shared prioritized genes',payload.meta.similarity_label||'Jaccard']){
    const th=document.createElement('th');th.scope='col';th.textContent=text;headRow.append(th);
  }
  header.append(headRow);table.append(header);
  const body=document.createElement('tbody');
  for(const edge of edges){
    const row=document.createElement('tr');
    row.dataset.source=edge.source;row.dataset.target=edge.target;
    for(const id of [edge.source,edge.target]){
      const cell=document.createElement('td'),button=document.createElement('button');
      button.type='button';button.className='connection-pick';button.textContent=nodeById.get(id).description;
      button.addEventListener('click',()=>expandNeighborhood(id));cell.append(button);row.append(cell);
    }
    const genes=document.createElement('td');genes.textContent=edge.shared_gene_symbols.replaceAll(';',', ');
    const jaccard=document.createElement('td');jaccard.textContent=fmt(edge.similarity??edge.jaccard,3);
    row.append(genes,jaccard);body.append(row);
    row.addEventListener('pointerenter',()=>{
      edgeElements.get(edge).classList.add('is-inspected');
      edgeLabelElements.get(edge)?.classList.add('is-inspected');
    });
    row.addEventListener('pointerleave',()=>{
      edgeElements.get(edge).classList.remove('is-inspected');
      edgeLabelElements.get(edge)?.classList.remove('is-inspected');
    });
  }
  table.append(body);scroll.append(table);panel.append(title,stats,scroll);
  if(!edges.length){const empty=document.createElement('p');empty.textContent='This module has no internal connections in the supplied map.';panel.append(empty);}
}

// Shared genes remain in the details table; the optional map labels are off by default.
const spreadControl = document.getElementById('spread-tiles');
const genesControl = document.getElementById('show-edge-genes');
const spacingControl = document.getElementById('tile-spacing');
const hoverSummary = document.getElementById('hover-summary');
const focusStatus = document.getElementById('focus-status');
let layoutFrame = null;
let hoverId=null;
var focusGeometry=null; // Hoisted: edge labels are drawn before interaction setup.
const overviewDimensions={width:2800,height:1800};
const focusDimensions={width:5600,height:4200};
const hoverMultiplier=1.3;
const hoverOverlay=el('g',{class:'hover-overlay','pointer-events':'none','aria-hidden':'true'},svg);

function measuredTile(node, selected, related) {
  const rect = labelElements.get(node.id).querySelector('rect').getBBox();
  const labelScale = selected ? 1.3 : 1;
  const nodeScale = selected ? 1.45 : 1;
  const radius = node.radius * nodeScale * textScale() + 4;
  return {id:node.id, rect, labelScale, nodeScale, radius, related,
    width:rect.width*labelScale*1.34+12,
    height:rect.height*labelScale*1.34+12};
}

function buildExpandedLayout(id) {
  const center = nodeById.get(id);
  const neighbors = new Set((relatedEdges.get(id) || [])
    .flatMap(edge => [edge.source, edge.target]).filter(key => key !== id));
  const bounds = {x0:90, x1:viewBoxWidth-90, y0:90, y1:viewBoxHeight-90};
  const cx=viewBoxWidth/2, cy=viewBoxHeight/2;
  const selectedTile=measuredTile(center,true,true);
  const hubRadius=Math.hypot(selectedTile.width/2,selectedTile.radius+82+selectedTile.height)+18;
  const geneHalf=Math.max(0,...(relatedEdges.get(id)||[]).map(edge=>{
    const box=edgeLabelElements.get(edge)?.querySelector('text').getBBox();
    return box?Math.hypot(box.width,box.height)/2+12:0;
  }));
  const circle={cx,cy,radius:Math.max(1080+Number(spacingControl.value)*1.5,hubRadius+geneHalf*2+126,payload.nodes.length>100?neighbors.size*20*textScale():0)};
  focusGeometry=circle;
  let guide=svg.querySelector('.connection-ring');
  if(!guide)guide=el('circle',{class:'connection-ring',fill:'none',stroke:'#cbd5e1','stroke-dasharray':'7 9','pointer-events':'none'},hullLayer);
  guide.setAttribute('cx',cx);guide.setAttribute('cy',cy);guide.setAttribute('r',circle.radius);
  guide.style.display=neighbors.size<3?'none':'';
  const ordered = payload.nodes.filter(node => neighbors.has(node.id))
    .sort((a,b)=>Math.atan2(a.py-center.py,a.px-center.px)-Math.atan2(b.py-center.py,b.px-center.px));
  const neighborIndex = new Map(ordered.map((node,index)=>[node.id,index]));
  const otherNodes = payload.nodes.filter(node => !neighbors.has(node.id) && node.id!==id)
    .sort((a,b)=>Math.atan2(a.py-900,a.px-1400)-Math.atan2(b.py-900,b.px-1400));
  const otherIndex = new Map(otherNodes.map((node,index)=>[node.id,index]));
  const focusNodes=payload.nodes.filter(node=>node.id===id||neighbors.has(node.id));
  const items = focusNodes.map(node => {
    const item = measuredTile(node, node.id===id, neighbors.has(node.id));
    if(node.id===id){
      item.markerX=cx;item.markerY=cy;item.ux=0;item.uy=-1;
      item.desiredX=cx;item.desiredY=cy-item.radius-82-item.height/2;
      circle.hubRadius=Math.hypot(item.width/2,cy-item.desiredY+item.height/2)+18;
    } else {
      const related=neighbors.has(node.id);
      const index=related?neighborIndex.get(node.id):otherIndex.get(node.id);
      const count=related?neighbors.size:otherNodes.length;
      const angle=-Math.PI/2+(index+.18)/Math.max(count,1)*Math.PI*2;
      const radius=related?circle.radius:Math.max(1740+(textScale()-1)*600,circle.radius+600);
      item.ux=Math.cos(angle);item.uy=Math.sin(angle);
      item.markerX=cx+item.ux*radius;item.markerY=cy+item.uy*radius;
      const support=Math.abs(item.ux)*item.width/2+Math.abs(item.uy)*item.height/2;
      item.desiredX=cx+item.ux*(radius+70+support);
      item.desiredY=cy+item.uy*(radius+70+support);
    }
    return item;
  });
  const obstacles=items.map(item=>({x:item.markerX,y:item.markerY,
    width:item.radius*2*hoverMultiplier+12,height:item.radius*2*hoverMultiplier+12}));
  const packed=packExteriorLabels(items,id,circle,bounds,obstacles,Number(spacingControl.value));
  const layouts=new Map();
  for (const item of items) {
    const point=packed.get(item.id);
    layouts.set(item.id, {x:item.markerX, y:item.markerY,
      labelX:point.x-item.rect.width*item.labelScale/2-item.rect.x*item.labelScale,
      labelY:point.y-item.rect.height*item.labelScale/2-item.rect.y*item.labelScale,
      nodeScale:item.nodeScale, labelScale:item.labelScale});
  }
  return layouts;
}

function setCanvasSize(focused){
  svg.classList.toggle('focus-layout',focused);
  syncTextMetrics(focused);
  let dimensions=focused?{width:focusDimensions.width+(textScale()-1)*2200,
    height:focusDimensions.height+(textScale()-1)*1800}:overviewDimensions;
  if(focused&&payload.nodes.length>100){const n=(relatedEdges.get(expandedPathwayId)||[]).length;const scale=textScale();const r=Math.max(1200,n*20*scale);dimensions={width:Math.max(dimensions.width,2*(r+1800*scale)),height:Math.max(dimensions.height,2*(r+1200*scale))};}
  viewBoxWidth=dimensions.width;viewBoxHeight=dimensions.height;
  svg.setAttribute('viewBox',`0 0 ${viewBoxWidth} ${viewBoxHeight}`);
  applyZoom(false);
}

function setLabelPosition(node,layout){
  const label=labelElements.get(node.id);if(!label)return;
  label.dataset.x=layout.labelX;label.dataset.y=layout.labelY;
  setLabelTransform(label,true,layout.labelScale);
  const box=label.querySelector('rect').getBBox();
  const left=layout.labelX+box.x*layout.labelScale;
  const top=layout.labelY+box.y*layout.labelScale;
  const right=left+box.width*layout.labelScale,bottom=top+box.height*layout.labelScale;
  const link=labelLinkElements.get(node.id);
  if(link){link.setAttribute('x1',layout.x);link.setAttribute('y1',layout.y);
    link.setAttribute('x2',Math.max(left,Math.min(right,layout.x)));
    link.setAttribute('y2',Math.max(top,Math.min(bottom,layout.y)));}
}

function edgeLabelTransform(edge){
  const source=nodePositions.get(edge.source),target=nodePositions.get(edge.target);
  const a=source||{x:edge.x1,y:edge.y1},b=target||{x:edge.x2,y:edge.y2};
  let x=(a.x+b.x)/2,y=(a.y+b.y)/2;
  const dx=b.x-a.x,dy=b.y-a.y;let angle=Math.atan2(dy,dx)*180/Math.PI;
  if(angle>90||angle< -90)angle+=180;
  if(focusGeometry&&(edge.source===expandedPathwayId||edge.target===expandedPathwayId)){
    const other=edge.source===expandedPathwayId?b:a;
    const ux=(other.x-focusGeometry.cx)/focusGeometry.radius;
    const uy=(other.y-focusGeometry.cy)/focusGeometry.radius;
    const text=edgeLabelElements.get(edge)?.querySelector('text');
    const box=text?.getBBox();
    const half=box?Math.hypot(box.width,box.height)/2+12:132;
    const radius=Math.min(focusGeometry.radius-half-50,
      Math.max(focusGeometry.radius*.65,focusGeometry.hubRadius+half+38));
    x=focusGeometry.cx+ux*radius;
    y=focusGeometry.cy+uy*radius;
  }
  return `translate(${x},${y}) rotate(${angle})`;
}

function cancelLayoutAnimation() {
  if (layoutFrame!==null) cancelAnimationFrame(layoutFrame);
  layoutFrame=null; svg.classList.remove('layout-moving');
}

function animateLayout(targets) {
  cancelLayoutAnimation();
  const from=new Map(Array.from(nodePositions,([id,position])=>[id,{...position}]));
  const duration=(document.getElementById('auto-fit')?.checked||window.matchMedia('(prefers-reduced-motion: reduce)').matches)?0:320;
  let start=null; svg.classList.add('layout-moving');
  const step=time=>{
    if(start===null) start=time;
    const t=duration?Math.min(1,(time-start)/duration):1;
    const eased=1-Math.pow(1-t,3);
    for(const [id,target] of targets){
      const old=from.get(id), next={};
      for(const key of ['x','y','labelX','labelY','nodeScale','labelScale'])
        next[key]=old[key]+(target[key]-old[key])*eased;
      applyNodeLayout(id,next);
    }
    for(const edge of payload.edges) updateEdgePosition(edge);
    if(t<1) layoutFrame=requestAnimationFrame(step);
    else {layoutFrame=null;svg.classList.remove('layout-moving');window.__enrichmentCamera?.layoutComplete();}
  };
  layoutFrame=requestAnimationFrame(step);
}

function setHoverReadout(node) {
  hoverSummary.replaceChildren();
  if(!node){
    hoverSummary.textContent=expandedPathwayId?'Click another pathway to switch focus. Click the selected tile again or Reset to restore the modules.':'Hover for evidence. Click a pathway to give it more space.';
    return;
  }
  const name=document.createElement('strong'); name.textContent=node.label;
  const info=document.createElement('span'); info.textContent=`Nominal P ${fmt(node.pvalue,5)} · pooled BH FDR ${fmt(node.qvalue,5)} · ${node.core_count} prioritized-gene hits`;
  hoverSummary.append(name,info);
}

function highlightSelection(id) {
  const related=relatedEdges.get(id)||[];
  const active=new Set([id]);related.forEach(edge=>{active.add(edge.source);active.add(edge.target);});
  svg.querySelectorAll('.node-marker,.label-group[data-id],.label-link').forEach(item=>{
    const selected=item.dataset.id===id;
    item.classList.toggle('dimmed',!active.has(item.dataset.id));
    item.classList.toggle('is-active',selected);
    item.classList.toggle('is-selected',selected);
    item.classList.toggle('is-expanded',active.has(item.dataset.id));
    if(item.matches('.label-group'))item.setAttribute('aria-pressed',String(selected));
  });
  svg.querySelectorAll('.edge,.edge-gene-label').forEach(item=>{
    item.classList.remove('is-inspected');
    const isRelated=item.dataset.source===id||item.dataset.target===id;
    item.classList.toggle('dimmed',!isRelated);
    item.classList.toggle('is-related',isRelated);
  });
  focusStatus.textContent=`Focus view · ${active.size-1} connected pathways · unrelated tiles hidden until Reset`;
  if(spreadControl.checked){document.getElementById('node-count').textContent=active.size;document.getElementById('edge-count').textContent=related.length;}
  document.getElementById('restore-overview').disabled=false;
}

function handlePathwayClick(id,event) {
  event?.stopPropagation();
  restoreHoverVisuals();
  if(expandedPathwayId===id){resetAll();return;}
  expandNeighborhood(id);
}

function expandNeighborhood(id) {
  if(!nodeById.has(id))return;
  window.__enrichmentCamera?.newView();
  clearModuleSelection();
  restoreHoverVisuals();
  const entering=!expandedPathwayId;
  expandedPathwayId=id;suppressHover=false;
  svg.classList.toggle('focus-layout',spreadControl.checked);
  svg.classList.add('has-selection');
  if(spreadControl.checked){
    setCanvasSize(true);animateLayout(buildExpandedLayout(id));
  } else {cancelLayoutAnimation();focusGeometry=null;setCanvasSize(false);restoreOriginalPositions();}
  highlightSelection(id);renderDetails(id);setHoverReadout(nodeById.get(id));
  if(!spreadControl.checked)window.__enrichmentCamera?.layoutComplete();
}

function resetExpandedNeighborhood() {
  window.__enrichmentCamera?.newView();
  clearModuleSelection();
  cancelLayoutAnimation();restoreHoverVisuals();expandedPathwayId=null;suppressHover=false;focusGeometry=null;
  setCanvasSize(false);
  svg.classList.remove('focus-layout','has-selection');restoreOriginalPositions();clearFocus();
  focusStatus.textContent='Module overview';document.getElementById('restore-overview').disabled=true;
  svg.querySelectorAll('[aria-pressed]').forEach(item=>item.setAttribute('aria-pressed','false'));
}

function handleBackgroundClick(event) {
  if(event.target.closest('.label-group,.node-marker,.module-hull'))return;
  if(expandedPathwayId||selectedModuleId)resetAll();
}
svg.addEventListener('click',handleBackgroundClick);

function restoreHoverVisuals(){
  hoverId=null;svg.classList.remove('has-hover');
  hoverOverlay.replaceChildren();
  svg.querySelectorAll('.is-hovered,.is-hover-neighbor,.is-hover-related').forEach(item=>item.classList.remove('is-hovered','is-hover-neighbor','is-hover-related'));
  for(const node of payload.nodes){const position=nodePositions.get(node.id);if(position){setMarkerPosition(node,position);setLabelPosition(node,position);}}
}

function focusNode(id) {
  const node=nodeById.get(id);if(!node)return;
  if(selectedModuleId&&String(node.module)!==selectedModuleId)return;
  if(layoutFrame!==null)return;
  restoreHoverVisuals();hoverId=id;
  setHoverReadout(node);
  const hoverEdges=(relatedEdges.get(id)||[]).filter(edge=>!selectedModuleId||
    (String(nodeById.get(edge.source).module)===selectedModuleId&&String(nodeById.get(edge.target).module)===selectedModuleId));
  const active=new Set([id]);hoverEdges.forEach(e=>{active.add(e.source);active.add(e.target);});
  svg.classList.add('has-hover');
  svg.querySelectorAll('.node-marker,.label-group[data-id],.label-link').forEach(item=>{
    item.classList.toggle('is-hovered',item.dataset.id===id);
    item.classList.toggle('is-hover-neighbor',active.has(item.dataset.id)&&item.dataset.id!==id);
  });
  svg.querySelectorAll('.edge,.edge-gene-label').forEach(item=>item.classList.toggle('is-hover-related',item.dataset.source===id||item.dataset.target===id));
  for(const key of active){
    const member=nodeById.get(key),position=nodePositions.get(key);
    setMarkerPosition(member,{...position,nodeScale:position.nodeScale*(key===id?1.3:1.1)});
  }
  const label=labelElements.get(id),position=nodePositions.get(id),box=label.querySelector('rect').getBBox();
  const cx=position.labelX+(box.x+box.width/2)*position.labelScale;
  const cy=position.labelY+(box.y+box.height/2)*position.labelScale;
  const scale=position.labelScale*((focusGeometry||selectedModuleId)?hoverMultiplier:1.65);
  const x=cx-(box.x+box.width/2)*scale,y=cy-(box.y+box.height/2)*scale;
  const copy=label.cloneNode(true);
  for(const attribute of ['data-id','data-module','tabindex','role','aria-label','aria-pressed'])copy.removeAttribute(attribute);
  copy.setAttribute('class','label-group hover-copy');copy.setAttribute('aria-hidden','true');
  copy.setAttribute('transform',`translate(${x},${y}) scale(${scale})`);
  hoverOverlay.appendChild(copy);
}

function focusModule(moduleId) {
  if(expandedPathwayId||selectedModuleId)return;
  restoreHoverVisuals();
  const members=nodesByModule.get(String(moduleId))||[];
  const module=moduleById.get(String(moduleId));
  const ids=new Set(members.map(node=>node.id));
  svg.querySelectorAll('.node-marker,.label-group[data-id],.label-link').forEach(item=>item.classList.toggle('dimmed',!ids.has(item.dataset.id)));
  svg.querySelectorAll('.edge').forEach(item=>item.classList.toggle('dimmed',!ids.has(item.dataset.source)||!ids.has(item.dataset.target)));
  svg.querySelectorAll('.module-hull,.module-link,.module-label').forEach(item=>item.classList.toggle('is-active',String(item.dataset.module)===String(moduleId)));
  hoverSummary.textContent=`${module.theme_label} · ${members.length} pathways. Click a pathway to spread its tiles.`;
}

function moveTooltip(event) {
  const group=event?.target?.closest('[data-id]');
  if(group&&group.dataset.id!==hoverId)focusNode(group.dataset.id);
}

function clearFocus(event) {
  const next=event?.relatedTarget?.closest?.('[data-id]')?.dataset.id;
  if(hoverId&&next===hoverId)return;
  restoreHoverVisuals();
  tooltip.style.opacity=0;
  if(selectedModuleId){highlightModuleSelection();setModuleReadout();return;}
  if(expandedPathwayId){setHoverReadout(nodeById.get(expandedPathwayId));return;}
  setHoverReadout(null);
  svg.querySelectorAll('.dimmed,.is-active,.is-related,.is-expanded,.is-selected,.is-inspected').forEach(item=>item.classList.remove('dimmed','is-active','is-related','is-expanded','is-selected','is-inspected'));
}

function renderDetails(id) {
  const node=nodeById.get(id);if(!node)return;
  const panel=document.getElementById('details');panel.replaceChildren();
  const title=document.createElement('strong');title.textContent=node.label;
  const stats=document.createElement('p');stats.className='evidence-facts';
  stats.textContent=`Nominal P = ${fmt(node.pvalue,6)} · pooled BH FDR = ${fmt(node.qvalue,6)} · ${node.core_count} prioritized genes: ${node.core_genes.replaceAll(';',', ')}. `;
  const record=document.createElement('a');record.href=node.source_url;record.target='_blank';record.rel='noopener';record.textContent='Pathway record';if(node.source_url)stats.append(record);
  const heading=document.createElement('div');heading.className='connection-heading';
  const edges=[...(relatedEdges.get(id)||[])].sort((a,b)=>(b.similarity??b.jaccard)-(a.similarity??a.jaccard));
  heading.textContent=`${edges.length} connected pathways · exact shared genes`;
  const scroll=document.createElement('div');scroll.className='connection-scroll';
  const table=document.createElement('table');table.setAttribute('aria-label','Shared genes for the selected pathway');
  const header=document.createElement('thead');const tr=document.createElement('tr');
  for(const label of ['Connected pathway','Shared prioritized genes',payload.meta.similarity_label||'Jaccard']){const th=document.createElement('th');th.scope='col';th.textContent=label;tr.append(th);}
  header.append(tr);table.append(header);const body=document.createElement('tbody');
  for(const edge of edges){
    const other=nodeById.get(edge.source===id?edge.target:edge.source);
    const row=document.createElement('tr');const name=document.createElement('td');const button=document.createElement('button');
    button.type='button';button.className='connection-pick';button.textContent=other.description;
    button.addEventListener('click',()=>expandNeighborhood(other.id));name.append(button);
    const genes=document.createElement('td');genes.textContent=edge.shared_gene_symbols.replaceAll(';',', ');
    const jaccard=document.createElement('td');jaccard.textContent=fmt(edge.similarity??edge.jaccard,3);
    row.append(name,genes,jaccard);body.append(row);
    row.addEventListener('pointerenter',()=>{
      edgeElements.get(edge).classList.add('is-inspected');
      edgeLabelElements.get(edge)?.classList.add('is-inspected');
    });
    row.addEventListener('pointerleave',()=>{
      edgeElements.get(edge).classList.remove('is-inspected');
      edgeLabelElements.get(edge)?.classList.remove('is-inspected');
    });
  }
  table.append(body);scroll.append(table);panel.append(title,stats,heading,scroll);
}

function resetAll() {
  resetExpandedNeighborhood();zoomIndex=0;applyZoom(false);
  document.getElementById('search-status').textContent='';
  document.getElementById('search-results').replaceChildren();
  document.getElementById('search').value='';
  document.getElementById('details').textContent='Select a pathway or module to inspect its connections and exact shared genes.';
  setHoverReadout(null);
}

document.getElementById('reset').addEventListener('click',resetAll);
document.getElementById('restore-overview').addEventListener('click',resetAll);
spreadControl.addEventListener('change',()=>{if(expandedPathwayId)expandNeighborhood(expandedPathwayId);});
spacingControl.addEventListener('input',()=>{
  document.getElementById('spacing-value').textContent=spacingControl.value+' px';
  if(selectedModuleId){layoutModuleFocus();return;}
  if(expandedPathwayId&&spreadControl.checked)animateLayout(buildExpandedLayout(expandedPathwayId));
});
genesControl.addEventListener('change',()=>svg.classList.toggle('show-edge-genes',genesControl.checked));
document.getElementById('text-size').addEventListener('input',changeTextSize);
document.getElementById('find').addEventListener('click',()=>{
  const query=document.getElementById('search').value.trim().toLowerCase();
  const found=query?payload.nodes.filter(node=>(node.label+' '+node.name+' '+node.core_genes).toLowerCase().includes(query)):[];
  document.getElementById('search-status').textContent=found.length?`${found.length} matching pathways; select a result`:'No matching pathways';
  const results=document.getElementById('search-results');results.replaceChildren();
  for(const node of found){const button=document.createElement('button');button.type='button';button.textContent=node.description;button.addEventListener('click',()=>expandNeighborhood(node.id));results.append(button);}
  if(found.length)expandNeighborhood(found[0].id);
});
document.getElementById('search').addEventListener('keydown',event=>{if(event.key==='Enter')document.getElementById('find').click();});
svg.querySelectorAll('.label-group[data-id]').forEach(group=>{
  group.setAttribute('tabindex','0');group.setAttribute('role','button');group.setAttribute('aria-pressed','false');
  group.setAttribute('aria-label',nodeById.get(group.dataset.id).description);
  group.addEventListener('keydown',event=>{if(event.key==='Enter'||event.key===' '){event.preventDefault();handlePathwayClick(group.dataset.id,event);}});
  group.addEventListener('focusin',()=>focusNode(group.dataset.id));
  group.addEventListener('focusout',clearFocus);
});
svg.querySelectorAll('.module-label').forEach(group=>{
  const key=group.dataset.module,module=moduleById.get(key);
  group.setAttribute('tabindex','0');group.setAttribute('role','button');group.setAttribute('aria-pressed','false');
  group.setAttribute('aria-label','Module: '+module.theme_label);
  group.addEventListener('click',event=>selectModule(key,event));
  group.addEventListener('keydown',event=>{if(event.key==='Enter'||event.key===' '){event.preventDefault();selectModule(key,event);}});
  group.addEventListener('focusin',()=>focusModule(key));group.addEventListener('focusout',clearFocus);
});
document.addEventListener('keydown',event=>{if(event.key==='Escape')resetAll();});
setHoverReadout(null);
window.__gwasMap={focusNode,focusModule,clearFocus,expandNeighborhood,resetExpandedNeighborhood};
