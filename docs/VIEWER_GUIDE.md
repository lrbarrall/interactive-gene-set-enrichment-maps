# Viewer guide

Open the [corrected caudate example](caudate/index.html) or the [exploratory ReHeaT example](reheat/index.html). The **Pathway selection and counts** section reports exclusions before and after the display cap.

## Choose an evidence view

**FDR-supported results** shows corrected pathways in connected modules of at least three terms. **Exploratory context** shows nominally selected terms that belong to qualifying modules; each retained term has at least two connections within its module. Neither network displays more than 100 pathways. Empty networks are valid outputs.

**Other significant pathways** lists corrected terms outside the displayed modules. These can be isolated terms or small groups below the module minimum. This is a display category, not evidence of statistical independence. Full corrected pathways beyond the network cap are not automatically included in this table if they belong to larger modules in the full analysis.

Use the third view's search box to find a pathway or gene. Expand a Genes cell to see the complete list. Download table (TSV) exports all its rows with nominal P, adjusted P/q, hits, genes, native NES when available, and the exclusion reason. No exploratory-only terms appear in this view.

## Explore pathways and modules

In the GSEA overview, each pathway label sits immediately to the right of its marker. Each module heading is above its group. When you resize the panel, change **Label size**, or return from pathway or module focus, markers and pathway labels are laid out together within their modules.

Click on a pathway to explore its connections. Click a module heading to isolate its members and internal connections. Hover highlights a pathway, its direct neighbours and their connecting edges; hit targets and the camera stay fixed. Blank background, Escape or Return to modules restores the overview. Module colours identify membership; module-heading leader lines are omitted.

## Text, fit and zoom

The **Label size** slider increases text and repacks the overview to accommodate it. Its readout gives the fitted pathway-label font size in pixels. Auto-fit keeps the complete current view inside the viewing box, which limits the displayed font size on dense maps.

The **+** button enlarges the drawing and text together, switching to manual zoom without recalculating the fit away. Use Fit or select Auto-fit to return to the complete view. The layout adapts elliptical pathway rows to the panel proportions.

## Genes and optional analysis overlays

Use Gene labels or the G shortcut to display complete shared-gene lists. Search finds pathways or exact gene identifiers. Optional analysis overlays remain off until selected and provide short explanations. Stability frequencies describe the specified analysis rather than biological probabilities.

## Export and offline use

Download current view as PDF captures the current network view, including module, pathway and gene-focused interactions. The third evidence view exports a TSV table. Download the repository ZIP and open an individual extracted map HTML to browse offline. No login or internet connection is required for the self-contained files; external pathway-record links require internet access.

## Interpret the evidence

ORA displays selected-gene overlap; GSEA displays native signed NES and leading-edge overlap. NES is not pathway fold change or activation. Connections do not establish independent genetic effects. Display filtering does not change the underlying enrichment P values, correction family or source gene statistics. Library, cohort and selection differences prevent a power ranking from corrected-pathway counts.

See the [reviewer checks](../evaluation/README.md) for the exercised browser states, remaining dense-label limitations and the distinction between the archived public engine and the atlas viewer.

## Build and cite

Use [Make your own map](MAKE_YOUR_OWN_MAP.md) to install the public engine and supply your own data. See [Notices](../NOTICE.md) for attribution and version reporting.

The HTML logo block shows **Designed by Lorna Barrall**, then **PI: Consuelo Walss-Bass** on the next line. These credits stay outside exported map graphics.
