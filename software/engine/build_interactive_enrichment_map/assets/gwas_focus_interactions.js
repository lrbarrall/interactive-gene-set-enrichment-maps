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
const focusDimensions={width:4200,height:3000};
const hoverMultiplier=1.3;
const hoverOverlay=el('g',{class:'hover-overlay','pointer-events':'none','aria-hidden':'true'},svg);

function measuredTile(node, selected, related) {
  const rect = labelElements.get(node.id).querySelector('rect').getBBox();
  const labelScale = selected ? 1.3 : 1;
  const nodeScale = selected ? 1.45 : 1;
  const radius = node.radius * nodeScale + 4;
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
  const circle={cx,cy,radius:760+Number(spacingControl.value)*1.5};
  focusGeometry=circle;
  let guide=svg.querySelector('.connection-ring');
  if(!guide)guide=el('circle',{class:'connection-ring',fill:'none',stroke:'#cbd5e1','stroke-dasharray':'7 9','pointer-events':'none'},hullLayer);
  guide.setAttribute('cx',cx);guide.setAttribute('cy',cy);guide.setAttribute('r',circle.radius);
  const ordered = payload.nodes.filter(node => neighbors.has(node.id))
    .sort((a,b)=>Math.atan2(a.py-center.py,a.px-center.px)-Math.atan2(b.py-center.py,b.px-center.px));
  const neighborIndex = new Map(ordered.map((node,index)=>[node.id,index]));
  const otherNodes = payload.nodes.filter(node => !neighbors.has(node.id) && node.id!==id)
    .sort((a,b)=>Math.atan2(a.py-900,a.px-1400)-Math.atan2(b.py-900,b.px-1400));
  const otherIndex = new Map(otherNodes.map((node,index)=>[node.id,index]));
  const items = payload.nodes.map(node => {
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
      const radius=related?circle.radius:1240;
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
  const dimensions=focused?focusDimensions:overviewDimensions;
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
    const half=(text?text.getBBox().width/2:120)+12;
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
  focusStatus.textContent=`Focus view · ${active.size-1} connected pathways · all ${payload.nodes.length} tiles remain available`;
  document.getElementById('restore-overview').disabled=false;
}

function handlePathwayClick(id,event) {
  event?.stopPropagation();
  restoreHoverVisuals();
  if(expandedPathwayId===id){resetAll();return;}
  expandNeighborhood(id);
}

function expandNeighborhood(id) {
  window.__enrichmentCamera?.newView();
  if(!nodeById.has(id))return;
  restoreHoverVisuals();
  const entering=!expandedPathwayId;
  expandedPathwayId=id;suppressHover=false;
  svg.classList.toggle('focus-layout',spreadControl.checked);
  svg.classList.add('has-selection');
  if(spreadControl.checked){
    setCanvasSize(true);animateLayout(buildExpandedLayout(id));
  } else {cancelLayoutAnimation();focusGeometry=null;setCanvasSize(false);restoreOriginalPositions();}
  highlightSelection(id);renderDetails(id);setHoverReadout(nodeById.get(id));
}

function resetExpandedNeighborhood() {
  window.__enrichmentCamera?.newView();
  cancelLayoutAnimation();restoreHoverVisuals();expandedPathwayId=null;suppressHover=false;focusGeometry=null;
  setCanvasSize(false);
  svg.classList.remove('focus-layout','has-selection');restoreOriginalPositions();clearFocus();
  focusStatus.textContent='Module overview';document.getElementById('restore-overview').disabled=true;
  svg.querySelectorAll('[aria-pressed]').forEach(item=>item.setAttribute('aria-pressed','false'));
}

function handleBackgroundClick(event) {
  if(event.target.closest('.label-group,.node-marker'))return;
  if(expandedPathwayId)resetAll();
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
  if(layoutFrame!==null)return;
  restoreHoverVisuals();hoverId=id;
  setHoverReadout(node);
  const active=new Set([id]);(relatedEdges.get(id)||[]).forEach(e=>{active.add(e.source);active.add(e.target);});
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
  const scale=position.labelScale*(focusGeometry?hoverMultiplier:1.65);
  const x=cx-(box.x+box.width/2)*scale,y=cy-(box.y+box.height/2)*scale;
  const copy=label.cloneNode(true);
  for(const attribute of ['data-id','data-module','tabindex','role','aria-label','aria-pressed'])copy.removeAttribute(attribute);
  copy.setAttribute('class','label-group hover-copy');copy.setAttribute('aria-hidden','true');
  copy.setAttribute('transform',`translate(${x},${y}) scale(${scale})`);
  hoverOverlay.appendChild(copy);
}

function focusModule(moduleId) {
  if(expandedPathwayId)return;
  const members=nodesByModule.get(String(moduleId))||[];
  const module=moduleById.get(String(moduleId));
  const ids=new Set(members.map(node=>node.id));
  svg.querySelectorAll('.node-marker,.label-group[data-id],.label-link').forEach(item=>item.classList.toggle('dimmed',!ids.has(item.dataset.id)));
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
  document.getElementById('details').textContent='Select a pathway to inspect its evidence and exact shared genes.';
  setHoverReadout(null);
}

document.getElementById('reset').addEventListener('click',resetAll);
document.getElementById('restore-overview').addEventListener('click',resetAll);
zoomFitButton.addEventListener('click',resetAll);
spreadControl.addEventListener('change',()=>{if(expandedPathwayId)expandNeighborhood(expandedPathwayId);});
spacingControl.addEventListener('input',()=>{
  document.getElementById('spacing-value').textContent=spacingControl.value+' px';
  if(expandedPathwayId&&spreadControl.checked)animateLayout(buildExpandedLayout(expandedPathwayId));
});
genesControl.addEventListener('change',()=>svg.classList.toggle('show-edge-genes',genesControl.checked));
document.getElementById('find').addEventListener('click',()=>{
  const query=document.getElementById('search').value.trim().toLowerCase();
  const found=query?payload.nodes.filter(node=>(node.label+' '+node.name+' '+node.core_genes).toLowerCase().includes(query)):[];
  document.getElementById('search-status').textContent=found.length?`${found.length} matching pathways; showing first`:'No matching pathways';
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
document.addEventListener('keydown',event=>{if(event.key==='Escape')resetAll();});
setHoverReadout(null);
window.__gwasMap={focusNode,focusModule,clearFocus,expandNeighborhood,resetExpandedNeighborhood};
