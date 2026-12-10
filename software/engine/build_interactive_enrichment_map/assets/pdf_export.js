/* MIT: export the rendered scene, not a recomputed network. No network calls. */
(() => {
  'use strict';
  if (window.__enrichmentPdf) return;
  // Use the exact embedded PDF faces for browser measurement as well.
  // Different browser and PDF fonts can change widths and clip full names.
  if (!window.__enrichmentFontsReady && window.__enrichmentPdfFonts) {
    const faces = [['regular','400'],['bold','700']].map(([name,weight])=>{
      const face = new FontFace('IGEM', `url(data:font/ttf;base64,${window.__enrichmentPdfFonts[name]})`, {weight});
      document.fonts.add(face);return face.load();
    });
    window.__enrichmentFontsReady = Promise.all(faces).then(()=>{
      if(typeof changeTextSize==='function')changeTextSize();
      window.__enrichmentCamera?.layoutComplete();
    });
  }
  const svg = document.querySelector('svg#network') || document.querySelector('svg');
  if (!svg) return;
  const viewport = document.getElementById('network-viewport') || svg.parentElement;
  const panel = document.createElement('div');
  panel.className = 'pdf-export-controls';
  panel.setAttribute('aria-label', 'Export the current graphical view');
  panel.innerHTML = '<strong>Export graphics</strong> '+
    '<label>PDF area <select id="pdf-area"><option value="layout">Current layout</option><option value="viewport">Visible zoomed area</option></select></label> '+
    '<label><input type="checkbox" id="pdf-last-hover"> Include last hover highlight</label> '+
    '<button type="button" id="download-view-pdf">Download current view as PDF</button> '+
    '<span id="pdf-status" role="status"></span>'+
    '<small>Overview, module, pathway and gene-focused views. Complete visible gene labels are retained. Shift+E exports while hovering.</small>';
  viewport.parentNode.insertBefore(panel, viewport);
  const style = document.createElement('style');
  style.textContent = '.pdf-export-controls{display:flex;align-items:center;gap:10px 16px;flex-wrap:wrap;padding:12px 18px;background:#f0f9fa;border-bottom:1px solid #b8d9de;font:13px Arial,sans-serif;color:#17243b}.pdf-export-controls label{display:flex;align-items:center;gap:6px}.pdf-export-controls button,.pdf-export-controls select{font:inherit;padding:7px 10px;border:1px solid #7697a6;background:white;border-radius:3px;color:#173e50}.pdf-export-controls button{cursor:pointer}.pdf-export-controls button:disabled{opacity:.6}.pdf-export-controls small{flex-basis:100%;color:#425c6b}#pdf-status{font-size:12px}';
  document.head.append(style);
  const status = document.getElementById('pdf-status');
  const button = document.getElementById('download-view-pdf');
  const properties = ['display','visibility','opacity','fill','fill-opacity','fill-rule','stroke','stroke-width','stroke-opacity','stroke-dasharray','stroke-dashoffset','stroke-linecap','stroke-linejoin','stroke-miterlimit','font-size','font-weight','font-style','font-family','text-anchor','dominant-baseline','letter-spacing','paint-order'];
  let lastHover = null;
  let hoverFrame = null;

  function capture() {
    const clone = svg.cloneNode(true);
    const source = [svg, ...svg.querySelectorAll('*')];
    const target = [clone, ...clone.querySelectorAll('*')];
    source.forEach((node, i) => {
      const css = getComputedStyle(node);
      properties.forEach(key => target[i].style.setProperty(key, css.getPropertyValue(key)));
      target[i].style.transition = 'none';
      target[i].style.animation = 'none';
      if (node.matches('text,tspan')) {
        target[i].style.fontFamily = 'IGEM';
        // SVG-to-PDF needs the registered named weight for every label type.
        target[i].style.fontWeight = Number.parseInt(css.fontWeight,10)>=600 || css.fontWeight==='bold' ? 'bold' : 'normal';
      }
      // Remove hidden objects explicitly. PDF converters may interpret a
      // display:none group differently from the browser's rendered scene.
      if(css.display==='none'||Number.parseFloat(css.opacity)===0||
         (css.visibility==='hidden'&&node.tagName.toLowerCase()!=='g')) target[i].remove();
    });
    // SVG paint-order is not honored by every PDF renderer. Preserve a white
    // text halo as a separate underlay so its stroke cannot obscure the genes.
    source.forEach((node,i)=>{
      if(!node.matches('text'))return;
      const css=getComputedStyle(node);
      if(!css.getPropertyValue('paint-order').startsWith('stroke') || css.stroke==='none' || Number.parseFloat(css.strokeWidth)===0)return;
      const foreground=target[i];if(!foreground.parentNode)return;
      const halo=foreground.cloneNode(true);
      [halo,...halo.querySelectorAll('tspan')].forEach(n=>n.style.setProperty('fill','none','important'));
      [foreground,...foreground.querySelectorAll('tspan')].forEach(n=>n.style.setProperty('stroke','none','important'));
      foreground.parentNode.insertBefore(halo,foreground);
    });
    clone.querySelectorAll('script,foreignObject').forEach(node => node.remove());
    clone.removeAttribute('id');
    clone.removeAttribute('aria-describedby');
    clone.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
    const box = svg.viewBox.baseVal;
    const bounds = {x:box.x, y:box.y, width:box.width, height:box.height};
    const focused = document.getElementById('focus-status')?.textContent || 'Map overview';
    const state = {evidence_view:JSON.parse(document.getElementById('figure-data')?.textContent||'{}').meta?.view_label||'Original application',focus:focused, text_percent:document.getElementById('text-size')?.value || '100',
      shared_gene_labels:!!document.getElementById('show-edge-genes')?.checked,
      icon_percent:document.getElementById('text-size')?.value||'100',
      zoom:document.getElementById('zoom-value')?.textContent||'Fit',auto_fit:!!document.getElementById('auto-fit')?.checked,
      tile_spacing:document.getElementById('tile-spacing')?.value || '',
      module:svg.dataset.selectedModule || null,
      selected_pathway:svg.querySelector('.label-group.is-selected[data-id]')?.dataset.id || null,
      hover:svg.classList.contains('has-hover'),
      membership:document.getElementById('membership-filter')?{highlight:document.getElementById('membership-filter').value,captions:document.getElementById('membership-labels').checked,variability:!!document.getElementById('membership-variability')?.checked,bridges:!!document.getElementById('membership-bridges')?.checked,details:!!document.getElementById('membership-details')?.checked,selected:window.__membershipEvidence?.selected||null,algorithm:window.__membershipEvidence?.settings.algorithm,runs:window.__membershipEvidence?.settings.runs,cutoff:window.__membershipEvidence?.settings.cutoff}:null,
      title:document.querySelector('h1,h2')?.textContent?.trim() || document.title || 'Interactive enrichment map'};
    return {clone,bounds,state};
  }

  function visibleBounds() {
    const a = svg.getBoundingClientRect(), b = viewport.getBoundingClientRect();
    const left=Math.max(a.left,b.left),top=Math.max(a.top,b.top);
    const right=Math.min(a.right,b.left+viewport.clientWidth),bottom=Math.min(a.bottom,b.top+viewport.clientHeight);
    if (right<=left || bottom<=top) throw new Error('The map viewport is not visible. Choose Current layout.');
    const inverse=svg.getScreenCTM().inverse();
    const p=new DOMPoint(left,top).matrixTransform(inverse),q=new DOMPoint(right,bottom).matrixTransform(inverse);
    return {x:p.x,y:p.y,width:q.x-p.x,height:q.y-p.y};
  }

  svg.addEventListener('pointerover', () => {
    if (hoverFrame) cancelAnimationFrame(hoverFrame);
    hoverFrame=requestAnimationFrame(()=>{
      hoverFrame=null;
      if(svg.classList.contains('has-hover')) lastHover=capture();
    });
  });

  async function exportPdf(options={}) {
    if (!window.jspdf?.jsPDF || !window.__enrichmentPdfFonts) throw new Error('Embedded PDF components are missing. Rebuild this HTML with the updated package.');
    await window.__enrichmentFontsReady;
    await document.fonts.ready;
    const last=options.lastHover ?? document.getElementById('pdf-last-hover').checked;
    if(last && !lastHover) throw new Error('Hover over a pathway first, or clear Include last hover highlight.');
    const snapshot = last ? {clone:lastHover.clone.cloneNode(true),bounds:{...lastHover.bounds},state:{...lastHover.state}} : capture();
    const scope=options.area || document.getElementById('pdf-area').value;
    const box=scope==='viewport' ? visibleBounds() : snapshot.bounds;
    const width=Math.max(760,Math.min(1800,box.width*.45));
    const m=snapshot.state.membership;
    const visibleMembership=m&&(m.captions||m.variability||m.bridges||m.highlight!=='all');
    const margin=24, header=92, footer=visibleMembership?76:46;
    const graphHeight=(width-2*margin)*box.height/box.width;
    const height=graphHeight+header+footer;
    if(!Number.isFinite(height) || height>14000) throw new Error('This view is too tall for one PDF page. Use a module view or the visible zoomed area.');
    const doc=new window.jspdf.jsPDF({orientation:width>height?'landscape':'portrait',unit:'pt',format:[width,height],compress:true,putOnlyUsedFonts:true});
    for(const [name,weight] of [['regular','normal'],['bold','bold']]){
      doc.addFileToVFS('IGEM-'+name+'.ttf',window.__enrichmentPdfFonts[name]);
      doc.addFont('IGEM-'+name+'.ttf','IGEM',weight);
    }
    doc.setFont('IGEM','bold');doc.setFontSize(15);
    const title=doc.splitTextToSize(snapshot.state.title,width-margin*2);
    doc.text(title.slice(0,2),margin,22);
    doc.setFont('IGEM','normal');doc.setFontSize(10);
    const stateText=snapshot.state.evidence_view+' | '+snapshot.state.focus+' | text '+snapshot.state.text_percent+'% | shared-gene labels '+(snapshot.state.shared_gene_labels?'on':'off')+' | '+(scope==='viewport'?'visible zoomed area':'current layout')+(snapshot.state.hover?' | hover highlight':'')+(visibleMembership?' | additional analyses on':'');
    doc.text(doc.splitTextToSize(stateText,width-margin*2).slice(0,2),margin,56);
    const clone=snapshot.clone;
    clone.setAttribute('viewBox',`${box.x} ${box.y} ${box.width} ${box.height}`);
    clone.setAttribute('width',String(box.width));clone.setAttribute('height',String(box.height));
    clone.style.width=box.width+'px';clone.style.height=box.height+'px';
    clone.style.overflow='hidden';clone.style.background='white';
    const host=document.createElement('div');
    host.style.cssText='position:fixed;left:-100000px;top:0;pointer-events:none;';
    host.append(clone);document.body.append(host);
    try { await doc.svg(clone,{x:margin,y:header,width:width-margin*2,height:graphHeight,loadExternalStyleSheets:false}); }
    finally {host.remove();}
    doc.setFont('IGEM','normal');doc.setFontSize(9);
    if(visibleMembership){
      const parts=['Analyses: '+m.algorithm+', '+m.runs+' runs; core cutoff '+(100*m.cutoff).toFixed(0)+'%.'];
      if(m.captions)parts.push('Labels: mean coassignment.');
      if(m.variability)parts.push('Variable: changing cohesion.');
      if(m.bridges)parts.push('Bridge: overlap links.');
      if(m.highlight!=='all')parts.push('Highlight: '+m.highlight+'.');
      parts.push('Algorithmic stability, not biological probability.');
      doc.text(doc.splitTextToSize(parts.join(' '),width-margin*2),margin,height-56);
    }
    doc.text('Fill: adjusted-P evidence. Star: corrected support within the stated scope. Links: shared selected genes.',margin,height-27);
    doc.text('Overlap does not encode fold change, effect direction, physical interaction or independent association.',margin,height-14);
    doc.setProperties({title:snapshot.state.title,subject:JSON.stringify({...snapshot.state,area:scope,viewBox:box}),creator:'build_interactive_enrichment_map 0.3.1a11',keywords:'enrichment map, current view, shared genes, membership evidence'});
    const safe=snapshot.state.title.replace(/[^a-z0-9_-]+/gi,'-').slice(0,70)||'enrichment-map';
    const kind=snapshot.state.hover?'hover':snapshot.state.selected_pathway?'pathway':snapshot.state.module?'module':'overview';
    const filename=safe+'-'+kind+'-'+scope+'.pdf';
    const bytes=doc.output('arraybuffer');
    if(options.download!==false){
      const blob=new Blob([bytes],{type:'application/pdf'}),url=URL.createObjectURL(blob);
      const link=document.createElement('a');link.href=url;link.download=filename;link.click();
      setTimeout(()=>URL.revokeObjectURL(url),30000);
    }
    return {bytes,filename,state:snapshot.state,viewBox:box};
  }
  async function download(){
    button.disabled=true;status.textContent='Preparing PDF…';
    try{const result=await exportPdf();status.textContent='Saved '+result.filename;}
    catch(error){status.textContent='PDF export: '+error.message;console.error(error);}
    finally{button.disabled=false;}
  }
  button.addEventListener('click',download);
  document.addEventListener('keydown',event=>{
    if(event.shiftKey&&event.key.toLowerCase()==='e'&&!event.target.closest('input,textarea,select,[contenteditable]')){
      event.preventDefault();download();
    }
  });
  window.__enrichmentPdf={exportPdf,capture};
})();
