// Wrap on complete gene names using the measured width of the available spoke.
function wrapSharedGenes(genes,maxWidth,measure) {
  const lines=[];let current='';
  for(const gene of genes){
    const candidate=current?current+', '+gene:gene;
    if(current&&measure(candidate)>maxWidth){lines.push(current+',');current=gene;}
    else current=candidate;
  }
  if(current)lines.push(current);
  return lines;
}
function stretchGeneLabel(edge,length) {
  const group=edgeLabelElements.get(edge),text=group?.querySelector('text');
  if(!text)return {width:0,height:0};
  const style=getComputedStyle(text),font=style.font||`${style.fontWeight} ${style.fontSize} ${style.fontFamily}`;
  const usable=Math.max(80,length*.76-35*textScale());
  const key=Math.round(usable/8)+'|'+font;
  if(group.dataset.spokeWidth!==key){
    const canvas=stretchGeneLabel.canvas||(stretchGeneLabel.canvas=document.createElement('canvas'));
    const context=canvas.getContext('2d');context.font=font;
    const genes=edge.shared_gene_symbols.split(';').filter(Boolean);
    const lines=wrapSharedGenes(genes,usable,value=>context.measureText(value).width);
    text.replaceChildren();
    lines.forEach((line,index)=>{
      const span=document.createElementNS('http://www.w3.org/2000/svg','tspan');
      span.setAttribute('x','0');span.setAttribute('dy',index===0?-(lines.length-1)*9*textScale():18*textScale());
      span.textContent=line;text.append(span);
    });
    group.dataset.spokeWidth=key;
  }
  return text.getBBox();
}
function edgeLabelTransform(edge){
  const source=nodePositions.get(edge.source),target=nodePositions.get(edge.target);
  const a=source||{x:edge.x1,y:edge.y1},b=target||{x:edge.x2,y:edge.y2};
  const dx=b.x-a.x,dy=b.y-a.y,length=Math.hypot(dx,dy)||1;
  let x=(a.x+b.x)/2,y=(a.y+b.y)/2,angle=Math.atan2(dy,dx)*180/Math.PI;
  if(angle>90||angle< -90)angle+=180;
  const box=stretchGeneLabel(edge,length);
  if(focusGeometry&&(edge.source===expandedPathwayId||edge.target===expandedPathwayId)){
    const hub=edge.source===expandedPathwayId?a:b,other=edge.source===expandedPathwayId?b:a;
    const ux=(other.x-hub.x)/length,uy=(other.y-hub.y)/length;
    const otherId=edge.source===expandedPathwayId?edge.target:edge.source;
    const spokes=(relatedEdges.get(expandedPathwayId)||[]).map(e=>({edge:e,id:e.source===expandedPathwayId?e.target:e.source}));
    spokes.sort((p,q)=>{
      const p1=nodePositions.get(p.id),q1=nodePositions.get(q.id);
      return Math.atan2(p1.y-hub.y,p1.x-hub.x)-Math.atan2(q1.y-hub.y,q1.x-hub.x)||p.id.localeCompare(q.id);
    });
    const index=Math.max(0,spokes.findIndex(s=>s.edge===edge));
    const half=box.width/2+12*textScale();
    const low=focusGeometry.hubRadius+half+22*textScale();
    const otherNode=nodeById.get(otherId),position=nodePositions.get(otherId);
    const marker=(otherNode?.radius||12)*(position?.nodeScale||1)*textScale();
    const high=length-half-marker-25*textScale();
    // Alternate radial centres; leave clear space around the hub and outer icon.
    const desired=length*([.48,.63,.78][index%3]);
    const radius=low<=high?Math.max(low,Math.min(high,desired)):length*.55;
    x=hub.x+ux*radius;y=hub.y+uy*radius;
  }
  return `translate(${x},${y}) rotate(${angle})`;
}
