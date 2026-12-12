"""Summarize each frozen task, and distinguish label text from its table."""
import json
from pathlib import Path
import re
import statistics
import sys

root = Path(sys.argv[1])
tasks = json.loads((root / 'tasks.json').read_text())
browser = json.loads((root / 'browser-effort.json').read_text())
baseline = json.loads((root / 'summary.json').read_text())


def score(reference, actual):
    gold, result = set(reference), set(actual or [])
    return dict(exact=actual is not None and gold == result,
                precision=len(gold & result)/len(result) if result else 0,
                recall=len(gold & result)/len(gold) if gold else int(not result),
                missing=actual is None)


def label_score(expected, label):
    if not label:
        return dict(present=False, literal_exact=False, omitted=len(expected), shown=False, browser_clipped=False, after_scroll=False)
    tokens = set(re.findall(r'[\w.\-]+', label['text']))
    loss = set(expected) - tokens
    return dict(present=True,literal_exact=not loss and tokens==set(expected),
                omitted=len(loss),shown=label['shown'],browser_clipped=label['browserClipped'],after_scroll=label['clippedAfterScroll'])


output = dict(browser=browser['browser'], bundles=baseline['bundle'],
              additional_installs={'project':0,'cytoscape':0},
              archive_extraction={'project':0,'cytoscape':1}, datasets={})
for name, pair in browser['datasets'].items():
    task = tasks[name]
    both = {}
    for arm, observed in pair.items():
        assert 'effort' in observed, observed
        edges = task['module']['edges']
        reference = task['reference']
        pair_scores = {k:score(reference[k]['genes'], observed['pairs'].get(k)) for k in task['pairs']}
        mod_scores = {k:score(reference[k]['genes'], (observed['module'] or {}).get(k)) for k in edges}
        labels = {'|'.join(sorted((e['a'],e['b']))):e for e in observed['effort'].get('labels',[])}
        label_scores = {k:label_score(reference[k]['genes'],labels.get(k)) for k in edges} if arm=='project' else None
        both[arm] = dict(
            setup=observed.get('datasetSetup',[]),
            pair_actions=observed['effort']['pairActions'],
            module_actions=observed['effort']['moduleActions'],
            label_setup=observed['effort'].get('labelSetup'),
            label_scroll=observed['effort'].get('labelScroll'),
            table_cells_clipped=sum(r['clippedInternally'] for r in observed['effort']['moduleRows']
                if '|'.join(sorted((r['a'],r['b']))) in edges),
            local_file_urls=observed['effort']['localRequests'],
            external_requests=len(observed['external']),
            pair_scores=pair_scores, module_scores=mod_scores, label_scores=label_scores,
            pair_exact=sum(v['exact'] for v in pair_scores.values()),
            precision=statistics.mean(v['precision'] for v in pair_scores.values()),
            recall=statistics.mean(v['recall'] for v in pair_scores.values()),
            module_exact=sum(v['exact'] for v in mod_scores.values()))
    output['datasets'][name]=both
(root / 'effort-summary.json').write_text(json.dumps(output,indent=2)+'\n')
for name, arms in output['datasets'].items():
    for arm, result in arms.items():
        scores=result['label_scores'] or {}
        print(name, arm, result['pair_exact'], result['precision'], result['recall'], result['module_exact'],
              result['pair_actions'],result['module_actions'],result['local_file_urls'],
              {key:sum(v[key] for v in scores.values()) for key in
               ['present','literal_exact','omitted','shown','browser_clipped','after_scroll']})
