"""Change leading-edge Jaccard alone and report graph coverage."""
import argparse
import csv
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples/published_gsea"))
from build_map import CONFIG, context_selection, corrected_selection, edges_for, graph_groups, load_native


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--caudate", type=Path, required=True)
    parser.add_argument("--reheat", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    caudate, reheat = map(load_native, (args.caudate, args.reheat))
    records = []
    for threshold in (.10, .15, .20, .25):
        config = dict(CONFIG, min_jaccard=threshold)
        corrected, _, audit = corrected_selection(caudate, config)
        context, context_audit = context_selection(reheat, config)
        for label, selected, metrics in [
            ("caudate_corrected", corrected,
             dict(candidates=audit["supported"], removed_before_cap=audit["other_significant"],
                  removed_by_cap=audit["removed_by_cap"],
                  removed_after_cap=audit["removed_by_group_minimum_after_cap"])),
            ("reheat_exploratory", context,
             dict(candidates=context_audit["candidates"],
                  removed_before_cap=context_audit["removed_by_degree_before_cap"],
                  removed_by_cap=context_audit["removed_by_cap"],
                  removed_after_cap=context_audit["removed_by_degree_after_cap"])),
        ]:
            edges = edges_for(selected, config)
            groups = graph_groups(selected, edges)
            assert sum(len(g) for g in groups) == len(selected)
            assert metrics["candidates"] - sum(n for label, n in metrics.items()
                                               if label != "candidates") == len(selected)
            records.append(dict(dataset=label, min_jaccard=threshold, **metrics,
                                displayed_terms=len(selected), edges=len(edges),
                                groups=len(groups), largest_group=max(map(len, groups), default=0)))
    with args.out.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(records[0]), delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


if __name__ == "__main__":
    main()
