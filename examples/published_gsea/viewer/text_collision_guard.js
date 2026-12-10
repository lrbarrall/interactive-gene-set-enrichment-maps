// Pack measured screen-space label bounds; retain every label and gene symbol.
function collisionFreeLabelPosition(box,placed,gap=6,bounds=null){
  const inside=p=>!bounds||(p.x>=bounds.x-.1&&p.y>=bounds.y-.1&&p.x+p.width<=bounds.x+bounds.width+.1&&p.y+p.height<=bounds.y+bounds.height+.1);
  if(bounds)box={...box,x:Math.max(bounds.x,Math.min(bounds.x+bounds.width-box.width,box.x)),y:Math.max(bounds.y,Math.min(bounds.y+bounds.height-box.height,box.y))};
  const clear=p=>inside(p)&&placed.every(q=>p.x+p.width+gap<=q.x||q.x+q.width+gap<=p.x||p.y+p.height+gap<=q.y||q.y+q.height+gap<=p.y);
  if(clear(box))return box;
  const step=Math.max(14,Math.min(50,box.height/2));
  for(let ring=1;ring<=30;ring++){
    const radius=ring*step,steps=16;
    for(let i=0;i<steps;i++){
      const angle=i/steps*Math.PI*2,p={...box,x:box.x+Math.cos(angle)*radius,y:box.y+Math.sin(angle)*radius};
      if(clear(p))return p;
    }
  }
  // Preview visibility takes priority when a dense map leaves no empty position.
  if(bounds)return box;
  // Unbounded fallback guarantees space without hiding or truncating text.
  return {...box,y:Math.max(box.y,...placed.map(q=>q.y+q.height))+gap+1};
}
(()=>{
  const root=document.getElementById('network');if(!root)return;
  const base=new WeakMap(),applied=new WeakMap();let timer=null,running=false;
  const options={attributes:true,attributeFilter:['transform','class','style','x','y','dy'],childList:true,subtree:true,characterData:true};
  const observer=new MutationObserver(records=>{if(records.some(r=>r.target!==root||r.attributeName==='class'))schedule();});
  function visible(group){const css=getComputedStyle(group),r=group.getBoundingClientRect();return css.display!=='none'&&css.visibility!=='hidden'&&(group.classList.contains('edge-gene-label')?genesControl.checked:Number(css.opacity)>.001)&&r.width>0&&r.height>0;}
  function fix(){
    if(running)return;running=true;cancelAnimationFrame(timer);timer=null;observer.disconnect();
    try{
      const hovering=root.classList.contains('has-hover');
      const fixed=group=>(focusGeometry?.kind==='ellipse-spokes'&&!group.classList.contains('hover-copy'))||(hovering&&!group.classList.contains('hover-copy'));
      const labels=[...root.querySelectorAll('.label-group,.module-label,.edge-gene-label')];
      for(const group of labels){if(fixed(group))continue;const current=group.getAttribute('transform')||'';if(current!==applied.get(group))base.set(group,current);group.setAttribute('transform',base.get(group)||'');}
      for(const group of labels)if(group.classList.contains('hover-copy'))constrainHoverPreview(group);
      const planned=hovering?new Set():arrangeModuleLabels();
      const locked=group=>fixed(group)||planned.has(group);
      const items=labels.filter(visible).map(group=>{const r=group.getBoundingClientRect();return{group,x:r.x,y:r.y,width:r.width,height:r.height,priority:group.classList.contains('hover-copy')?0:group.classList.contains('is-selected')?1:group.classList.contains('module-label')?2:group.classList.contains('edge-gene-label')?4:3};}).sort((a,b)=>a.priority-b.priority||b.width*b.height-a.width*a.height);
      const placed=items.filter(item=>locked(item.group)).map(item=>({...item}));
      for(const item of items){
        if(locked(item.group))continue;
        const point=collisionFreeLabelPosition(item,placed,6,item.group.classList.contains('hover-copy')?hoverPreviewBounds():null);placed.push(point);
        const matrix=item.group.parentNode.getScreenCTM();if(!matrix)continue;
        const inverse=matrix.inverse(),dx=point.x-item.x,dy=point.y-item.y;
        const localX=inverse.a*dx+inverse.c*dy,localY=inverse.b*dx+inverse.d*dy;
        const transform=`translate(${localX},${localY}) `+(item.group.getAttribute('transform')||'');
        item.group.setAttribute('transform',transform);
        if(item.group.classList.contains('hover-copy'))constrainHoverPreview(item.group);
        applied.set(item.group,item.group.getAttribute('transform'));
      }
      const measured=items.map(item=>item.group.getBoundingClientRect());let overlaps=0;
      for(let i=0;i<measured.length;i++)for(let j=i+1;j<measured.length;j++){const a=measured[i],b=measured[j];if(a.left<b.right-.5&&a.right>b.left+.5&&a.top<b.bottom-.5&&a.bottom>b.top+.5)overlaps++;}
      window.__textCollisionReport={labels:items.length,overlappingPairs:overlaps,scope:'Measured visible label rectangles, including rotated gene labels'};
    }finally{running=false;observer.observe(root,options);}
  }
  function schedule(){cancelAnimationFrame(timer);timer=requestAnimationFrame(()=>{fix();if(!root.classList.contains('has-hover'))window.__enrichmentCamera?.layoutComplete();});}
  window.__avoidTextCollisions=fix;
  observer.observe(root,options);
  document.addEventListener('click',schedule);document.addEventListener('input',schedule);document.addEventListener('change',schedule);window.addEventListener('resize',schedule);
  window.addEventListener('load',schedule);document.fonts?.ready.then(schedule);schedule();
})();
