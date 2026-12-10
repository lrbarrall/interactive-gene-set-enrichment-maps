"""Drawing interface adapted from the user’s microglia map; GWAS semantics only."""
import json
import math
VIEW_W=2800
VIEW_H=1800
PLOT_X0=230
PLOT_X1=2570
PLOT_Y0=155
PLOT_Y1=1585

def wrap_text(text: str, width: int) -> list[str]:
    words = str(text).replace("\n", " ").split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = word if not current else f"{current} {word}"
        if len(candidate) <= width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines or [""]

def convex_hull(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    unique = sorted(set((round(x, 4), round(y, 4)) for x, y in points))
    if len(unique) <= 2:
        return unique

    def cross(o: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower: list[tuple[float, float]] = []
    for point in unique:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], point) <= 0:
            lower.pop()
        lower.append(point)

    upper: list[tuple[float, float]] = []
    for point in reversed(unique):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], point) <= 0:
            upper.pop()
        upper.append(point)
    return lower[:-1] + upper[:-1]

def padded_hull(points: list[tuple[float, float]], padding: float = 48.0) -> list[tuple[float, float]]:
    hull = convex_hull(points)
    if len(hull) < 3:
        return hull
    cx = sum(x for x, _ in hull) / len(hull)
    cy = sum(y for _, y in hull) / len(hull)
    padded = []
    for x, y in hull:
        dx = x - cx
        dy = y - cy
        distance = math.hypot(dx, dy) or 1.0
        padded.append((x + dx / distance * padding, y + dy / distance * padding))
    return padded

def estimate_label(lines: list[str], font_size: float) -> tuple[float, float]:
    width = max(len(line) for line in lines) * font_size * 0.56 + 12
    height = len(lines) * font_size * 1.18 + 8
    return width, height

def place_labels(labels: list[dict[str, object]]) -> None:
    for label in labels:
        label["cx"] = float(label["anchor_x"])
        label["cy"] = float(label["anchor_y"])

    for _ in range(260):
        for label in labels:
            label["cx"] = float(label["cx"]) + (float(label["anchor_x"]) - float(label["cx"])) * 0.012
            label["cy"] = float(label["cy"]) + (float(label["anchor_y"]) - float(label["cy"])) * 0.012

        for i, a in enumerate(labels):
            aw = float(a["width"])
            ah = float(a["height"])
            acx = float(a["cx"])
            acy = float(a["cy"])
            for b in labels[i + 1 :]:
                bw = float(b["width"])
                bh = float(b["height"])
                bcx = float(b["cx"])
                bcy = float(b["cy"])
                overlap_x = (aw + bw) / 2 + 3 - abs(acx - bcx)
                overlap_y = (ah + bh) / 2 + 2 - abs(acy - bcy)
                if overlap_x > 0 and overlap_y > 0:
                    if overlap_x < overlap_y:
                        direction = -1 if acx < bcx else 1
                        push = overlap_x * 0.50
                        acx += direction * push
                        b["cx"] = bcx - direction * push
                    else:
                        direction = -1 if acy < bcy else 1
                        push = overlap_y * 0.50
                        acy += direction * push
                        b["cy"] = bcy - direction * push
            a["cx"] = acx
            a["cy"] = acy

        for label in labels:
            w = float(label["width"])
            h = float(label["height"])
            label["cx"] = min(VIEW_W - 38 - w / 2, max(38 + w / 2, float(label["cx"])))
            label["cy"] = min(VIEW_H - 130 - h / 2, max(116 + h / 2, float(label["cy"])))

def marker_points(source_group: str, radius: float) -> str:
    if source_group == "Reactome":
        return f"0,{-radius:.2f} {radius:.2f},0 0,{radius:.2f} {-radius:.2f},0"
    if source_group == "KEGG":
        return f"0,{-radius:.2f} {radius * 0.95:.2f},{radius * 0.84:.2f} {-radius * 0.95:.2f},{radius * 0.84:.2f}"
    return ""

def fmt_points(points: list[tuple[float, float]]) -> str:
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in points)

