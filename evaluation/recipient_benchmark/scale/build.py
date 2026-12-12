"""Build controlled scale cases using the release GSEA builder."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import time

REPO = Path(__file__).resolve().parents[3]
BUILDER = REPO / "scripts/gsea/build_map.py"
EXPECTED_REHEAT = "41278dc2df4a68ad5041b10aa4fd58577e9e304417bb1572cb9f297df456d231"
SYNTHETIC_COUNTS = [(25, 5), *((n, g) for n in (100, 250, 500, 1000) for g in (5, 10))]


def synthetic(path, count, group_size):
    fields = ("uid", "source", "term_id", "term", "source_url", "pvalue",
              "adjusted_pvalue", "hit_genes", "adjustment_method",
              "correction_scope", "tool", "tool_version", "NES", "ES", "set_size")
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, delimiter="\t", lineterminator="\n", fieldnames=fields)
        writer.writeheader()
        for i in range(count):
            group = i // group_size
            shared = [f"G{group:04d}_{j:02d}" for j in range(12)]
            unique = [f"U{i:04d}_{j:02d}" for j in range(4)]
            writer.writerow(dict(uid=f"SYNTH:{i:04d}", source="Synthetic",
                                 term_id=f"Synthetic_{i:04d}", term=f"Synthetic pathway {i:04d}",
                                 pvalue=0.01, adjusted_pvalue=0.9, hit_genes=";".join(shared + unique),
                                 adjustment_method="BH", correction_scope="synthetic",
                                 tool="Scale fixture", tool_version="1", NES=1.2, ES=.3, set_size=16))


def build(root, reheat, repeats):
    root.mkdir(parents=True, exist_ok=False)
    assert hashlib.sha256(reheat.read_bytes()).hexdigest() == EXPECTED_REHEAT, "Unexpected ReHeaT input digest"
    cases = [(f"reheat-{n}", reheat, n, None) for n in (25, 50, 100, 250)]
    for count, group in SYNTHETIC_COUNTS:
        name = f"synthetic-{count}-degree-{group-1}"
        source = root / f"{name}.tsv"
        synthetic(source, count, group)
        cases.append((name, source, count, count * (group-1) // 2))
    results = []
    for name, source, cap, expected_links in cases:
        durations = []
        for repeat in range(repeats):
            output = root / (name if repeat == 0 else f"{name}-repeat")
            env = dict(os.environ, PYTHONHASHSEED="0")
            command = [sys.executable, "-c",
                       "from pathlib import Path; import runpy,sys; "
                       "script,cap,*args=sys.argv[1:]; sys.path.insert(0,str(Path(script).parent)); "
                       "scope=runpy.run_path(script); main=scope['main']; "
                       "main.__globals__['DISPLAY_CAP']=int(cap); sys.argv=[script,*args]; main()",
                       str(BUILDER), str(cap), "--results", str(source), "--out", str(output),
                       "--study", name, "--min-jaccard", "0.375"]
            start = time.perf_counter()
            subprocess.run(command, cwd=REPO, env=env, check=True, capture_output=True)
            durations.append(time.perf_counter()-start)
            if repeat:
                from shutil import rmtree
                rmtree(output)
        view = json.loads((output_for := root / name / "map_data.json").read_text())["views"]["context"]
        nodes, edges = len(view["nodes"]), len(view["edges"])
        if expected_links is not None:
            assert (nodes, edges) == (cap, expected_links), (name, nodes, edges)
        results.append(dict(case=name, cap=cap, pathways=nodes, links=edges,
                            bytes=output_for.with_name("index.html").stat().st_size,
                            build_s=durations, build_median_s=statistics.median(durations)))
        print(name, nodes, edges, [round(n, 2) for n in durations], flush=True)
    record = dict(platform=platform.platform(), machine=platform.machine(), python=platform.python_version(),
                  cpu=os.cpu_count(), cases=results)
    (root / "build.json").write_text(json.dumps(record, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("reheat", type=Path)
    parser.add_argument("--repeats", type=int, default=3, choices=(1, 3))
    args = parser.parse_args()
    build(args.output.resolve(), args.reheat.resolve(), args.repeats)
