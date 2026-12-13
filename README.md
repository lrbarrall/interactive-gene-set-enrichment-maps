# Interactive Gene Set Enrichment Maps

**Current project:** [GeneReticarta](https://github.com/lrbarrall/GeneReticarta). The [current map site](https://lrbarrall.github.io/GeneReticarta/) carries the new name. This repository preserves the earlier releases and cited map URLs.

Build and share a pathway-overlap network as a single interactive HTML file. The ORA workflow starts from a selected gene list and an eligible background. The signed GSEA workflow starts from an existing results table and preserves the source probabilities, signed scores and leading-edge genes. The generated map opens in a browser offline and supports pathway and module focus, exact shared-gene labels, and current-view PDF export.

The GSEA overview keeps pathway labels beside their markers and positions module headings above their groups. Maps built with v0.4.2 can show exact shared genes in a side panel when you select a link or look up two pathways. [Viewer guide](docs/VIEWER_GUIDE.md)

| Start here | What it demonstrates |
| --- | --- |
| [Build your own map](docs/MAKE_YOUR_OWN_MAP.md) | Install the build environment, prepare your data and generate a map. |
| [BrainSeq caudate corrected GSEA](https://lrbarrall.github.io/interactive-gene-set-enrichment-maps/caudate/) | GO and Reactome subset of the original 6,015-test family. The corrected network has 31 pathways and 80 links, with 14 separate rows. The exploratory network has 78 pathways and 200 links. |
| [ReHeaT exploratory GSEA](https://lrbarrall.github.io/interactive-gene-set-enrichment-maps/reheat/) | GO subset of the original 5,998-test family. The exploratory network shows 96 pathways and 201 links. |
| [Mouse cardiac proteomics ORA](https://lrbarrall.github.io/interactive-gene-set-enrichment-maps/proteomics/#context) | One map combines Reactome, WikiPathways, GO BP and CC, and STRING clusters, with a separate association tab in the viewer. [FDR-supported view](https://lrbarrall.github.io/interactive-gene-set-enrichment-maps/proteomics/) · [Rebuild instructions](examples/proteomics_ora/README.md) |
| [Shared-gene panel benchmark](evaluation/recipient_benchmark/PANEL_COMPARISON.md) | Matched browser comparison with Cytoscape and before-and-after build profiling. |
| [Validation checks and threshold analysis](evaluation/README.md) · [Related tools](evaluation/related_tools.md) | Clean-install versions, unequal-P ORA cross-check and Jaccard sensitivity on frozen inputs. |

## Quick start

Start from the [v0.4.2 release](https://github.com/lrbarrall/interactive-gene-set-enrichment-maps/releases/tag/v0.4.2) for the current source and wheel. Use Python 3.12 and R. From the repository root, run the following with a new output directory. The installer restores the exact R package versions in the release lock file. macOS arm64 and Ubuntu x86-64 are supported build platforms. For Windows, see [WSL build instructions and offline viewing](docs/WINDOWS.md).

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install software/build_interactive_enrichment_map-0.4.2-py3-none-any.whl scipy==1.13.1
Rscript --vanilla scripts/install_r_dependencies.R .Rlib
bash scripts/check_examples.sh example-output .Rlib
```

SciPy is used only for the independent regression cross-check. The ORA builder uses R and its analysis packages. The signed GSEA builder uses Python once the input TSV is ready. The ReHeaT RDS converter needs base R. Each build writes an `index.html` you can open directly or upload to a static host. [Input formats and commands](docs/MAKE_YOUR_OWN_MAP.md) · [Viewer guide](docs/VIEWER_GUIDE.md)

## Software and attribution

Lorna Barrall and Consuelo Walss-Bass maintain this standalone software repository. Version **0.4.2** includes the shared-gene panel, on-demand labels and exact indexed overlap calculation. The signed viewer code, examples and validation checks are versioned by this repository. The original schizophrenia atlas remains available as a separate research-results gallery. [Source atlas](https://lrbarrall.github.io/Schizophrenia-Interactive-Enrichment-Map/gallery.html) · [MIT license](LICENSE) · [Citation metadata](CITATION.cff) · [Unified v0.4.1 Zenodo archive](https://doi.org/10.5281/zenodo.25065676) · [Data and dependency notices](NOTICE.md)

The v0.4.1 Zenodo archive preserves the earlier engine, signed GSEA viewer, offline examples and manuscript verification materials. The signed builder is in [scripts/gsea](scripts/gsea) and the R lock is in [scripts](scripts/r-dependencies.lock.tsv). The earlier [v0.4.0 code-only deposit](https://doi.org/10.5281/zenodo.25054114) stays available for citations to that version.

## Current browser verification

The [Current browser viewers workflow](https://github.com/lrbarrall/interactive-gene-set-enrichment-maps/actions/workflows/verify-current-viewers.yml) opens the current GitHub Pages artifacts from local files. It checks the BrainSeq caudate, ReHeaT and integrated PC1468 maps, including their manifests, evidence tabs, pathway and module focus, shared genes and the PC1468 STRING downloads. The matrix uses Chrome, Edge and Playwright Firefox on Windows Server 2025, Chromium and WebKit on macOS, and Chromium and Playwright Firefox on Ubuntu. Chromium-based jobs also exercise PDF export. The historical Windows workflow continues to verify the archived v0.4.1 files.
