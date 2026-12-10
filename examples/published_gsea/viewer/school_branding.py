"""Embed the supplied UTHealth mark in HTML headers only, never map exports."""
import base64,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
ALT='UTHealth Houston'
def image_uri():return 'data:image/png;base64,'+base64.b64encode((ROOT/'assets/school_logo.png').read_bytes()).decode()
def brand_template(template):
    # Replace either earlier branding version without touching the graph payload.
    template=re.sub(r'<style id="school-brand-style-v[12]">.*?</style>','',template,flags=re.S)
    template=re.sub(r'<div class="school-brand"><img id="school-logo"[^>]*></div>','',template)
    # Restore the original unbranded PDF header from the prior branded revision.
    start="const schoolLogo=document.getElementById('school-logo');"
    end='const title=doc.splitTextToSize(snapshot.state.title,width-margin*2-logoWidth-20);'
    if start in template:
        first=template.index(start);last=template.index(end,first)+len(end)
        template=template[:first]+'const title=doc.splitTextToSize(snapshot.state.title,width-margin*2);'+template[last:]
    template=template.replace('const margin=24, header=110, footer=visibleMembership?76:46;','const margin=24, header=92, footer=visibleMembership?76:46;')
    template=template.replace('doc.text(doc.splitTextToSize(stateText,width-margin*2).slice(0,2),margin,76);','doc.text(doc.splitTextToSize(stateText,width-margin*2).slice(0,2),margin,56);')
    assert 'const schoolLogo=' not in template
    return template

def brand_page(page):
    """Place the mark in the outer Evidence view box; it never enters the SVG."""
    page=re.sub(r'<style id="school-brand-style-v3">.*?</style>','',page,flags=re.S)
    page=re.sub(r'<div class="school-brand">.*?</div>','',page,flags=re.S)
    if not (ROOT / "assets/school_logo.png").is_file():
        return page
    css="""<style id="school-brand-style-v3">
    .evidence-bar{display:grid;grid-template-columns:max-content max-content max-content 1fr minmax(180px,320px);align-items:center}
    .evidence-bar>b{grid-column:1;grid-row:1}.evidence-bar #view-fdr{grid-column:2;grid-row:1}.evidence-bar #view-context{grid-column:3;grid-row:1}
    .evidence-bar .school-brand{grid-column:5;grid-row:1;justify-self:end;align-self:start;width:100%;max-width:320px;background:white}
    .school-brand img{display:block;width:100%;height:auto;object-fit:contain}
    .school-brand-credit{display:block;text-align:center;font:500 12px/1.4 Arial,sans-serif;color:#4b5563;padding:0 6px 5px}
    .evidence-bar #view-status{grid-column:1/-1;grid-row:2}
    @media(max-width:760px){.evidence-bar{grid-template-columns:minmax(0,1fr) minmax(150px,240px)}.evidence-bar>b{grid-column:1;grid-row:1}.evidence-bar .school-brand{grid-column:2;grid-row:1}.evidence-bar #view-fdr{grid-column:1;grid-row:2}.evidence-bar #view-context{grid-column:2;grid-row:2}.evidence-bar #view-status{grid-row:3}.evidence-bar button{max-width:100%}}
    @media print{.school-brand{display:none!important}}
    </style>"""
    page=page.replace('</head>',css+'</head>',1)
    marker='<p id="view-status"'
    assert marker in page
    image='<div class="school-brand"><img id="school-logo" alt="'+ALT+'" width="567" height="115" src="'+image_uri()+'"><span class="school-brand-credit">Designed by Lorna Barrall<br>PI: Consuelo Walss-Bass</span></div>'
    return page.replace(marker,image+marker,1)

def brand_svg(path):
    """Remove the legacy mark from static exports; branding is HTML-only."""
    content=path.read_text()
    content=re.sub(r'<g id="school-logo-static">.*?</g>','',content,flags=re.S)
    path.write_text(content)
