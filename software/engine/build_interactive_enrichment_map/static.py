"""Dependency-free vector export; every text field is XML escaped."""
from html import escape
import json
import math

def write_static_svg(payload, path):
    pieces = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2800 1800" role="img">',
              '<title>'+escape(payload['meta']['study'])+'</title>',
              '<rect width="2800" height="1800" fill="white"/>',
              '<style>text{font-family:Arial,sans-serif;fill:#111827} .note{font-size:20px}</style>',
              '<text x="80" y="50" font-size="32" font-weight="bold">'+escape(payload['meta']['study'])+'</text>']
    for m in payload['modulePolygons']:
        pieces.append(f'<polygon points="{m["points"]}" fill="{m["color"]}" fill-opacity=".07" stroke="{m["color"]}"/>')
    for edge in payload['edges']:
        pieces.append(f'<line x1="{edge["x1"]}" y1="{edge["y1"]}" x2="{edge["x2"]}" y2="{edge["y2"]}" stroke="#b7bfc8" stroke-width="{edge["width"]}" opacity=".5"/>')
    module_colors={str(m['module']):m['color'] for m in payload['modules']}
    for node in payload['nodes']:
        x,y,r=node['px'],node['py'],node['radius']
        common=f'fill="{node["fill"]}" stroke="{node["stroke"]}" stroke-width="3"'
        if node['source_group'] in ('KEGG','Reactome'):
            pieces.append(f'<polygon points="{node["marker_points"]}" transform="translate({x},{y})" {common}/>')
        else:
            pieces.append(f'<circle cx="{x}" cy="{y}" r="{r}" {common}/>')
        lx,ly,w,h=(node[k] for k in ('label_x','label_y','label_width','label_height'))
        pieces.append(f'<line x1="{x}" y1="{y}" x2="{lx+w/2}" y2="{ly+h/2}" stroke="#9ca3af" stroke-dasharray="4 4"/>')
        pieces.append(f'<rect x="{lx}" y="{ly}" width="{w}" height="{h}" fill="{module_colors.get(str(node.get("module")), "white")}" fill-opacity="{.14 if str(node.get("module")) in module_colors else .94}" stroke="#94a3b8"/>')
        for i,line in enumerate(node['label_lines']):
            pieces.append(f'<text x="{lx+8}" y="{ly+22+i*22}" font-size="20" font-weight="bold">{escape(line)}</text>')
    for m in payload['modules']:
        x,y,w,h=(m[k] for k in ('px','py','label_width','label_height'))
        pieces.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{m["color"]}" fill-opacity=".28"/>')
        for i,line in enumerate(m['label_lines']):
            pieces.append(f'<text x="{x+8}" y="{y+29+i*28}" font-size="26" font-weight="bold">{escape(line)}</text>')
    notes = [payload['meta']['filters'],
             'Fill: adjusted-P evidence for corrected terms; unfilled: no corrected support. Details retain adjustment availability.',
             'Edges: shared query genes. Regional independence and effect direction are not encoded.']
    for i,note in enumerate(notes):
        pieces.append(f'<text class="note" x="80" y="{1680+32*i}">{escape(note)}</text>')
    pieces.append('</svg>')
    path.write_text('\n'.join(pieces),encoding='utf-8')

def empty_map(out, metadata, config):
    payload=dict(nodes=[],edges=[],modules=[],modulePolygons=[],meta=dict(nodeCount=0,edgeCount=0,
        study=metadata['study'],reference=metadata['reference'],config=config,
        filters='No connected modules pass the specified display criteria.'))
    text='No connected modules pass the specified display criteria. Complete statistics and filtering audits are retained in tables/.'
    html='<!doctype html><html lang="en"><meta charset="utf-8"><title>'+escape(metadata['study'])+'</title><main><h1>'+escape(metadata['study'])+'</h1><p>'+text+'</p><p><a href="map.svg">Static SVG</a> · <a href="map_data.json">Map data</a></p></main></html>'
    from .pdf_export import add_pdf_export
    html=html.replace('<main>', '<main><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 200"><text x="30" y="90" font-family="Arial" font-size="24">No connected modules pass the specified display criteria.</text></svg>')
    html=add_pdf_export(html)
    for name in ['index.html','offline.html']:(out/name).write_text(html,encoding='utf-8')
    (out/'map_data.json').write_text(json.dumps(payload,indent=2),encoding='utf-8')
    write_static_svg(payload,out/'map.svg')
    return payload
