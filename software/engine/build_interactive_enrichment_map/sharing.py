"""Package a completed common-engine map for offline sharing or GitHub upload."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import zipfile


def package_map(source, out, selection_report=None):
    source, out = Path(source).resolve(), Path(out).resolve()
    archive = out.with_name(out.name + ".zip")
    if out.exists() or archive.exists():
        raise ValueError("Use a new output folder and ZIP filename: " + str(out))
    if source == out or source in out.parents:
        raise ValueError("Put the sharing folder outside the source map directory.")
    provenance_path = source / "provenance.json"
    if provenance_path.is_symlink():
        raise ValueError("Symbolic links are not accepted as map inputs.")
    provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
    recorded_outputs = provenance.get("outputs", {})
    if provenance.get("status") != "complete" or not isinstance(recorded_outputs, dict):
        raise ValueError("The source must be a completed common-engine build with output hashes.")
    outputs = {}
    for recorded, expected in recorded_outputs.items():
        # v0.1.0 uses the platform's native separators in provenance. Keep its
        # original file unchanged, but use portable paths in the sharing bundle.
        relative = recorded.replace("\\", "/")
        rel = PurePosixPath(relative)
        if rel.is_absolute() or ".." in rel.parts or ":" in relative or str(rel) != relative:
            raise ValueError("Unsafe output path in provenance: " + recorded)
        if relative in outputs:
            raise ValueError("Duplicate normalized output path in provenance: " + relative)
        outputs[relative] = expected
    required = {"index.html", "offline.html", "map.svg", "map_data.json", "tables/summary.json", "inputs/query.txt", "inputs/background.txt", "inputs/sets.tsv", "inputs/config.json"}
    if provenance.get("mode") == "import":
        required = {"index.html","offline.html","map.svg","map_data.json","tables/summary.json","inputs/results.tsv","inputs/config.json"}
    if not required.issubset(outputs):
        raise ValueError("Incomplete map provenance. Rebuild with the common engine before packaging.")
    files = {}
    for relative, expected in outputs.items():
        rel = PurePosixPath(relative)
        path = source.joinpath(*rel.parts)
        if path.is_symlink() or any(parent.is_symlink() for parent in path.parents if parent != source):
            raise ValueError("Symbolic links are not accepted: " + relative)
        payload = path.read_bytes()
        if hashlib.sha256(payload).hexdigest() != expected:
            raise ValueError("Source file changed after analysis: " + relative)
        files[relative] = path
    summary = json.loads(files["tables/summary.json"].read_text(encoding="utf-8"))
    selection_path = Path(selection_report) if selection_report else None
    if selection_path:
        selection = json.loads(selection_path.read_text(encoding="utf-8"))
        for name in ["query.txt", "background.txt"]:
            # The engine may normalize text to the host's line endings. Compare
            # the same UTF-8/LF gene-list representation written by the helper.
            normalized = files["inputs/" + name].read_text(encoding="utf-8").encode("utf-8")
            if selection.get("outputs", {}).get(name) != hashlib.sha256(normalized).hexdigest():
                raise ValueError("Selection report does not match the map's normalized " + name)
    out.mkdir(parents=True)
    for relative, path in sorted(files.items()):
        dest = out / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, dest)
    shutil.copyfile(provenance_path, out / "provenance.json")
    if selection_path:
        shutil.copyfile(selection_path, out / "gene_selection.json")
    readme = """# Interactive enrichment map

## Open the map

Download this whole folder or its ZIP, extract the ZIP, then double-click `index.html`.
No Python, R, internet connection or viewer login is needed to view it.
`offline.html` is an identical standalone copy. Keep `map_data.json` and `map.svg`
beside the HTML so its download links work. GitHub's file view displays HTML source;
download the files to interact with the map.

## Navigate

Click a module title to isolate it. Click a pathway to open its connection circle.
Hover to enlarge a pathway and highlight its neighbors. Use **Increase text**,
**Tile spacing**, search, zoom and **Shared-gene labels** to inspect the network.
Use **Return to modules**, **Reset** or Escape to restore the overview.
Links show shared selected genes, not effect direction, physical interactions or
independent genetic associations. Module labels in the common engine are neutral.

## Results and reproduction

"""
    readme += f"This build contains **{summary['displayed_terms']} context terms** and **{summary['edges']} links** from **{summary.get('tested_terms',summary.get('imported_terms'))} tested or imported terms**. The initial view shows all terms with corrected support.\n\n"
    readme += """`tables/all_terms.tsv` retains the entire tested family, including terms absent from
the displayed map. `inputs/` contains the normalized query, background, pathway
memberships and configuration. `provenance.json` records the engine version and
original checksums. `MAP_SHA256.json` covers every file in this sharing folder
except itself. When supplied during packaging, `gene_selection.json` preserves
the upstream selection rule and original table checksum. Retain that original
gene-results table separately.

To recompute after installing the engine and its R dependencies, run from this
folder (use a new output directory):

```sh
python -m build_interactive_enrichment_map build --query inputs/query.txt --background inputs/background.txt --sets inputs/sets.tsv --config inputs/config.json --study "Reproduced enrichment map" --out reproduced-map
```

If a project R library was used, add `--r-library /path/to/.Rlib`. If present,
add `--loci inputs/gene_loci.tsv` to repeat the optional regional audit. These
commands reproduce statistical membership; a changed title or platform can change
file hashes. No displayed modules is also a valid analysis result.

## Upload to GitHub

In your chosen repository, select **Add file > Upload files**, drag this entire
folder into the upload area, and commit the changes. Upload the extracted folder
to browse its contents; uploading just the ZIP provides a download instead.
A private repository requires collaborator access. Uploading does not publish a
website or enable GitHub Pages. Review the included gene lists and annotation
terms before choosing a public repository: all map genes are embedded in the HTML,
and this folder also contains the complete normalized input files.

Generated by the local preview Python API (`MapResult.share`).
Retain the installed package version and its dependency specification.
"""
    if provenance.get("mode") == "import":
        start = readme.index('`tables/all_terms.tsv` retains')
        end = readme.index('## Upload to GitHub')
        readme = readme[:start]+'''The canonical native statistics and their correction scopes are in `inputs/results.tsv`.
The original tool output is retained in `inputs/original_results.tsv`. No enrichment
or multiplicity correction was recomputed. Reproduce this imported map with:

```sh
python -m build_interactive_enrichment_map import --results inputs/results.tsv --out reproduced-map
```

'''+readme[end:]
    (out / "README.md").write_text(readme, encoding="utf-8")
    hashes = {str(path.relative_to(out).as_posix()): hashlib.sha256(path.read_bytes()).hexdigest()
              for path in sorted(out.rglob("*")) if path.is_file()}
    (out / "MAP_SHA256.json").write_text(json.dumps(hashes, indent=2) + "\n", encoding="utf-8")
    with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as zipped:
        for path in sorted(out.rglob("*")):
            if path.is_file():
                info = zipfile.ZipInfo(out.name + "/" + path.relative_to(out).as_posix(), date_time=(1980, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o100644 << 16
                zipped.writestr(info, path.read_bytes())
    return {"folder": str(out), "zip": str(archive), "files": len(hashes) + 1,
            "zip_sha256": hashlib.sha256(archive.read_bytes()).hexdigest()}

