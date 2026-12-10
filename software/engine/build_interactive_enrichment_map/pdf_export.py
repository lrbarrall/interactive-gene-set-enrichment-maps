"""Bundle offline, licensed PDF export into a generated or existing HTML map."""
import base64
import json
from pathlib import Path
import re

ASSETS=Path(__file__).with_name('assets')

def add_pdf_export(page):
    if 'id="download-view-pdf"' in page or '/* IGEM_PDF_EXPORT */' in page:
        return page
    fonts={name:base64.b64encode((ASSETS/'vendor'/filename).read_bytes()).decode('ascii')
           for name,filename in [('regular','NotoSans-Regular.ttf'),('bold','NotoSans-Bold.ttf')]}
    notices={name:(ASSETS/'vendor'/filename).read_text(encoding='utf-8') for name,filename in
             [('jsPDF','jsPDF-LICENSE.txt'),('svg2pdf.js','svg2pdf-LICENSE.txt'),('Noto Sans','NotoSans-LICENSE.txt')]}
    scripts=['/* IGEM_PDF_EXPORT */',
             (ASSETS/'vendor/jspdf.umd.min.js').read_text(encoding='utf-8'),
             (ASSETS/'vendor/svg2pdf.umd.min.js').read_text(encoding='utf-8'),
             'window.__enrichmentPdfLicenses='+json.dumps(notices)+';',
             'window.__enrichmentPdfFonts='+json.dumps(fonts)+';',
             (ASSETS/'pdf_export.js').read_text(encoding='utf-8')]
    # A literal closing-script token inside a bundled string must not terminate
    # its containing HTML script. The browser still receives valid JavaScript.
    bundle='\n'.join('<script>'+re.sub(r'</script',r'<\\/script',script,flags=re.I)+'</script>' for script in scripts)
    if '</body>' in page:return page.replace('</body>',bundle+'\n</body>')
    return page+'\n'+bundle
