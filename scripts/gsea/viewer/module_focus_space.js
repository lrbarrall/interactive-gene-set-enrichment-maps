// Give each pathway a measured label-and-marker cell in a focused module.
function moduleFocusCards(items,aspect,spacing=24,labelScale=1){
  const cards=items.map(item=>({...item,width:item.labelWidth+item.radius*2+spacing*3,height:Math.max(item.labelHeight,item.radius*2)+spacing*2,referenceWidth:item.labelWidth/labelScale+((item.radius-6)/Math.sqrt(labelScale)+6)*2+spacing*3,referenceHeight:Math.max(item.labelHeight/labelScale,((item.radius-6)/Math.sqrt(labelScale)+6)*2)+spacing*2}));
  if(!cards.length)return{cards:[],width:1,height:1};
  let best=null;
  for(let rows=1;rows<=Math.min(cards.length,Math.ceil(Math.sqrt(cards.length)*3));rows++){
    const weights=Array.from({length:rows},(_,r)=>Math.sqrt(1-Math.pow((r+.5)/rows*2-1,2))),total=weights.reduce((a,b)=>a+b,0);
    const extra=cards.length-rows,counts=weights.map(w=>1+Math.floor(extra*w/total));
    const fractions=weights.map((w,i)=>({i,f:extra*w/total-Math.floor(extra*w/total)})).sort((a,b)=>b.f-a.f||a.i-b.i);
    for(let rest=cards.length-counts.reduce((a,b)=>a+b,0),j=0;rest>0;rest--,j++)counts[fractions[j%rows].i]++;
    const bands=[];let cursor=0,y=0;
    for(const count of counts){const row=cards.slice(cursor,cursor+count);cursor+=count;const width=row.reduce((sum,c)=>sum+c.width,0)+spacing*Math.max(0,row.length-1),height=Math.max(...row.map(c=>c.height));bands.push({row,width,height,y});y+=height+spacing;}
    const width=Math.max(...bands.map(b=>b.width)),height=y-spacing;
    const refWidth=Math.max(...bands.map(b=>b.row.reduce((sum,c)=>sum+c.referenceWidth,0)+spacing*Math.max(0,b.row.length-1))),refHeight=bands.reduce((sum,b)=>sum+Math.max(...b.row.map(c=>c.referenceHeight))+spacing,0)-spacing,score=Math.abs(Math.log(refWidth/refHeight/aspect));
    if(!best||score<best.score){const result=[];for(const band of bands){let x=(width-band.width)/2;for(const card of band.row){result.push({...card,x,y:band.y+(band.height-card.height)/2});x+=card.width+spacing;}}best={cards:result,width,height,score};}
  }
  return best;
}
function layoutModuleFocus(resetZoom=false){
  if(!selectedModuleId)return;
  cancelLayoutAnimation();restoreHoverVisuals();focusGeometry=null;
  svg.classList.remove('focus-layout');syncTextMetrics(false);
  const members=[...(nodesByModule.get(selectedModuleId)||[])].sort((a,b)=>a.py-b.py||a.px-b.px||a.id.localeCompare(b.id));
  const scale=textScale(),spacing=Math.max(18,Number(spacingControl.value));
  const items=members.map(node=>{const rect=labelElements.get(node.id).querySelector('rect').getBBox();return{id:node.id,node,rect,labelWidth:rect.width,labelHeight:rect.height,radius:node.radius*1.45*Math.sqrt(scale)+6};});
  const panel=document.getElementById('network-viewport'),aspect=Math.max(.4,panel.clientWidth/Math.max(1,panel.clientHeight));
  const plan=moduleFocusCards(items,aspect,spacing,scale),title=moduleLabelLayer.querySelector(`[data-module="${selectedModuleId}"]`),caption=title.querySelector('rect').getBBox();
  const width=Math.max(plan.width,caption.width+spacing*2),header=caption.height+spacing*3;
  title.dataset.x=width/2-caption.x-caption.width/2;title.dataset.y=spacing-caption.y;setLabelTransform(title,false);
  const targets=new Map(),points=[];
  for(const [index,card] of plan.cards.entries()){
    const angle=-Math.PI/2+index/plan.cards.length*Math.PI*2;
    const ry=Math.max(350,members.length*50)*Math.sqrt(scale),rx=ry*aspect;
    const x=members.length<=12?width/2+rx*Math.cos(angle):(card.x+card.radius+spacing)*2;
    const y=members.length<=12?header+ry+ry*Math.sin(angle):header+(card.y+card.height/2)*2;
    const labelX=card.x+card.radius*2+spacing*2-card.rect.x;
    const labelY=header+card.y+(card.height-card.labelHeight)/2-card.rect.y;
    targets.set(card.id,{x,y,labelX,labelY,nodeScale:1.45,labelScale:1});points.push({x,y});
  }
  const outline=moduleHullPoints(points,Math.max(30,spacing));
  hullLayer.querySelector(`.module-hull[data-module="${selectedModuleId}"]`).setAttribute('points',outline.map(p=>`${p.x},${p.y}`).join(' '));
  const margin=spacing;viewBoxWidth=width+margin*2;viewBoxHeight=header+plan.height+margin*2;
  svg.setAttribute('viewBox',`${-margin} ${-margin} ${viewBoxWidth} ${viewBoxHeight}`);
  if(resetZoom){zoomIndex=0;window.__enrichmentCamera?.newView();}
  applyZoom(false);animateLayout(targets);
}
