"""Evidence-preserving views over frozen result tables, without re-testing.

The primary view includes ALL corrected terms, including isolated terms. The
context view is a separate presentation of nominal candidates. It never lends
corrected status to their neighbours. Complete native statistics remain on disk.
"""
import csv
import json
import math
from pathlib import Path
import re
import tempfile
from html import escape


def read(path):
    if not path.exists(): return []
    with path.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t'))


def write(path, rows, fields):
    with path.open('w', encoding='utf-8', newline='') as f:
        w=csv.DictWriter(f, fieldnames=fields, delimiter='\t', extrasaction='ignore')
        w.writeheader();w.writerows(rows)


def corrected(row, cutoff):
    q=row.get('q_global', '')
    method=row.get('adjustment_method','BH').strip().lower()
    valid=method in {'bh','by','fdr','bonferroni','holm','hochberg','hommel','benjamini-hochberg','benjamini-yekutieli','qvalue','storey'}
    return valid and q not in ('', 'NA', 'NaN') and row.get('correction_scope', 'pooled full tested family').strip().lower() not in ('', 'unknown', 'not supplied', 'na', 'n/a') and float(q)<cutoff


def edges_for(rows, cfg):
    metric = cfg.get('similarity_metric', 'jaccard')
    cutoff = cfg[f'min_{metric}']
    gene_sets = [set(filter(None, r['hits'].split(';'))) for r in rows]
    result=[]
    for i,a in enumerate(rows):
        genes_a = gene_sets[i]
        for k,b in enumerate(rows[i+1:], i+1):
            genes_b = gene_sets[k]
            shared = genes_a & genes_b
            if len(shared) < cfg['min_shared_genes']:
                continue
            jaccard = len(shared) / len(genes_a | genes_b)
            score = len(shared) / min(len(genes_a), len(genes_b)) if metric == 'overlap' else jaccard
            if score >= cutoff:
                result.append({'from': a['uid'], 'to': b['uid'], 'shared_n': len(shared),
                               'jaccard': jaccard, 'similarity': score,
                               'shared_genes': ';'.join(sorted(shared)), 'edge_type': 'shared query genes'})
    return result


def graph_groups(rows, edges):
    """Connected display groups, not inferred biological modules."""
    adjacency={r['uid']:set() for r in rows}
    for e in edges:adjacency[e['from']].add(e['to']);adjacency[e['to']].add(e['from'])
    seen=set();groups=[]
    for r in rows:
        if r['uid'] in seen:continue
        todo=[r['uid']];component=set()
        while todo:
            u=todo.pop()
            if u in component:continue
            component.add(u);todo.extend(adjacency[u]-component)
        seen|=component
        if len(component)>=3:groups.append(component)
    return groups


def prepare(rows, edges, cfg, *, primary, community):
    from .template import wrap_text
    rows=[dict(r) for r in rows]
    # Evidence views are derived from all_terms, not from filtered map_nodes.
    if primary:
        rows.sort(key=lambda r:(float(r['q_global']),float(r['pvalue']),r['uid']))
        groups=graph_groups(rows,edges)
    else:
        core_ids=sorted({int(community[r['uid']]['stable_core']) for r in rows if r['uid'] in community and int(community[r['uid']]['stable_core'])>0})
        groups=[{r['uid'] for r in rows if int(community.get(r['uid'],{}).get('stable_core',0))==c} for c in core_ids] if community else graph_groups(rows,edges)
    modules=[]
    colors=['#00a9ba','#8b5cf6','#ca8a04','#059669','#c026d3','#e11d48']
    for i,group in enumerate(groups,1):
        members=sorted((r for r in rows if r['uid'] in group), key=lambda r:(float(r['q_global'] or 1),float(r['pvalue']),r['uid']))
        title=members[0]['term']
        modules.append(dict(module=i,theme=title,color=colors[(i-1)%len(colors)]))
    for i,r in enumerate(rows):
        r['source_group']='GO' if r['source'].startswith('GO') else r['source'] if r['source'] in ('KEGG','Reactome') else 'Other'
        r['short_id']='term_'+str(i+1)
        r['module']=next((j for j,g in enumerate(groups,1) if r['uid'] in g),0)
        is_corrected=corrected(r,cfg['fdr_cutoff'])
        r['strict_FDR_supported']=str(is_corrected)
        r['label']='\n'.join(wrap_text(('* ' if is_corrected else '')+r['source']+': '+r['term'],25))
        # Native q values are not re-estimated; a display-only placeholder is
        # removed from the payload below when the native statistic is absent.
        if r.get('q_global','') in ('','NA','NaN'):r['q_global']=1
        r.setdefault('term_id','');r.setdefault('source_url','');r.setdefault('set_size',0)
        if primary:
            angle=2*math.pi*i/max(1,len(rows))
            r['x']=math.cos(angle) if len(rows)>1 else 0
            r['y']=math.sin(angle) if len(rows)>1 else 0
    return rows,modules


