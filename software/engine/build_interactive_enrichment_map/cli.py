"""Portable command line; Python has no third-party runtime dependencies."""
import argparse
import csv
import hashlib
import importlib.metadata
import json
import math
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time
from urllib.parse import urlparse

from . import __version__

DEFAULTS = {
    "min_set_size": 10, "max_set_size": 500, "nominal_p_cutoff": 0.01,
    "min_hits": 3, "min_shared_genes": 2, "min_jaccard": 0.15,
    "similarity_metric": "jaccard", "min_overlap": 0.60,
    "min_module_terms": 3, "redundancy_jaccard": 0.5, "seed": 149,
    "fdr_cutoff": 0.05, "default_source_cap": 24, "apply_source_caps": False,
    "stability_runs": 100, "consensus_cutoff": 0.80,
    "caps": {"GO BP": 24, "GO CC": 12, "GO MF": 8, "Reactome": 24, "KEGG": 24},
}
FIELDS = ["uid", "source", "term_id", "term", "source_url", "genes"]

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def write_tsv(path, rows, fields):
    with Path(path).open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)

def read_genes(path):
    genes = []
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        gene = line.strip()
        if not gene or gene.startswith("#"):
            continue
        if any(c.isspace() or c in ";\x00" for c in gene):
            raise ValueError("One gene identifier per line is required: " + repr(gene))
        genes.append(gene)
    return sorted(set(genes))

