/* MIT: expose saved coassignment evidence; never recompute or filter statistics. */
(() => {
  'use strict';
  const data=JSON.parse(document.getElementById('figure-data').textContent);
  const settings=data.meta.membership;if(!settings)return;
  const svg=document.querySelector('svg#network');
  const nodes=new Map(data.nodes.map(n=>[n.id,n]));
  const labels=new Map([...svg.querySelectorAll('.label-group[data-id]')].map(g=>[g.dataset.id,g]));
  const pct=value=>value===null||value===undefined?'Not assessed':(value===1||value===0?String(value*100):(value*100).toFixed(1))+'%';
  const stateLabel={stable_core:'Stable core',boundary:'Boundary',unassigned:'Unassigned',not_assessed:'Not assessed'};
  let selected=null;
  const css=document.createElement('style');
  css.textContent=`
    .membership-controls{padding:9px 18px;border-bottom:1px solid #cbd5e1;background:#f8fafc;font:13px/1.5 Arial,sans-serif;color:#243546}
    .membership-options>summary{cursor:pointer;font-weight:600;color:#0e6176}.membership-options[open]>summary{margin-bottom:10px}
    #membership-active{font-weight:400;color:#526777;margin-left:8px}.membership-controls button{font:inherit;padding:5px 9px;background:white;border:1px solid #94a3b8;cursor:pointer}
    .membership-controls .membership-row{display:flex;gap:10px 20px;align-items:center;flex-wrap:wrap}
    .membership-controls label{display:flex;gap:7px;align-items:center}.membership-controls select{font:inherit;padding:6px;border:1px solid #94a3b8;background:white;max-width:100%}
    .membership-controls p{margin:7px 0 0}.membership-controls details{margin-top:6px}.membership-controls summary{cursor:pointer;color:#0e6176}
    .membership-key{display:inline-flex;align-items:center;gap:5px;margin-right:14px}.membership-dot{width:9px;height:9px;display:inline-block;border-radius:50%;background:#047857}
    .membership-dot.variable{background:#b45309}.membership-dot.bridge{background:#7c3aed;border-radius:1px}.membership-dot.unassigned{background:#64748b}
    .label-group:not(.module-label) text tspan.membership-caption{font-size:.65em;font-weight:600;fill:#047857;letter-spacing:0}
    .label-group[data-membership-variable=true] text tspan.membership-caption,.label-group[data-membership-state=boundary] text tspan.membership-caption{fill:#92400e}
    .label-group[data-membership-state=unassigned] text tspan.membership-caption,.label-group[data-membership-state=not_assessed] text tspan.membership-caption{fill:#475569}
    .membership-evidence-faint{opacity:.10!important}.membership-box{padding:12px 14px;margin:12px 0;background:#f8fafc;border:1px solid #d7e1e8;border-radius:5px}
    .membership-box h3{font-size:15px;margin:0 0 8px}.membership-box p{margin:5px 0}.membership-box .membership-tags{display:flex;flex-wrap:wrap;gap:7px;margin:7px 0}
    .membership-tag{padding:3px 8px;border:1px solid #9eb9b2;color:#065f46;background:#ecfdf5;border-radius:12px;font-size:12px}
    .membership-tag.variable{border-color:#d8b175;color:#92400e;background:#fffbeb}.membership-tag.bridge{border-color:#c4b5fd;color:#6d28d9;background:#f5f3ff}
    .membership-tag.unassigned{border-color:#cbd5e1;color:#475569;background:white}.membership-profile-scroll{overflow:auto;max-height:330px}
    .membership-profile-table{border-collapse:collapse;width:100%;font-size:12px;text-align:left}.membership-profile-table th,.membership-profile-table td{padding:7px 9px;border-bottom:1px solid #dbe4eb;vertical-align:top}
    .membership-profile-table th{position:sticky;top:0;background:#eaf1f5}.membership-profile-table tr.own-core{background:#ecfdf5}.membership-meter{height:5px;width:100%;background:#e2e8f0;margin-top:5px}.membership-meter span{display:block;height:5px;background:#0e7490}
    .membership-profile-table button{font:inherit;text-align:left;background:transparent;border:0;color:#0e6176;text-decoration:underline;cursor:pointer;padding:0}
    .membership-downloads{display:flex;flex-wrap:wrap;gap:14px;margin-top:10px}.membership-downloads button{font:inherit;border:1px solid #94a3b8;background:white;padding:5px 9px;cursor:pointer}
    .analysis-explanation{position:fixed;z-index:100;box-sizing:border-box;width:min(370px,calc(100vw - 24px));margin:0;padding:16px 44px 16px 17px;border:1px solid #0e7490;border-radius:7px;background:white;color:#183344;box-shadow:0 5px 20px #16384b35;font:14px/1.5 Arial,sans-serif}
    .analysis-explanation[hidden]{display:none}.analysis-explanation h3{margin:0 0 7px;font-size:15px;line-height:1.35}.analysis-explanation p{margin:0}
    .analysis-explanation button{position:absolute;right:5px;top:5px;width:34px;height:34px;border:0;border-radius:4px;background:white;color:#334155;font:24px/1 Arial,sans-serif;cursor:pointer}.analysis-explanation button:hover{background:#e7f3f5}.analysis-explanation button:focus-visible{outline:3px solid #f59e0b;outline-offset:1px}
    @media(max-width:700px){.membership-controls{padding:11px}.membership-box{padding:10px}.membership-profile-table{min-width:650px}}
  `;
  document.head.append(css);
  const controls=document.createElement('section');controls.className='membership-controls';controls.setAttribute('aria-label','Clustering membership evidence');
  controls.innerHTML='<details class="membership-options" id="membership-options"><summary>Additional analyses <span id="membership-active">Off</span></summary><div class="membership-row"><label><input id="membership-labels" type="checkbox"> Core labels and frequencies</label><label><input id="membership-variability" type="checkbox"> Variable membership</label><label><input id="membership-bridges" type="checkbox"> Cross-core bridges</label><label><input id="membership-details" type="checkbox"> Detailed coassignment</label><button id="membership-clear" type="button">Hide all analyses</button></div><div class="membership-row" style="margin-top:10px"><label>Highlight <select id="membership-filter"><option value="all">All terms</option><option value="stable_core">Stable-core terms</option><option value="variable">Variable membership</option><option value="bridge">Cross-core graph bridges</option><option value="unassigned">Unassigned terms</option><option value="not_assessed">Not assessed</option></select></label><span id="membership-filter-status" role="status"></span></div><p id="membership-counts"></p><details><summary>How to read the membership evidence</summary><p id="membership-definitions"></p><p>A stable-core term may also vary across runs or bridge other cores. These flags overlap. Mean coassignment averages pairwise frequencies to a core; it is not a probability of assignment. Graph bridges describe shared-gene overlap on the full context graph.</p><p>These frequencies describe algorithmic stability under the saved settings. They do not measure biological truth, pathway significance or robustness to changing the input genes. Highlighting changes opacity only; no terms, genes, links or statistics are removed.</p></details></details>';
  const viewport=document.getElementById('network-viewport')||svg.parentElement;
  const pdf=document.querySelector('.pdf-export-controls');(pdf||viewport).before(controls);
  const filter=document.getElementById('membership-filter'),showLabels=document.getElementById('membership-labels');
  const showVariable=document.getElementById('membership-variability'),showBridges=document.getElementById('membership-bridges'),showDetails=document.getElementById('membership-details');
  const explanation=document.createElement('section');explanation.id='analysis-explanation';explanation.className='analysis-explanation';explanation.hidden=true;
  explanation.setAttribute('role','dialog');explanation.setAttribute('aria-modal','false');explanation.setAttribute('aria-labelledby','analysis-explanation-title');explanation.setAttribute('aria-describedby','analysis-explanation-text');
  explanation.innerHTML='<button type="button" aria-label="Close explanation">×</button><h3 id="analysis-explanation-title"></h3><p id="analysis-explanation-text"></p>';
  document.body.append(explanation);let explanationOrigin=null;
  const explanations={
    'membership-labels':['Core labels and frequencies','Adds each term’s core ID and mean coassignment frequency. Stable cores meet the '+pct(settings.cutoff)+' minimum pairwise coassignment criterion across '+settings.runs+' saved '+settings.algorithm+' runs. This describes clustering stability, not biological certainty.'],
    'membership-variability':['Variable membership','Marks terms whose within-core cohesion changes across runs, and boundary terms without a core whose pairwise assignments vary. Changes involving only outside terms do not mark an otherwise consistent core as variable.'],
    'membership-bridges':['Cross-core bridges','Marks terms with shared-gene links to terms in at least two cores; their own core counts when linked to another member. This describes overlap in the graph, not a physical interaction. A bridge can have stable membership.'],
    'membership-details':['Detailed coassignment','Adds per-core mean and range of coassignment, complete shared genes and pairwise frequencies to pathway details and hover readouts. These frequencies describe the saved clustering analysis; they are not pathway P values or probabilities of a biological mechanism.']
  };
  function closeExplanation(returnFocus=false){
    const origin=explanationOrigin;explanation.hidden=true;explanationOrigin=null;
    origin?.removeAttribute('aria-describedby');if(returnFocus)origin?.focus({preventScroll:true});
  }
  function openExplanation(control){
    closeExplanation();explanationOrigin=control;
    const [title,text]=explanations[control.id];explanation.querySelector('h3').textContent=title;explanation.querySelector('p').textContent=text;
    control.setAttribute('aria-describedby','analysis-explanation-text');explanation.hidden=false;
    positionExplanation();
    explanation.querySelector('button').focus({preventScroll:true});
  }
  function positionExplanation(){
    if(!explanationOrigin||explanation.hidden)return;
    const anchor=explanationOrigin.parentElement.getBoundingClientRect();
    const row=explanationOrigin.closest('.membership-row').getBoundingClientRect();
    const left=Math.max(12,Math.min(anchor.left,innerWidth-explanation.offsetWidth-12));
    const top=Math.max(12,Math.min(row.bottom+10,innerHeight-explanation.offsetHeight-12));
    explanation.style.left=left+'px';explanation.style.top=top+'px';
  }
  for(const control of [showLabels,showVariable,showBridges,showDetails]){
    control.setAttribute('aria-controls','analysis-explanation');
    control.addEventListener('change',()=>{if(control.checked)openExplanation(control);else if(explanationOrigin===control)closeExplanation();});
  }
  explanation.querySelector('button').addEventListener('click',()=>closeExplanation(true));
  document.addEventListener('pointerdown',event=>{if(!explanation.hidden&&!explanation.contains(event.target)&&!explanationOrigin?.parentElement.contains(event.target))closeExplanation();});
  document.addEventListener('keydown',event=>{if(event.key==='Escape'&&!explanation.hidden){event.preventDefault();event.stopImmediatePropagation();closeExplanation(true);}},true);
  window.addEventListener('resize',positionExplanation);
  document.getElementById('membership-options').addEventListener('toggle',event=>{if(!event.target.open)closeExplanation();});
  const counts={core:0,variable:0,bridge:0,unassigned:0,not_assessed:0};
  for(const n of data.nodes){const m=n.membership;if(!m)continue;
    if(m.state==='stable_core')counts.core++;if(m.variable)counts.variable++;if(m.graph_bridge)counts.bridge++;
    if(m.state==='unassigned')counts.unassigned++;if(m.state==='not_assessed')counts.not_assessed++;
    const g=labels.get(n.id);if(!g)continue;
    g.dataset.membershipState=m.state;g.dataset.membershipVariable=String(m.variable);g.dataset.graphBridge=String(m.graph_bridge);
    const t=document.createElementNS('http://www.w3.org/2000/svg','tspan');t.classList.add('membership-caption');t.setAttribute('x','0');t.setAttribute('dy','21.6');
    t.style.display='none';g.querySelector('text').append(t);
    g.setAttribute('aria-label',n.description);
  }
  const key=document.getElementById('membership-counts');
  function keyItem(label,count,kind){const span=document.createElement('span');span.className='membership-key';const dot=document.createElement('i');dot.className='membership-dot '+kind;span.append(dot,document.createTextNode(count+' '+label));return span;}
  key.append(keyItem('stable-core terms',counts.core,''),keyItem('variable',counts.variable,'variable'),keyItem('graph bridges',counts.bridge,'bridge'),keyItem('unassigned',counts.unassigned,'unassigned'));
  if(counts.not_assessed)key.append(keyItem('not assessed',counts.not_assessed,'unassigned'));
  document.getElementById('membership-definitions').textContent='Saved '+settings.algorithm+' runs: '+settings.runs+'. Stable cores meet the '+pct(settings.cutoff)+' minimum pairwise coassignment criterion, with graph connectivity and minimum-size rules. Variable: within-core cohesion varies, or a term without a core has changing pairwise membership. Changes involving only outside terms do not label a stable core as uncertain. Bridge: qualifying links to terms in at least two stable cores; the own core counts.';
  const matches=n=>{const m=n.membership;return filter.value==='all'||(filter.value==='variable'?m?.variable:filter.value==='bridge'?m?.graph_bridge:m?.state===filter.value);};
  function applyHighlight(){
    const selectedIds=new Set(data.nodes.filter(matches).map(n=>n.id));
    svg.querySelectorAll('.node-marker,.label-group[data-id],.label-link').forEach(g=>g.classList.toggle('membership-evidence-faint',!selectedIds.has(g.dataset.id)));
    svg.querySelectorAll('.edge,.edge-gene-label').forEach(g=>g.classList.toggle('membership-evidence-faint',filter.value!=='all'&&!selectedIds.has(g.dataset.source)&&!selectedIds.has(g.dataset.target)));
    document.getElementById('membership-filter-status').textContent=filter.value==='all'?'All '+data.nodes.length+' terms retained':selectedIds.size+' of '+data.nodes.length+' terms highlighted; all remain in the map';
    updateActiveReadout();
  }
  filter.addEventListener('change',applyHighlight);
  function updateActiveReadout(){
    const count=[showLabels,showVariable,showBridges,showDetails].filter(c=>c.checked).length+(filter.value==='all'?0:1);
    document.getElementById('membership-active').textContent=count?count+' option'+(count===1?'':'s')+' on':'Off';
  }
  function updateCaptions(){
    for(const n of data.nodes){
      const g=labels.get(n.id),m=n.membership,t=g?.querySelector('.membership-caption');if(!t)continue;
      const parts=[];
      if(showLabels.checked){
        if(m.state==='stable_core')parts.push('Core '+m.core,pct(m.within_mean)+' mean');
        else parts.push(stateLabel[m.state]);
      }
      if(showVariable.checked&&m.variable)parts.push(m.core?'Variable cohesion':'Boundary membership');
      if(showBridges.checked&&m.graph_bridge)parts.push('Bridge');
      t.textContent=parts.join(' · ');t.style.display=parts.length?'':'none';
      t.style.fill=showVariable.checked&&m.variable?'#92400e':!showLabels.checked&&showBridges.checked&&m.graph_bridge?'#6d28d9':m.core?'#047857':'#475569';
      g.setAttribute('aria-label',n.description+(parts.length?'. '+t.textContent:''));
    }
    if(typeof changeTextSize==='function')changeTextSize();
    updateActiveReadout();
  }
  for(const c of [showLabels,showVariable,showBridges])c.addEventListener('change',updateCaptions);
  showDetails.addEventListener('change',()=>{
    if(selected&&nodes.has(selected))window.renderDetails(selected);
    if(!showDetails.checked)document.querySelector('.membership-hover')?.remove();
    updateActiveReadout();
  });
  document.getElementById('membership-clear').addEventListener('click',()=>{
    closeExplanation();
    for(const c of [showLabels,showVariable,showBridges,showDetails])c.checked=false;
    filter.value='all';updateCaptions();applyHighlight();
    if(selected&&nodes.has(selected))window.renderDetails(selected);
    document.querySelector('.membership-hover')?.remove();
  });
  // Existing layout measures the text box, so captions take part in repulsion.
  if(typeof changeTextSize==='function')changeTextSize();
  applyHighlight();
  function tag(text,kind=''){const t=document.createElement('span');t.className='membership-tag '+kind;t.textContent=text;return t;}
  function describe(m){
    if(!m?.assessed)return 'Clustering membership not assessed for this term.';
    return (m.core?'Stable core '+m.core+'; mean within-core coassignment '+pct(m.within_mean):stateLabel[m.state])+(m.variable?(m.core?'; within-core cohesion varies across runs':'; pairwise memberships vary across runs'):'')+(m.graph_bridge?'; shared-gene graph bridge across '+m.linked_cores.length+' cores':'')+'. '+m.runs+' '+m.algorithm+' runs.';
  }
  function download(name,text,type='text/tab-separated-values;charset=utf-8'){
    const url=URL.createObjectURL(new Blob([text],{type})),a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);
  }
  function tsv(rows){return rows.map(r=>r.map(v=>String(v??'').replaceAll('\t',' ').replaceAll('\n',' ')).join('\t')).join('\n')+'\n';}
  function addDetails(id){
    const n=nodes.get(id);if(!n)return;selected=id;
    const m=n.membership,panel=document.getElementById('details');panel.querySelector('.membership-box')?.remove();
    const box=document.createElement('section');box.className='membership-box';box.setAttribute('aria-label','Membership evidence for '+n.description);
    const h=document.createElement('h3');h.textContent='Clustering membership evidence';box.append(h);
    const tags=document.createElement('div');tags.className='membership-tags';tags.append(tag(m.core?'Stable core '+m.core:stateLabel[m.state],m.core?'':'unassigned'));
    if(m.variable)tags.append(tag('Variable coassignment','variable'));if(m.graph_bridge)tags.append(tag('Cross-core graph bridge','bridge'));box.append(tags);
    const summary=document.createElement('p');summary.textContent=describe(m);box.append(summary);
    if(m.assessed){
      const line=document.createElement('p');line.textContent=m.algorithm+' · '+m.runs+' runs · seeds '+m.seed_start+'–'+m.seed_end+' · core cutoff '+pct(m.cutoff)+'. Retained in a group of at least '+data.meta.config.min_module_terms+' connected terms in '+pct(m.retention_frequency)+' of runs.';box.append(line);
      const definition=document.createElement('p');definition.textContent='Mean and range below are pairwise coassignment frequencies to each stable core, excluding this term itself. Linked terms and genes refer to the full exploratory context graph.';box.append(definition);
      const scroll=document.createElement('div');scroll.className='membership-profile-scroll';
      const table=document.createElement('table');table.className='membership-profile-table';table.setAttribute('aria-label','Coassignment frequencies to each stable core');
      const head=document.createElement('thead'),tr=document.createElement('tr');
      for(const s of ['Stable core','Mean coassignment','Pairwise range','Linked terms','Shared genes on links']){const th=document.createElement('th');th.scope='col';th.textContent=s;tr.append(th);}head.append(tr);table.append(head);
      const body=document.createElement('tbody');
      for(const p of [...m.profile].sort((a,b)=>(b.mean??-1)-(a.mean??-1)||a.core-b.core)){
        const row=document.createElement('tr');if(p.core===m.core)row.className='own-core';
        const title=document.createElement('td');title.textContent='Core '+p.core+' · '+p.label+' ('+p.terms+' terms)';
        const target=data.meta.view==='context'?data.nodes.find(n=>n.membership?.core===p.core&&n.module!=='0'):null;
        if(target){const button=document.createElement('button');button.type='button';button.textContent='Open this core';button.addEventListener('click',()=>selectModule(target.module));title.append(document.createElement('br'),button);}
        const mean=document.createElement('td');mean.textContent=pct(p.mean);
        if(p.mean!==null){const meter=document.createElement('div');meter.className='membership-meter';const fill=document.createElement('span');fill.style.width=(100*p.mean)+'%';meter.append(fill);mean.append(meter);}
        const range=document.createElement('td');range.textContent=p.minimum===null?'Not assessed':pct(p.minimum)+'–'+pct(p.maximum);
        const count=document.createElement('td');count.textContent=p.neighbor_terms;
        const genes=document.createElement('td');genes.textContent=p.shared_genes.join(', ')||'None';row.append(title,mean,range,count,genes);body.append(row);
      }
      table.append(body);scroll.append(table);box.append(scroll);
    }
    const caveat=document.createElement('p');caveat.textContent='Conditional algorithmic stability, not biological probability or corrected pathway significance. A graph bridge is an overlap connection and can have stable membership.';box.append(caveat);
    const links=document.createElement('div');links.className='membership-downloads';
    const jsonButton=document.createElement('button');jsonButton.type='button';jsonButton.textContent='Download this term’s membership evidence';jsonButton.addEventListener('click',()=>download(n.id+'-membership.json',JSON.stringify({uid:n.uid,source:n.source_detail,pathway:n.description,membership:m},null,2),'application/json'));
    const tsvButton=document.createElement('button');tsvButton.type='button';tsvButton.textContent='Download all term memberships';tsvButton.addEventListener('click',()=>download('membership-evidence.tsv',tsv([['uid','pathway','state','core','variable','graph_bridge','mean_within_core','runs','algorithm'],...data.nodes.map(n=>[n.uid,n.description,n.membership.state,n.membership.core,n.membership.variable,n.membership.graph_bridge,n.membership.within_mean,n.membership.runs,n.membership.algorithm])])));
    links.append(jsonButton,tsvButton);box.append(links);
    const heading=panel.querySelector('.connection-heading');panel.insertBefore(box,heading||null);
    const connectionTable=panel.querySelector('.connection-scroll table');
    if(connectionTable){
      const th=document.createElement('th');th.scope='col';th.textContent='Coassignment';connectionTable.querySelector('thead tr').append(th);
      const edges=data.edges.filter(e=>e.source===id||e.target===id).sort((a,b)=>b.jaccard-a.jaccard);
      connectionTable.querySelectorAll('tbody tr').forEach((row,i)=>{const td=document.createElement('td');td.textContent=pct(edges[i]?.coassignment);row.append(td);});
    }
  }
  const oldDetails=window.renderDetails;
  if(typeof oldDetails==='function')window.renderDetails=function(id){selected=id;oldDetails(id);if(showDetails.checked)addDetails(id);};
  const oldHover=window.setHoverReadout;
  if(typeof oldHover==='function')window.setHoverReadout=function(node){oldHover(node);if(node&&showDetails.checked){const line=document.createElement('span');line.className='membership-hover';line.textContent=describe(node.membership);document.getElementById('hover-summary').append(line);}};
  const oldReset=window.resetAll;
  if(typeof oldReset==='function')window.resetAll=function(){selected=null;filter.value='all';oldReset();applyHighlight();};
  const oldSelectModule=window.selectModule;
  if(typeof oldSelectModule==='function')window.selectModule=function(...args){selected=null;filter.value='all';applyHighlight();return oldSelectModule(...args);};
  // Existing Reset listeners retain their functions; ensure they also clear this display preference.
  document.getElementById('reset').addEventListener('click',()=>{selected=null;filter.value='all';applyHighlight();});
  document.getElementById('restore-overview').addEventListener('click',()=>{selected=null;filter.value='all';applyHighlight();});
  window.__membershipEvidence={settings,counts,applyHighlight,select:id=>{expandNeighborhood(id);},get selected(){return selected;},describe};
})();
