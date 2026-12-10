"""Independently reconstruct GSEA display graphs and compare selection settings."""

import argparse
from collections import deque
import csv
from itertools import combinations
import json
from pathlib import Path


def read_rows(path):
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def connected_components(nodes, adjacency):
    remaining = set(nodes)
    components = []
    while remaining:
        component = set()
        frontier = [min(remaining)]
        while frontier:
            node = frontier.pop()
            if node in remaining:
                remaining.remove(node)
                component.add(node)
                frontier.extend(adjacency[node] & remaining)
        components.append(component)
    return components


def two_core(nodes, adjacency):
    active = set(nodes)
    degree = {node: len(adjacency[node] & active) for node in active}
    queue = deque(node for node in active if degree[node] < 2)
    while queue:
        node = queue.popleft()
        if node in active:
            active.remove(node)
            for neighbour in adjacency[node] & active:
                degree[neighbour] -= 1
                if degree[neighbour] == 1:
                    queue.append(neighbour)
    return active


def candidate_pairs(rows, view):
    candidates = {}
    for row in rows:
        p = float(row["pvalue"])
        q = float(row["adjusted_pvalue"]) if row["adjusted_pvalue"] else float("inf")
        genes = set(filter(None, row["hit_genes"].split(";")))
        if (view == "fdr" and q < .05) or (view == "context" and p < .05 and len(genes) >= 3):
            candidates[row["uid"]] = (genes, (q, p, -len(genes), row["uid"]))
    similarities = {}
    for a, b in combinations(candidates, 2):
        genes_a, genes_b = candidates[a][0], candidates[b][0]
        shared = genes_a & genes_b
        if len(shared) >= 2:
            jaccard = len(shared) / len(genes_a | genes_b)
            overlap = len(shared) / min(len(genes_a), len(genes_b))
            similarities[frozenset((a, b))] = (shared, jaccard, overlap, (jaccard + overlap) / 2)
    return candidates, similarities


def display(candidates, similarities, view, metric, cutoff, cap):
    edges = {pair: values[0] for pair, values in similarities.items() if values[metric] >= cutoff}
    adjacency = {name: set() for name in candidates}
    for pair in edges:
        a, b = pair
        adjacency[a].add(b)
        adjacency[b].add(a)

    def prune(nodes):
        if view == "context":
            return two_core(nodes, adjacency)
        return set().union(*(g for g in connected_components(nodes, adjacency) if len(g) >= 3))

    eligible = prune(candidates)
    selected = set(sorted(eligible, key=lambda uid: candidates[uid][1])[:cap])
    shown = prune(selected)
    groups = connected_components(shown, adjacency)
    final_edges = {pair: genes for pair, genes in edges.items() if pair <= shown}
    counts = [len(candidates), len(candidates) - len(eligible), len(eligible) - len(selected),
              len(selected) - len(shown), len(shown), len(final_edges), len(groups),
              max(map(len, groups), default=0)]
    return shown, final_edges, groups, adjacency, counts


def verify(snapshot, shown, final_edges, groups):
    uid_by_id = {node["id"]: node["uid"] for node in snapshot["nodes"]}
    assert set(uid_by_id.values()) == shown
    actual_edges = {
        frozenset(uid_by_id[edge[key]] for key in ("source", "target")):
            set(edge["shared_gene_symbols"].split(";"))
        for edge in snapshot["edges"]
    }
    assert len(actual_edges) == len(snapshot["edges"])
    assert actual_edges == final_edges
    module_members = {}
    for node in snapshot["nodes"]:
        module_members.setdefault(node["module"], set()).add(node["uid"])
    assert set(map(frozenset, module_members.values())) == set(map(frozenset, groups))


def topology(group, adjacency):
    pairs = list(combinations(group, 2))
    edges = [(a, b) for a, b in pairs if b in adjacency[a]]
    largest_distance = 0
    for root in group:
        queue = deque([(root, 0)])
        visited = set()
        while queue:
            node, distance = queue.popleft()
            if node not in visited:
                visited.add(node)
                largest_distance = max(largest_distance, distance)
                queue.extend((neighbour, distance + 1) for neighbour in adjacency[node] & group - visited)
    bridges = 0
    for a, b in edges:
        adjacency[a].remove(b)
        adjacency[b].remove(a)
        bridges += len(connected_components(group, adjacency)) > 1
        adjacency[a].add(b)
        adjacency[b].add(a)
    return len(group), len(edges), len(edges) / len(pairs), largest_distance, bridges


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--caudate", type=Path, required=True)
    parser.add_argument("--reheat", type=Path, required=True)
    parser.add_argument("--demo-root", type=Path, required=True)
    parser.add_argument("--context-cutoff", type=float, default=.375)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    datasets = (("caudate", "fdr", args.caudate), ("caudate", "context", args.caudate),
                ("reheat", "context", args.reheat))
    settings = (("Jaccard", (.10, .15, .20, .25, .375, .60)),
                ("Overlap", (.375, .60)), ("Equal-weight combined", (.375, .60)))
    with args.out.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerow(("dataset", "view", "metric", "cutoff", "cap", "candidates",
                         "removed_initial", "removed_by_cap", "removed_final", "displayed",
                         "edges", "groups", "largest_group", "retained_id_jaccard_vs_default"))
        for dataset, view, source in datasets:
            candidates, pairs = candidate_pairs(read_rows(source), view)
            baseline_cutoff = .15 if view == "fdr" else args.context_cutoff
            baseline, edges, groups, adjacency, _ = display(candidates, pairs, view, 1, baseline_cutoff, 100)
            data = json.loads((args.demo_root / dataset / "map_data.json").read_text())
            verify(data["views"][view], baseline, edges, groups)
            if dataset == "caudate" and view == "fdr":
                print("Largest corrected caudate component (terms, edges, density, diameter, bridges):",
                      topology(max(groups, key=len), adjacency))
            for metric, (name, cutoffs) in enumerate(settings, 1):
                for cutoff in cutoffs:
                    for cap in (100, None):
                        shown, _, _, _, counts = display(candidates, pairs, view, metric, cutoff, cap)
                        writer.writerow((dataset, view, name, cutoff, cap or "none", *counts,
                                         f"{len(shown & baseline) / len(shown | baseline):.6f}"))


if __name__ == "__main__":
    main()
