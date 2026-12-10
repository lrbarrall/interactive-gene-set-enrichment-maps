// Keep full hover previews within the visible map, including manual zoom/panning.
function hoverPreviewBounds(){
  const panel=document.getElementById('network-viewport'),p=panel.getBoundingClientRect(),s=svg.getBoundingClientRect(),gap=8;
  const left=Math.max(p.left+panel.clientLeft,s.left,0)+gap,top=Math.max(p.top+panel.clientTop,s.top,0)+gap;
  const right=Math.min(p.left+panel.clientLeft+panel.clientWidth,s.right,innerWidth)-gap,bottom=Math.min(p.top+panel.clientTop+panel.clientHeight,s.bottom,innerHeight)-gap;
  return {x:left,y:top,width:Math.max(1,right-left),height:Math.max(1,bottom-top)};
}
function constrainHoverPreview(group){
  if(!group?.classList.contains('hover-copy'))return;
  const bounds=hoverPreviewBounds();if(bounds.width<=1||bounds.height<=1)return;
  let rect=group.getBoundingClientRect();const parent=group.parentNode.getScreenCTM();if(!parent)return;
  const inverse=parent.inverse(),fit=Math.min(1,bounds.width/Math.max(1,rect.width),bounds.height/Math.max(1,rect.height));
  if(fit<1){
    const center=new DOMPoint(rect.x+rect.width/2,rect.y+rect.height/2).matrixTransform(inverse);
    group.setAttribute('transform',`translate(${center.x},${center.y}) scale(${fit}) translate(${-center.x},${-center.y}) `+(group.getAttribute('transform')||''));
    rect=group.getBoundingClientRect();
  }
  const x=Math.max(bounds.x,Math.min(bounds.x+bounds.width-rect.width,rect.x)),y=Math.max(bounds.y,Math.min(bounds.y+bounds.height-rect.height,rect.y));
  const dx=x-rect.x,dy=y-rect.y;
  group.setAttribute('transform',`translate(${inverse.a*dx+inverse.c*dy},${inverse.b*dx+inverse.d*dy}) `+(group.getAttribute('transform')||''));
  const final=group.getBoundingClientRect();window.__hoverPreviewReport={bounded:true,scaleAdjustment:fit,bounds:{...bounds},preview:{x:final.x,y:final.y,width:final.width,height:final.height},fullText:group.querySelector('text')?.textContent||''};
}
