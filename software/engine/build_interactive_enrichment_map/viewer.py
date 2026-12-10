"""Rebuild the GWAS viewer from frozen ORA tables, with no expression statistics."""
import csv
import json
import math
import re
import shutil
from pathlib import Path

ASSETS = Path(__file__).resolve().parent / 'assets'


def _build_single_viewer(tables, out, metadata, config):
    from . import template as v
    TABLES, OUT = Path(tables), Path(out)
    # TSV retains full precision; jsonlite's default digits round small P values.
    with (TABLES / 'map_nodes.tsv').open(encoding='utf-8') as f:
        raw = {'nodes':list(csv.DictReader(f, delimiter='\t'))}
    for r in raw['nodes']:
        for key in ['x','y','pvalue','q_global']:
            r[key]=float(r[key])
        for key in ['module','hit_count','set_size']:
            r[key]=int(r[key])
        r['strict_FDR_supported']=r['strict_FDR_supported'].lower() in ('true','1')
    with (TABLES / 'map_modules.tsv').open(encoding='utf-8') as f:
        modules = list(csv.DictReader(f, delimiter='\t'))
    nodes, labels, polygons, module_data = [], [], [], []
    evidence_min = -math.log10(config['fdr_cutoff'])
    evidence_max = max((-math.log10(max(n['q_global'], 1e-300)) for n in raw['nodes']), default=evidence_min)
    xvals = [n['x'] for n in raw['nodes']] or [0]
    yvals = [n['y'] for n in raw['nodes']] or [0]
    def xy(x, y):
        return (1400 if max(xvals)==min(xvals) else 300 + (x-min(xvals))/(max(xvals)-min(xvals))*2200,
                900 if max(yvals)==min(yvals) else 1490 - (y-min(yvals))/(max(yvals)-min(yvals))*1150)
    colors = {'GO BP':'#00c8d7', 'GO CC':'#8b5cf6', 'GO MF':'#e11dff',
              'Reactome':'#f59e0b', 'KEGG':'#0a6bb7'}
    custom_colors=['#475569','#b45309','#4d7c0f','#6d28d9','#be123c']
    for index,source in enumerate(sorted({r['source'] for r in raw['nodes']} - set(colors))):
        colors[source]=custom_colors[index%len(custom_colors)]
    lookup = {}
    for r in raw['nodes']:
        px, py = xy(r['x'], r['y'])
        lines = r['label'].split('\n')
        width, height = v.estimate_label(lines, 20)
        score = -math.log10(max(r['q_global'],1e-300))
        t = min(1, max(0, (score-evidence_min)/max(evidence_max-evidence_min,1e-8)))
        rgb = [round(a+(b-a)*t) for a,b in zip((255,248,176),(0,100,0))]
        fill = '#' + ''.join(f'{c:02x}' for c in rgb)
        radius = 10 + 2*math.sqrt(r['hit_count'])
        n = dict(id=r['short_id'], uid=r['uid'], name=r['term_id'], description=r['term'],
            label=r['label'].replace('\n',' '), label_lines=lines, source_group=r['source_group'],
            source_detail=r['source'], source_url=r['source_url'], pvalue=r['pvalue'],
            qvalue=r['q_global'], evidence_score=score, set_size=r['set_size'],
            core_count=r['hit_count'], core_genes=r['hits'], module=str(r['module']),
            strict_FDR_supported=r['strict_FDR_supported'], px=px, py=py, radius=radius,
            fill=fill, stroke=colors.get(r['source'],'#475569'), marker_points=v.marker_points(r['source_group'],radius),
            label_width=width, label_height=height)
        labels.append(dict(id=n['id'],kind='node',anchor_x=px+20,anchor_y=py-height/2-24,width=width,height=height))
        lookup[r['uid']] = n
        nodes.append(n)
    for mi, m in enumerate(modules):
        members = [n for n in nodes if n['module']==m['module']]
        points = [(n['px'],n['py']) for n in members]
        cx, cy = sum(x for x,y in points)/len(points), sum(y for x,y in points)/len(points)
        title = m['theme'].replace(' / ', ' · ')
        lines = v.wrap_text(title, 29)
        width,height = v.estimate_label(lines,32)
        # Keep module banners out of the pathway field, as in the reference figure.
        mx = cx
        my = min(n['py'] for n in members)-height-100
        module_data.append(dict(module=m['module'],term_count=len(members),theme_label=title,
            color=m['color'],px=mx-width/2,py=my,label_lines=lines,label_width=width,label_height=height,
            centroid_px=cx,centroid_py=cy,leader_x1=mx,leader_y1=my+height,leader_x2=cx,leader_y2=cy))
        polygons.append(dict(module=m['module'],color=m['color'],points=v.fmt_points(v.padded_hull(points,65))))
    v.place_labels(labels)
    lab = {l['id']:l for l in labels}
    for n in nodes:
        n['label_x']=lab[n['id']]['cx']-n['label_width']/2
        n['label_y']=lab[n['id']]['cy']-n['label_height']/2
    with (TABLES/'map_edges.tsv').open(encoding='utf-8') as f:
        edges = []
        for r in csv.DictReader(f, delimiter='\t'):
            a,b=lookup[r['from']],lookup[r['to']]
            genes=r['shared_genes'].split(';')
            score = float(r.get('similarity') or r['jaccard'])
            edges.append(dict(source=a['id'],target=b['id'],shared=int(r['shared_n']),
                jaccard=float(r['jaccard']),similarity=score,shared_gene_symbols=r['shared_genes'],
                gene_label=', '.join(genes),
                gene_count=len(genes),edge_type=r['edge_type'],x1=a['px'],y1=a['py'],x2=b['px'],y2=b['py'],
                stroke='#c0c5cb',width=0.6+score*1.7,opacity=0.36))
    metric = config.get('similarity_metric', 'jaccard')
    metric_label = 'Overlap coefficient' if metric == 'overlap' else 'Jaccard'
    payload=dict(nodes=nodes,edges=edges,modules=module_data,modulePolygons=polygons,
        meta=dict(nodeCount=len(nodes),edgeCount=len(edges),study=metadata['study'],
            method='Exploratory over-representation analysis, not MAGMA',
            filters=f"Nominal P < {config['nominal_p_cutoff']}; ≥{config['min_hits']} query hits; edges ≥{config['min_shared_genes']} shared hits and {metric_label} ≥{config[f'min_{metric}']}; modules ≥{config['min_module_terms']} terms",
            similarity_metric=metric, similarity_label=metric_label,
            reference=metadata['reference'], config=config, evidence_min=evidence_min, evidence_max=evidence_max,
            edgeMeaning='Shared prioritized genes; neither log2 fold change nor GWAS effect direction'))
    html=v.build_html(payload)
    # Preserve every gene name; wrap longer lists at gene boundaries so the
    # full labels still fit within the clear annulus between hub and rim.
    html=html.replace('text.textContent = edge.gene_label;', '''
      const geneLines=[];let geneLine="";
      for(const gene of edge.shared_gene_symbols.split(";")){
        const candidate=geneLine?geneLine+", "+gene:gene;
        if(geneLine&&candidate.length>32){geneLines.push(geneLine+",");geneLine=gene;}
        else geneLine=candidate;
      }
      if(geneLine)geneLines.push(geneLine);
      geneLines.forEach((line,index)=>{
        const span=el("tspan",{x:0,dy:index===0?-(geneLines.length-1)*9:18},text);
        span.textContent=line;
      });''')
    html=html.replace('font-size: 12.0px','font-size: 20.0px').replace('font-size: 19.0px','font-size: 32.0px')
    html=html.replace('addTextLines(label, node.label_lines, 9.0)','addTextLines(label, node.label_lines, 20.0)')
    html=html.replace('addTextLines(group, module.label_lines, 19.0)','addTextLines(group, module.label_lines, 32.0)')
    html=html.replace('el("rect", { fill: module.color, stroke: module.color }, group);','el("rect", { style: `fill:${module.color};stroke:${module.color}` }, group);')
    # Keep hit areas stationary on hover; moving a label under the pointer can
    # turn a click into a background click. Selection still enlarges neighborhoods.
    html=html.replace('setLabelTransform(label, true);','setLabelTransform(label, false);')
    html=html.replace('        labelLayer.appendChild(label);','        // Preserve stable pointer hit order.')
    html=html.replace('if (marker) nodeLayer.appendChild(marker);','// Preserve stable marker hit order.')
    html=html.replace('where hovering labels or markers enlarges the selected label and highlights connected edges','where hovering highlights connected edges and selecting a pathway expands its neighborhood')
    # Add persistent explanations, export links, search and selected-pathway evidence.
    html=html.replace('</style>', '''
      .context,.details { padding:12px 18px; font-size:13px; line-height:1.55; }
      .context { background:#f8fafc; border-bottom:1px solid #e5e7eb; }
      .context p { margin:3px 0; } .downloads { display:flex; gap:18px; flex-wrap:wrap; }
      .search { display:flex; gap:8px; align-items:center; flex-wrap:wrap; margin-top:10px; }
      .search input { min-width:230px; padding:7px 9px; border:1px solid #9ca3af; }
      .search button { padding:7px 12px; cursor:pointer; background:white; border:1px solid #9ca3af; }
      .details { min-height:58px; border-top:1px solid #e5e7eb; overflow-wrap:anywhere; }
      .label-group:focus-visible rect { stroke:#111827; stroke-width:3; }
    </style>''')
    html=html.replace('<div class="network-viewport"', '''<div class="context">
      <p><b>Explore the current 47-term map.</b> Hover for pathway evidence; click to expand connected pathways and show shared-gene links. Click the background or Reset to restore the map.</p>
      <p>Exploratory ORA: nominal P &lt; 0.01, ≥3 prioritized-gene hits. Edges: ≥2 shared hits and Jaccard ≥0.15. Only connected modules with ≥3 terms are shown. A star marks pooled BH FDR &lt; 0.05 (5 terms).</p>
      <p>Fill = unsigned −log₁₀ nominal P; size = prioritized-gene hits. Shared-gene links describe overlap. They do not represent log₂ fold change, risk direction, or independent genetic effects.</p>
      <div class="search"><label for="search">Find pathway or gene</label><input id="search" type="search" placeholder="e.g. synapse, GRIN2A"><button id="find" type="button">Find</button><button id="reset" type="button">Reset</button><span id="search-status" role="status"></span></div>
      </div><div class="network-viewport"''')
    html=html.replace('<div class="legend">', '<div id="details" class="details" aria-live="polite">Select a pathway to inspect its evidence and exact shared genes.</div><div class="legend">')
    html=html.replace('</section>', '''<div class="context downloads"><a href="gwas_interactive_offline.html" download>Download offline map</a><a href="map_data.json" download>Download network data</a><a href="gwas_refined_modules_crh_style.pdf">Static figure PDF</a><a href="https://doi.org/10.6084/m9.figshare.19426775" target="_blank" rel="noopener">Public GWAS source</a></div></section>''')
    extra='''
      function renderDetails(id) {
        const n=nodeById.get(id); if(!n) return;
        const panel=document.getElementById('details'); panel.replaceChildren();
        const title=document.createElement('strong'); title.textContent=n.label; panel.append(title,document.createElement('br'));
        const text=document.createElement('span'); text.textContent=`Nominal P = ${fmt(n.pvalue,6)}; pooled BH FDR = ${fmt(n.qvalue,6)}; ${n.core_count} prioritized genes: ${n.core_genes.replaceAll(';',', ')}. `; panel.append(text);
        const link=document.createElement('a'); link.href=n.source_url; link.target='_blank'; link.rel='noopener'; link.textContent='Pathway record'; if(n.source_url)panel.append(link);
        const overlaps=document.createElement('div'); overlaps.textContent='Shared-gene links: '+(relatedEdges.get(id)||[]).map(e=>{const other=nodeById.get(e.source===id?e.target:e.source);return `${other.description} [${e.shared_gene_symbols.replaceAll(';',', ')}; ${payload.meta.similarity_label||"Jaccard"}=${fmt(e.similarity??e.jaccard,3)}]`;}).join(' · '); panel.append(overlaps);
      }
      function resetAll(){resetExpandedNeighborhood(); clearFocus();zoomIndex=0;applyZoom(false);document.getElementById('search-status').textContent='';document.getElementById('details').textContent='Select a pathway to inspect its evidence and exact shared genes.';}
      document.getElementById('reset').addEventListener('click',resetAll);
      document.getElementById('find').addEventListener('click',()=>{
        resetExpandedNeighborhood(); clearFocus();
        const query=document.getElementById('search').value.trim().toLowerCase();
        const found=query?payload.nodes.filter(n=>(n.label+' '+n.name+' '+n.core_genes).toLowerCase().includes(query)):[];
        document.getElementById('search-status').textContent=found.length?`${found.length} matching pathways; showing first`:'No matching pathways';
        if(found.length){expandNeighborhood(found[0].id);renderDetails(found[0].id);}
      });
      document.getElementById('search').addEventListener('keydown',e=>{if(e.key==='Enter')document.getElementById('find').click();});
      svg.querySelectorAll('.label-group[data-id]').forEach(g=>{
        g.setAttribute('tabindex','0');g.setAttribute('role','button');g.setAttribute('aria-label',nodeById.get(g.dataset.id).description);
        g.addEventListener('click',()=>renderDetails(g.dataset.id));
        g.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();resetExpandedNeighborhood();expandNeighborhood(g.dataset.id);renderDetails(g.dataset.id);}});
      });
      svg.querySelectorAll('.node-marker').forEach(g=>g.addEventListener('click',()=>renderDetails(g.dataset.id)));
    '''
    html=html.replace('    window.__gwasMap =',extra+'\n    window.__gwasMap =')
    # format precision for nominal P near the display cutoff.
    html=html.replace('Math.abs(number) < 0.001','Math.abs(number) < 0.0001')
    # Replace the former neighbourhood-only spread code with measured packing
    # of every tile. Keep the reusable SVG rendering and frozen pathway data.
    a=html.index('    function initialExpandedLayout(')
    b=html.index('    function addTextLines(',a)
    html=html[:a]+html[b:]
    a=html.index('    function handlePathwayClick(')
    b=html.index('    applyZoom(false);',a)
    interactions=(ASSETS/'gwas_tile_layout.js').read_text(encoding='utf-8')+'\n'+(ASSETS/'gwas_focus_interactions.js').read_text(encoding='utf-8')
    html=html[:a]+interactions+'\n'+html[b:]
    html=html.replace('const viewBoxWidth = 2800;','let viewBoxWidth = 2800;').replace('const viewBoxHeight = 1800;','let viewBoxHeight = 1800;')
    html=re.sub(r'<title id="network-title">.*?</title>','',html)
    html=html.replace('role="img" aria-labelledby="network-title network-desc"',
        'role="group" aria-label="GWAS pathway network" aria-describedby="network-desc"')
    html=html.replace('Hover for pathway evidence; click to expand connected pathways and show shared-gene links. Click the background or Reset to restore the map.',
        'Click a pathway to open its circle of connections. Labels stay outside the circle; hover enlarges a pathway and highlights its links. Reset restores the modules.')
    toolbar='''
      <div class="focus-toolbar" aria-label="Pathway layout controls">
        <label class="toggle"><input id="spread-tiles" type="checkbox" checked> Spread tiles on click</label>
        <label class="spacing-control" for="tile-spacing">Tile spacing <input id="tile-spacing" type="range" min="12" max="48" step="6" value="24"><output id="spacing-value" for="tile-spacing">24 px</output></label>
        <button id="restore-overview" type="button" disabled>Return to modules</button>
        <span id="focus-status" role="status">Module overview</span>
      </div>
      <div id="hover-summary" class="hover-summary" aria-live="off"></div>
      <div class="gene-label-bar" id="gene-label-bar" role="group" aria-label="Gene label display">
        <label class="gene-label-toggle" id="gene-label-toggle" for="show-edge-genes">
          <span class="gene-label-title">Gene labels</span>
          <input id="show-edge-genes" type="checkbox" role="switch" aria-label="Show shared gene labels" aria-keyshortcuts="G">
          <span id="gene-label-state" class="gene-label-state" aria-hidden="true">OFF</span>
        </label>
      </div>
    '''
    html=html.replace('<div class="network-viewport"',toolbar+'<div class="network-viewport"')
    html=html.replace('</style>', '''
      .focus-toolbar { display:flex; align-items:center; gap:12px 22px; flex-wrap:wrap; padding:12px 18px; border-bottom:1px solid #e5e7eb; background:#fff; font-size:13px; }
      .focus-toolbar label { display:flex; align-items:center; gap:7px; font-weight:600; }
      .focus-toolbar input[type=checkbox] { width:16px; height:16px; accent-color:#0e7490; }
      .focus-toolbar input[type=range] { width:95px; accent-color:#0e7490; }
      .focus-toolbar button { padding:6px 10px; background:#fff; border:1px solid #94a3b8; color:#0f172a; cursor:pointer; }
      .focus-toolbar button:disabled { color:#94a3b8; cursor:default; border-color:#e2e8f0; }
      #focus-status { color:#475569; font-size:12px; }
      #spacing-value { min-width:34px; font-size:12px; font-weight:400; }
      .hover-summary { min-height:58px; padding:9px 18px; background:#f8fafc; border-bottom:1px solid #e5e7eb; color:#334155; font-size:12px; display:flex; flex-direction:column; gap:3px; justify-content:center; }
      .hover-summary strong { font-size:13px; color:#0f172a; }
      .tooltip { display:none; }
      .edge-gene-label { opacity:0 !important; visibility:hidden; }
      .show-edge-genes .edge-gene-label.is-related { opacity:.94 !important; visibility:visible; }
      .edge.is-related { stroke-width:1.4 !important; opacity:.75 !important; }
      .has-selection .edge:not(.is-related) { opacity:.025; }
      .focus-layout .edge:not(.is-related) { opacity:0; }
      .focus-layout .module-hull,.focus-layout .module-label,.focus-layout .module-link { visibility:hidden; pointer-events:none; }
      .focus-layout .label-link { opacity:.45; stroke-width:.65; }
      .focus-layout .label-link.is-selected { opacity:0; }
      .connection-ring { visibility:hidden; stroke-width:1; }
      .focus-layout .connection-ring { visibility:visible; }
      .focus-layout .label-group.dimmed { opacity:.55; }
      .focus-layout .node-marker.dimmed { opacity:.45; }
      .focus-layout .label-group.is-expanded rect { stroke:#94a3b8; stroke-width:.8; }
      .has-selection .label-group.is-selected rect { fill:#ecfeff; stroke:#0e7490; stroke-width:3; }
      .has-selection .node-marker.is-selected { stroke-width:3; }
      .node-marker.is-expanded { filter:none; stroke-width:2; }
      .layout-moving .label-group { transition:none; }
      .edge.is-inspected { stroke:#0e7490; stroke-width:3 !important; opacity:1 !important; }
      .show-edge-genes .edge-gene-label.is-inspected { opacity:1 !important; }
      .connection-heading { font-size:12px; font-weight:700; color:#475569; padding:8px 0 5px; }
      .connection-scroll { max-height:205px; overflow:auto; border:1px solid #e2e8f0; }
      .connection-scroll table { border-collapse:collapse; width:100%; font-size:12px; text-align:left; }
      .connection-scroll th { position:sticky; top:0; background:#f8fafc; z-index:1; font-weight:700; }
      .connection-scroll td,.connection-scroll th { padding:7px 10px; border-bottom:1px solid #e2e8f0; vertical-align:top; }
      .connection-scroll tr:hover td { background:#ecfeff; }
      .connection-pick { font:inherit; text-align:left; color:#0e7490; border:0; padding:0; background:none; cursor:pointer; text-decoration:underline; }
      .evidence-facts { margin:5px 0; }
      .label-group:focus { outline:none; }
      .label-group:focus-visible rect { stroke:#0e7490; stroke-width:4; }
      .has-hover .edge:not(.is-hover-related) { opacity:.035 !important; }
      .has-hover .edge.is-hover-related { opacity:1 !important; stroke:#0e7490; stroke-width:2.8 !important; }
      .has-hover .label-group[data-id]:not(.is-hovered):not(.is-hover-neighbor):not(.is-selected) { opacity:.25; }
      .has-hover .label-group.is-hover-neighbor { opacity:1; }
      .has-hover .label-group.is-hovered { opacity:1; }
      .label-group.is-hovered rect { fill:#ecfeff; stroke:#0e7490; stroke-width:2; }
      .hover-overlay { pointer-events:none; }
      .label-group.hover-copy rect { fill:#ecfeff; stroke:#0e7490; stroke-width:2; }
      .has-hover .node-marker:not(.is-hovered):not(.is-hover-neighbor) { opacity:.25; }
      .has-hover .node-marker.is-hovered,.has-hover .node-marker.is-hover-neighbor { opacity:1; stroke-width:3; }
      .edge-gene-label text { font-size:15px; }
      .has-hover .edge-gene-label:not(.is-hover-related) { opacity:.12 !important; }
      .show-edge-genes:not(.focus-layout) .edge-gene-label.is-hover-related { opacity:1 !important; visibility:visible; }
      @media (prefers-reduced-motion:reduce) { .label-group,.edge { transition:none; } }
      @media (max-width:780px) { .focus-toolbar { gap:10px 16px; padding:10px; } .spacing-control { order:3; } .hover-summary { padding:9px 10px; min-height:68px; } .connection-scroll { max-height:220px; } }
    </style>''')
    from .enhance import enhance_viewer
    html=enhance_viewer(html)

    from html import escape
    html=html.replace('GWAS Prioritized Gene Enrichment Map',escape(metadata['study']))
    html=html.replace('GO-Reactome-KEGG Cross-Pathway Enrichment Map',escape(metadata['study']))
    html=html.replace('Schizophrenia | exploratory GWAS-derived ORA | 3 connected modules',f"Exploratory gene-list ORA | {len(modules)} connected modules")
    html=html.replace('Explore the current 47-term map.',f"Explore the {len(nodes)}-term map.")
    html=html.replace('Exploratory ORA: nominal P &lt; 0.01, ≥3 prioritized-gene hits. Edges: ≥2 shared hits and Jaccard ≥0.15. Only connected modules with ≥3 terms are shown. A star marks pooled BH FDR &lt; 0.05 (5 terms).',escape(payload['meta']['filters'])+f". A star marks pooled BH FDR < {config['fdr_cutoff']} ({sum(n['strict_FDR_supported'] for n in nodes)} terms).")
    html=html.replace('<span>2 (P = 0.01)</span><span>6.27</span>',f"<span>{evidence_min:.2f}</span><span>{evidence_max:.2f}</span>")
    html=html.replace('prioritized-gene','query-gene').replace('prioritized genes','query genes').replace('Prioritized-gene','Query-gene')
    html=html.replace('e.g. synapse, GRIN2A','Pathway name or exact gene identifier')
    html=html.replace('gwas_interactive_offline.html','offline.html').replace('gwas_refined_modules_crh_style.pdf','map.svg').replace('Static figure PDF','Static figure SVG')
    reference_link='<a href="https://doi.org/10.6084/m9.figshare.19426775" target="_blank" rel="noopener">Public GWAS source</a>'
    html=html.replace(reference_link,('<a href="'+escape(metadata['reference'],quote=True)+'" target="_blank" rel="noopener">Study reference</a>') if metadata['reference'] else '')
    # A custom library must not inherit the historical GO/Reactome/KEGG legend.
    source_keys=''.join('<span><span class="swatch" style="color:'+colors[source]+'"></span>'+escape(source)+'</span>' for source in sorted({n['source_detail'] for n in nodes}))
    legend='<div class="legend"><div class="legend-block"><div class="legend-title">Source / ontology</div><div class="legend-row">'+source_keys+'</div></div>'
    legend+=f'<div class="legend-block"><div class="legend-title">Unsigned −log₁₀ nominal P</div><div class="nes-bar"></div><div class="nes-ticks"><span>{evidence_min:.2f}</span><span>{evidence_max:.2f}</span></div></div>'
    legend+='<div class="legend-block"><div class="legend-title">Overlap links</div><div class="legend-row"><span class="edge-key" style="color:#c0c5cb"><span class="edge-line" aria-hidden="true"></span>Shared query genes</span></div></div><div class="legend-block"><div class="legend-title">Marker size</div><div class="legend-row">Number of query-gene hits</div></div></div>'
    start=html.index('<div class="legend">');end=html.index('\n      </div>',start)+len('\n      </div>')
    html=html[:start]+legend+html[end:]
    from .pdf_export import add_pdf_export
    html=add_pdf_export(html)
    gene_control=(ASSETS/'gene_label_control.js').read_text(encoding='utf-8')
    html=html.replace('</body>','<script>'+gene_control+'</script></body>')
    from .viewport import install_viewport_fit
    html=install_viewport_fit(html)
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'index.html').write_text(html,encoding='utf-8')
    (OUT/'offline.html').write_text(html,encoding='utf-8')
    (OUT/'map_data.json').write_text(json.dumps(payload,indent=2),encoding='utf-8')
    from .static import write_static_svg
    write_static_svg(payload,OUT/'map.svg')
    return payload


def build_viewer(tables, out, metadata, config):
    from .evidence import build_evidence_viewer
    return build_evidence_viewer(tables, out, metadata, config)
