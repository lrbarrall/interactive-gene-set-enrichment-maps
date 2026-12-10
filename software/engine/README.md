# build_interactive_enrichment_map 0.3.1a11

MIT-licensed Python/R engine for constructing interactive enrichment maps from your own gene lists, eligible backgrounds and pathway membership files. The Python, R, JavaScript, CSS and bundled viewer assets here are byte-for-byte copies of the package files inside the accompanying archived wheel. The packaging configuration and this README were added for public source installation; rebuilt wheel metadata and archive hashes can differ from the archived wheel.

Follow [Make your own map](../../docs/MAKE_YOUR_OWN_MAP.md) for complete input formats, R setup and a verified artificial example. No account or private repository access is required. R and its packages must be installed separately.

From the public repository root, install the archived wheel:

```sh
python -m pip install software/build_interactive_enrichment_map-0.3.1a11-py3-none-any.whl
```

Or install this editable source instead:

```sh
python -m pip install -e software/engine
```

Use `python -m build_interactive_enrichment_map build --help` or import `build_map` from Python. Install either the wheel or the source into your environment; both provide the same package version.

The engine generates HTML/offline HTML, SVG, network JSON, full enrichment tables and provenance. It also supports importing native enrichment results without recalculating their reported probabilities. The study gallery applies additional rendering helpers; see the vignette for the distinction. This is an alpha research-software release, not a package-index publication.

Original code is MIT licensed: see LICENSE. Bundled jsPDF and svg2pdf.js retain their MIT notices, and Noto Sans retains the SIL Open Font License in `build_interactive_enrichment_map/assets/vendor/`. Biological pathway catalogues and study datasets are not bundled with the engine.
