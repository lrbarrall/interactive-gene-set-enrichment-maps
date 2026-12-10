function fittedTextDescription(percent,pixels,automatic){
  return{requested:Number.isFinite(pixels)?`${pixels.toFixed(1)} px`:'Measuring…',shown:automatic?'Full map fitted':'Manual zoom'};
}
(()=>{
  const control=document.getElementById('text-size'),output=document.getElementById('text-size-value'),root=document.getElementById('network');if(!control||!output||!root)return;
  const label=control.closest('label');
  for(const node of label.childNodes)if(node.nodeType===3&&(node.textContent.includes('Increase text')||node.textContent.includes('Text size')))node.textContent='Label size ';
  control.title='Increase label size relative to the map spacing. The readout shows the displayed font size. Auto-fit keeps the complete view inside the panel and limits the maximum size.';
  let readout=document.getElementById('fitted-text-size');if(!readout){readout=document.createElement('span');readout.id='fitted-text-size';readout.setAttribute('aria-live','polite');output.after(readout);}
  const style=document.createElement('style');style.textContent='.gene-label-bar .text-scale-control{max-width:850px;flex-wrap:wrap}.gene-label-bar #text-size-value{min-width:7.5em;white-space:nowrap}#fitted-text-size{font-size:12px;font-weight:600;white-space:nowrap;color:#425c6b}';document.head.append(style);
  function update(){
    if(!payload.nodes.length){control.disabled=true;output.textContent='No pathways';readout.textContent='Empty network';return;}
    const sizes=[];
    for(const text of root.querySelectorAll('.label-group[data-id] text')){
      const box=text.getBoundingClientRect(),css=getComputedStyle(text),matrix=text.getScreenCTM();
      if(box.width&&box.height&&css.visibility!=='hidden'&&matrix){const size=parseFloat(css.fontSize)*Math.hypot(matrix.c,matrix.d);if(Number.isFinite(size)&&size>0)sizes.push(size);}
    }
    sizes.sort((a,b)=>a-b);const pixels=sizes.length?sizes[Math.floor(sizes.length/2)]:NaN,automatic=Boolean(document.getElementById('auto-fit')?.checked);
    const text=fittedTextDescription(Number(control.value),pixels,automatic);
    output.textContent=text.requested;readout.textContent=text.shown;
    control.setAttribute('aria-valuetext',`${text.requested}; ${text.shown}`);
  }
  window.__updateFittedTextSize=update;
  document.addEventListener('input',()=>requestAnimationFrame(update));document.addEventListener('change',()=>requestAnimationFrame(update));window.addEventListener('resize',()=>requestAnimationFrame(update));document.fonts?.ready.then(()=>requestAnimationFrame(update));requestAnimationFrame(update);
})();
