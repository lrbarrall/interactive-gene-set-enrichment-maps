"""Display-only module isolation and text scaling for the accepted GWAS viewer."""
from pathlib import Path

ROOT=Path(__file__).resolve().parent

def enhance_viewer(html):
    html=html.replace('<span>Nodes</span><strong>', '<span>Nodes</span><strong id="node-count">',1)
    html=html.replace('<span>Edges</span><strong>', '<span>Edges</span><strong id="edge-count">',1)
    start=html.index('// Shared genes remain in the details table;')
    end=html.index('window.__gwasMap=',start)
    end=html.index(';',end)+1
    html=html[:start]+(ROOT/'assets/gwas_module_text_interactions.js').read_text(encoding='utf-8')+'\nrestoreOriginalPositions();\n'+html[end:]
    anchor='      for (const edge of payload.edges) updateEdgePosition(edge);\n    }'
    assert anchor in html
    html=html.replace(anchor,'      restoreOverviewLabels();\n'+anchor,1)
    control='''<label for="text-size">Increase text <input id="text-size" type="range" min="100" max="600" step="10" value="100" title="Enlarge labels and pathway icons together from 100% to 600%"><output id="text-size-value" for="text-size">100%</output></label>
        '''
    html=html.replace('<button id="restore-overview"',control+'<button id="restore-overview"',1)
    html=html.replace('Labels stay outside the circle; hover enlarges a pathway and highlights its links. Reset restores the modules.',
        'Labels stay outside the circle; hover enlarges a pathway and highlights its links. Click a module title to open only that module and its internal connections. Use Increase text for larger labels.')
    html=html.replace('<span id="search-status" role="status"></span></div>',
        '<span id="search-status" role="status"></span></div><div id="search-results" class="search-results"></div>')
    html=html.replace('Select a pathway to inspect its evidence and exact shared genes.',
        'Select a pathway or module to inspect its evidence and exact shared genes.')
    css='''
      .label-group:not(.module-label) text {font-size:calc(20px * var(--map-text-scale,1));}
      .module-label text {font-size:calc(32px * var(--map-text-scale,1));}
      .edge-gene-label text {font-size:calc(15px * var(--map-text-scale,1));fill:#111827;stroke:white;stroke-width:4;paint-order:stroke fill;font-weight:700;}
      #text-size-value {min-width:38px;font-size:12px;font-weight:400;}
      .search-results {display:flex;flex-wrap:wrap;gap:6px;max-height:150px;overflow:auto;}
      .search-results button {font:inherit;font-size:12px;margin-top:6px;background:white;border:1px solid #cbd5e1;padding:5px 8px;cursor:pointer;color:#0e7490;}
      .module-hull {cursor:default;}
      .network-viewport.module-viewport {display:flex;}
      .module-viewport #network {margin:auto;flex:none;}
      .module-selection .node-marker:not(.is-module-member),
      .module-selection .label-group[data-id]:not(.is-module-member),
      .module-selection .label-link:not(.is-module-member),
      .module-selection .module-label:not(.is-selected),
      .module-selection .module-hull:not(.is-selected),
      .module-selection .module-link,.module-selection .plot-frame {display:none;}
      .module-selection .label-group:not(.module-label) text {font-size:calc(32px * var(--map-text-scale,1));}
      .module-selection .module-label text {font-size:calc(42px * var(--map-text-scale,1));}
      .module-selection .edge:not(.is-related),.module-selection .edge-gene-label:not(.is-related) {display:none !important;}
      .module-selection .module-label.is-selected rect {fill-opacity:.9;stroke:#0e7490;stroke-width:3;}
      .module-selection .label-group.is-module-member rect {fill:rgba(255,255,255,.98);stroke:#475569;stroke-width:1.2;}
      .module-selection .node-marker.is-module-member {stroke-width:3;filter:none;}
      .module-selection .module-hull.is-selected {fill-opacity:.18;stroke-opacity:1;stroke-width:4;}
      .module-selection .label-link.is-module-member {opacity:.8;}
      .focus-layout .plot-frame {visibility:hidden;}
      button:focus-visible,input:focus-visible {outline:2px solid #0e7490;outline-offset:3px;}
      @media(max-width:780px){.search input{min-width:0;width:100%;}.search label{width:100%;}.focus-toolbar{align-items:flex-start;}}
    '''
    html=html.replace('</style>',css+'\n</style>')
    # Viewport fitting uses the current SVG viewBox for every layout.
    assert html.count('id="text-size"')==1
    assert 'node.nes' not in html and 'node.direction' not in html
    return html
