# Interactive Gene Set Enrichment Maps

Build and share a pathway-overlap network as a single interactive HTML file. The ORA workflow starts from a selected gene list and an eligible background. The signed GSEA workflow starts from an existing results table and preserves the source probabilities, signed scores and leading-edge genes. The generated map opens in a browser offline and supports pathway and module focus, exact shared-gene labels, and current-view PDF export.

| Start here | What it demonstrates |
| --- | --- |
| [Build your own map](docs/MAKE_YOUR_OWN_MAP.md) | Install the reviewer environment, prepare your data and generate a map. |
| [BrainSeq caudate corrected GSEA](https://lrbarrall.github.io/interactive-gene-set-enrichment-maps/caudate/) | All 6,015 tests. The corrected network has 34 pathways and 93 links, with 15 more pathways in the separate table. The exploratory network has 74 pathways and 241 links. |
| [ReHeaT exploratory GSEA](https://lrbarrall.github.io/interactive-gene-set-enrichment-maps/reheat/) | 74 exploratory pathways and 185 links when the corrected view is empty. |
| [Reviewer checks and threshold analysis](evaluation/README.md) · [Related tools](evaluation/related_tools.md) | Clean-install versions, unequal-P ORA cross-check and Jaccard sensitivity on frozen inputs. |

## Quick start

Use Python 3.9+ and R. From the repository root, run the following with a new output directory. This route uses the current CRAN binary packages on macOS. Linux may need its standard R build libraries.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install software/build_interactive_enrichment_map-0.3.1a12-py3-none-any.whl scipy==1.13.1
Rscript --vanilla scripts/install_reviewer_r.R .Rlib-reviewer
bash scripts/check_examples.sh reviewer-output .Rlib-reviewer
```

SciPy is used only for the independent regression cross-check. The ORA builder uses R and its analysis packages. The signed GSEA builder uses Python once the input TSV is ready. The ReHeaT RDS converter needs base R. Each build writes an `index.html` you can open directly or upload to a static host. [Input formats and commands](docs/MAKE_YOUR_OWN_MAP.md) · [Viewer guide](docs/VIEWER_GUIDE.md)

## Software and attribution

Lorna Barrall and Consuelo Walss-Bass maintain this standalone software repository. The included engine wheel and matching source are version **0.3.1a12**. The signed viewer code, examples and reviewer checks are versioned by this repository. The original schizophrenia atlas remains available as a separate research-results gallery. [Source atlas](https://lrbarrall.github.io/Schizophrenia-Interactive-Enrichment-Map/gallery.html) · [MIT license](LICENSE) · [Citation metadata](CITATION.cff) · [Data and dependency notices](NOTICE.md)
