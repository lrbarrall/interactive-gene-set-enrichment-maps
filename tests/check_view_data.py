"""Check the preserved values and graph records for both worked examples."""
import csv
import hashlib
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


def check_ora_summary(out, name, *, tested, total, module_graph, displayed):
    directory = out / name
    summary_path = directory / "tables/summary.json"
    summary = load(summary_path)
    cli_summary = json.JSONDecoder().raw_decode((out / f"{name}-cli.log").read_text())[0]
    assert cli_summary == summary
    assert summary["tested_terms"] == tested
    assert summary["total_corrected_terms"] == total
    assert summary["corrected_terms_in_module_graph"] == summary["strict_FDR_supported"] == module_graph
    assert summary["displayed_corrected_terms"] == displayed
    data = load(directory / "map_data.json")
    assert len(data["views"]["fdr"]["nodes"]) == displayed
    provenance = load(directory / "provenance.json")
    assert hashlib.sha256(summary_path.read_bytes()).hexdigest() == provenance["outputs"]["tables/summary.json"]


def main():
    out, caudate_table = map(Path, sys.argv[1:])
    check_ora_summary(out, "ora", tested=12, total=9, module_graph=9, displayed=9)
    check_ora_summary(out, "unequal", tested=6, total=1, module_graph=0, displayed=1)
    caudate = load(out / "caudate/map_data.json")
    native = read_table(caudate_table)
    assert len(native) == 6015
    check_view(caudate["views"]["fdr"], native, nodes=34, edges=93, groups=4)
    check_view(caudate["views"]["context"], native, nodes=74, edges=241, groups=7)
    shown = {n["uid"] for n in caudate["nodes"]}
    other = {n["uid"] for n in caudate["other_significant"]}
    supported = {uid for uid, row in native.items() if float(row["adjusted_pvalue"]) < .05}
    assert len(shown) == 34 and len(other) == 15 and not shown & other and shown | other == supported
    assert any(n["uid"] not in supported for n in caudate["views"]["context"]["nodes"])
    reheat = load(out / "reheat/map_data.json")
    check_view(reheat["views"]["context"], read_table(out / "reheat.tsv"), nodes=74, edges=185, groups=9)
    assert not reheat["views"]["fdr"]["nodes"]
    audit = reheat["pruning"]["context"]
    assert [audit[k] for k in ("candidates", "removed_by_degree_before_cap", "removed_by_cap",
            "removed_by_degree_after_cap", "displayed")] == [533, 168, 265, 26, 74]
    for example in ("caudate", "reheat"):
        hosted = Path(__file__).resolve().parents[1] / "docs" / example
        manifest = load(hosted / "provenance.json")
        rebuilt = load(out / example / "provenance.json")
        for key in ("engine_version", "input_sha256", "context", "corrected_audit", "display_config"):
            assert manifest[key] == rebuilt[key], (example, key)
        assert manifest["outputs"].keys() == {"index.html", "map_data.json", "map.svg", "context.svg"}
        for name, checksum in manifest["outputs"].items():
            assert hashlib.sha256((hosted / name).read_bytes()).hexdigest() == checksum
    print("Synthetic ORA and both viewer manifests verified.")


if __name__ == "__main__":
    main()
