"""Apply the shared responsive camera to new or previously generated viewers.

This changes presentation code only. Embedded pathway data are retained.
"""
import json
from pathlib import Path
import re


def upgrade_layout_source(source):
    """Remove legacy forced zoom and fit each newly selected logical view."""
    if "function restoreOverviewLabels() {" in source or "function packOverviewLabels() {" in source:
        packing = (Path(__file__).parent / "assets/overview_labels.js").read_text(encoding="utf-8")
        name = "packOverviewLabels" if "function packOverviewLabels()" in source else "restoreOverviewLabels"
        if "function labelCollisionIndex(" in source:
            packing = re.search(r"function restoreOverviewLabels\(\) \{\n.*?\n\}", packing, re.S)[0]
        packing = packing.replace("function restoreOverviewLabels()", "function " + name + "()")
        source = re.sub(r"function " + name + r"\(\) \{\n.*?\n\}", lambda match: packing, source, count=1, flags=re.S)
    source = source.replace("(selectedModuleId?42:32)*scale", "(selectedModuleId?42:26)*scale")
    source = source.replace("(selectedModuleId?32:20)*scale*1.08));\n    decorateLabel(label);\n  });\n  edgeLabelElements", "(selectedModuleId?42:26)*scale*1.08));\n    decorateLabel(label,10*scale,6*scale);\n  });\n  edgeLabelElements")
    source = source.replace('el("rect", {}, label);', 'el("rect", {style: moduleById.has(String(node.module)) ? `fill:${moduleById.get(String(node.module)).color};fill-opacity:.14` : "fill:white;fill-opacity:.94"}, label);')
    source = re.sub(r"  if\(entering&&spreadControl\.checked&&zoomIndex<[36]\)\{zoomIndex=[36];applyZoom\(false\);\}\n", "", source)
    source = re.sub(r"  if\(spreadControl\.checked\)requestAnimationFrame\(\(\)=>\{\n    const scale=svg\.clientWidth/viewBoxWidth;\n    viewport\.scrollLeft=viewBoxWidth/2\*scale-viewport\.clientWidth/2;\n    viewport\.scrollTop=viewBoxHeight/2\*scale-viewport\.clientHeight/2;\n  \}\);\n", "", source)
    for name in ["expandNeighborhood(id)", "resetExpandedNeighborhood()", "selectModule(moduleId,event)"]:
        anchor = "function " + name + " {\n"
        if anchor in source and "window.__enrichmentCamera?.newView();" not in source.split(anchor, 1)[1][:250]:
            source = source.replace(anchor, anchor + "  window.__enrichmentCamera?.newView();\n")
    source = source.replace("const duration=window.matchMedia('(prefers-reduced-motion: reduce)').matches?0:320;",
        "const duration=(document.getElementById('auto-fit')?.checked||window.matchMedia('(prefers-reduced-motion: reduce)').matches)?0:320;")
    source = source.replace("else {layoutFrame=null;svg.classList.remove('layout-moving');}",
        "else {layoutFrame=null;svg.classList.remove('layout-moving');window.__enrichmentCamera?.layoutComplete();}")
    source = source.replace("(selectedModuleId?42:26)*scale*1.08));\n    decorateLabel(label);", "(selectedModuleId?42:26)*scale*1.08));\n    decorateLabel(label,10*scale,6*scale);")
    return source


def install_viewport_fit(html):
    """Update a standalone page or its embedded evidence-view template."""
    html = html.replace('<iframe id="map-frame" title="Interactive enrichment map"', '<iframe id="map-frame" aria-label="Interactive enrichment map"')
    bundle = re.search(r'(<script id="enrichment-views" type="application/json">)(.*?)(</script>)', html, re.S)
    if bundle:
        state = json.loads(bundle[2])
        state["template"] = install_viewport_fit(state["template"])
        encoded = json.dumps(state, separators=(",", ":")).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
        return html[:bundle.start(2)] + encoded + html[bundle.end(2):]
    if 'id="network"' not in html or "function applyZoom" not in html:
        return html
    html = upgrade_layout_source(html)
    html = re.sub(r'<input\b[^>]*\bid="text-size"[^>]*>',
        lambda match: re.sub(r'\bmax="\d+"', 'max="600"', match[0]), html)
    # Match module and pathway typography in the browser and vector PDF.
    html = re.sub(r'<style id="biem-module-style">.*?</style>', '', html, flags=re.S)
    style = (Path(__file__).parent / "assets/module_style.css").read_text(encoding="utf-8")
    html = html.replace('</head>', '<style id="biem-module-style">' + style + '</style></head>')
    # Update the offline PDF renderer while retaining its embedded fonts.
    html = re.sub(r'<script>/\* MIT: export the rendered scene, not a recomputed network\. No network calls\. \*/.*?</script>',
        lambda match: '<script>' + (Path(__file__).parent / "assets/pdf_export.js").read_text(encoding="utf-8") + '</script>', html, flags=re.S)
    # Remove exactly the old camera script, leaving other scripts and data intact.
    html = re.sub(r'<script(?: id="biem-viewport-fit")?>/\* MIT: fit the active rendered diagram, with explicit manual zoom\. \*/.*?</script>', '', html, flags=re.S)
    camera = (Path(__file__).parent / "assets/viewport_fit.js").read_text(encoding="utf-8")
    return html.replace("</body>", '<script id="biem-viewport-fit">' + camera + '</script></body>')
