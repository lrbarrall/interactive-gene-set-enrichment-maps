"""Keep larger text readable on screen instead of cancelling it with auto-fit."""
from pathlib import Path
import re
from text_collision_guard import add_text_collision_guard
from responsive_module_fit import add_responsive_fit
from hover_stability import add_stable_hover
from sticky_auto_fit import add_sticky_auto_fit
from module_focus_space import add_module_focus_space

def compact_map_context(template):
    """Remove the two verbose overview paragraphs while retaining instructions/search."""
    def clean(match):
        body=match[1]
        count=0
        def paragraph(m):
            nonlocal count
            count+=1
            return '<p hidden></p>' if count <= 2 else m[0]
        return '<div class="context">'+re.sub(r'<p\b[^>]*>.*?</p>',paragraph,body,flags=re.S)+'</div>'
    template=re.sub(r'<div class="context">(.*?)</div>',clean,template,count=1,flags=re.S)
    template=re.sub(r'if\(ps\[0\]\).*?(?=if\(ps\[2\]\))',
                    "if(ps[0]){ps[0].textContent='';ps[0].hidden=true;}"
                    "if(ps[1]){ps[1].textContent='';ps[1].hidden=true;}",
                    template,count=1,flags=re.S)
    return template

def _add_readable_text(template):
    template=add_module_focus_space(add_stable_hover(add_responsive_fit(add_text_collision_guard(compact_map_context(template)))))
    template=template.replace("subtitle.textContent=meta.view_label+' · '+meta.moduleMeaning;", "subtitle.textContent=meta.view_label;")
    template=template.replace('Click a pathway to give it more space.','Click on a pathway to explore its connections.')
    template=template.replace('Click a pathway to spread its tiles.','Click on a pathway to explore its connections.')
    if 'sobp-readable-text-v1' in template:
        return add_sticky_auto_fit(template.replace("auto.addEventListener('change',()=>{if(auto.checked)fit();else applyZoom(true);});","auto.addEventListener('change',()=>{readableText=false;if(auto.checked)fit();else applyZoom(true);});"))
    marker='<script id="biem-viewport-fit">'
    assert marker in template
    functions=Path(__file__).with_suffix('.js').read_text()
    template=template.replace(marker,'<script id="sobp-readable-text-v1">'+functions+'</script>'+marker,1)
    old='  applyZoom=function(keepCenter=true){'
    assert old in template;template=template.replace(old,'  let readableText=false;\n'+old,1)
    old='    const factor=zoomLevels[zoomIndex];'
    new='''    if(readableText&&Number(textSize?.value||100)>100){
      zoomIndex=readableZoomChoice(scale,Number(textSize.value),network.classList.contains('module-selection'),Boolean(document.getElementById('show-edge-genes')?.checked),zoomLevels);
      auto.checked=zoomIndex===0;
    }
    const factor=zoomLevels[zoomIndex];'''
    assert old in template;template=template.replace(old,new,1)
    old='function newView(){clearTimeout(timer);timer=null;auto.checked=true;zoomIndex=0;schedule();}'
    new="function newView(){readableText=Number(textSize?.value||100)>100;clearTimeout(timer);timer=null;auto.checked=true;zoomIndex=0;schedule();}"
    assert old in template;template=template.replace(old,new,1)
    old='function fit(){newView();frameContent(false);}'
    assert old in template;template=template.replace(old,'function fit(){newView();readableText=false;auto.checked=true;zoomIndex=0;frameContent(false);}',1)
    old="for(const id of ['zoom-in','zoom-out'])document.getElementById(id).addEventListener('click',()=>{auto.checked=false;},true);"
    assert old in template;template=template.replace(old,old.replace('auto.checked=false;','readableText=false;auto.checked=false;'),1)
    old="document.getElementById('text-size')?.addEventListener('input',schedule);"
    new="document.getElementById('text-size')?.addEventListener('input',()=>{readableText=Number(textSize.value)>100;if(!readableText){auto.checked=true;zoomIndex=0;}schedule();},true);"
    assert old in template;template=template.replace(old,new,1)
    template=template.replace("window.__enrichmentCamera={version:2,", "window.__enrichmentCamera={version:3,get readability(){return readableText;},",1)
    old="(document.getElementById('auto-fit')?.checked||window.matchMedia('(prefers-reduced-motion: reduce)').matches)?0:320"
    template=template.replace(old,"(document.getElementById('auto-fit')?.checked||Number(document.getElementById('text-size')?.value||100)>100||window.matchMedia('(prefers-reduced-motion: reduce)').matches)?0:320")
    template=template.replace("document.getElementById('zoom-fit').title='Fit the current view without clearing the selection';", "document.getElementById('zoom-fit').title='Fit the whole current view; text may appear smaller. Increase text again for readable zoom.';")
    template=template.replace('Click a pathway to fit its direct connections to the panel.', 'Click on a pathway to explore its connections.')
    template=template.replace('Auto-fit adjusts to the available panel; + and − let you zoom manually, and Fit keeps your current selection.', 'Enlarging text can switch to scrollable zoom so labels stay readable. Fit shows the whole current selection; + and − adjust zoom manually.')
    old="auto.addEventListener('change',()=>{if(auto.checked)fit();else applyZoom(true);});"
    new="auto.addEventListener('change',()=>{readableText=false;if(auto.checked)fit();else applyZoom(true);});"
    assert old in template;template=template.replace(old,new,1)
    return add_sticky_auto_fit(template)


def add_readable_text(template):
    from pathway_focus_ellipse import add_pathway_focus_ellipse
    return add_pathway_focus_ellipse(_add_readable_text(template))
