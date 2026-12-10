"""Keep hover targets and the fitted camera fixed during pathway highlighting."""
import re

def add_stable_hover(template):
    old='if(position){setMarkerPosition(node,position);setLabelPosition(node,position);}'
    template=template.replace(old,'if(position){setMarkerPosition(node,position);}',1)
    start="  const label=labelElements.get(id),position=nodePositions.get(id),box=label.querySelector('rect').getBBox();"
    end='  hoverOverlay.appendChild(copy);'
    if start in template:
        a=template.index(start);b=template.index(end,a)+len(end)
        template=template[:a]+'''  // Anchor the preview to the measured label, including collision offsets.
  const label=labelElements.get(id),box=label.getBBox();
  const relative=svg.getCTM().inverse().multiply(label.getCTM());
  const anchor=new DOMPoint(box.x+box.width/2,box.y+box.height/2).matrixTransform(relative);
  const scale=(focusGeometry||selectedModuleId)?hoverMultiplier:1.3;
  const copy=label.cloneNode(true);
  for(const attribute of ['data-id','data-module','tabindex','role','aria-label','aria-pressed'])copy.removeAttribute(attribute);
  copy.setAttribute('class','label-group hover-copy');copy.setAttribute('aria-hidden','true');
  copy.setAttribute('transform',`translate(${anchor.x},${anchor.y}) scale(${scale}) translate(${-anchor.x},${-anchor.y}) matrix(${relative.a},${relative.b},${relative.c},${relative.d},${relative.e},${relative.f})`);
  hoverOverlay.appendChild(copy);'''+template[b:]
    template=template.replace('const grow=0.08;','const grow=0.30;')
    if 'hoverOverlay.appendChild(copy);constrainHoverPreview(copy);' not in template:
        template=template.replace('hoverOverlay.appendChild(copy);','hoverOverlay.appendChild(copy);constrainHoverPreview(copy);',1)
    return template
