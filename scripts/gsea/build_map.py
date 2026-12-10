"""Build an offline, atlas-style viewer from a canonical published GSEA table."""
import argparse
import csv
import hashlib
import json
import math
from html import escape
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from collections import Counter

from build_interactive_enrichment_map import __version__
from build_interactive_enrichment_map.evidence import corrected, edges_for, graph_groups
from build_interactive_enrichment_map.importer import FIELDS, import_results, read_results
from build_interactive_enrichment_map.static import write_static_svg


sys.path.insert(0, str(Path(__file__).resolve().parent / "viewer"))

from display_graph import add_background_reset, connected_core
from gene_label_spacing import add_gene_spacing
from module_evidence_views import install_other_tab
from module_overview_layout import layout_modules
from module_palette import recolour_views
from readable_text_zoom import add_readable_text
from school_branding import brand_page
from text_size_800 import add_large_text
SLOT = re.compile(r'(<script id="enrichment-views" type="application/json">)(.*?)(</script>)', re.S)
FILL = "Fill shows signed GSEA NES. Size shows the leading-edge gene count. Links show leading-edge overlap."
CONTEXT = ("Exploratory P < 0.05, ≥3 leading-edge genes. Links require ≥2 shared genes and "
           "{metric} ≥{cutoff:g}. Minimum degree 2 and maximum 100 pathways.")

CONFIG = dict(nominal_p_cutoff=.05, min_hits=3, min_shared_genes=2, min_jaccard=.15,
              min_module_terms=3, stability_runs=0, apply_source_caps=False)
DISPLAY_CAP = 100
NES_PALETTES = {
    "red-green": ("#b40426", "#fff8b0", "#006400", "Red", "Green"),
    "blue-orange": ("#b14d00", "#f7f7f7", "#005b9f", "Orange", "Blue"),
}


def nes_color(score, limit, palette):
    negative, midpoint, positive, _, _ = palette
    neutral = bytes.fromhex(midpoint[1:])
    endpoint = bytes.fromhex((positive if score >= 0 else negative)[1:])
    proportion = abs(score) / limit if limit else 0
    return "#" + "".join(f"{round(a + (b - a) * proportion):02x}" for a, b in zip(neutral, endpoint))


def patch_template(template, palette):
    legend = """<script>
(() => {
  const p = JSON.parse(document.getElementById('figure-data').textContent);
  const legend = document.querySelector('.legend');
  const note = document.createElement('p');
  note.className = 'gsea-legend-note';
  note.textContent = '__POSITIVE_NAME__: ' + p.meta.positive + '. __NEGATIVE_NAME__: ' + p.meta.negative +
    '. Marker size shows leading-edge gene count. Links show leading-edge overlap.';
  legend.prepend(note);
  const bar = document.querySelector('.nes-bar');
  bar.style.background = 'linear-gradient(to right,__NEGATIVE__,__MIDPOINT__,__POSITIVE__)';
  bar.parentElement.querySelector('.legend-title').textContent = 'Signed GSEA NES';
  bar.parentElement.querySelector('.nes-ticks').innerHTML =
    '<span>−' + p.meta.nes_limit.toFixed(2) + '</span><span>0</span><span>' +
    p.meta.nes_limit.toFixed(2) + '</span>';
})();</script>"""
    for token, value in zip(("__NEGATIVE__", "__MIDPOINT__", "__POSITIVE__", "__NEGATIVE_NAME__", "__POSITIVE_NAME__"), palette):
        legend = legend.replace(token, value)
    replacements = {
        "marker.style.fill='#ffffff';marker.style.strokeDasharray='4 2'": "marker.style.fill=node.fill",
        "Fill: −log10 adjusted P for corrected terms. Unfilled markers lack corrected support; details distinguish nominal context from unavailable adjustment. Star: corrected support. Size: query hits. Shared-gene links encode membership overlap, without direction or independent genetic effects.": FILL,
        "Fill: adjusted-P evidence. Star: corrected support within the stated scope. Links: shared selected genes.": "Fill: signed GSEA NES. Links: shared leading-edge genes. Context is exploratory.",
        "GWAS pathway network": "GSEA pathway network",
        "Interactive GWAS enrichment network": "Interactive GSEA enrichment network",
        "Exploratory gene-list ORA": "Pre-ranked GSEA",
        "query-gene hits": "leading-edge genes",
        "query genes": "leading-edge genes",
        "query hits": "leading-edge genes",
        "${node.core_count} leading-edge genes:": "NES = ${node.NES.toFixed(3)} · ES = ${node.ES.toFixed(3)} · ${node.core_count} leading-edge genes:",
        "${node.core_count} leading-edge genes`;": "${node.core_count} leading-edge genes · NES ${node.NES.toFixed(3)}`;",
    }
    for original, revised in replacements.items():
        if original not in template:
            raise ValueError(f"Public viewer template changed: {original}")
        template = template.replace(original, revised)
    template = template.replace("</body>", legend + "</body>")
    template = template.replace('<svg id="network"', '<svg id="network" data-pathway-labels="adjacent"', 1)
    template = template.replace("</head>", """<style>
.module-link{display:none!important;}
#network[data-overview-paired]:not(.has-selection) .label-link{display:none;}
.gsea-legend-note{max-width:300px;margin:0;font-size:13px;}
</style></head>""", 1)
    template = add_background_reset(template)
    return add_readable_text(add_large_text(add_gene_spacing(template)))


