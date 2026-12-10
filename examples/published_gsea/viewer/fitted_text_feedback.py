"""Show the requested text scale separately from the actual fitted font size."""
from pathlib import Path
import re

def add_fitted_text_feedback(template):
    if 'sobp-fitted-text-feedback-v1' in template:
        script=Path(__file__).with_suffix('.js').read_text()
        return re.sub(r'<script id="sobp-fitted-text-feedback-v1">.*?</script>',lambda m:'<script id="sobp-fitted-text-feedback-v1">'+script+'</script>',template,count=1,flags=re.S)
    old='panel.scrollTop=zoomIndex===0?0:panel.scrollHeight*cy-panel.clientHeight/2;'
    template=template.replace(old,old+'\n      window.__updateFittedTextSize?.();',1)
    script=Path(__file__).with_suffix('.js').read_text();head,tail=template.rsplit('</body>',1)
    return head+'<script id="sobp-fitted-text-feedback-v1">'+script+'</script></body>'+tail
