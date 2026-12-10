"""Grow label text relative to fixed layout gaps, rather than scaling the whole map."""

def add_label_growth(template):
    template=template.replace("const iconScale=layout.nodeScale*(Number(document.getElementById('text-size')?.value||100)/100);","const iconScale=layout.nodeScale*Math.sqrt(Number(document.getElementById('text-size')?.value||100)/100);")
    if "svg.style.setProperty('--map-heading-scale'" not in template:template=template.replace("svg.style.setProperty('--map-text-scale',scale);","svg.style.setProperty('--map-text-scale',scale);svg.style.setProperty('--map-heading-scale',Math.sqrt(scale));")
    template=template.replace('(selectedModuleId?42:26)*scale*1.08','(selectedModuleId?42:26)*Math.sqrt(scale)*1.08')
    template=template.replace('decorateLabel(label,10*scale,6*scale);','decorateLabel(label,10*Math.sqrt(scale),6*Math.sqrt(scale));')
    template=template.replace('node.radius*textScale()*2+10','node.radius*Math.sqrt(textScale())*2+10')
    template=template.replace('node.radius * nodeScale * textScale() + 4','node.radius * nodeScale * Math.sqrt(textScale()) + 4')
    template=template.replace("(position?.nodeScale||1)*textScale()","(position?.nodeScale||1)*Math.sqrt(textScale())")
    if 'sobp-label-growth-style'  not in template:
        style='<style id="sobp-label-growth-style">.module-label text{font-size:calc(32px * var(--map-heading-scale,1))!important}.module-selection .module-label text{font-size:calc(42px * var(--map-heading-scale,1))!important}</style>'
        template=template.replace('</head>',style+'</head>',1)
    template=template.replace("document.getElementById('text-size-value').textContent=control.value+'%';","window.__updateFittedTextSize?.();")
    return template
