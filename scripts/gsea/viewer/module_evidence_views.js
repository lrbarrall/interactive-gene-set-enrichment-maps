    function renderOther(){
      const panel=document.getElementById('other-pathways');panel.replaceChildren();
      const heading=document.createElement('h2');heading.textContent='Other significant pathways';panel.append(heading);
      const summary=document.createElement('p');summary.textContent=(bundle.other_significant||[]).length+' corrected pathways outside the displayed modules (q < 0.05).';panel.append(summary);
      const input=document.createElement('input');input.type='search';input.placeholder='Find a pathway or gene';input.setAttribute('aria-label','Find other significant pathways or genes');panel.append(input);
      const download=document.createElement('button');download.textContent='Download table (TSV)';panel.append(download);
      const table=document.createElement('table');table.setAttribute('aria-label','Corrected pathways outside network modules');panel.append(table);
      const columns=[['Pathway','term'],['Source','source'],['Adjusted P / q','qvalue'],['Nominal P','pvalue'],['Hits','hit_count'],['NES','NES'],['Genes','genes'],['Display status','reason']];
      function draw(){table.replaceChildren();const head=document.createElement('thead'),hr=document.createElement('tr');for(const [label] of columns){const th=document.createElement('th');th.textContent=label;hr.append(th);}head.append(hr);table.append(head);const body=document.createElement('tbody'),query=input.value.trim().toLowerCase();
        for(const row of bundle.other_significant||[]){if(query&&!`${row.term} ${row.source} ${row.genes}`.toLowerCase().includes(query))continue;const tr=document.createElement('tr');for(const [,key] of columns){const td=document.createElement('td');if(key==='genes'){const detail=document.createElement('details'),s=document.createElement('summary'),p=document.createElement('p');s.textContent='View '+row.hit_count+' genes';p.textContent=row.genes.replaceAll(';',', ');detail.append(s,p);td.append(detail);}else if(key==='term'&&/^https?:\/\//.test(row.source_url||'')){const a=document.createElement('a');a.textContent=row.term;a.href=row.source_url;a.target='_blank';a.rel='noopener';td.append(a);}else td.textContent=row[key]===null||row[key]===undefined?'—':String(row[key]);tr.append(td);}body.append(tr);}table.append(body);
      }
      input.addEventListener('input',draw);draw();download.onclick=()=>{const clean=v=>String(v??'').replaceAll('\t',' ').replaceAll('\n',' '),tsv=columns.map(c=>c[0]).join('\t')+'\n'+(bundle.other_significant||[]).map(r=>columns.map(c=>clean(r[c[1]])).join('\t')).join('\n');const url=URL.createObjectURL(new Blob([tsv],{type:'text/tab-separated-values;charset=utf-8'})),a=document.createElement('a');a.href=url;a.download='other_significant_pathways.tsv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
    }
    function setView(key){
      if(key!=='other'&&!bundle.views[key])throw Error('Unknown evidence view');activeView=key;
      for(const view of ['fdr','context','other'])document.getElementById('view-'+view).setAttribute('aria-pressed',String(view===key));
      const other=document.getElementById('other-pathways');frame.hidden=key==='other';other.hidden=key!=='other';
      if(key==='other'){renderOther();document.getElementById('view-status').textContent='Other significant pathways: '+(bundle.other_significant||[]).length+' corrected terms outside displayed modules.';return;}
      const p=bundle.views[key];let page=bundle.template.replace('__ENRICHMENT_PAYLOAD__',JSON.stringify(p).replaceAll('<',String.fromCharCode(92)+'u003c'));
      for(const [name,url] of Object.entries(bundle.download_data||{}))page=page.replaceAll('href="'+name+'"','href="'+url+'"');frame.srcdoc=page;
      document.getElementById('view-status').textContent=p.meta.view_label+': '+p.nodes.length+' terms in modules, '+p.edges.length+' links.';
    }
    for(const key of ['fdr','context','other'])document.getElementById('view-'+key).onclick=()=>setView(key);