def build_html(payload: dict[str, object]) -> str:
    payload_json = json.dumps(payload, separators=(",", ":")).replace("</", "<\\/")
    node_count = payload["meta"]["nodeCount"]  # type: ignore[index]
    edge_count = payload["meta"]["edgeCount"]  # type: ignore[index]
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>GWAS Prioritized Gene Enrichment Map</title>
  <style>
    :root {{
      color-scheme: light;
      --ink: #111827;
      --muted: #4b5563;
      --panel: #ffffff;
      --soft: #f8fafc;
      --line: #e5e7eb;
    }}

    * {{ box-sizing: border-box; }}

    body {{
      margin: 0;
      background: #f3f4f6;
      color: var(--ink);
      font-family: Helvetica, Arial, sans-serif;
    }}

    main {{
      width: min(100vw, 1760px);
      margin: 0 auto;
      padding: 18px;
    }}

    .figure-shell {{
      background: var(--panel);
      border: 1px solid #d1d5db;
      overflow: hidden;
    }}

    .topbar {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 18px;
      padding: 16px 18px 10px;
      border-bottom: 1px solid var(--line);
      flex-wrap: wrap;
    }}

    h1 {{
      margin: 0;
      font-size: clamp(18px, 1.5vw, 27px);
      line-height: 1.1;
      letter-spacing: 0;
    }}

    .subtitle {{
      margin-top: 5px;
      color: var(--muted);
      font-size: 13px;
      font-weight: 700;
      letter-spacing: 0;
    }}

    .counts {{
      display: grid;
      grid-template-columns: auto auto;
      gap: 4px 12px;
      color: var(--muted);
      font-size: 12px;
      text-align: right;
      white-space: nowrap;
    }}

    .counts strong {{ color: var(--ink); }}

    .topbar-actions {{
      display: flex;
      align-items: center;
      justify-content: flex-end;
      gap: 14px;
      flex-wrap: wrap;
    }}

    .zoom-controls {{
      display: inline-flex;
      align-items: center;
      gap: 4px;
      padding: 3px;
      border: 1px solid #d1d5db;
      background: #ffffff;
    }}

    .zoom-controls button {{
      min-width: 30px;
      height: 28px;
      border: 0;
      background: #f8fafc;
      color: #111827;
      font-size: 14px;
      font-weight: 800;
      line-height: 1;
      cursor: pointer;
    }}

    .zoom-controls button:hover {{ background: #e5e7eb; }}
    .zoom-controls button:disabled {{ color: #9ca3af; cursor: default; }}

    #zoom-value {{
      min-width: 44px;
      color: #374151;
      font-size: 12px;
      font-weight: 800;
      text-align: center;
    }}

    .network-viewport {{
      overflow: auto;
      background: #ffffff;
      border-bottom: 1px solid var(--line);
      height: min(78vh, 980px);
      min-height: 520px;
    }}

    svg {{
      display: block;
      width: 100%;
      height: auto;
      margin: 0 auto;
      background: #ffffff;
      touch-action: manipulation;
    }}

    .plot-frame {{
      fill: none;
      stroke: #e5e7eb;
      stroke-width: 1;
    }}

    .module-hull {{
      fill-opacity: 0.075;
      stroke-width: 2.2;
      stroke-opacity: 0.60;
    }}

    .edge {{
      vector-effect: non-scaling-stroke;
      stroke-linecap: round;
      transition: opacity 120ms ease, stroke-width 120ms ease;
    }}

    .reset-catcher {{
      fill: #ffffff;
      opacity: 0;
    }}

    .node-marker {{
      vector-effect: non-scaling-stroke;
      stroke-width: 2;
      cursor: pointer;
      transition: opacity 120ms ease, filter 120ms ease, stroke-width 120ms ease;
    }}

    .label-link {{
      stroke: #6b7280;
      stroke-width: 0.55;
      stroke-dasharray: 2 2;
      opacity: 0.42;
      vector-effect: non-scaling-stroke;
      pointer-events: none;
    }}

    .module-link {{
      stroke-width: 1.0;
      stroke-dasharray: 8 7;
      opacity: 0.34;
      vector-effect: non-scaling-stroke;
      pointer-events: none;
    }}

    .label-group {{
      cursor: pointer;
      transition: opacity 120ms ease, transform 160ms ease;
    }}

    .label-group rect {{
      fill: rgba(255, 255, 255, 0.88);
      stroke: rgba(31, 41, 55, 0.32);
      stroke-width: 0.7;
      vector-effect: non-scaling-stroke;
    }}

    .label-group text {{
      fill: #111827;
      font-size: 12.0px;
      font-weight: 700;
      line-height: 1;
      pointer-events: none;
    }}

    .module-label rect {{
      fill-opacity: 0.52;
      stroke-width: 1.1;
    }}

    .module-label text {{
      font-size: 19.0px;
      font-weight: 800;
    }}

    .dimmed {{ opacity: 0.13; }}
    .label-group.dimmed {{ opacity: 0.23; }}

    .edge.is-related {{
      opacity: 0.92 !important;
      stroke-width: 4.5 !important;
    }}

    .edge-gene-label {{
      opacity: 0;
      pointer-events: none;
      transition: opacity 120ms ease;
    }}

    .edge-gene-label.is-related {{
      opacity: 0.96;
    }}

    .edge-gene-label.dimmed {{
      opacity: 0;
    }}

    .edge-gene-label text {{
      fill: #111827;
      stroke: rgba(255, 255, 255, 0.96);
      stroke-width: 4.2px;
      paint-order: stroke fill;
      font-size: 12px;
      font-weight: 850;
      letter-spacing: 0;
    }}

    .module-hull.is-active {{
      fill-opacity: 0.18;
      stroke-opacity: 0.95;
      stroke-width: 5;
    }}

    .module-link.is-active {{
      opacity: 0.9;
      stroke-width: 2.2;
    }}

    .node-marker.is-active {{
      stroke-width: 3.6;
      filter: drop-shadow(0 2px 5px rgba(17, 24, 39, 0.45));
    }}

    .node-marker.is-expanded {{
      stroke-width: 4.2;
      filter: drop-shadow(0 4px 9px rgba(17, 24, 39, 0.52));
    }}

    .label-group.is-expanded rect {{
      fill: rgba(255, 255, 255, 0.98);
      stroke: #111827;
      stroke-width: 1.5;
    }}

    .label-link.is-expanded {{
      opacity: 0.75;
      stroke-width: 1.1;
    }}

    .label-group.is-active rect {{
      fill: rgba(255, 255, 255, 0.98);
      stroke: #111827;
      stroke-width: 1.35;
    }}

    .legend {{
      display: grid;
      grid-template-columns: 1.2fr 1fr 1.25fr 1.1fr;
      gap: 18px;
      padding: 8px 18px 17px;
      border-top: 1px solid var(--line);
      align-items: center;
    }}

    .legend-block {{ min-width: 0; }}

    .legend-title {{
      margin-bottom: 6px;
      color: #111827;
      font-size: 12px;
      font-weight: 800;
    }}

    .legend-row {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px 14px;
      color: #374151;
      font-size: 12px;
      font-weight: 700;
      align-items: center;
    }}

    .swatch {{
      display: inline-block;
      width: 10px;
      height: 10px;
      margin-right: 4px;
      border-radius: 50%;
      vertical-align: -1px;
      background: currentColor;
    }}

    .edge-key {{
      display: inline-flex;
      align-items: center;
      gap: 7px;
    }}

    .edge-line {{
      display: inline-block;
      width: 34px;
      height: 0;
      border-top: 3px solid currentColor;
      border-radius: 999px;
      flex: 0 0 auto;
    }}

    .collection-key {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }}

    .collection-symbol {{
      display: inline-block;
      width: 12px;
      height: 12px;
      border: 2px solid #111827;
      background: #ffffff;
      flex: 0 0 auto;
    }}

    .collection-symbol.go {{ border-radius: 50%; }}
    .collection-symbol.reactome {{ transform: rotate(45deg); }}
    .collection-symbol.kegg {{
      width: 0;
      height: 0;
      border-left: 7px solid transparent;
      border-right: 7px solid transparent;
      border-bottom: 13px solid #111827;
      border-top: 0;
      background: transparent;
    }}

    .nes-bar {{
      width: min(220px, 100%);
      height: 13px;
      border: 1px solid #cbd5e1;
      background: linear-gradient(90deg, #fff8b0, #006400);
    }}

    .nes-ticks {{
      display: flex;
      justify-content: space-between;
      width: min(220px, 100%);
      margin-top: 4px;
      color: #4b5563;
      font-size: 11px;
      font-weight: 700;
    }}

    .tooltip {{
      position: fixed;
      z-index: 30;
      max-width: min(420px, calc(100vw - 28px));
      padding: 10px 12px;
      background: #111827;
      color: #f9fafb;
      border: 1px solid rgba(255,255,255,0.2);
      box-shadow: 0 16px 35px rgba(17, 24, 39, 0.25);
      font-size: 12px;
      line-height: 1.4;
      pointer-events: none;
      opacity: 0;
      transform: translate(-9999px, -9999px);
      transition: opacity 80ms ease;
    }}

    .tooltip strong {{
      display: block;
      margin-bottom: 5px;
      color: #ffffff;
      font-size: 13px;
      line-height: 1.25;
    }}

    .tooltip .muted {{ color: #d1d5db; }}

    @media (max-width: 780px) {{
      main {{ padding: 8px; }}
      .topbar {{ display: block; }}
      .counts {{
        margin-top: 10px;
        display: flex;
        text-align: left;
        gap: 12px;
      }}
      .network-viewport {{
        height: min(72vh, 680px);
        min-height: 420px;
      }}
      .legend {{ grid-template-columns: 1fr; }}
    }}
  </style>
</head>
<body>
  <main>
    <section class="figure-shell" aria-label="Interactive GWAS enrichment network">
      <div class="topbar">
        <div>
          <h1>GO-Reactome-KEGG Cross-Pathway Enrichment Map</h1>
          <div class="subtitle">Schizophrenia | exploratory GWAS-derived ORA | 3 connected modules</div>
        </div>
        <div class="topbar-actions">
          <div class="zoom-controls" aria-label="Map zoom">
            <button type="button" id="zoom-out" aria-label="Zoom out" title="Zoom out">-</button>
            <button type="button" id="zoom-fit" aria-label="Fit whole map" title="Fit whole map">Fit</button>
            <button type="button" id="zoom-in" aria-label="Zoom in" title="Zoom in">+</button>
            <output id="zoom-value" aria-live="polite">Fit</output>
            <label class="auto-fit-control" title="Keep the active diagram fitted to the map panel"><input id="auto-fit" type="checkbox" checked> Auto-fit</label>
          </div>
          <div class="counts" aria-label="Network size">
            <span>Nodes</span><strong>{node_count}</strong>
            <span>Edges</span><strong>{edge_count}</strong>
          </div>
        </div>
      </div>
      <div class="network-viewport" id="network-viewport">
        <svg id="network" viewBox="0 0 {VIEW_W} {VIEW_H}" role="img" aria-labelledby="network-title network-desc">
          <title id="network-title">Interactive GWAS pathway network</title>
          <desc id="network-desc">A pathway enrichment network where hovering labels or markers enlarges the selected label and highlights connected edges.</desc>
        </svg>
      </div>
      <div class="legend">
        <div class="legend-block">
          <div class="legend-title">Source / ontology</div>
          <div class="legend-row">
            <span><span class="swatch" style="color:#00c8d7"></span>GO BP</span>
            <span><span class="swatch" style="color:#8b5cf6"></span>GO CC</span>
            <span><span class="swatch" style="color:#e11dff"></span>GO MF</span>
            <span><span class="swatch" style="color:#f59e0b"></span>Reactome</span>
            <span><span class="swatch" style="color:#0a6bb7"></span>KEGG</span>
          </div>
        </div>
        <div class="legend-block">
          <div class="legend-title">Unsigned −log₁₀ nominal P</div>
          <div class="nes-bar"></div>
          <div class="nes-ticks"><span>2 (P = 0.01)</span><span>6.27</span></div>
        </div>
        <div class="legend-block">
          <div class="legend-title">Overlap edge</div>
          <div class="legend-row">
            <span class="edge-key" style="color:#d1d5db"><span class="edge-line" aria-hidden="true"></span>GO-GO</span>
            <span class="edge-key" style="color:#005f73"><span class="edge-line" aria-hidden="true"></span>GO-KEGG</span>
            <span class="edge-key" style="color:#111827"><span class="edge-line" aria-hidden="true"></span>GO-Reactome</span>
            <span class="edge-key" style="color:#9b5de5"><span class="edge-line" aria-hidden="true"></span>KEGG-Reactome</span>
          </div>
        </div>
        <div class="legend-block">
          <div class="legend-title">Collection</div>
          <div class="legend-row">
            <span class="collection-key"><span class="collection-symbol go" aria-hidden="true"></span>GO</span>
            <span class="collection-key"><span class="collection-symbol reactome" aria-hidden="true"></span>Reactome</span>
            <span class="collection-key"><span class="collection-symbol kegg" aria-hidden="true"></span>KEGG</span>
          </div>
        </div>
      </div>
    </section>
  </main>
  <div id="tooltip" class="tooltip" role="tooltip"></div>
  <script id="figure-data" type="application/json">{payload_json}</script>
  <script>
    const payload = JSON.parse(document.getElementById("figure-data").textContent);
    const svg = document.getElementById("network");
    const viewport = document.getElementById("network-viewport");
    const zoomOutButton = document.getElementById("zoom-out");
    const zoomFitButton = document.getElementById("zoom-fit");
    const zoomInButton = document.getElementById("zoom-in");
    const zoomValue = document.getElementById("zoom-value");
    const tooltip = document.getElementById("tooltip");
    const NS = "http://www.w3.org/2000/svg";
    const viewBoxWidth = {VIEW_W};
    const viewBoxHeight = {VIEW_H};
    const zoomLevels = [1, 1.25, 1.6, 2, 2.6, 3.3, 4.2];
    let zoomIndex = 0;
    const nodeById = new Map(payload.nodes.map((node) => [node.id, node]));
    const moduleById = new Map(payload.modules.map((module) => [String(module.module), module]));
    const relatedEdges = new Map();
    const nodesByModule = new Map();
    const nodePositions = new Map(payload.nodes.map((node) => [node.id, {{
      x: node.px,
      y: node.py,
      labelX: node.label_x,
      labelY: node.label_y,
      nodeScale: 1,
      labelScale: 1
    }}]));
    const markerElements = new Map();
    const labelElements = new Map();
    const labelLinkElements = new Map();
    let expandedPathwayId = null;
    let suppressHover = false;
    const plotBounds = {{
      x0: {PLOT_X0 + 70},
      x1: {PLOT_X1 - 70},
      y0: {PLOT_Y0 + 80},
      y1: {PLOT_Y1 - 95}
    }};

    for (const node of payload.nodes) {{
      relatedEdges.set(node.id, []);
      const moduleKey = String(node.module);
      if (!nodesByModule.has(moduleKey)) nodesByModule.set(moduleKey, []);
      nodesByModule.get(moduleKey).push(node);
    }}
    for (const edge of payload.edges) {{
      if (relatedEdges.has(edge.source)) relatedEdges.get(edge.source).push(edge);
      if (relatedEdges.has(edge.target)) relatedEdges.get(edge.target).push(edge);
    }}

    function el(name, attrs = {{}}, parent = svg) {{
      const element = document.createElementNS(NS, name);
      for (const [key, value] of Object.entries(attrs)) {{
        element.setAttribute(key, value);
      }}
      parent.appendChild(element);
      return element;
    }}

    function fmt(value, digits = 3) {{
      if (value === null || value === undefined || Number.isNaN(Number(value))) return "NA";
      const number = Number(value);
      if (Math.abs(number) > 0 && Math.abs(number) < 0.001) return number.toExponential(2);
      return number.toFixed(digits).replace(/0+$/, "").replace(/\\.$/, "");
    }}

    function applyZoom(keepCenter = true) {{
      const oldScrollWidth = viewport.scrollWidth || viewport.clientWidth;
      const oldScrollHeight = viewport.scrollHeight || viewport.clientHeight;
      const centerX = keepCenter ? (viewport.scrollLeft + viewport.clientWidth / 2) / oldScrollWidth : 0.5;
      const centerY = keepCenter ? (viewport.scrollTop + viewport.clientHeight / 2) / oldScrollHeight : 0.5;
      const box=svg.viewBox.baseVal;
      const cameraWidth=box.width||viewBoxWidth,cameraHeight=box.height||viewBoxHeight;
      if(document.getElementById('auto-fit')?.checked)zoomIndex=0;
      const fitScale = Math.min(Math.max(1,viewport.clientWidth)/cameraWidth,Math.max(1,viewport.clientHeight)/cameraHeight);
      const zoom = zoomLevels[zoomIndex];
      const displayWidth = Math.max(1, Math.floor(cameraWidth * fitScale * zoom+1e-7));
      const displayHeight = Math.max(1, Math.floor(cameraHeight * fitScale * zoom+1e-7));
      svg.style.width = `${{displayWidth}}px`;
      svg.style.height = `${{displayHeight}}px`;
      zoomValue.textContent = zoomIndex === 0 ? "Fit" : `${{Math.round(zoom * 100)}}%`;
      zoomOutButton.disabled = zoomIndex === 0;
      zoomInButton.disabled = zoomIndex === zoomLevels.length - 1;
      requestAnimationFrame(() => {{
        viewport.scrollLeft = zoomIndex===0?0:viewport.scrollWidth * centerX - viewport.clientWidth / 2;
        viewport.scrollTop = zoomIndex===0?0:viewport.scrollHeight * centerY - viewport.clientHeight / 2;
      }});
    }}

    zoomOutButton.addEventListener("click", () => {{
      document.getElementById('auto-fit').checked=false;
      zoomIndex = Math.max(0, zoomIndex - 1);
      if(zoomIndex===0)document.getElementById('auto-fit').checked=true;
      applyZoom(true);
    }});
    zoomInButton.addEventListener("click", () => {{
      document.getElementById('auto-fit').checked=false;
      zoomIndex = Math.min(zoomLevels.length - 1, zoomIndex + 1);
      applyZoom(true);
    }});
    zoomFitButton.addEventListener("click", () => {{
      document.getElementById('auto-fit').checked=true;
      zoomIndex = 0;
      if(window.__enrichmentCamera)window.__enrichmentCamera.fit();else applyZoom(false);
    }});

    function setLabelTransform(group, active = false, activeScale = 2.15) {{
      const x = Number(group.dataset.x);
      const y = Number(group.dataset.y);
      const scale = active ? activeScale : 1;
      group.setAttribute("transform", `translate(${{x}},${{y}}) scale(${{scale}})`);
    }}

    function clamp(value, min, max) {{
      return Math.max(min, Math.min(max, value));
    }}

    function edgeLabelTransform(edge) {{
      const source = nodePositions.get(edge.source);
      const target = nodePositions.get(edge.target);
      const x1 = source ? source.x : edge.x1;
      const y1 = source ? source.y : edge.y1;
      const x2 = target ? target.x : edge.x2;
      const y2 = target ? target.y : edge.y2;
      const dx = x2 - x1;
      const dy = y2 - y1;
      let angle = Math.atan2(dy, dx) * 180 / Math.PI;
      if (angle > 90 || angle < -90) angle += 180;
      return `translate(${{(x1 + x2) / 2}},${{(y1 + y2) / 2}}) rotate(${{angle}})`;
    }}

    function setMarkerPosition(node, layout) {{
      const marker = markerElements.get(node.id);
      if (!marker) return;
      const iconScale=layout.nodeScale*(Number(document.getElementById('text-size')?.value||100)/100);
      if (marker.tagName.toLowerCase() === "circle") {{
        marker.setAttribute("cx", layout.x);
        marker.setAttribute("cy", layout.y);
        marker.setAttribute("r", node.radius * iconScale);
      }} else {{
        marker.setAttribute("transform", `translate(${{layout.x}},${{layout.y}}) scale(${{iconScale}})`);
      }}
    }}

    function setLabelPosition(node, layout) {{
      const label = labelElements.get(node.id);
      if (!label) return;
      label.dataset.x = layout.labelX;
      label.dataset.y = layout.labelY;
      setLabelTransform(label, true, layout.labelScale);
      const link = labelLinkElements.get(node.id);
      if (link) {{
        link.setAttribute("x1", layout.x);
        link.setAttribute("y1", layout.y);
        link.setAttribute("x2", layout.labelX);
        link.setAttribute("y2", layout.labelY + node.label_height * layout.labelScale / 2);
      }}
    }}

    function updateEdgePosition(edge) {{
      const source = nodePositions.get(edge.source);
      const target = nodePositions.get(edge.target);
      const line = edgeElements.get(edge);
      if (line && source && target) {{
        line.setAttribute("x1", source.x);
        line.setAttribute("y1", source.y);
        line.setAttribute("x2", target.x);
        line.setAttribute("y2", target.y);
      }}
      const geneLabel = edgeLabelElements.get(edge);
      if (geneLabel) geneLabel.setAttribute("transform", edgeLabelTransform(edge));
    }}

    function applyNodeLayout(id, layout) {{
      const node = nodeById.get(id);
      if (!node) return;
      nodePositions.set(id, layout);
      setMarkerPosition(node, layout);
      setLabelPosition(node, layout);
    }}

    function restoreOriginalPositions() {{
      for (const node of payload.nodes) {{
        const layout = {{
          x: node.px,
          y: node.py,
          labelX: node.label_x,
          labelY: node.label_y,
          nodeScale: 1,
          labelScale: 1
        }};
        nodePositions.set(node.id, layout);
        setMarkerPosition(node, layout);
        const label = labelElements.get(node.id);
        if (label) {{
          label.dataset.x = node.label_x;
          label.dataset.y = node.label_y;
          setLabelTransform(label, false);
        }}
        const link = labelLinkElements.get(node.id);
        if (link) {{
          link.setAttribute("x1", node.px);
          link.setAttribute("y1", node.py);
          link.setAttribute("x2", node.label_x);
          link.setAttribute("y2", node.label_y + node.label_height / 2);
        }}
      }}
      for (const edge of payload.edges) updateEdgePosition(edge);
    }}

    function initialExpandedLayout(centerNode, related) {{
      const neighborIds = Array.from(new Set(
        related.flatMap((edge) => [edge.source, edge.target]).filter((id) => id !== centerNode.id)
      ));
      const count = neighborIds.length;
      const rx = Math.min((plotBounds.x1 - plotBounds.x0) * 0.42, Math.max(330, 260 + count * 28));
      const ry = Math.min((plotBounds.y1 - plotBounds.y0) * 0.36, Math.max(220, 170 + count * 18));
      const centerX = clamp(centerNode.px, plotBounds.x0 + rx, plotBounds.x1 - rx);
      const centerY = clamp(centerNode.py, plotBounds.y0 + ry, plotBounds.y1 - ry);
      const layouts = new Map();
      layouts.set(centerNode.id, {{
        x: centerX,
        y: centerY,
        labelX: clamp(centerX + 34, plotBounds.x0, plotBounds.x1 - centerNode.label_width * 2.25),
        labelY: clamp(centerY - centerNode.label_height * 2.25 - 42, plotBounds.y0, plotBounds.y1 - centerNode.label_height * 2.25),
        nodeScale: 2.0,
        labelScale: 2.25
      }});

      const sorted = neighborIds
        .map((id) => {{
          const node = nodeById.get(id);
          return {{
            id,
            angle: Math.atan2((node ? node.py : centerNode.py) - centerNode.py, (node ? node.px : centerNode.px) - centerNode.px)
          }};
        }})
        .sort((a, b) => a.angle - b.angle);
      const startAngle = sorted.length ? sorted[0].angle : -Math.PI;
      sorted.forEach((entry, index) => {{
        const node = nodeById.get(entry.id);
        if (!node) return;
        const angle = count === 1 ? entry.angle : startAngle + index * (Math.PI * 2 / count);
        const x = clamp(centerX + Math.cos(angle) * rx, plotBounds.x0 + 28, plotBounds.x1 - 28);
        const y = clamp(centerY + Math.sin(angle) * ry, plotBounds.y0 + 28, plotBounds.y1 - 28);
        const labelScale = 1.42;
        const side = Math.cos(angle);
        const vertical = Math.sin(angle);
        let labelX = x + Math.cos(angle) * 74;
        let labelY = y + Math.sin(angle) * 58 - node.label_height * labelScale / 2;
        if (side < -0.25) labelX -= node.label_width * labelScale;
        else if (Math.abs(side) <= 0.25) labelX -= node.label_width * labelScale / 2;
        if (vertical < -0.45) labelY -= node.label_height * labelScale * 0.15;
        if (vertical > 0.45) labelY += node.label_height * labelScale * 0.15;
        layouts.set(node.id, {{
          x,
          y,
          labelX,
          labelY,
          nodeScale: 1.62,
          labelScale
        }});
      }});
      return layouts;
    }}

    function repelExpandedLabels(layouts) {{
      const ids = Array.from(layouts.keys());
      for (let iteration = 0; iteration < 75; iteration += 1) {{
        for (let i = 0; i < ids.length; i += 1) {{
          for (let j = i + 1; j < ids.length; j += 1) {{
            const aId = ids[i];
            const bId = ids[j];
            const aNode = nodeById.get(aId);
            const bNode = nodeById.get(bId);
            const a = layouts.get(aId);
            const b = layouts.get(bId);
            if (!aNode || !bNode || !a || !b) continue;
            const aw = aNode.label_width * a.labelScale;
            const ah = aNode.label_height * a.labelScale;
            const bw = bNode.label_width * b.labelScale;
            const bh = bNode.label_height * b.labelScale;
            const acx = a.labelX + aw / 2;
            const acy = a.labelY + ah / 2;
            const bcx = b.labelX + bw / 2;
            const bcy = b.labelY + bh / 2;
            const overlapX = (aw + bw) / 2 + 20 - Math.abs(acx - bcx);
            const overlapY = (ah + bh) / 2 + 14 - Math.abs(acy - bcy);
            if (overlapX > 0 && overlapY > 0) {{
              const signX = acx <= bcx ? -1 : 1;
              const signY = acy <= bcy ? -1 : 1;
              if (overlapX < overlapY) {{
                a.labelX += signX * overlapX * 0.56;
                b.labelX -= signX * overlapX * 0.56;
              }} else {{
                a.labelY += signY * overlapY * 0.56;
                b.labelY -= signY * overlapY * 0.56;
              }}
            }}
          }}
        }}
        for (const id of ids) {{
          const node = nodeById.get(id);
          const layout = layouts.get(id);
          if (!node || !layout) continue;
          const width = node.label_width * layout.labelScale;
          const height = node.label_height * layout.labelScale;
          layout.labelX = clamp(layout.labelX, plotBounds.x0, plotBounds.x1 - width);
          layout.labelY = clamp(layout.labelY, plotBounds.y0, plotBounds.y1 - height);
        }}
      }}
      return layouts;
    }}

    function buildExpandedLayout(id) {{
      const centerNode = nodeById.get(id);
      if (!centerNode) return new Map();
      return repelExpandedLabels(initialExpandedLayout(centerNode, relatedEdges.get(id) || []));
    }}

    function addTextLines(group, lines, fontSize) {{
      const text = el("text", {{ x: 0, y: 0 }}, group);
      lines.forEach((line, index) => {{
        const span = el("tspan", {{ x: 0, dy: index === 0 ? 0 : fontSize * 1.08 }}, text);
        span.textContent = line;
      }});
      return text;
    }}

    function decorateLabel(group, padX = 4.5, padY = 3.2) {{
      const text = group.querySelector("text");
      const box = text.getBBox();
      const rect = group.querySelector("rect");
      rect.setAttribute("x", box.x - padX);
      rect.setAttribute("y", box.y - padY);
      rect.setAttribute("width", box.width + padX * 2);
      rect.setAttribute("height", box.height + padY * 2);
      rect.setAttribute("rx", 2.2);
      rect.setAttribute("ry", 2.2);
    }}

    const hullLayer = el("g", {{ class: "hulls" }});
    const edgeLayer = el("g", {{ class: "edges" }});
    const edgeLabelLayer = el("g", {{ class: "edge-gene-labels" }});
    const linkLayer = el("g", {{ class: "label-links" }});
    const nodeLayer = el("g", {{ class: "nodes" }});
    const labelLayer = el("g", {{ class: "labels" }});
    const moduleLinkLayer = el("g", {{ class: "module-links" }});
    const moduleLabelLayer = el("g", {{ class: "module-labels" }});

    el("rect", {{
      class: "reset-catcher",
      x: 0,
      y: 0,
      width: {VIEW_W},
      height: {VIEW_H},
      "pointer-events": "all"
    }}, hullLayer);

    el("rect", {{
      class: "plot-frame",
      x: {PLOT_X0 - 20},
      y: {PLOT_Y0 - 30},
      width: {PLOT_X1 - PLOT_X0 + 40},
      height: {PLOT_Y1 - PLOT_Y0 + 60}
    }}, hullLayer);

    for (const hull of payload.modulePolygons) {{
      el("polygon", {{
        class: "module-hull",
        points: hull.points,
        fill: hull.color,
        stroke: hull.color,
        "data-module": hull.module
      }}, hullLayer);
    }}

    const edgeElements = new Map();
    const edgeLabelElements = new Map();
    payload.edges.forEach((edge, index) => {{
      const line = el("line", {{
        class: "edge",
        x1: edge.x1,
        y1: edge.y1,
        x2: edge.x2,
        y2: edge.y2,
        stroke: edge.stroke,
        "stroke-width": edge.width,
        opacity: edge.opacity,
        "data-source": edge.source,
        "data-target": edge.target,
        "data-index": index
      }}, edgeLayer);
      edgeElements.set(edge, line);

      if (edge.gene_label) {{
        const dx = edge.x2 - edge.x1;
        const dy = edge.y2 - edge.y1;
        let angle = Math.atan2(dy, dx) * 180 / Math.PI;
        if (angle > 90 || angle < -90) angle += 180;
        const group = el("g", {{
          class: "edge-gene-label",
          transform: edgeLabelTransform(edge),
          "data-source": edge.source,
          "data-target": edge.target,
          "data-index": index
        }}, edgeLabelLayer);
        const text = el("text", {{
          x: 0,
          y: -6,
          "text-anchor": "middle"
        }}, group);
        text.textContent = edge.gene_label;
        edgeLabelElements.set(edge, group);
      }}
    }});

    for (const node of payload.nodes) {{
      const labelLink = el("line", {{
        class: "label-link",
        x1: node.px,
        y1: node.py,
        x2: node.label_x,
        y2: node.label_y + node.label_height / 2,
        "data-id": node.id
      }}, linkLayer);
      labelLinkElements.set(node.id, labelLink);

      let marker;
      if (node.source_group === "GO" || node.source_group === "Other") {{
        marker = el("circle", {{
          class: "node-marker",
          cx: node.px,
          cy: node.py,
          r: node.radius,
          fill: node.fill,
          stroke: node.stroke,
          "data-module": node.module,
          "data-id": node.id
        }}, nodeLayer);
      }} else {{
        marker = el("polygon", {{
          class: "node-marker",
          points: node.marker_points,
          fill: node.fill,
          stroke: node.stroke,
          transform: `translate(${{node.px}},${{node.py}})`,
          "data-module": node.module,
          "data-id": node.id
        }}, nodeLayer);
      }}
      markerElements.set(node.id, marker);
      marker.addEventListener("pointerenter", (event) => focusNode(node.id, event));
      marker.addEventListener("pointermove", moveTooltip);
      marker.addEventListener("pointerleave", clearFocus);
      marker.addEventListener("click", (event) => handlePathwayClick(node.id, event));

      const label = el("g", {{
        class: "label-group",
        "data-id": node.id,
        "data-module": node.module,
        "data-x": node.label_x,
        "data-y": node.label_y
      }}, labelLayer);
      el("rect", {{}}, label);
      addTextLines(label, node.label_lines, 9.0);
      setLabelTransform(label, false);
      labelElements.set(node.id, label);
      label.addEventListener("pointerenter", (event) => focusNode(node.id, event));
      label.addEventListener("pointermove", moveTooltip);
      label.addEventListener("pointerleave", clearFocus);
      label.addEventListener("click", (event) => handlePathwayClick(node.id, event));
    }}

    for (const module of payload.modules) {{
      el("line", {{
        class: "module-link",
        x1: module.leader_x1,
        y1: module.leader_y1,
        x2: module.leader_x2,
        y2: module.leader_y2,
        stroke: module.color,
        "data-module": module.module
      }}, moduleLinkLayer);

      const group = el("g", {{
        class: "label-group module-label",
        "data-module": module.module,
        "data-x": module.px,
        "data-y": module.py
      }}, moduleLabelLayer);
      el("rect", {{ fill: module.color, stroke: module.color }}, group);
      addTextLines(group, module.label_lines, 19.0);
      setLabelTransform(group, false);
      group.addEventListener("pointerenter", (event) => focusModule(module.module, event));
      group.addEventListener("pointermove", moveTooltip);
      group.addEventListener("pointerleave", clearFocus);
    }}

    document.querySelectorAll(".label-group").forEach((label) => decorateLabel(label));

    function handlePathwayClick(id, event) {{
      event.stopPropagation();
      if (expandedPathwayId) {{
        suppressHover = true;
        resetExpandedNeighborhood();
        setTimeout(clearFocus, 0);
        setTimeout(clearFocus, 200);
        return;
      }}
      expandNeighborhood(id, event);
    }}

    function handleBackgroundClick() {{
      if (expandedPathwayId) {{
        suppressHover = false;
        resetExpandedNeighborhood();
      }} else if (suppressHover) {{
        suppressHover = false;
        clearFocus();
      }}
    }}

    function expandNeighborhood(id, event) {{
      const node = nodeById.get(id);
      if (!node) return;
      suppressHover = false;
      expandedPathwayId = id;
      const related = relatedEdges.get(id) || [];
      const activeIds = new Set([id]);
      related.forEach((edge) => {{
        activeIds.add(edge.source);
        activeIds.add(edge.target);
      }});

      const layout = buildExpandedLayout(id);
      for (const [nodeId, position] of layout.entries()) applyNodeLayout(nodeId, position);
      for (const edge of payload.edges) updateEdgePosition(edge);

      svg.querySelectorAll(".node-marker,.edge,.edge-gene-label,.label-group,.label-link,.module-hull,.module-link").forEach((item) => {{
        item.classList.add("dimmed");
        item.classList.remove("is-active", "is-related", "is-expanded");
      }});

      for (const nodeId of activeIds) {{
        const member = nodeById.get(nodeId);
        if (!member) continue;
        const marker = markerElements.get(nodeId);
        const label = labelElements.get(nodeId);
        const link = labelLinkElements.get(nodeId);
        if (marker) {{
          marker.classList.remove("dimmed");
          marker.classList.add("is-active", "is-expanded");
          nodeLayer.appendChild(marker);
        }}
        if (label) {{
          label.classList.remove("dimmed");
          label.classList.add("is-active", "is-expanded");
          labelLayer.appendChild(label);
        }}
        if (link) {{
          link.classList.remove("dimmed");
          link.classList.add("is-expanded");
        }}
      }}

      for (const edge of related) {{
        const line = edgeElements.get(edge);
        if (line) {{
          line.classList.remove("dimmed");
          line.classList.add("is-related");
          edgeLayer.appendChild(line);
        }}
        const geneLabel = edgeLabelElements.get(edge);
        if (geneLabel) {{
          geneLabel.classList.remove("dimmed");
          geneLabel.classList.add("is-related");
          edgeLabelLayer.appendChild(geneLabel);
        }}
      }}

      tooltip.textContent = "";
      tooltip.style.opacity = 1;
      moveTooltip(event);
      centerExpandedView(layout);
    }}

    function centerExpandedView(layout) {{
      const points = Array.from(layout.values());
      if (!points.length) return;
      const minX = Math.min(...points.map((point) => point.x));
      const maxX = Math.max(...points.map((point) => point.x));
      const minY = Math.min(...points.map((point) => point.y));
      const maxY = Math.max(...points.map((point) => point.y));
      const centerX = (minX + maxX) / 2;
      const centerY = (minY + maxY) / 2;
      requestAnimationFrame(() => {{
        const scale = svg.clientWidth / viewBoxWidth || 1;
        viewport.scrollLeft = centerX * scale - viewport.clientWidth / 2;
        viewport.scrollTop = centerY * scale - viewport.clientHeight / 2;
      }});
    }}

    function resetExpandedNeighborhood() {{
      if (!expandedPathwayId) return;
      expandedPathwayId = null;
      restoreOriginalPositions();
      clearFocus();
    }}

    svg.addEventListener("click", handleBackgroundClick);

    function focusNode(id, event) {{
      if (expandedPathwayId || suppressHover) return;
      const node = nodeById.get(id);
      if (!node) return;
      svg.querySelectorAll(".node-marker,.edge,.edge-gene-label,.label-group,.label-link").forEach((item) => {{
        item.classList.add("dimmed");
        item.classList.remove("is-active", "is-related");
      }});
      svg.querySelectorAll(`[data-id="${{CSS.escape(id)}}"]`).forEach((item) => {{
        item.classList.remove("dimmed");
        item.classList.add("is-active");
      }});
      const label = svg.querySelector(`.label-group[data-id="${{CSS.escape(id)}}"]`);
      if (label) {{
        setLabelTransform(label, true);
        labelLayer.appendChild(label);
      }}
      const marker = svg.querySelector(`.node-marker[data-id="${{CSS.escape(id)}}"]`);
      if (marker) nodeLayer.appendChild(marker);

      const neighbors = new Set([id]);
      for (const edge of relatedEdges.get(id) || []) {{
        neighbors.add(edge.source);
        neighbors.add(edge.target);
        const line = edgeElements.get(edge);
        if (line) {{
          line.classList.remove("dimmed");
          line.classList.add("is-related");
          edgeLayer.appendChild(line);
        }}
        const geneLabel = edgeLabelElements.get(edge);
        if (geneLabel) {{
          geneLabel.classList.remove("dimmed");
          geneLabel.classList.add("is-related");
          edgeLabelLayer.appendChild(geneLabel);
        }}
      }}
      for (const neighborId of neighbors) {{
        svg.querySelectorAll(`[data-id="${{CSS.escape(neighborId)}}"]`).forEach((item) => {{
          item.classList.remove("dimmed");
        }});
      }}

      const module = payload.modules.find((item) => item.module === node.module);
      const coreGenes = String(node.core_genes || "").split(";").filter(Boolean);
      const visibleGenes = coreGenes.join(", ");
      tooltip.textContent = "";
      tooltip.style.opacity = 1;
      moveTooltip(event);
    }}

    function focusModule(moduleId, event) {{
      if (expandedPathwayId || suppressHover) return;
      const moduleKey = String(moduleId);
      const module = moduleById.get(moduleKey);
      const members = nodesByModule.get(moduleKey) || [];
      const memberIds = new Set(members.map((node) => node.id));
      const internalEdges = payload.edges.filter((edge) => memberIds.has(edge.source) && memberIds.has(edge.target));

      svg.querySelectorAll(".node-marker,.edge,.edge-gene-label,.label-group,.label-link,.module-hull,.module-link").forEach((item) => {{
        item.classList.add("dimmed");
        item.classList.remove("is-active", "is-related");
      }});

      const activeModuleLabel = svg.querySelector(`.module-label[data-module="${{CSS.escape(moduleKey)}}"]`);
      if (activeModuleLabel) {{
        activeModuleLabel.classList.remove("dimmed");
        activeModuleLabel.classList.add("is-active");
        setLabelTransform(activeModuleLabel, true, 1.35);
        moduleLabelLayer.appendChild(activeModuleLabel);
      }}

      const activeHull = svg.querySelector(`.module-hull[data-module="${{CSS.escape(moduleKey)}}"]`);
      if (activeHull) {{
        activeHull.classList.remove("dimmed");
        activeHull.classList.add("is-active");
      }}
      const activeModuleLink = svg.querySelector(`.module-link[data-module="${{CSS.escape(moduleKey)}}"]`);
      if (activeModuleLink) {{
        activeModuleLink.classList.remove("dimmed");
        activeModuleLink.classList.add("is-active");
      }}

      for (const node of members) {{
        svg.querySelectorAll(`[data-id="${{CSS.escape(node.id)}}"]`).forEach((item) => {{
          item.classList.remove("dimmed");
          item.classList.add("is-active");
        }});
      }}

      for (const edge of internalEdges) {{
        const line = edgeElements.get(edge);
        if (line) {{
          line.classList.remove("dimmed");
          line.classList.add("is-related");
          edgeLayer.appendChild(line);
        }}
      }}

      const sourceCounts = members.reduce((acc, node) => {{
        acc[node.source_detail] = (acc[node.source_detail] || 0) + 1;
        return acc;
      }}, {{}});
      const sourceSummary = Object.entries(sourceCounts)
        .sort((a, b) => a[0].localeCompare(b[0]))
        .map(([source, count]) => `${{source}} ${{count}}`)
        .join(" | ");

      tooltip.textContent = "";
      tooltip.style.opacity = 1;
      moveTooltip(event);
    }}

    function moveTooltip(event) {{
      if (!event) return;
      const margin = 14;
      const box = tooltip.getBoundingClientRect();
      let x = event.clientX + 16;
      let y = event.clientY + 16;
      if (x + box.width + margin > window.innerWidth) x = event.clientX - box.width - 16;
      if (y + box.height + margin > window.innerHeight) y = event.clientY - box.height - 16;
      tooltip.style.transform = `translate(${{Math.max(margin, x)}}px, ${{Math.max(margin, y)}}px)`;
    }}

    function clearFocus() {{
      if (expandedPathwayId) return;
      tooltip.style.opacity = 0;
      tooltip.style.transform = "translate(-9999px, -9999px)";
      svg.querySelectorAll(".dimmed,.is-active,.is-related,.is-expanded").forEach((item) => {{
        item.classList.remove("dimmed", "is-active", "is-related", "is-expanded");
      }});
      svg.querySelectorAll(".label-group").forEach((label) => setLabelTransform(label, false));
    }}

    window.__gwasMap = {{ focusNode, focusModule, clearFocus, expandNeighborhood, resetExpandedNeighborhood }};

    applyZoom(false);
  </script>
</body>
</html>
"""
