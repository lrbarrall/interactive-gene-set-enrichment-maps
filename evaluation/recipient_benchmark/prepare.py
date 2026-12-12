"""Prepare reference tasks and a matched set of Cytoscape Generic inputs."""
import csv
from fractions import Fraction
import hashlib
from itertools import combinations
import json
from pathlib import Path
import sys

DATASETS = {
    "caudate": ("fdr", "0.15", 6015, "hit_genes"),
    "reheat": ("context", "0.375", 5998, "hit_genes"),
    "ora": ("fdr", "0.15", 3228, "hits"),
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def key(a, b):
    return "|".join(sorted((a, b)))


def main(root):
    result = {}
    for name, (view, cutoff, family, membership_column) in DATASETS.items():
        folder = root / name
        manifest = json.loads((folder/"provenance.json").read_text())
        assert digest(folder/"index.html") == manifest["outputs"]["index.html"]
        assert digest(folder/"map_data.json") == manifest["outputs"]["map_data.json"]
        if membership_column=="hits":
            expected_hash=manifest["outputs"]["tables/all_terms.tsv"]
        else:
            expected_hash=manifest["input_sha256"]
        assert digest(folder/"canonical.tsv")==expected_hash, name
        with (folder/"canonical.tsv").open() as ts:
            canonical={r["uid"]:r for r in csv.DictReader(ts, delimiter="\t")}
        graph=json.loads((folder/"map_data.json").read_text())["views"][view]
        nodes={}
        for i, node in enumerate(sorted(graph["nodes"],key=lambda n:n["uid"]),1):
            uid=node["uid"]
            row=canonical[uid]
            genes=set(row[membership_column].split(";"))-{""}
            assert genes==set(node["core_genes"].split(";")), uid
            nodes[node["id"]]=dict(id=node["id"],uid=uid,cy_id=f"{name.upper()}_{i:03}",
                                   label=node["description"],module=str(node.get("module","")),genes=sorted(genes),
                                   p=row["pvalue"],q=row.get("adjusted_pvalue",row.get("q_global")))
        matched={}
        for a,b in combinations(nodes.values(),2):
            ga,gb=set(a["genes"]),set(b["genes"])
            shared=sorted(ga & gb)
            score=Fraction(len(shared),len(ga | gb))
            if len(shared)>=2 and score>=Fraction(cutoff):
                pair=key(a["id"],b["id"])
                matched[pair]=dict(a=a["id"],b=b["id"],genes=shared,jaccard=float(score),
                                   stratum=f"{'low' if score < Fraction(1,2) else 'high'}-{len(shared)<20}",
                                   rank=hashlib.sha256(f"20261211/{name}/{key(a['uid'],b['uid'])}".encode()).hexdigest())
        pairs=sorted({row["stratum"] for row in matched.values()})
        sampled=[k for band in pairs for k in sorted((k for k,d in matched.items() if d["stratum"]==band),
                 key=lambda k:matched[k]["rank"])[:3]]
        modules=[]
        for m in sorted({n["module"] for n in nodes.values()} - {"","0","None"}):
            edges=[k for k,v in matched.items() if nodes[v["a"]]["module"]==nodes[v["b"]]["module"]==m]
            if len(edges)>=3:
                shared=set.intersection(*(set(matched[k]["genes"]) for k in edges))
                modules.append((not bool(shared),-len(edges),int(m),edges,sorted(shared)))
        _,_,m,module_edges,module_genes=min(modules)
        with (folder/"sets.gmt").open("w") as gmt, (folder/"generic.tsv").open("w") as ts:
            out=csv.writer(ts, delimiter="\t",lineterminator="\n")
            out.writerow(["Name","Description","pvalue","qvalue","phenotype","genes"])
            for n in nodes.values():
                out.writerow([n["cy_id"],n["label"],n["p"],n["q"],"+1",",".join(n["genes"])])
                gmt.write("\t".join([n["cy_id"],n["label"],*n["genes"]])+"\n")
        result[name]=dict(view=view,cutoff=float(cutoff),family=family,html_hash=digest(folder/"index.html"),
                          canonical_hash=expected_hash,nodes=nodes,reference=matched,pairs=sampled,
                          module=dict(id=str(m),edges=module_edges,genes=module_genes),
                          project_edges=sorted(key(v["source"],v["target"]) for v in graph["edges"]))
    (root/"tasks.json").write_text(json.dumps(result,indent=2)+"\n")


if __name__=="__main__":
    main(Path(sys.argv[1]))
