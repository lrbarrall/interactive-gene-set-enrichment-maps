"""Score matched tasks, recipient bundle size, and integrity."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


def exact_task(record, expected):
    found=set(record or [])
    gold=set(expected)
    return dict(exact=record is not None and found==gold, missing=record is None,
                precision=len(found & gold)/len(found) if found else 0,
                recall=len(found & gold)/len(gold) if gold else int(not found))


def artifact_size(files):
    return dict(files=len(files),bytes=sum(f.stat().st_size for f in files))


def main(root):
    tasks=json.loads((root/"tasks.json").read_text())
    browser=json.loads((root/"browser.json").read_text())
    cy=root/"cy-web/web_session"
    data_file=cy/"data/networks.js"
    raw=data_file.read_text().strip().removesuffix(";")
    networks=json.loads(raw.split("=",1)[1])
    project_files=[root/n/"index.html" for n in tasks]
    manifests=[root/n/"provenance.json" for n in tasks]
    complete_folder=[p for p in cy.rglob("*") if p.is_file() and p.name!=".DS_Store"]
    cy_checksum_files=[p for p in complete_folder if re.search(r"checksum|sha256|provenance",p.name,re.I)]
    assert not cy_checksum_files, "Inspect candidate stock integrity records before scoring."
    result=dict(browser=browser["browser"],platform=browser["platform"],
                bundle=dict(project_view=artifact_size(project_files),
                            project_with_provenance=artifact_size(project_files+manifests),
                            cytoscape=artifact_size(complete_folder)),datasets={})
    for name,t in tasks.items():
        summary={}
        manifest=json.loads((root/name/"provenance.json").read_text())
        cy_network=networks[name]
        cy_metadata=cy_network.get("data",{})
        assert not any(re.search(r"jaccard|cutoff|test.family|correction.scope|enrichmentmap.version",k,re.I)
                       for k in cy_metadata), "Inspect explicit metadata before scoring."
        for system,record in browser["datasets"][name].items():
            pairs=[exact_task(record["pairs"].get(k),t["reference"][k]["genes"]) for k in t["pairs"]]
            m=record.get("module") or {}
            edges=t["module"]["edges"]
            common=set.intersection(*(set(m[k]) for k in edges)) if set(edges)<=set(m) else set()
            coverage=set(t["project_edges"] if system=="project" else record["coverage"])
            item=dict(pairs=len(pairs),exact=sum(p["exact"] for p in pairs),missing=sum(p["missing"] for p in pairs),
                      precision=sum(p["precision"] for p in pairs)/len(pairs),recall=sum(p["recall"] for p in pairs)/len(pairs),
                      module_edges=len(edges),module_exact=bool(m) and common==set(t["module"]["genes"]) and
                      all(exact_task(m.get(k),t["reference"][k]["genes"])["exact"] for k in edges),
                      simultaneous_module_rows=sum(k in m for k in edges),module_genes=len(common),
                      graph_links=len(coverage),reference_links=len(t["reference"]),
                      reference_covered=len(coverage & set(t["reference"])),
                      external_requests=len(record.get("external",[])),
                      browser_errors=record.get("errors",[]) + ([record["error"]] if "error" in record else []),
                      pair_route=record.get("pairRoute",[]),module_route=record.get("moduleRoute",[]), dataset_setup=record.get("datasetSetup",[]))
            if system=="project":
                cfg=manifest.get("config") or manifest["corrected_display_config" if t["view"]=="fdr" else "display_config"]
                data=(root/name/"index.html").read_bytes()
                trusted=manifest["outputs"]["index.html"]
                assert trusted==t["html_hash"]
                stale=json.loads(json.dumps(cfg))
                stale["min_jaccard"]=round(float(cfg["min_jaccard"])+0.1,3)
                stale_cfg=json.loads(json.dumps(stale))
                matches_bytes=sha256(data).hexdigest()==trusted
                stale_same_bytes=matches_bytes and stale_cfg["min_jaccard"]!=t["cutoff"]
                item.update(provenance=dict(cutoff=cfg["min_jaccard"],version=manifest.get("version",manifest.get("engine_version")),
                                            family=next((t["family"] for s in record.get("correctionScopes",[])
                                                         if str(t["family"]) in s.replace(",","")),None)),
                            integrity=dict(genuine=matches_bytes,
                                           modified_rejected=sha256(data+b"\n").hexdigest()!=trusted,
                                           simulated_stale_cutoff=stale_cfg["min_jaccard"],
                                           simulated_stale_cutoff_flagged=stale_same_bytes))
            else:
                item.update(provenance=dict(cutoff=None,version=None,family=None,host_generator=cy_network.get("generated_by")),
                            integrity="No stock output checksum in delivered folder")
            summary[system]=item
        result["datasets"][name]=summary
    (root/"summary.json").write_text(json.dumps(result,indent=2)+"\n")


if __name__=="__main__":
    main(Path(sys.argv[1]))
