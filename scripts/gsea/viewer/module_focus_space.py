"""Use measured, spacious pathway cells when a dense module is selected."""
from pathlib import Path
import re

def add_module_focus_space(template):
    source=Path(__file__).with_suffix('.js').read_text()
    marker='// Give each pathway a measured label-and-marker cell in a focused module.'
    if marker in template:
        start=template.index(marker);end=template.index('\nlet selectedModuleId=null;',start)
        template=template[:start]+source+'\n'+template[end:]
    else:
        template=re.sub(r'function layoutModuleFocus\(resetZoom=false\)\s*\{.*?(?=\nlet selectedModuleId=null;)',lambda m:source+'\n',template,count=1,flags=re.S)
    # Recompute the selected-module canvas when the actual panel changes size.
    if "if(selectedModuleId){layoutModuleFocus();return;}if(!expandedPathwayId" not in template:
        template=template.replace("if(!expandedPathwayId&&!selectedModuleId){restoreOriginalPositions();", "if(selectedModuleId){layoutModuleFocus();return;}if(!expandedPathwayId&&!selectedModuleId){restoreOriginalPositions();")
    return template
