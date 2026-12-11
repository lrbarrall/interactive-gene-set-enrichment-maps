# Interactive Gene Set Enrichment Maps

Build and share a pathway-overlap network as a single interactive HTML file. The ORA workflow starts from a selected gene list and an eligible background. The signed GSEA workflow starts from an existing results table and preserves the source probabilities, signed scores and leading-edge genes. The generated map opens in a browser offline and supports pathway and module focus, exact shared-gene labels, and current-view PDF export.

The GSEA overview keeps pathway labels beside their markers and positions module headings above their groups. [Viewer guide](docs/VIEWER_GUIDE.md)

| Start here | What it demonstrates |
| --- | --- |
| [Build your own map](docs/MAKE_YOUR_OWN_MAP.md) | Install the build environment, prepare your data and generate a map. |
| [BrainSeq caudate corrected GSEA](https://lrbarrall.github.io/interactive-gene-set-enrichment-maps/caudate/) | GO and Reactome subset of the original 6,015-test family. The corrected network has 31 pathways and 80 links, with 14 separate rows. The exploratory network has 78 pathways and 200 links. |
| [ReHeaT exploratory GSEA](https://lrbarrall.github.io/interactive-gene-set-enrichment-maps/reheat/) | GO subset of the original 5,998-test family. The exploratory network shows 96 pathways and 201 links. |
| [Validation checks and threshold analysis](evaluation/README.md) · [Related tools](evaluation/related_tools.md) | Clean-install versions, unequal-P ORA cross-check and Jaccard sensitivity on frozen inputs. |

## Quick start

Use Python 3.12 and R. From the repository root, run the following with a new output directory. The installer restores the exact R package versions in the release lock file. macOS arm64 and Ubuntu x86-64 are supported build platforms. For Windows, see [WSL build instructions and offline viewing](docs/WINDOWS.md).

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install software/build_interactive_enrichment_map-0.4.1-py3-none-any.whl scipy==1.13.1
Rscript --vanilla scripts/install_r_dependencies.R .Rlib
bash scripts/check_examples.sh example-output .Rlib
```

SciPy is used only for the independent regression cross-check. The ORA builder uses R and its analysis packages. The signed GSEA builder uses Python once the input TSV is ready. The ReHeaT RDS converter needs base R. Each build writes an `index.html` you can open directly or upload to a static host. [Input formats and commands](docs/MAKE_YOUR_OWN_MAP.md) · [Viewer guide](docs/VIEWER_GUIDE.md)

## Software and attribution

Lorna Barrall and Consuelo Walss-Bass maintain this standalone software repository. The included engine wheel and matching source are version **0.4.1**. The signed viewer code, examples and validation checks are versioned by this repository. The original schizophrenia atlas remains available as a separate research-results gallery. [Source atlas](https://lrbarrall.github.io/Schizophrenia-Interactive-Enrichment-Map/gallery.html) · [MIT license](LICENSE) · [Citation metadata](CITATION.cff) · [Unified v0.4.1 Zenodo archive](https://doi.org/10.5281/zenodo.25065676) · [Data and dependency notices](NOTICE.md)

Version 0.4.1 brings the engine, signed GSEA viewer, offline examples and manuscript verification materials into one versioned release. The signed builder is in [scripts/gsea](scripts/gsea) and the R lock is in [scripts](scripts/r-dependencies.lock.tsv). The earlier [v0.4.0 code-only deposit](https://doi.org/10.5281/zenodo.25054114) stays available for citations to that version.