def read_sets(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        if not set(FIELDS).issubset(reader.fieldnames or []):
            raise ValueError("Gene-set TSV requires columns: " + ", ".join(FIELDS))
        rows = [{key: (row[key] or "").strip() for key in FIELDS} for row in reader]
    validate_sets(rows)
    return rows

def validate_sets(rows):
    seen = set()
    if not rows:
        raise ValueError("At least one gene set is required")
    for row in rows:
        if not all(row[key] for key in ("uid", "source", "term")):
            raise ValueError("Empty required gene-set field")
        if row["uid"] in seen:
            raise ValueError("Duplicate gene-set uid: " + row["uid"])
        seen.add(row["uid"])
        if row["source_url"] and urlparse(row["source_url"]).scheme not in ("https", "http"):
            raise ValueError("Pathway URLs must use https or http")
        genes = row["genes"].split(";") if row["genes"] else []
        if any(not g or any(c.isspace() or c == "\x00" for c in g) for g in genes):
            raise ValueError("Invalid semicolon-delimited membership: " + row["uid"])
        row["genes"] = ";".join(sorted(set(genes)))

def read_gmt(specs):
    rows = []
    for spec in specs:
        if "=" not in spec:
            raise ValueError("GMT syntax is --gmt 'SOURCE=/path/to/library.gmt'")
        source, filename = spec.split("=", 1)
        if not source.strip():
            raise ValueError("GMT source name must be nonempty")
        with Path(filename).open(encoding="utf-8-sig") as handle:
            for number, line in enumerate(handle, 1):
                if not line.strip():
                    continue
                fields = line.rstrip("\r\n").split("\t")
                if len(fields) < 3:
                    raise ValueError("GMT row requires term, description and genes: " + str(number))
                term, description = fields[:2]
                rows.append(dict(uid=source+"::"+term, source=source, term_id=term,
                                 term=term, source_url=description if urlparse(description).scheme in ("http", "https") else "",
                                 genes=";".join(sorted(set(g for g in fields[2:] if g)))))
    validate_sets(rows)
    return rows

def load_config(path):
    cfg = json.loads(json.dumps(DEFAULTS))
    if path:
        supplied = json.loads(Path(path).read_text(encoding='utf-8'))
        if not isinstance(supplied, dict) or set(supplied)-set(DEFAULTS):
            raise ValueError("Unknown configuration keys or non-object configuration")
        cfg.update(supplied)
    integer_keys = ["min_set_size", "max_set_size", "min_hits", "min_shared_genes",
                    "min_module_terms", "default_source_cap", "seed", "stability_runs"]
    for key in integer_keys:
        if type(cfg[key]) is not int or cfg[key] < (0 if key in ("seed", "stability_runs") else 1):
            raise ValueError("Invalid positive integer configuration: " + key)
    if cfg["min_module_terms"] < 3 or cfg["max_set_size"] < cfg["min_set_size"]:
        raise ValueError("Modules require at least three terms; set-size limits must be ordered")
    if cfg["similarity_metric"] not in ("jaccard", "overlap"):
        raise ValueError("similarity_metric must be jaccard or overlap")
    for key in ["nominal_p_cutoff", "min_jaccard", "min_overlap", "redundancy_jaccard", "fdr_cutoff", "consensus_cutoff"]:
        if isinstance(cfg[key], bool) or not isinstance(cfg[key], (int, float)) or not math.isfinite(cfg[key]) or not 0 < cfg[key] <= 1:
            raise ValueError("Probability or similarity must be in (0,1]: " + key)
    if not isinstance(cfg["caps"], dict) or any(type(v) is not int or v < 1 for v in cfg["caps"].values()):
        raise ValueError("Source caps must be a dictionary of positive integers")
    if not cfg["caps"]:
        raise ValueError("An empty caps dictionary is ambiguous; use apply_source_caps=false to disable budgets")
    if type(cfg["apply_source_caps"]) is not bool:
        raise ValueError("apply_source_caps must be true or false")
    return cfg

def run(args):
    rscript = shutil.which(args.rscript)
    if not rscript:
        raise ValueError("Rscript was not found; install R and run scripts/install_r_dependencies.R")
    cfg = load_config(args.config)
    if cfg["similarity_metric"] != "jaccard":
        raise ValueError("ORA uses Jaccard. The overlap coefficient is available for imported results.")
    if getattr(args, "legacy_source_caps", False):
        cfg["apply_source_caps"] = True
    if getattr(args, "no_source_caps", False):
        cfg["apply_source_caps"] = False
    if args.reference and urlparse(args.reference).scheme not in ("http", "https"):
        raise ValueError("Study references must use https or http")
    rows = read_sets(args.sets) if args.sets else read_gmt(args.gmt)
    query, background = read_genes(args.query), read_genes(args.background)
    if not query or not background:
        raise ValueError("Query and background must both contain genes")
    missing = sorted(set(query)-set(background))
    if missing:
        raise ValueError("Query genes outside the supplied background: " + ", ".join(missing[:20]))
    if args.loci:
        with Path(args.loci).open(encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle, delimiter="\t")
            if not {"gene", "locus"}.issubset(reader.fieldnames or []):
                raise ValueError("Locus TSV needs gene and locus columns")
            loci = [{"gene": row["gene"].strip(), "locus": row["locus"].strip()} for row in reader]
        if any(not r["gene"] or not r["locus"] for r in loci) or len({r["gene"] for r in loci}) != len(loci):
            raise ValueError("Locus rows require one nonempty, unique assignment per gene")
        if not set(query).issubset(r["gene"] for r in loci):
            raise ValueError("Every query gene needs a locus assignment; partial audits are rejected")
    out = Path(args.out).expanduser().resolve()
    if out.exists():
        raise ValueError("Output directory must be new: " + str(out))
    out.mkdir(parents=True)
    inputs = out / "inputs"
    tables = out / "tables"
    inputs.mkdir(); tables.mkdir()
    for name, genes in [("query", query), ("background", background)]:
        (inputs/(name+".txt")).write_text("\n".join(genes)+"\n", encoding="utf-8")
    write_tsv(inputs/"sets.tsv", rows, FIELDS)
    if args.loci:
        write_tsv(inputs/"gene_loci.tsv", loci, ["gene", "locus"])
    config_file = inputs / "config.json"
    config_file.write_text(json.dumps(cfg, indent=2)+"\n")
    source = Path(__file__).with_name("analysis.R")
    env = dict(os.environ)
    selected_library = args.r_library or os.environ.get("IGEM_R_LIBRARY")
    if selected_library:
        env["R_LIBS_USER"] = str(Path(selected_library).resolve())
    provenance = dict(software="build_interactive_enrichment_map", version=__version__,
                      Python=sys.version, platform=platform.platform(),
                      analysis_sha256=digest(source), config=cfg,
                      inputs={p.name:digest(p) for p in sorted(inputs.iterdir())},
                      study=args.study, reference=args.reference,
                      status="analysis_started")
    (out/"provenance.json").write_text(json.dumps(provenance, indent=2)+"\n")
    started = time.perf_counter(); timings = {}
    result = subprocess.run([rscript, "--vanilla", str(source), str(inputs), str(tables), str(config_file)],
                            env=env, text=True, encoding="utf-8", errors="replace", stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    (out/"analysis.log").write_text(result.stdout, encoding="utf-8")
    if result.returncode:
        raise RuntimeError("R analysis failed; see " + str(out/"analysis.log"))
    timings["analysis_seconds"] = time.perf_counter()-started
    started = time.perf_counter()
    if cfg["stability_runs"]:
        community = Path(__file__).with_name("community.R")
        target = tables / "community"
        proc = subprocess.run([rscript, "--vanilla", str(community), str(tables), str(target), str(config_file)],
                              env=env, text=True, encoding="utf-8", errors="replace", stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        (out/"community.log").write_text(proc.stdout, encoding="utf-8")
        if proc.returncode:
            raise RuntimeError("Community summary failed; see " + str(out/"community.log"))
    timings["clustering_seconds"] = time.perf_counter()-started
    started = time.perf_counter()
    from .viewer import build_viewer
    viewer = build_viewer(tables, out, {"study":args.study, "reference":args.reference}, cfg)
    summary_path = tables / "summary.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    summary["displayed_corrected_terms"] = len(viewer["views"]["fdr"]["nodes"])
    summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    timings["viewer_seconds"] = time.perf_counter()-started
    (out/"timings.json").write_text(json.dumps(timings,indent=2))
    provenance["status"] = "complete"
    provenance["outputs"] = {str(p.relative_to(out)):digest(p) for p in sorted(out.rglob("*"))
                              if p.is_file() and p.name != "provenance.json"}
    (out/"provenance.json").write_text(json.dumps(provenance, indent=2)+"\n")
    print(json.dumps(summary, indent=2))
    print("Open: " + str(out/"index.html"))

def main():
    parser = argparse.ArgumentParser(description="Build an exploratory GWAS gene-list enrichment map")
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build", help="Compute ORA, modules, static SVG and offline interactive map")
    build.add_argument("--query", required=True)
    build.add_argument("--background", required=True)
    libraries = build.add_mutually_exclusive_group(required=True)
    libraries.add_argument("--sets", help="Canonical six-column gene-set TSV")
    libraries.add_argument("--gmt", action="append", help="SOURCE=path.gmt; may be repeated")
    build.add_argument("--out", required=True)
    build.add_argument("--config", help="JSON overrides of the documented defaults")
    budget = build.add_mutually_exclusive_group()
    budget.add_argument("--legacy-source-caps", action="store_true", help="Explicitly enable the legacy source budgets")
    budget.add_argument("--no-source-caps", action="store_true",
                       help="Disable source budgets while retaining all other filters")
    build.add_argument("--loci", help="Optional complete gene/locus assignments for a regional audit")
    build.add_argument("--study", default="GWAS gene-list enrichment map")
    build.add_argument("--reference", default="")
    build.add_argument("--rscript", default="Rscript")
    build.add_argument("--r-library", help="R library restored with renv")
    native = sub.add_parser("import", help="Display native enrichment statistics without recalculating P or adjusted P")
    native.add_argument("--results", required=True)
    native.add_argument("--out", required=True)
    native.add_argument("--adapter", choices=["canonical", "clusterprofiler", "enrichr"], default="canonical")
    native.add_argument("--source")
    native.add_argument("--correction-scope")
    native.add_argument("--tool-version", default="not supplied")
    native.add_argument("--adjustment-method", help="clusterProfiler pAdjustMethod, such as BH or bonferroni")
    native.add_argument("--study", default="Imported enrichment results")
    native.add_argument("--reference", default="")
    args = parser.parse_args()
    try:
        if args.command == "import":
            from .importer import import_results
            result = import_results(args.results,out=args.out,adapter=args.adapter,source=args.source,
                correction_scope=args.correction_scope,tool_version=args.tool_version,adjustment_method=args.adjustment_method,study=args.study,reference=args.reference)
            print("Open: "+str(result.html))
        else:
            run(args)
    except (ValueError, OSError, RuntimeError) as error:
        parser.exit(2, "Error: " + str(error) + "\n")
