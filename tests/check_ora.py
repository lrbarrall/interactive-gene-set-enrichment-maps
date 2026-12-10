"""Check the full ORA table with exact combinatorics and optional SciPy."""
import csv
from fractions import Fraction
from math import comb, isclose
from pathlib import Path
import sys


def exact_tail(population, pathway, draws, hits):
    return sum((Fraction(comb(pathway, k) * comb(population - pathway, draws - k),
                         comb(population, draws))
                for k in range(max(hits, 0, draws - population + pathway), min(pathway, draws) + 1)),
               Fraction(0))


def main():
    inputs, output = map(Path, sys.argv[1:])
    background = set((inputs / "background.txt").read_text().splitlines())
    query = set((inputs / "query.txt").read_text().splitlines())
    assert len(background) == 40 and len(query) == 8 and query <= background
    expected = {}
    try:
        from scipy.stats import hypergeom
    except ImportError:
        hypergeom = None
    with (inputs / "sets.tsv").open() as handle:
        for row in csv.DictReader(handle, delimiter="\t"):
            members = background & set(row["genes"].split(";"))
            n, k = len(members), len(query & members)
            if not 3 <= n <= 20:
                continue
            p = exact_tail(len(background), n, len(query), k)
            if hypergeom is not None:
                assert isclose(float(p), hypergeom.sf(k-1, len(background), n, len(query)), rel_tol=1e-13)
            expected[row["uid"]] = n, k, p
    ordered = sorted(expected, key=lambda uid: expected[uid][2])
    assert len(ordered) == len({v[2] for v in expected.values()}) == 6
    q_by_id = {}
    floor = Fraction(1)
    for position in range(len(ordered), 0, -1):
        uid = ordered[position-1]
        floor = min(floor, len(ordered) * expected[uid][2] / position)
        q_by_id[uid] = floor
    with (output / "tables" / "all_terms.tsv").open() as handle:
        rows = {r["uid"]: r for r in csv.DictReader(handle, delimiter="\t")}
    assert rows.keys() == expected.keys()
    for uid, result in rows.items():
        n, k, p = expected[uid]
        assert (int(result["set_size"]), int(result["hit_count"])) == (n, k)
        assert isclose(float(result["pvalue"]), float(p), rel_tol=1e-12)
        assert isclose(float(result["q_global"]), float(q_by_id[uid]), rel_tol=1e-12)
        print(f"{uid}\t{n}\t{k}\t{float(p):.10g}\t{float(q_by_id[uid]):.10g}")
    print("Six distinct P values and pooled BH verified" +
          (" against exact combinatorics and SciPy." if hypergeom else " against exact combinatorics."))


if __name__ == "__main__":
    main()
