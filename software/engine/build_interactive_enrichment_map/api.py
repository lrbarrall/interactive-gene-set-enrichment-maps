"""Small Python interface to the packaged R analysis and standalone viewer.

Building requires R plus the packages in renv.lock. Viewing a completed HTML
requires only a browser. This module performs no upload or website deployment.
"""
from argparse import Namespace
import base64
from contextlib import redirect_stdout
from dataclasses import dataclass
import html
import io
import json
import os
from pathlib import Path
import tempfile
from typing import Mapping


@dataclass(frozen=True)
class MapResult:
    """Paths and notebook display for one completed, auditable map build."""

    directory: Path

    @property
    def html(self):
        return self.directory / "index.html"

    @property
    def svg(self):
        return self.directory / "map.svg"

    @property
    def local_url(self):
        """A file URL for this computer, not a remotely accessible HTTPS URL."""
        return self.html.as_uri()

    @property
    def summary(self):
        return json.loads((self.directory/"tables/summary.json").read_text(encoding="utf-8"))

    @property
    def config(self):
        return json.loads((self.directory/"inputs/config.json").read_text(encoding="utf-8"))

    def notebook_html(self, height=760):
        """Embed the live map without requiring a local server or IPython import.

        Downloads in this display copy are embedded as data URLs. The original
        output files and their recorded checksums remain unchanged.
        """
        if type(height) is not int or not 200 <= height <= 3000:
            raise ValueError("Notebook height must be an integer from 200 to 3000")
        page = self.html.read_text(encoding="utf-8")
        downloads = {}
        for filename, mime in [("offline.html", "text/html"),
                               ("map_data.json", "application/json"),
                               ("map.svg", "image/svg+xml")]:
            payload = base64.b64encode((self.directory/filename).read_bytes()).decode("ascii")
            downloads[filename] = "data:"+mime+";base64,"+payload
            page = page.replace('href="'+filename+'"',
                                'href="data:'+mime+';base64,'+payload+'"')
        if 'id="enrichment-views"' in page:
            import re
            match = re.search(r'(<script id="enrichment-views" type="application/json">)(.*?)(</script>)',page,re.S)
            data = json.loads(match.group(2)); data['download_data'] = downloads
            serialized = json.dumps(data,separators=(',',':')).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
            page = page[:match.start(2)]+serialized+page[match.end(2):]
        return ('<iframe title="Interactive enrichment map" '
                'sandbox="allow-scripts allow-downloads allow-popups" '
                'style="width:100%;border:1px solid #d1d5db;border-radius:8px" '
                'height="'+str(height)+'" srcdoc="'+html.escape(page, quote=True)+'"></iframe>')

    def _repr_html_(self):
        return self.notebook_html()

    def share(self, folder, *, selection_report=None):
        """Verify and package all results, inputs and provenance for sharing.

        Returns paths to a new folder and ZIP. Does not publish a website.
        """
        from .sharing import package_map
        return package_map(self.directory, folder, selection_report)


def build_map(*, query, background, gene_sets=None, gmt=None, out,
              study="Gene-list enrichment map", reference="", config=None,
              source_caps=None, loci=None, rscript="Rscript", r_library=None):
    """Generate a static SVG, standalone interactive HTML and full result tables.

    query/background: paths to one-ID-per-line UTF-8 text files, without headers.
    gene_sets: complete pathway memberships in the documented six-column TSV.
    gmt: optional sequence of SOURCE=path.gmt strings instead of gene_sets.
    out: new output directory; existing results are never overwritten.
    config: mapping overriding the engine's statistical/network settings.
    source_caps: "legacy" (configured budgets; historically 24/12/8/24/24),
                 None (no source budgets), or a mapping of source names to budgets.
                 Unlisted sources use default_source_cap when budgets are enabled.
    r_library: optional restored R package library; defaults to IGEM_R_LIBRARY.

    No gene ID conversion, variant-to-gene assignment, differential expression,
    automatic threshold relaxation or upload is performed. A source-cap change
    keeps the ORA family fixed but can change downstream network modules.
    """
    from .cli import DEFAULTS, load_config, run
    if (gene_sets is None) == (gmt is None):
        raise ValueError("Supply exactly one of gene_sets or gmt")
    if config is not None and not isinstance(config, Mapping):
        raise ValueError("config must be a dictionary of engine settings")
    overrides = dict(config or {})
    if "apply_source_caps" in overrides:
        raise ValueError("Use source_caps=None or source_caps='legacy' to control source budgets")
    if source_caps is None:
        overrides["apply_source_caps"] = False
    elif isinstance(source_caps, str) and source_caps == "legacy":
        overrides["apply_source_caps"] = True
    elif isinstance(source_caps, Mapping):
        if not source_caps:
            raise ValueError("An empty source_caps dictionary is ambiguous; use None for no budgets or 'legacy' explicitly")
        caps = dict(DEFAULTS["caps"])
        caps.update(source_caps)
        overrides.update(caps=caps, apply_source_caps=True)
    else:
        raise ValueError("source_caps must be 'legacy', None, or a source-to-integer mapping")
    if gmt is not None:
        if isinstance(gmt, str):
            raise ValueError("gmt must be a sequence, such as ['GO BP=pathways.gmt']")
        gmt = list(gmt)
        if not gmt:
            raise ValueError("At least one GMT library is required")
    with tempfile.TemporaryDirectory(prefix="gwas-map-api-") as temp:
        config_file = Path(temp)/"config.json"
        config_file.write_text(json.dumps(overrides, indent=2)+"\n", encoding="utf-8")
        load_config(config_file)  # Fail before creating output for invalid settings.
        args = Namespace(query=str(query), background=str(background),
                         sets=str(gene_sets) if gene_sets is not None else None,
                         gmt=gmt, out=str(out), config=str(config_file),
                         study=study, reference=reference,
                         loci=str(loci) if loci is not None else None,
                         rscript=str(rscript),
                         r_library=r_library or os.environ.get("IGEM_R_LIBRARY"),
                         no_source_caps=False)
        with redirect_stdout(io.StringIO()):
            run(args)
    return MapResult(Path(out).expanduser().resolve())
