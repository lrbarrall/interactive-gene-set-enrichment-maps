"""Install joint elliptical pathway focus with connection-constrained gene labels."""
from pathlib import Path
import re

def add_pathway_focus_ellipse(template):
    script=Path(__file__).with_suffix('.js').read_text();tag='sobp-pathway-focus-ellipse-v1'
    template=re.sub(r'<script id="'+tag+r'">.*?</script>','',template,flags=re.S)
    # Guard may move the hover preview, but must never detach planned spoke labels.
    template=template.replace("const fixed=group=>hovering&&!group.classList.contains('hover-copy')&&!group.classList.contains('edge-gene-label');","const fixed=group=>(focusGeometry?.kind==='ellipse-spokes'&&!group.classList.contains('hover-copy'))||(hovering&&!group.classList.contains('hover-copy')&&!group.classList.contains('edge-gene-label'));" )
    if 'Freeze the camera during pathway hover.' not in template:
        template=template.replace('function frameContent(keepCenter=false){', "function frameContent(keepCenter=false){\n    if(network.classList.contains('has-hover'))return; // Freeze the camera during pathway hover.",1)
    head,tail=template.rsplit('</body>',1)
    return head+'<script id="'+tag+'">'+script+'</script></body>'+tail