def build_evidence_viewer(tables, out, metadata, cfg):
    from . import __version__
    from .viewer import _build_single_viewer
    from .static import write_static_svg
    tables,out=Path(tables),Path(out);out.mkdir(parents=True,exist_ok=True)
    all_rows=read(tables/'all_terms.tsv');byuid={r['uid']:r for r in all_rows}
    context=read(tables/'map_nodes.tsv')
    primary=[r for r in all_rows if corrected(r,cfg['fdr_cutoff'])]
    context_edges=read(tables/'map_edges.tsv');primary_edges=edges_for(primary,cfg)
    community={r['uid']:r for r in read(tables/'community/consensus_terms.tsv')}
    if community:
        # Keep unstable candidates available for inspection, rather than let a
        # single reference partition decide which boundary terms can be seen.
        positions={r['uid']:r for r in context}
        context=[]
        for i,uid in enumerate(community):
            r=dict(byuid[uid]);position=positions.get(uid,{})
            angle=2*math.pi*i/max(1,len(community))
            r.update(x=position.get('x',3*math.cos(angle)),y=position.get('y',3*math.sin(angle)))
            context.append(r)
        context_edges=edges_for(context,cfg)
    from .membership import membership_evidence, export_membership
    membership_rows=list({r['uid']:r for r in context+primary}.values())
    membership, membership_settings, coassignment=membership_evidence(tables,membership_rows,context_edges,cfg)
    export_membership(out,membership)
    templates={};views={}
    with tempfile.TemporaryDirectory(prefix='biem-views-') as folder:
        folder=Path(folder)
        for key,rows,edges in [('fdr',primary,primary_edges),('context',context,context_edges)]:
            rows,modules=prepare(rows,edges,cfg,primary=key=='fdr',community=community)
            t=folder/key;t.mkdir();o=t/'rendered';o.mkdir()
            fields=list(dict.fromkeys([k for r in rows for k in r]+['uid','x','y','pvalue','q_global','module','hit_count','set_size','strict_FDR_supported','label','short_id','term','source','source_group','source_url','term_id','hits']))
            write(t/'map_nodes.tsv',rows,fields)
            write(t/'map_edges.tsv',edges,['from','to','shared_n','jaccard','similarity','shared_genes','edge_type'])
            write(t/'map_modules.tsv',modules,['module','theme','color'])
            payload=_build_single_viewer(t,o,metadata,cfg)
            for n in payload['nodes']:
                r=byuid[n['uid']];c=community.get(n['uid'])
                if r.get('q_global','') in ('','NA','NaN'):n['qvalue']=None;n['fill']='#ffffff'
                if not n['strict_FDR_supported']:n['fill']='#ffffff'
                n['adjustment_method']=r.get('adjustment_method','BH')
                n['correction_scope']=r.get('correction_scope',f'Pooled BH across {len(all_rows)} size-eligible tests; all sources')
                n['tool']=r.get('tool','Common ORA engine')
                n['tool_version']=r.get('tool_version',__version__)
                n['evidence_state']='corrected' if corrected(r,cfg['fdr_cutoff']) else 'nominal context' if n['qvalue'] is not None else 'adjustment unavailable'
                n['stable_core']=int(c['stable_core']) if c else None
                n['retention_frequency']=float(c['retention_frequency']) if c else None
                n['best_core_coassignment']=float(c['best_core_coassignment']) if c and c['best_core_coassignment'] not in ('NA','') else None
                n['within_core_coassignment']=float(c['within_core_coassignment']) if c and c['within_core_coassignment'] not in ('NA','') else None
                n['membership']=membership.get(n['uid'])
                if metadata.get('gene_effects'):
                    n['gene_effects']=[metadata['gene_effects'][g] for g in n['core_genes'].split(';') if g in metadata['gene_effects']]
                n['boundary_status']={'stable_core':'stable core','boundary':'boundary','unassigned':'unassigned','not_assessed':'not assessed'}[n['membership']['state']]
            uid_by_id={n['id']:n['uid'] for n in payload['nodes']}
            for edge in payload['edges']:
                a,b=uid_by_id[edge['source']],uid_by_id[edge['target']]
                edge['coassignment']=coassignment.get(a,{}).get(b) if membership[a]['assessed'] and membership[b]['assessed'] else None
            title='FDR-supported results' if key=='fdr' else 'Exploratory context'
            explanation=(f"All terms with adjusted P < {cfg['fdr_cutoff']} and a stated correction scope. Isolated terms are retained; no source budgets, redundancy or module filters are applied to this view." if key=='fdr' else f"Nominal P < {cfg['nominal_p_cutoff']}; ≥{cfg['min_hits']} hits. With repeated clustering, every pre-module representative remains inspectable, including uncertain boundary terms. Hollow markers indicate terms without corrected support. Stable cores summarize repeated Louvain co-assignment; other terms are uncertain or not assessed.")
            if not payload['nodes']:explanation+=' No terms pass this view; thresholds are unchanged.'
            payload['meta'].update(view=key,view_label=title,filters=explanation,
                evidence_min=-math.log10(cfg['fdr_cutoff']),evidence_encoding='-log10 adjusted P; native correction scope retained',
                moduleMeaning='Connected display groups, not independent evidence' if key=='fdr' else 'Repeated-seed stable cores; not biological validation',
                membership=membership_settings)
            views[key]=payload;templates[key]=(o/'index.html').read_text(encoding='utf-8')
    # The renderer and licensed PDF dependencies are embedded once. Only the
    # frozen data payload changes when switching views; no statistics are run.
    common=templates['fdr']
    common=re.sub(r'(<script id="figure-data" type="application/json">).*?(</script>)',r'\1__ENRICHMENT_PAYLOAD__\2',common,flags=re.S)
    if '__ENRICHMENT_PAYLOAD__' not in common:
        raise RuntimeError('Viewer data placeholder was not found')
    common=common.replace('Unsigned −log₁₀ nominal P','−log₁₀ adjusted P').replace('Fill = unsigned −log₁₀ nominal P','Fill = −log₁₀ adjusted P')
    common=common.replace('pooled BH FDR = ${fmt(n.qvalue,6)}','${n.adjustment_method} adjusted P = ${fmt(n.qvalue,6)}')
    common=common.replace('pooled BH FDR ${fmt(node.qvalue,5)}','${node.adjustment_method} adjusted P ${fmt(node.qvalue,5)}')
    common=common.replace('pooled BH FDR = ${fmt(node.qvalue,6)}','${node.adjustment_method} adjusted P = ${fmt(node.qvalue,6)}')
    # Add the actual scope and stability status to hover and details, including
    # imported statistics whose multiplicity family differs across sources.
    common=common.replace('hoverSummary.append(name,info);',"hoverSummary.append(name,info); const scope=document.createElement('span');scope.textContent=node.correction_scope;hoverSummary.append(scope);")
    common=common.replace("stats.className='evidence-facts';", "stats.className='evidence-facts';")
    common=common.replace("panel.append(title,stats,heading,scroll);", "panel.append(title,stats,heading,scroll);const scope=document.createElement('p');scope.textContent=node.tool+' '+node.tool_version+'. Correction scope: '+node.correction_scope;panel.append(scope);")
    common=common.replace('Star: pooled BH FDR support.','Star: corrected support within stated scope.')
    common=common.replace("panel.append(title,stats,heading,scroll);", "panel.append(title,stats,heading,scroll);if(node.gene_effects?.length){const effect=document.createElement('div');const h=document.createElement('h4');h.textContent='Published gene expression effects';effect.append(h);const t=document.createElement('table');const hr=document.createElement('tr');for(const x of ['Gene','log2 fold change','Gene BH FDR']){const cell=document.createElement('th');cell.textContent=x;hr.append(cell);}t.append(hr);for(const g of node.gene_effects){const tr=document.createElement('tr');for(const x of [g.gene,g.log2FC,g.gene_FDR]){const td=document.createElement('td');td.textContent=x;tr.append(td);}t.append(tr);}effect.append(t);panel.append(effect);}")
    common=common.replace('</style>', '.focus-layout .label-group.dimmed,.focus-layout .node-marker.dimmed,.focus-layout .label-link.dimmed{display:none}\n</style>')
    hook='''<script>
    (()=>{const p=JSON.parse(document.getElementById('figure-data').textContent);const meta=p.meta;
    const nodeCount=document.getElementById('node-count'),edgeCount=document.getElementById('edge-count');if(nodeCount)nodeCount.textContent=p.nodes.length;if(edgeCount)edgeCount.textContent=p.edges.length;
    const context=document.querySelector('.context');if(context){const ps=context.querySelectorAll('p');if(ps[0])ps[0].textContent=meta.view_label+' — '+meta.filters;if(ps[1])ps[1].textContent='Fill: −log10 adjusted P for corrected terms. Unfilled markers lack corrected support; details distinguish nominal context from unavailable adjustment. Star: corrected support. Size: query hits. Shared-gene links encode membership overlap, without direction or independent genetic effects.';if(ps[2])ps[2].textContent='Click a pathway to fit its direct connections to the panel. Reset or Return to modules restores all terms. Auto-fit adjusts to the available panel; + and − let you zoom manually, and Fit keeps your current selection. Hover highlights links; Search finds pathways or genes; Download view PDF exports the current view.';}
    const ticks=document.querySelectorAll('.nes-ticks span');if(ticks.length>=2){ticks[0].textContent=meta.evidence_min.toFixed(2);ticks[1].textContent=meta.evidence_max.toFixed(2);}
    document.querySelector('svg#network').classList.toggle('large-map',p.nodes.length>100);
    const subtitle=document.querySelector('.subtitle');if(subtitle)subtitle.textContent=meta.view_label+' · '+meta.moduleMeaning;
    for(const node of p.nodes){const marker=document.querySelector('.node-marker[data-id="'+node.id+'"]');if(marker){marker.dataset.evidence=node.evidence_state;marker.dataset.stability=node.boundary_status;if(!node.strict_FDR_supported){marker.style.fill='#ffffff';marker.style.strokeDasharray='4 2';}}}
    if(!p.nodes.length){const d=document.getElementById('details');if(d)d.textContent=meta.filters;const ns='http://www.w3.org/2000/svg';const text=document.createElementNS(ns,'text');text.setAttribute('x',1400);text.setAttribute('y',850);text.setAttribute('text-anchor','middle');text.setAttribute('font-size',36);text.textContent='No terms pass this evidence view';document.querySelector('svg').append(text);}
    const resize=()=>parent.postMessage({type:'biem-height',height:document.body.scrollHeight},'*');new ResizeObserver(resize).observe(document.body);resize();
    })();</script>'''
    common=common.replace('</body>',hook+'</body>')
    asset=Path(__file__).with_name('assets')/'membership_evidence.js'
    common=common.replace('</body>','<script>'+asset.read_text(encoding='utf-8')+'</script></body>')
    state={'format_version':2,'default_view':'fdr','views':views,'template':common,'download_data':{}}
    encoded=json.dumps(state,separators=(',',':')).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    page='''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'''+escape(metadata['study'])+'''</title><style>
    body{margin:0;background:#f1f5f9;color:#0f172a;font:15px Arial,sans-serif}main{max-width:1800px;margin:auto;background:white}.evidence-bar{padding:18px 20px;border-bottom:2px solid #0e7490;display:flex;gap:12px;align-items:center;flex-wrap:wrap}.evidence-bar button{font:inherit;padding:10px 14px;cursor:pointer;border:1px solid #64748b;background:white;border-radius:4px}.evidence-bar button[aria-pressed=true]{background:#0e7490;color:white}.evidence-bar p{margin:0;font-size:13px;width:100%}iframe{border:0;width:100%;min-height:1100px;display:block}</style></head><body><main>
    <nav class="evidence-bar" aria-label="Evidence views"><b>Evidence view</b><button id="view-fdr" aria-pressed="true">FDR-supported results</button><button id="view-context" aria-pressed="false">Exploratory context</button><p id="view-status" role="status"></p></nav><iframe id="map-frame" aria-label="Interactive enrichment map" sandbox="allow-scripts allow-downloads allow-popups allow-same-origin"></iframe></main>
    <script id="enrichment-views" type="application/json">'''+encoded+'''</script><script>
    const bundle=JSON.parse(document.getElementById('enrichment-views').textContent);const frame=document.getElementById('map-frame');let activeView='fdr';
    const sendViewport=()=>frame.contentWindow?.postMessage({type:'biem-viewport',height:window.innerHeight},'*');
    frame.addEventListener('load',sendViewport);window.addEventListener('resize',sendViewport);new ResizeObserver(sendViewport).observe(frame);
    function setView(key){if(!bundle.views[key])throw Error('Unknown evidence view');activeView=key;const p=bundle.views[key];let page=bundle.template.replace('__ENRICHMENT_PAYLOAD__',JSON.stringify(p).replaceAll('<',String.fromCharCode(92)+'u003c'));
    for(const [name,url] of Object.entries(bundle.download_data||{}))page=page.replaceAll('href="'+name+'"','href="'+url+'"');frame.srcdoc=page;
    for(const view of ['fdr','context'])document.getElementById('view-'+view).setAttribute('aria-pressed',String(view===key));document.getElementById('view-status').textContent=p.meta.view_label+': '+p.nodes.length+' terms, '+p.edges.length+' links. Switching views changes the display, never the statistics.';}
    for(const key of ['fdr','context'])document.getElementById('view-'+key).onclick=()=>setView(key);
    window.addEventListener('message',e=>{if(e.source===frame.contentWindow&&e.data?.type==='biem-height')frame.style.height=Math.min(2200,Math.max(900,e.data.height))+'px';});
    window.addEventListener('keydown',event=>{if(event.key.toLowerCase()!=='g'||event.repeat||event.altKey||event.ctrlKey||event.metaKey||event.shiftKey||event.target.closest?.('input,textarea,select,button,[contenteditable=true]'))return;const control=frame.contentWindow?.__geneLabelControl;if(control){event.preventDefault();control.toggle();}});
    window.__enrichmentMap={setView,get activeView(){return activeView},get frame(){return frame},views:bundle.views};setView(location.hash==='#context'?'context':bundle.default_view);
    </script></body></html>'''
    for name in ['index.html','offline.html']:(out/name).write_text(page,encoding='utf-8')
    exported={**views['fdr'],'format_version':2,'default_view':'fdr','views':views}
    (out/'map_data.json').write_text(json.dumps(exported,indent=2),encoding='utf-8')
    write_static_svg(views['fdr'],out/'map.svg');write_static_svg(views['context'],out/'context.svg')
    return exported
