"""Install measured spoke-width gene wrapping in current viewer templates."""
from pathlib import Path

def add_gene_spacing(template):
    if 'sobp-gene-spacing-v1' in template:return template
    script=(Path(__file__).with_name('gene_label_spacing.js')).read_text()
    # A later script overrides the prior fixed 32-character wrapping layout.
    script+='''\n(()=>{const refresh=()=>requestAnimationFrame(()=>{for(const edge of payload.edges)updateEdgePosition(edge);});
    document.getElementById('show-edge-genes')?.addEventListener('change',refresh);
    document.getElementById('text-size')?.addEventListener('input',refresh);
    refresh();})();\n'''
    head,tail=template.rsplit('</body>',1)
    return head+'<script id="sobp-gene-spacing-v1">'+script+'</script></body>'+tail
