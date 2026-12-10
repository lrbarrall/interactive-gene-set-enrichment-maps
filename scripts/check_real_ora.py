"""Check the complete BrainSeq GO BP ORA family and its corrected-view graph."""

import argparse
import json
from itertools import combinations
from pathlib import Path

import numpy as np
from scipy.stats import hypergeom

from audit_display_sensitivity import read_rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path)
    args = parser.parse_args()
    output = args.build
    config = json.loads((output / "inputs/config.json").read_text())
    background = set((output / "inputs/background.txt").read_text().splitlines())
    query = set((output / "inputs/query.txt").read_text().splitlines())
    native = {r["uid"]: r for r in read_rows(output / "tables/all_terms.tsv")}
    memberships = {r["uid"]: set(r["genes"].split(";")) & background
                   for r in read_rows(output / "inputs/sets.tsv") if r["source"] == "GO BP"}
    memberships = {uid: genes for uid, genes in memberships.items()
                   if config["min_set_size"] <= len(genes) <= config["max_set_size"]}
    assert native.keys() == memberships.keys()
    hits = {uid: genes & query for uid, genes in memberships.items()}
    p = hypergeom.sf([len(genes) - 1 for genes in hits.values()], len(background),
                    [len(genes) for genes in memberships.values()], len(query))
    order = np.argsort(p)
    sorted_q = np.minimum.accumulate((p[order] * len(p) / np.arange(1, len(p) + 1))[::-1])[::-1]
    q = np.empty_like(p)
    q[order] = np.minimum(1, sorted_q)
    max_p_error = max(abs(float(native[uid]["pvalue"]) - value) for uid, value in zip(hits, p))
    max_q_error = max(abs(float(native[uid]["q_global"]) - value) for uid, value in zip(hits, q))
    assert max_p_error < 1e-10 and max_q_error < 1e-10
    corrected = {uid for uid, value in zip(hits, q) if value < config["fdr_cutoff"]}

    graph = json.loads((output / "map_data.json").read_text())["views"]["fdr"]
    node_ids = {node["id"]: node["uid"] for node in graph["nodes"]}
    assert set(node_ids.values()) == corrected
    expected = {}
    for a, b in combinations(corrected, 2):
        shared = hits[a] & hits[b]
        score = len(shared) / len(hits[a] | hits[b])
        if len(shared) >= config["min_shared_genes"] and score >= config["min_jaccard"]:
            expected[frozenset((a, b))] = shared
    actual = {frozenset((node_ids[edge["source"]], node_ids[edge["target"]])):
              set(edge["shared_gene_symbols"].split(";")) for edge in graph["edges"]}
    assert len(actual) == len(graph["edges"]) and actual == expected
    provenance = json.loads((output / "provenance.json").read_text())
    print(json.dumps({
        "engine_version": provenance["version"],
        "inputs_sha256": provenance["inputs"],
        "background_genes": len(background), "query_genes": len(query),
        "tested_pathways": len(native), "corrected_pathways": len(corrected),
        "corrected_edges": len(actual), "corrected_groups": len(graph["modules"]),
        "max_absolute_p_difference": float(max_p_error),
        "max_absolute_bh_difference": float(max_q_error),
    }, indent=2))


if __name__ == "__main__":
    main()
