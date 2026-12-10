# Related enrichment network tools

This comparison describes documented workflows. It records what a reader receives and distinguishes documented features from features we did not test. Dates and versions refer to the cited resource. These entries do not compare statistical accuracy, runtime or usability.

| Tool | Input and output in the documented workflow | Sharing and inspection |
| --- | --- | --- |
| EnrichmentMap for Cytoscape | Enrichment results and associated gene sets become a pathway-overlap network in Cytoscape. | Cytoscape supports exploration of individual gene sets and overlapping genes. [Merico et al. (2010)](https://doi.org/10.1371/journal.pone.0013984) |
| enrichplot | `emapplot` renders a similarity network from enrichment result objects, including GSEA objects after pairwise similarity calculation. | The documented result is a ggplot object. The manual documents selectable similarity and edge thresholds. [Bioconductor manual](https://bioconductor.org/packages/release/bioc/manuals/enrichplot/man/enrichplot.pdf) · [clusterProfiler 4.0 paper](https://doi.org/10.1016/j.xinn.2021.100141) |
| aPEAR | An R package for clustering similar terms and drawing an enrichment network. | The paper describes interactive exploration and compares similarity and clustering options across datasets. [Kerseviciute and Gordevicius (2023)](https://doi.org/10.1093/bioinformatics/btad672) |
| GeDi | An R/Bioconductor package and Shiny application with several distance metrics, clustering options and enrichment result adapters. | Automates an HTML report containing inputs, parameters and visual summaries. The publication describes converters including fgsea. [Nedwed et al.](https://doi.org/10.1186/s12859-025-06335-6) |
| vissE.cloud | A webserver for analysing and visualising gene-set results and groups. | Interactive exploration takes place in the web application. [vissE.cloud paper](https://doi.org/10.1093/nar/gkad337) |
| Metascape | A web workflow for enrichment and networks across submitted gene lists. | Its enrichment networks can be downloaded as Cytoscape sessions. [Zhou et al. (2019)](https://doi.org/10.1038/s41467-019-09234-6) · [FAQ](https://metascape.org/gp/Content/MenuPages/faq.html?v=version1069) |
| EnrichmentScope in OmicScope | A module for enrichment and network plots. | Documented export supports exploration in external network tools. [OmicScope documentation](https://omicscope.readthedocs.io/en/latest/enrichmentscope.html) |
| Cytoscape Web | Browser implementation of Cytoscape for network visualization and analysis. | Interactive network viewer and integration with web tools and databases. [Ono et al. (2025)](https://doi.org/10.1093/nar/gkaf365) |
| Interactive Gene Set Enrichment Maps | ORA from explicitly specified test inputs or signed GSEA from an existing table. | One offline interactive HTML file, exact shared-gene edge labels, current-view PDF and a separate hash-bearing build manifest. [Vignette](../docs/MAKE_YOUR_OWN_MAP.md) |

Browser graph libraries such as Cytoscape.js serve as visualization components. The comparison above focuses on applications that take enrichment inputs and construct a pathway network. [Cytoscape.js paper](https://doi.org/10.1093/bioinformatics/btv557)