def display_row(row):
    if row["term"] != row["term_id"].replace("_", " "):
        return row
    clean_name = re.sub(r"^(GO|REACTOME|KEGG|HALLMARK|NABA|BIOCARTA|PID|WP|SIG)_", "", row["term_id"])
    term = clean_name.replace("_", " ").lower().capitalize()
    return {**row, "term": term}


def load_native(path):
    canonical = read_results(path)
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        required = {"ES", "NES", "set_size"}
        if not required <= set(reader.fieldnames or []):
            raise ValueError("Signed GSEA requires ES, NES and set_size columns.")
        rows = list(reader)
    for row, source in zip(canonical, rows):
        for key in ("ES", "NES"):
            row[key] = float(source[key])
            if not math.isfinite(row[key]):
                raise ValueError(f"{row['uid']}: {key} must be finite")
        row["set_size"] = int(source["set_size"])
        row["hits"] = row["hit_genes"]
        row["q_global"] = row["adjusted_pvalue"]
        row["hit_count"] = len(row["hits"].split(";")) if row["hits"] else 0
        if not 0 <= row["hit_count"] <= row["set_size"] or row["set_size"] < 1:
            raise ValueError(f"{row['uid']}: set_size must include every leading-edge gene")
    return canonical


def rank(row):
    q = float(row["adjusted_pvalue"]) if row["adjusted_pvalue"] else math.inf
    return q, float(row["pvalue"]), -row["hit_count"], row["uid"]


def context_selection(rows, config=CONFIG):
    candidates = [r for r in rows if float(r["pvalue"]) < config["nominal_p_cutoff"]
                  and r["hit_count"] >= config["min_hits"]]
    nodes = [dict(id=r["uid"]) for r in candidates]
    edges = [dict(source=e["from"], target=e["to"]) for e in edges_for(candidates, config)]
    core, edges = connected_core(nodes, edges, minimum=2)
    eligible = {n["id"] for n in core}
    capped = sorted((r for r in candidates if r["uid"] in eligible), key=rank)[:DISPLAY_CAP]
    final, _ = connected_core([dict(id=r["uid"]) for r in capped], edges, minimum=2)
    retained = {n["id"] for n in final}
    audit = dict(candidates=len(candidates), removed_by_degree_before_cap=len(candidates)-len(eligible),
                 eligible_before_cap=len(eligible), removed_by_cap=len(eligible)-len(capped),
                 removed_by_degree_after_cap=len(capped)-len(retained), displayed=len(retained))
    return [r for r in capped if r["uid"] in retained], audit


