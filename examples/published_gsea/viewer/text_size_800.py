"""Expand the viewer text range and size label backgrounds from measured text."""
import re
BOX_FUNCTION='''function decorateLabel(group, padX, padY) {
      const text=group.querySelector('text'),rect=group.querySelector('rect');
      if(!text||!rect)return;
      const box=text.getBBox();
      const fontSize=parseFloat(getComputedStyle(text).fontSize)||20;
      const horizontal=padX===undefined?Math.max(6,fontSize*.30):padX;
      const vertical=padY===undefined?Math.max(4,fontSize*.22):padY;
      rect.setAttribute('x',box.x-horizontal);rect.setAttribute('y',box.y-vertical);
      rect.setAttribute('width',box.width+horizontal*2);rect.setAttribute('height',box.height+vertical*2);
      rect.setAttribute('rx',Math.max(2.2,fontSize*.07));rect.setAttribute('ry',Math.max(2.2,fontSize*.07));
    }'''
def add_large_text(template):
    template=re.sub(r'(<input\b[^>]*\bid="text-size"[^>]*\bmax=")600(")',r'\g<1>800\2',template)
    template=template.replace("textSize.max='600'","textSize.max='800'").replace('from 100% to 600%','from 100% to 800%')
    template=re.sub(r'function decorateLabel\(group,[^)]*\)\s*\{.*?\n    \}',lambda m:BOX_FUNCTION,template,count=1,flags=re.S)
    assert 'fontSize*.30' in template
    assert 'max="800"' in template and "textSize.max='800'" in template
    return template
