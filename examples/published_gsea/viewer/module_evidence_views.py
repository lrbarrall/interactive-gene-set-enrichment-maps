"""Install the atlas evidence table and its TSV download."""
from pathlib import Path


def install_other_tab(page):
    if 'id="view-other"' not in page:page=page.replace('<button id="view-context" aria-pressed="false">Exploratory context</button>','<button id="view-context" aria-pressed="false">Exploratory context</button><button id="view-other" aria-pressed="false" title="Corrected pathways outside displayed modules; absence of links does not establish statistical independence.">Other significant pathways</button>',1)
    if 'id="other-pathways"' not in page:page=page.replace('</iframe>','</iframe><section id="other-pathways" hidden style="padding:20px;overflow-x:auto"></section>',1)
    start=page.index('    function setView(key)');end=page.index('    window.addEventListener(\'message\'',start)
    source=Path(__file__).with_suffix('.js').read_text()
    page=page[:start]+source+'\n'+page[end:]
    if 'sobp-other-table-style' not in page:page=page.replace('</head>','<style id="sobp-other-table-style">#other-pathways table{border-collapse:collapse;width:100%;font-size:14px}#other-pathways th,#other-pathways td{padding:9px;border:1px solid #d4dde5;text-align:left;vertical-align:top}#other-pathways th{background:#eef7fa}#other-pathways input{padding:8px;min-width:260px;margin:8px 12px 15px 0}#other-pathways details{max-width:420px;overflow-wrap:anywhere}#map-frame[hidden],#other-pathways[hidden]{display:none!important}</style></head>',1)
    if 'sobp-other-tab-layout' not in page:
        css='<style id="sobp-other-tab-layout">.evidence-bar{grid-template-columns:max-content max-content max-content max-content 1fr minmax(180px,320px)}.evidence-bar #view-other{grid-column:4;grid-row:1}.evidence-bar .school-brand{grid-column:6}@media(max-width:1100px){.evidence-bar{grid-template-columns:minmax(0,1fr) minmax(150px,240px)}.evidence-bar .school-brand{grid-column:2;grid-row:1}.evidence-bar #view-fdr{grid-column:1;grid-row:2}.evidence-bar #view-context{grid-column:2;grid-row:2}.evidence-bar #view-other{grid-column:1/-1;grid-row:3}.evidence-bar #view-status{grid-column:1/-1;grid-row:4}.evidence-bar button{max-width:100%}}</style>'
        page=page.replace('</head>',css+'</head>',1)
    page=page.replace("setView(location.hash==='#context'?'context':bundle.default_view)","setView(['context','other'].includes(location.hash.slice(1))?location.hash.slice(1):bundle.default_view)")
    return page