def corrected_selection(rows, config=CONFIG):
    supported = [r for r in rows if corrected(r, .05)]
    edges = edges_for(supported, config)
    groups = graph_groups(supported, edges)
    module_ids = set().union(*groups)
    capped = sorted((r for r in supported if r["uid"] in module_ids), key=rank)[:DISPLAY_CAP]
    capped_ids = {r["uid"] for r in capped}
    capped_edges = [e for e in edges if {e["from"], e["to"]} <= capped_ids]
    retained = set().union(*graph_groups(capped, capped_edges))
    other = [
        dict(uid=r["uid"], term=r["term"], source=r["source"], source_url=r["source_url"],
             pvalue=float(r["pvalue"]), qvalue=float(r["adjusted_pvalue"]),
             hit_count=r["hit_count"], genes=r["hits"], NES=r["NES"],
             reason="Outside a connected group of at least three corrected pathways")
        for r in sorted(supported, key=rank) if r["uid"] not in module_ids
    ]
    audit = dict(supported=len(supported), other_significant=len(other),
                 removed_by_cap=len(module_ids)-len(capped),
                 removed_by_group_minimum_after_cap=len(capped)-len(retained),
                 displayed=len(retained))
    return [r for r in capped if r["uid"] in retained], other, audit


def render_import(directory, rows, args, config):
    directory.mkdir()
    results = directory / "display_input.tsv"
    with results.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, delimiter="\t", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(display_row(row) for row in rows)
    imported = import_results(results, out=directory / "viewer",
                              study=args.study, reference=args.reference, config=config)
    page = imported.html.read_text(encoding="utf-8")
    match = SLOT.search(page)
    return page, match, json.loads(match[2])


