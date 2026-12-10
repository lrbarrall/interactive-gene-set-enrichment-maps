"""Import native enrichment statistics without recomputing multiplicity.

Canonical inputs identify each source, tool, adjustment and correction scope.
No adjusted statistic is estimated from the rows in this file. An unknown
scope or missing adjusted P cannot acquire an FDR-supported marker.
"""
import csv
import json
import math
from pathlib import Path
import shutil
import tempfile
from urllib.parse import urlparse
from .api import MapResult
from .cli import digest,load_config,write_tsv
from . import __version__

FIELDS=['uid','source','term_id','term','source_url','pvalue','adjusted_pvalue','hit_genes','adjustment_method','correction_scope','tool','tool_version']


def read_results(path, *, adapter='canonical', source=None, correction_scope=None, tool_version='not supplied', adjustment_method=None):
    with Path(path).open(encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f,delimiter='\t');names=set(reader.fieldnames or []);raw=list(reader)
    if adapter=='canonical':
        required={'uid','source','term','pvalue','adjusted_pvalue','hit_genes','adjustment_method','correction_scope','tool'}
        if not required<=names:raise ValueError('Canonical result TSV requires: '+', '.join(sorted(required)))
        rows=[{k:r.get(k,'').strip() for k in FIELDS} for r in raw]
    elif adapter in ('clusterprofiler','enrichr'):
        if not source or not correction_scope:raise ValueError('Native adapters require source and an explicitly declared correction_scope')
        required={'ID','Description','pvalue','p.adjust','geneID'} if adapter=='clusterprofiler' else {'Term','P-value','Adjusted P-value','Genes'}
        if not required<=names:raise ValueError(adapter+' TSV requires: '+', '.join(sorted(required)))
        if adapter=='clusterprofiler' and not adjustment_method:
            raise ValueError('Declare the native pAdjustMethod as adjustment_method; p.adjust does not imply BH')
        rows=[]
        for r in raw:
            tid=r['ID'] if adapter=='clusterprofiler' else r['Term']
            hits=r['geneID'].replace('/',';') if adapter=='clusterprofiler' else r['Genes']
            genes=sorted(set(g.strip() for g in hits.split(';') if g.strip()))
            if adapter=='clusterprofiler' and r.get('Count') and int(r['Count'])!=len(genes):raise ValueError('Native Count does not match the gene list: '+tid)
            rows.append(dict(uid=source+'::'+tid,source=source,term_id=tid,
                term=r['Description'] if adapter=='clusterprofiler' else r['Term'],source_url='',
                pvalue=r['pvalue'] if adapter=='clusterprofiler' else r['P-value'],
                adjusted_pvalue=r['p.adjust'] if adapter=='clusterprofiler' else r['Adjusted P-value'],
                hit_genes=';'.join(genes),adjustment_method=adjustment_method if adapter=='clusterprofiler' else 'BH',
                correction_scope=correction_scope,tool=adapter,tool_version=tool_version))
    else:raise ValueError('Unknown adapter: '+adapter)
    seen=set()
    for r in rows:
        if not all(r.get(k) for k in ('uid','source','term','tool')):raise ValueError('Result identifiers, source, term and tool must be nonempty')
        if r['uid'] in seen:raise ValueError('Duplicate result uid: '+r['uid'])
        seen.add(r['uid'])
        for key in ('pvalue','adjusted_pvalue'):
            if key=='adjusted_pvalue' and r[key] in ('','NA'):r[key]='';continue
            try:x=float(r[key])
            except (ValueError,TypeError):raise ValueError('Invalid '+key+': '+r['uid'])
            if not math.isfinite(x) or not 0<=x<=1:raise ValueError('Probability outside [0,1]: '+r['uid'])
        if r['source_url'] and urlparse(r['source_url']).scheme not in ('https','http'):raise ValueError('Source URLs must use https or http')
        genes=r['hit_genes'].split(';') if r['hit_genes'] else []
        if any(not g or any(c.isspace() or c=='\x00' for c in g) for g in genes):raise ValueError('Use exact, semicolon-delimited gene identifiers')
        r['hit_genes']=';'.join(sorted(set(genes)))
        r['correction_scope']=r['correction_scope'] or 'unknown'
        r['adjustment_method']=r['adjustment_method'] or 'not supplied'
        if r['adjusted_pvalue'] and r['adjustment_method']=='not supplied':raise ValueError('State the adjustment method when adjusted P is supplied')
    if not rows:raise ValueError('At least one enrichment result is required')
    return rows


