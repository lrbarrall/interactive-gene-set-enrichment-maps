"""Describe saved clustering evidence without changing pathways or statistics.

Core membership, variation across runs and structural bridging are separate
properties. In particular a stable-core member can also be a graph bridge.
"""
import csv
import json
import math
from pathlib import Path


def _read(path):
    if not path.is_file():
        return []
    with path.open(encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream, delimiter='\t'))


def _number(value):
    try:
        x = float(value)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def membership_evidence(tables, rows, edges, cfg):
    """Read the fixed-graph coassignment matrix and return per-term profiles."""
    folder = Path(tables)/'community'
    terms = {r['uid']: r for r in _read(folder/'consensus_terms.tsv')}
    cores = {int(r['stable_core']): r for r in _read(folder/'consensus_cores.tsv')}
    protocol = json.loads((folder/'protocol.json').read_text()) if (folder/'protocol.json').is_file() else {}
    nr = int(protocol.get('runs', 0))
    cutoff = float(protocol.get('coassignment_cutoff', cfg.get('consensus_cutoff', .8)))
    matrix = {}
    for r in _read(folder/'coassignment.tsv'):
        matrix[r['uid']] = {uid: _number(value) for uid, value in r.items() if uid != 'uid'}
    groups = {}
    for uid, term in terms.items():
        c = int(term.get('stable_core', 0))
        if c > 0:
            groups.setdefault(c, []).append(uid)
    adjacency = {r['uid']: [] for r in rows}
    for edge in edges:
        for a, b in [(edge['from'], edge['to']), (edge['to'], edge['from'])]:
            adjacency.setdefault(a, []).append((b, edge.get('shared_genes', '')))
    answer = {}
    for r in rows:
        uid = r['uid']; term = terms.get(uid, {})
        saved = matrix.get(uid, {})
        # Do not turn missing or disabled consensus into an uncertainty score.
        assessed = nr > 0 and bool(term) and str(term.get('consensus_assessed', '')).lower() in {'true','1'} and bool(saved)
        if assessed:
            expected = set(terms)
            if not expected.issubset(saved) or any(saved[x] is None or not 0 <= saved[x] <= 1 for x in expected):
                raise ValueError('Incomplete or invalid coassignment values for '+uid)
        core = int(term.get('stable_core', 0)) if assessed else None
        values = [v for other,v in saved.items() if other != uid and v is not None] if assessed else []
        variable = any(1e-12 < v < 1-1e-12 for v in values)
        state = 'not_assessed' if not assessed else 'stable_core' if core else 'boundary' if variable else 'unassigned'
        profile = []
        linked = []
        for c, ids in sorted(groups.items()):
            target = [x for x in ids if x != uid]
            scores = [saved[x] for x in target] if assessed else []
            neighbors = [(x, genes) for x,genes in adjacency.get(uid, []) if x in ids]
            genes = sorted({g for _, names in neighbors for g in names.split(';') if g})
            label = cores.get(c, {}).get('label', 'Core '+str(c))
            item = dict(core=c, label=label, terms=len(ids), compared_terms=len(target),
                        mean=sum(scores)/len(scores) if scores else None,
                        minimum=min(scores) if scores else None, maximum=max(scores) if scores else None,
                        neighbor_terms=len(neighbors), shared_genes=genes)
            profile.append(item)
            if neighbors:
                linked.append(dict(core=c,label=label,neighbor_terms=len(neighbors),shared_genes=genes))
        within = next((p for p in profile if p['core']==core), None)
        # Moving outside terms can change pairwise C without changing a core's
        # own cohesion. Expose that separately instead of flagging every core
        # member as uncertain merely because another term occasionally joins.
        all_pair_variation = variable
        if core:
            variable = within is not None and within['minimum'] is not None and within['minimum'] < 1-1e-12
        answer[uid] = dict(state=state, assessed=assessed, core=core,
            variable=variable, graph_bridge=assessed and len(linked)>=2,
            any_pair_variation=all_pair_variation,
            linked_cores=linked if assessed else [], profile=profile if assessed else [],
            within_mean=within['mean'] if within else None,
            within_minimum=within['minimum'] if within else None,
            retention_frequency=_number(term.get('retention_frequency')) if assessed else None,
            core_label=cores.get(core,{}).get('label'),
            algorithm=protocol.get('algorithm','not supplied'),runs=nr if assessed else 0,
            seed_start=protocol.get('seed_start'),seed_end=protocol.get('seed_end'),
            cutoff=cutoff,scope='Fixed pre-module context graph; connectivity split; small groups treated as individual singletons')
    settings = dict(algorithm=protocol.get('algorithm','not supplied'), runs=nr, cutoff=cutoff,
        variable_definition='For a stable-core term, at least one within-core pair has coassignment below one. For a term without a core, at least one pairwise frequency varies across runs. Changes involving only outside terms are reported separately.',
        bridge_definition='At least one qualifying shared-gene edge to a term in each of at least two stable cores, including the own core when applicable. This is graph structure, not uncertain assignment.',
        mean_definition='Mean pairwise coassignment to the listed core, excluding the selected term itself. It is not an assignment probability.',
        interpretation='Conditional algorithmic stability on the saved graph and run settings; not biological probability, corrected pathway significance, or perturbation robustness.')
    return answer, settings, matrix


def export_membership(out, records):
    """Write complete evidence as JSON and two rectangular, reusable TSVs."""
    out = Path(out)
    (out/'membership_evidence.json').write_text(json.dumps(records,indent=2,allow_nan=False),encoding='utf-8')
    fields = ['uid','state','core','variable','graph_bridge','within_mean','within_minimum','retention_frequency','algorithm','runs','cutoff']
    with (out/'membership_evidence.tsv').open('w',encoding='utf-8',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=fields,delimiter='\t',extrasaction='ignore');w.writeheader()
        for uid,r in records.items():w.writerow(dict(uid=uid,**r))
    fields = ['uid','core','label','terms','compared_terms','mean','minimum','maximum','neighbor_terms','shared_genes']
    with (out/'membership_core_profiles.tsv').open('w',encoding='utf-8',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=fields,delimiter='\t');w.writeheader()
        for uid,r in records.items():
            for profile in r['profile']:
                row=dict(uid=uid,**profile);row['shared_genes']=';'.join(profile['shared_genes']);w.writerow(row)