def write_svg(payload, path):
    write_static_svg(payload, path)
    boxes = payload["nodes"] + payload["modules"]
    width = max([1400, *(n.get("label_x", n["px"]) + n["label_width"] + 80 for n in boxes)])
    bottom = max([120, *(n.get("label_y", n["py"]) + n["label_height"] + 60 for n in boxes)])
    svg = path.read_text().replace('viewBox="0 0 2800 1800"', f'viewBox="0 0 {width:.0f} {bottom+120:.0f}"')
    svg = svg.replace('width="2800" height="1800"', 'width="100%" height="100%"')
    for i in range(3):
        svg = svg.replace(f'class="note" x="80" y="{1680+32*i}"', f'class="note" x="80" y="{bottom+32*i:.0f}"')
    svg = svg.replace(
        "Fill: adjusted-P evidence for corrected terms; unfilled: no corrected support. Details retain adjustment availability.",
        "Fill: signed GSEA NES. Marker size: leading-edge gene count.",
    ).replace(
        "Edges: shared query genes. Regional independence and effect direction are not encoded.",
        "Links: shared leading-edge genes.",
    )
    path.write_text(svg)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, required=True, help="Full canonical GSEA TSV")
    parser.add_argument("--out", type=Path, required=True, help="New output directory")
    parser.add_argument("--study", required=True, help="Viewer title")
    parser.add_argument("--reference", default="", help="Optional https:// source URL")
    parser.add_argument("--positive", default="positive NES", help="Meaning of positive NES")
    parser.add_argument("--negative", default="negative NES", help="Meaning of negative NES")
    parser.add_argument("--similarity", choices=("jaccard", "overlap"), default="jaccard",
                        help="Coefficient used to construct pathway links")
    threshold = parser.add_mutually_exclusive_group()
    threshold.add_argument("--min-similarity", type=float, help="Set the similarity cutoff for both views")
    threshold.add_argument("--min-jaccard", type=float, help="Legacy spelling for a Jaccard override in both views")
    parser.add_argument("--input-note", default="", help="Describe a supplied subset or coverage limitation")
    parser.add_argument("--nes-palette", choices=NES_PALETTES, default="blue-orange",
                        help="Signed NES palette. Use blue-orange for red–green colour-vision accessibility.")
    args = parser.parse_args()
    metric = args.similarity
    cutoff = args.min_similarity if args.min_jaccard is None else args.min_jaccard
    if args.min_jaccard is not None and metric != "jaccard":
        parser.error("--min-jaccard requires --similarity jaccard")
    if cutoff is not None and not 0 < cutoff <= 1:
        parser.error("The similarity cutoff must be greater than 0 and at most 1")
    default_context = .375 if metric == "jaccard" else .60
    default_corrected = .15 if metric == "jaccard" else .60
    key = f"min_{metric}"
    config = {**CONFIG, "similarity_metric": metric, key: default_context if cutoff is None else cutoff}
    fdr_config = {**config, key: default_corrected if cutoff is None else cutoff}
    palette = NES_PALETTES[args.nes_palette]
    if args.out.exists():
        parser.error("--out must be a new directory")
    rows = load_native(args.results)
    native = {r["uid"]: r for r in rows}
    context, context_audit = context_selection(rows, config)
    fdr, other, corrected_audit = corrected_selection(rows, fdr_config)
    total_fdr = corrected_audit["supported"]

    with TemporaryDirectory(prefix="published-gsea-") as temp:
        temp = Path(temp)
        page, match, bundle = render_import(temp / "context", context or rows[:1], args, config)
        if fdr:
            _, _, corrected_bundle = render_import(temp / "corrected", fdr, args, fdr_config)
            bundle["views"]["fdr"] = corrected_bundle["views"]["fdr"]

    limit = max(abs(row["NES"]) for row in rows)
    args.out.mkdir(parents=True)
    supported = f"{total_fdr:,} of {len(rows):,} supplied pathways have adjusted P < 0.05 with a stated correction scope."
    if not total_fdr:
        supported += " Select Exploratory context to inspect nominal results."
    recolour_views(bundle["views"])
    for key, selected in (("fdr", fdr), ("context", context)):
        payload = bundle["views"][key]
        if not selected:
            for field in ("nodes", "edges", "modules", "modulePolygons"):
                payload[field] = []
        if {n["uid"] for n in payload["nodes"]} != {r["uid"] for r in selected}:
            raise RuntimeError("The displayed pathways do not match the atlas selection.")
        degree = Counter(uid for e in payload["edges"] for uid in (e["source"], e["target"]))
        for node in payload["nodes"]:
            row = native[node["uid"]]
            assert node["pvalue"] == float(row["pvalue"])
            assert node["qvalue"] == (float(row["adjusted_pvalue"]) if row["adjusted_pvalue"] else None)
            assert node["core_genes"] == row["hit_genes"]
            assert key == "fdr" or degree[node["id"]] >= 2
            node.update(NES=row["NES"], ES=row["ES"], set_size=row["set_size"])
            node["fill"] = nes_color(node["NES"], limit, palette)
        for edge in payload["edges"]:
            edge["edge_type"] = "shared leading-edge genes"
        payload["meta"].update(
            nodeCount=len(payload["nodes"]), edgeCount=len(payload["edges"]),
            method="Published pre-ranked GSEA",
            filters=supported if key == "fdr" else CONTEXT.format(
                metric=payload["meta"]["similarity_label"], cutoff=config[f"min_{metric}"]),
            moduleMeaning="Connected groups by leading-edge overlap",
            edgeMeaning="Shared leading-edge genes",
            evidence_encoding="Signed normalized enrichment score",
            nes_limit=limit, display_limit=DISPLAY_CAP, minimum_display_degree=2 if key == "context" else 0,
            positive=args.positive, negative=args.negative,
        )
        layout_modules(payload)
        write_svg(payload, args.out / ("map.svg" if key == "fdr" else "context.svg"))

    default = "fdr" if fdr or not context else "context"
    bundle.update(default_view=default, other_significant=other,
                  pruning=dict(context=context_audit, corrected=corrected_audit))
    bundle["template"] = patch_template(bundle["template"], palette)
    encoded = json.dumps(bundle, separators=(",", ":"), ensure_ascii=True).replace("<", "\\u003c")
    page = page[:match.start(2)] + encoded + page[match.end(2):]
    page = install_other_tab(brand_page(page))
    footer = (
        '<p style="margin:0;padding:0 20px 12px;background:#fff;font:14px Arial,sans-serif">'
        + escape(supported)
        + (f' <a href="{escape(args.reference, quote=True)}">Study source</a>' if args.reference else "")
        + "</p>"
    )
    label = "Jaccard" if metric == "jaccard" else "Overlap coefficient"
    footer += (
        '<p style="margin:0;padding:0 20px 12px">Exploratory groups reflect ranked entry, the '
        f'{DISPLAY_CAP}-pathway cap, degree pruning and {label} ≥ {config[f"min_{metric}"]:g}. '
        f'The corrected network uses {label} ≥ {fdr_config[f"min_{metric}"]:g}.</p>'
    )
    if args.input_note:
        footer += '<p style="margin:0;padding:0 20px 12px">' + escape(args.input_note) + '</p>'
    audit = (
        '<details style="padding:0 20px 12px"><summary>Pathway selection and counts</summary>'
        f'<p>Exploratory candidates: {context_audit["candidates"]:,}. '
        f'Removed by the two-neighbor rule before cap: {context_audit["removed_by_degree_before_cap"]:,}. '
        f'Removed by the {DISPLAY_CAP}-term cap: {context_audit["removed_by_cap"]:,}. '
        f'Removed by the two-neighbor rule after cap: {context_audit["removed_by_degree_after_cap"]:,}. '
        f'Displayed: {context_audit["displayed"]:,}.</p>'
        f'<p>Corrected terms displayed: {corrected_audit["displayed"]:,}. '
        f'Listed in Other significant pathways: {corrected_audit["other_significant"]:,}. '
        f'Removed by cap: {corrected_audit["removed_by_cap"]:,}. '
        f'Removed from groups below three terms after cap: {corrected_audit["removed_by_group_minimum_after_cap"]:,}.</p>'
        '<p>The cap ranks terms by adjusted P, nominal P, descending leading-edge count and pathway identifier.</p></details>'
    )
    page = page.replace("</nav><iframe", "</nav>" + footer + audit + "<iframe", 1)
    (args.out / "index.html").write_text(page, encoding="utf-8")
    (args.out / "map_data.json").write_text(json.dumps({
        **bundle["views"][default], "format_version": 2,
        "default_view": default, "views": bundle["views"], "other_significant": other,
        "pruning": bundle["pruning"],
    }, indent=2) + "\n", encoding="utf-8")
    digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    payload = bundle["views"]["context"]
    manifest = dict(
        mode="published GSEA with atlas display selection and layout",
        engine_version=__version__,
        input_sha256=digest(args.results), supplied_tests=len(rows), corrected_terms=total_fdr,
        corrected_in_modules=len(fdr), other_significant=len(other), display_config=config,
        corrected_display_config=fdr_config,
        corrected_audit=corrected_audit, input_note=args.input_note,
        context=dict(**context_audit, terms=len(payload["nodes"]), edges=len(payload["edges"]),
                     groups=len(payload["modules"])),
        outputs={name: digest(args.out / name) for name in ("index.html", "map_data.json", "map.svg", "context.svg")},
    )
    manifest["nes_palette"] = args.nes_palette
    (args.out / "provenance.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Open {args.out / 'index.html'} ({len(payload['nodes'])} exploratory terms, {len(payload['edges'])} links).")


if __name__ == "__main__":
    main()