def import_results(results, *, out, adapter='canonical', source=None, correction_scope=None,
                   tool_version='not supplied', adjustment_method=None, study='Imported enrichment results', reference='',config=None):
    """Make offline HTML/SVG from native output; never re-run ORA or BH.

    TSV adapters: canonical, clusterprofiler (symbol geneID), enrichr. Map genes
    to one identifier namespace BEFORE import; adapters never translate IDs.
    Imported context uses connected groups because complete pathway memberships
    and the native testing universe are not supplied. It applies neither source
    caps nor full-membership redundancy. These differences are recorded.
    """
    from .evidence import corrected,edges_for,graph_groups
    from .viewer import build_viewer
    rows=read_results(results,adapter=adapter,source=source,correction_scope=correction_scope,tool_version=tool_version,adjustment_method=adjustment_method)
    if reference and urlparse(reference).scheme not in ('https','http'):raise ValueError('Reference must use https or http')
    cfg=load_config(None);overrides=dict(config or {})
    if set(overrides)-set(cfg):raise ValueError('Unknown config keys')
    if overrides.get('apply_source_caps') or overrides.get('stability_runs',0):raise ValueError('Native import supports no source budgets or clustering runs; use the complete membership build mode for repeated-seed clustering')
    cfg.update(overrides,stability_runs=0,apply_source_caps=False)
    with tempfile.TemporaryDirectory(prefix='biem-import-config-') as tmp:
        cp=Path(tmp)/'config.json';cp.write_text(json.dumps(cfg));cfg=load_config(cp)
    out=Path(out).expanduser().resolve()
    if out.exists():raise ValueError('Output directory must be new: '+str(out))
    out.mkdir(parents=True);inputs=out/'inputs';tables=out/'tables';inputs.mkdir();tables.mkdir()
    shutil.copy2(results,inputs/'original_results.tsv');write_tsv(inputs/'results.tsv',rows,FIELDS)
    (inputs/'config.json').write_text(json.dumps(cfg,indent=2))
    all_rows=[]
    for r in rows:
        d=dict(r,q_global=r['adjusted_pvalue'],hits=r['hit_genes'],hit_count=len(r['hit_genes'].split(';')) if r['hit_genes'] else 0,set_size=0)
        d['strict_FDR_supported']=corrected(d,cfg['fdr_cutoff']);all_rows.append(d)
    selected=[d for d in all_rows if float(d['pvalue'])<cfg['nominal_p_cutoff'] and d['hit_count']>=cfg['min_hits']]
    edges=edges_for(selected,cfg);groups=graph_groups(selected,edges);retained=set().union(*groups) if groups else set()
    nodes=[dict(r,x=math.cos(i*2*math.pi/max(len(selected),1)),y=math.sin(i*2*math.pi/max(len(selected),1))) for i,r in enumerate(selected) if r['uid'] in retained]
    edges=[e for e in edges if e['from'] in retained and e['to'] in retained]
    fields=list(all_rows[0]);write_tsv(tables/'all_terms.tsv',all_rows,fields)
    write_tsv(tables/'map_nodes.tsv',nodes,fields+['x','y'])
    write_tsv(tables/'map_edges.tsv',edges,['from','to','shared_n','jaccard','similarity','shared_genes','edge_type'])
    write_tsv(tables/'map_modules.tsv',[],['module','theme','color'])
    write_tsv(tables/'module_audit.tsv',[],['uid','decision'])
    summary=dict(mode='import',imported_terms=len(rows),displayed_terms=len(nodes),edges=len(edges),
        FDR_supported_terms=sum(r['strict_FDR_supported'] for r in all_rows),
        statistics='Native p and adjusted p preserved; no recalculation or pooling',
        context_selection='Nominal P and hit thresholds, then connected components of at least min_module_terms; no membership-based redundancy or source budgets',
        clustering='Not assessed; connected display groups are not Louvain stable cores',
        correction_families=sorted({r['tool']+' | '+r['source']+' | '+r['adjustment_method']+' | '+r['correction_scope'] for r in rows}))
    (tables/'summary.json').write_text(json.dumps(summary,indent=2))
    build_viewer(tables,out,dict(study=study,reference=reference),cfg)
    provenance=dict(software='build_interactive_enrichment_map',version=__version__,mode='import',status='complete',
        config=cfg,study=study,reference=reference,adapter=adapter,inputs={p.name:digest(p) for p in inputs.iterdir()},
        outputs={str(p.relative_to(out)):digest(p) for p in out.rglob('*') if p.is_file()})
    (out/'provenance.json').write_text(json.dumps(provenance,indent=2))
    return MapResult(out)
