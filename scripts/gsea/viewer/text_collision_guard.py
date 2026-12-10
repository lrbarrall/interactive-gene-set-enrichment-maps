"""Add final measured-label packing to all interaction and export states."""
from pathlib import Path
import re

def add_text_collision_guard(template):
    helper=Path(__file__).with_name('hover_label_fit.js').read_text()+'\n'+Path(__file__).with_name('module_label_priority.js').read_text()
    if 'sobp-text-collision-guard-v1' in template:
        script=helper+'\n'+Path(__file__).with_suffix('.js').read_text()
        return re.sub(r'<script id="sobp-text-collision-guard-v1">.*?</script>',lambda m:'<script id="sobp-text-collision-guard-v1">'+script+'</script>',template,count=1,flags=re.S)
    template=template.replace('  function capture() {','  function capture() {\n    window.__avoidTextCollisions?.();',1)
    # The hover copy replaces the original label visually, preserving the hit target.
    style='<style>.has-hover .label-group[data-id].is-hovered{opacity:0!important;}</style>'
    script=helper+'\n'+Path(__file__).with_suffix('.js').read_text()
    head,tail=template.rsplit('</body>',1)
    return head+style+'<script id="sobp-text-collision-guard-v1">'+script+'</script></body>'+tail
