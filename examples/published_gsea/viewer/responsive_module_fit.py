"""Use viewport proportions for separated-module overviews and tight camera bounds."""
from pathlib import Path
import re

def add_responsive_fit(template):
    if 'sobp-responsive-module-fit-v1' in template:
        script=Path(__file__).with_suffix('.js').read_text()
        return re.sub(r'<script id="sobp-responsive-module-fit-v1">.*?</script>',lambda m:'<script id="sobp-responsive-module-fit-v1">'+script+'</script>',template,count=1,flags=re.S)
    template=template.replace('.connection-ring,.plot-frame\';','.connection-ring\';')
    template=template.replace("const grow=(network.classList.contains('focus-layout')||network.classList.contains('module-selection')) ? 0.3 : 0.65;",'const grow=0.08;')
    template=template.replace('const padding=Math.max(36,Math.max(right-left,bottom-top)*.018);','const padding=Math.max(12,Math.max(right-left,bottom-top)*.012);')
    script=Path(__file__).with_suffix('.js').read_text()
    head,tail=template.rsplit('</body>',1)
    return head+'<style>.plot-frame{display:none!important;}</style><script id="sobp-responsive-module-fit-v1">'+script+'</script></body>'+tail
