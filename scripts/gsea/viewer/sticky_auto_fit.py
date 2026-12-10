"""Keep the user's Auto-fit selection authoritative when text size changes."""

from fitted_text_feedback import add_fitted_text_feedback
from label_growth import add_label_growth

def add_sticky_auto_fit(template):
    template=template.replace('if(readableText&&Number(textSize?.value||100)>100){','if(!auto.checked&&readableText&&Number(textSize?.value||100)>100){')
    template=template.replace('      auto.checked=zoomIndex===0;','      // Manual text zoom must not change the Auto-fit checkbox.')
    old="document.getElementById('text-size')?.addEventListener('input',()=>{readableText=Number(textSize.value)>100;if(!readableText){auto.checked=true;zoomIndex=0;}schedule();},true);"
    new="document.getElementById('text-size')?.addEventListener('input',()=>{readableText=!auto.checked&&Number(textSize.value)>100;if(auto.checked)zoomIndex=0;schedule();},true);"
    template=template.replace(old,new)
    template=template.replace('function newView(){readableText=Number(textSize?.value||100)>100;','function newView(){readableText=false;')
    template=template.replace('Fit the whole current view; text may appear smaller. Increase text again for readable zoom.','Fit the whole current view. Auto-fit stays enabled when text size changes.')
    template=template.replace('Enlarging text can switch to scrollable zoom so labels stay readable. Fit shows the whole current selection; + and − adjust zoom manually.','Auto-fit keeps the current selection inside the viewing box when text size changes. Turn Auto-fit off or use + and − for manual zoom.')
    old='    const box=contentBounds();'
    new='    if(!auto.checked){applyZoom(keepCenter);return;} // Preserve the fitted bounds during manual zoom.\n    const box=contentBounds();'
    if 'Preserve the fitted bounds during manual zoom.' not in template:template=template.replace(old,new,1)
    return add_fitted_text_feedback(add_label_growth(template))
