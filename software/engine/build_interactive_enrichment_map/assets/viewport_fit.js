/* MIT: fit the active rendered diagram, with explicit manual zoom. */
(() => {
  'use strict';
  const network=document.getElementById('network'),panel=document.getElementById('network-viewport');
  if(!network||!panel)return;
  let auto=document.getElementById('auto-fit');
  const legacy=!auto;
  if(!auto){
    const control=document.createElement('label');control.className='auto-fit-control';
    control.title='Keep the active diagram fitted to the map panel';
    auto=document.createElement('input');auto.id='auto-fit';auto.type='checkbox';auto.checked=true;
    control.append(auto,' Auto-fit');document.querySelector('.zoom-controls')?.append(control);
    network.classList.add('fit-legacy');
  }
  const style=document.createElement('style');
  style.textContent=`
    .network-viewport{display:flex;flex-direction:column;min-height:0;max-width:100%;box-sizing:border-box;overflow:auto;overscroll-behavior:contain}
    .network-viewport>svg{flex:none;margin:auto;max-width:none}
    /* The layout already animates coordinates. A second CSS transform tween
       would let the camera measure an intermediate, soon-obsolete position. */
    .network-viewport .label-group{transition:opacity 120ms ease}
    .hover-summary{height:88px;min-height:88px;box-sizing:border-box;overflow-y:auto}
    .gene-label-bar .zoom-controls{margin-left:auto;gap:4px;flex-shrink:0;background:white;align-items:center;flex-wrap:wrap}
    .gene-label-bar .zoom-controls button{min-width:38px;height:38px;font-size:16px}
    .gene-label-bar .text-scale-control{display:inline-flex;align-items:center;gap:10px;flex:1 1 280px;min-width:0;max-width:550px;min-height:50px;box-sizing:border-box;padding:8px 12px;font-size:14px;font-weight:700}
    .gene-label-bar .text-scale-control input[type=range]{flex:1 1 120px;min-width:70px;width:clamp(90px,18vw,260px);accent-color:#0e7490;cursor:pointer}
    .gene-label-bar #text-size-value{min-width:3.7em;font-size:14px;font-weight:600;font-variant-numeric:tabular-nums}
    .auto-fit-control{display:inline-flex;align-items:center;gap:5px;padding:6px;font-size:12px;font-weight:600;white-space:nowrap;cursor:pointer;color:#17394a}
    .auto-fit-control input{width:16px;height:16px;accent-color:#0e7490;margin:0}
    .fit-legacy.focus-layout .node-marker.dimmed,.fit-legacy.focus-layout .label-group[data-id].dimmed,.fit-legacy.focus-layout .label-link.dimmed,.fit-legacy.focus-layout .plot-frame{display:none}
    @media(max-width:700px){.gene-label-bar .text-scale-control{flex-basis:100%;max-width:none;padding:4px 0}.gene-label-bar .zoom-controls{order:4;margin-left:0}.hover-summary{height:100px;min-height:100px}}
  `;
  document.head.append(style);
  const bar=document.getElementById('gene-label-bar'),zoom=document.querySelector('.zoom-controls');
  if(bar&&zoom)bar.append(zoom);
  const textSize=document.getElementById('text-size'),textControl=textSize?.closest('label');
  if(textSize){
    textSize.max='600';
    textSize.title='Enlarge labels and pathway icons together from 100% to 600%';
    if(bar&&textControl){textControl.classList.add('text-scale-control');bar.insertBefore(textControl,zoom||null);}
  }
  // One camera calculation serves both current and earlier generated viewers.
  // The initial renderer may run before this script; subsequent zooms always
  // use the measured viewBox and both dimensions of the actual panel.
  applyZoom=function(keepCenter=true){
    const oldWidth=panel.scrollWidth||panel.clientWidth,oldHeight=panel.scrollHeight||panel.clientHeight;
    const cx=keepCenter?(panel.scrollLeft+panel.clientWidth/2)/oldWidth:.5;
    const cy=keepCenter?(panel.scrollTop+panel.clientHeight/2)/oldHeight:.5;
    const box=network.viewBox.baseVal;
    if(auto.checked)zoomIndex=0;
    const scale=Math.min(Math.max(1,panel.clientWidth)/Math.max(1,box.width),Math.max(1,panel.clientHeight)/Math.max(1,box.height));
    const factor=zoomLevels[zoomIndex];
    network.style.width=Math.max(1,Math.floor(box.width*scale*factor+1e-7))+'px';
    network.style.height=Math.max(1,Math.floor(box.height*scale*factor+1e-7))+'px';
    zoomValue.textContent=zoomIndex===0?'Fit':Math.round(factor*100)+'%';
    zoomOutButton.disabled=zoomIndex===0;zoomInButton.disabled=zoomIndex===zoomLevels.length-1;
    requestAnimationFrame(()=>{
      panel.scrollLeft=zoomIndex===0?0:panel.scrollWidth*cx-panel.clientWidth/2;
      panel.scrollTop=zoomIndex===0?0:panel.scrollHeight*cy-panel.clientHeight/2;
    });
  };
  document.getElementById('zoom-fit').title='Fit the current view without clearing the selection';
  document.getElementById('zoom-fit').setAttribute('aria-label','Fit current view');
  let timer=null,hostHeight=null;
  function availableHeight(){
    if(hostHeight!==null)return hostHeight;
    try{return window.parent!==window?window.parent.innerHeight:window.innerHeight;}
    catch{return window.innerHeight;}
  }
  function sizePanel(){
    const height=Math.round(Math.max(260,Math.min(900,availableHeight()*.72)));
    if(panel.style.height!==height+'px')panel.style.height=height+'px';
  }
  function contentBounds(){
    const root=network.getCTM();if(!root)return null;const inverse=root.inverse();
    let left=Infinity,top=Infinity,right=-Infinity,bottom=-Infinity;
    const query='.node-marker,.label-group[data-id],.module-label,.module-hull,.edge-gene-label,.connection-ring,.plot-frame';
    for(const item of network.querySelectorAll(query)){
      const css=getComputedStyle(item);
      if(css.display==='none'||css.visibility==='hidden'||Number(css.opacity)===0)continue;
      const b=item.getBBox(),ctm=item.getCTM();
      if(!ctm||!Number.isFinite(b.width)||!Number.isFinite(b.height)||(!b.width&&!b.height))continue;
      const m=inverse.multiply(ctm);
      const points=[[b.x,b.y],[b.x+b.width,b.y],[b.x+b.width,b.y+b.height],[b.x,b.y+b.height]].map(([x,y])=>new DOMPoint(x,y).matrixTransform(m));
      let x0=Math.min(...points.map(p=>p.x)),x1=Math.max(...points.map(p=>p.x));
      let y0=Math.min(...points.map(p=>p.y)),y1=Math.max(...points.map(p=>p.y));
      // Reserve space for the existing hover enlargement, without reframing
      // the camera on pointer movement or moving its hit targets.
      if(item.matches('.label-group[data-id]')){
        const grow=(network.classList.contains('focus-layout')||network.classList.contains('module-selection')) ? 0.3 : 0.65;
        const dx=(x1-x0)*grow/2,dy=(y1-y0)*grow/2;x0-=dx;x1+=dx;y0-=dy;y1+=dy;
      }
      left=Math.min(left,x0);top=Math.min(top,y0);right=Math.max(right,x1);bottom=Math.max(bottom,y1);
    }
    if(![left,top,right,bottom].every(Number.isFinite))return null;
    const padding=Math.max(36,Math.max(right-left,bottom-top)*.018);
    const rounded=n=>Math.round(n*1000)/1000;
    return {x:rounded(left-padding),y:rounded(top-padding),width:Math.max(1,rounded(right-left+2*padding)),height:Math.max(1,rounded(bottom-top+2*padding))};
  }
  function frameContent(keepCenter=false){
    if(typeof layoutFrame!=='undefined'&&layoutFrame!==null){schedule();return;}
    const box=contentBounds();
    if(box)network.setAttribute('viewBox',`${box.x} ${box.y} ${box.width} ${box.height}`);
    applyZoom(keepCenter);
  }
  function schedule(){
    clearTimeout(timer);timer=setTimeout(()=>{timer=null;frameContent(!auto.checked);},60);
  }
  function newView(){clearTimeout(timer);timer=null;auto.checked=true;zoomIndex=0;schedule();}
  function fit(){newView();frameContent(false);}
  // Resize the existing camera immediately. Recomputing all label bounds is
  // deferred, so a narrow window never briefly retains a wide SVG canvas.
  function resize(){sizePanel();applyZoom(!auto.checked);schedule();}
  auto.addEventListener('change',()=>{if(auto.checked)fit();else applyZoom(true);});
  document.getElementById('zoom-fit').addEventListener('click',event=>{event.stopImmediatePropagation();fit();},true);
  for(const id of ['zoom-in','zoom-out'])document.getElementById(id).addEventListener('click',()=>{auto.checked=false;},true);
  document.getElementById('show-edge-genes')?.addEventListener('change',schedule);
  document.getElementById('text-size')?.addEventListener('input',schedule);
  document.getElementById('tile-spacing')?.addEventListener('input',schedule);
  window.addEventListener('resize',resize);
  window.addEventListener('message',event=>{
    if(event.source!==parent||event.data?.type!=='biem-viewport'||!Number.isFinite(event.data.height))return;
    if(hostHeight===event.data.height)return;hostHeight=event.data.height;resize();
  });
  new ResizeObserver(()=>{applyZoom(!auto.checked);schedule();}).observe(panel);
  window.__enrichmentCamera={version:2,fit,newView,layoutComplete:schedule,contentBounds,resize,get automatic(){return auto.checked;}};
  sizePanel();schedule();document.fonts.ready.then(schedule);
})();
