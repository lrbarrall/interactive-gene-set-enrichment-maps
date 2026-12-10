"""Compare connected display groups with a common leading-edge/hit-set distance."""

import argparse
import csv
from itertools import combinations
from pathlib import Path

from audit_display_sensitivity import candidate_pairs, display, read_rows


def quality(groups, candidates):
    if len(groups) < 2:
        return "NA", "NA"

    def distance(a, b):
        genes_a, genes_b = candidates[a][0], candidates[b][0]
        return 1 - len(genes_a & genes_b) / len(genes_a | genes_b)

    within = max(distance(a, b) for group in groups for a, b in combinations(group, 2))
    between = min(distance(a, b) for left, right in combinations(groups, 2)
                  for a in left for b in right)
    scores = []
    for group in groups:
        for node in group:
            local = sum(distance(node, v) for v in group if v != node) / (len(group) - 1)
            neighbour = min(sum(distance(node, v) for v in other) / len(other)
                            for other in groups if other is not group)
            scores.append((neighbour - local) / max(local, neighbour) if max(local, neighbour) else 0)
    return f"{sum(scores) / len(scores):.6f}", f"{between / within:.6f}" if within else "NA"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--caudate", type=Path, required=True)
    parser.add_argument("--reheat", type=Path, required=True)
    parser.add_argument("--ora-all-terms", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    ora = [
        {**row, "adjusted_pvalue": row["q_global"], "hit_genes": row["hits"]}
        for row in read_rows(args.ora_all_terms)
    ]
    datasets = (
        ("caudate_gsea_corrected", "fdr", read_rows(args.caudate)),
        ("reheat_gsea_exploratory", "context", read_rows(args.reheat)),
        ("caudate_ora_corrected", "fdr", ora),
    )
    with args.out.open("w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output, delimiter="\t", lineterminator="\n")
        writer.writerow(("dataset", "jaccard_cutoff", "candidates", "retained",
                         "groups", "largest_group", "silhouette", "dunn"))
        for dataset, view, rows in datasets:
            candidates, pairs = candidate_pairs(rows, view)
            for cutoff in (.15, .25, .375, .60):
                shown, _, groups, _, _ = display(candidates, pairs, view, 1, cutoff, None)
                writer.writerow((dataset, cutoff, len(candidates), len(shown), len(groups),
                                 max(map(len, groups), default=0), *quality(groups, candidates)))


if __name__ == "__main__":
    main()
