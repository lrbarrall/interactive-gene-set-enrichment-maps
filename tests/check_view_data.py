"""Check the preserved values and graph records for both worked examples."""
import csv
import json
from pathlib import Path
import sys


def load(path):
    return json.loads(path.read_text())


def check_view(payload, native, *, nodes, edges, groups):
    assert (len(payload["nodes"]), len(payload["edges"]), len(payload["modules"])) == (nodes, edges, groups)
    genes_by_node = {}
    for node in payload["nodes"]:
        row = native[node["uid"]]
        assert (node["pvalue"], node["qvalue"], node["ES"], node["NES"]) == tuple(
            float(row[k]) for k in ("pvalue", "adjusted_pvalue", "ES", "NES"))
        genes = set(node["core_genes"].split(";"))
        assert genes == set(row["hit_genes"].split(";"))
        genes_by_node[node["id"]] = genes
    for edge in payload["edges"]:
        a, b = (genes_by_node[edge[k]] for k in ("source", "target"))
        assert edge["shared"] == len(a & b) >= 2
        assert edge["jaccard"] == len(a & b) / len(a | b) >= .15
        assert set(edge["shared_gene_symbols"].split(";")) == a & b


def read_table(path):
    with path.open() as handle:
        return {r["uid"]: r for r in csv.DictReader(handle, delimiter="\t")}


def main():
    out, caudate_table = map(Path, sys.argv[1:])
    ora = load(out / "ora/tables/summary.json")
    assert (ora["tested_terms"], ora["strict_FDR_supported"], ora["edges"]) == (12, 9, 9)
    caudate = load(out / "caudate/map_data.json")
    native = read_table(caudate_table)
    check_view(caudate["views"]["fdr"], native, nodes=34, edges=93, groups=4)
    shown = {n["uid"] for n in caudate["nodes"]}
    other = {n["uid"] for n in caudate["other_significant"]}
    assert len(shown) == 34 and len(other) == 15 and not shown & other and shown | other == native.keys()
    reheat = load(out / "reheat/map_data.json")
    check_view(reheat["views"]["context"], read_table(out / "reheat.tsv"), nodes=74, edges=185, groups=9)
    assert not reheat["views"]["fdr"]["nodes"]
    audit = reheat["pruning"]["context"]
    assert [audit[k] for k in ("candidates", "removed_by_degree_before_cap", "removed_by_cap",
            "removed_by_degree_after_cap", "displayed")] == [533, 168, 265, 26, 74]
    print("Synthetic ORA and both viewer manifests verified.")


if __name__ == "__main__":
    main()
