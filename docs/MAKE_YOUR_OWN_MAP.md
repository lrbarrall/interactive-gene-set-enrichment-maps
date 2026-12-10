# Make your own interactive enrichment map

Choose the workflow for the data you have. [Build an ORA map](#1-obtain-the-build-software) from a selected gene list and pathway annotations, or [build a signed GSEA map](#worked-example-published-heart-failure-gsea) from an existing results table. Both workflows generate an interactive `index.html` you can open offline or publish as a link.

## 1. Obtain the build software

The open-source analysis engine is **build_interactive_enrichment_map 0.4.1**, a Python package that calls R. The [installable wheel](../software/build_interactive_enrichment_map-0.4.1-py3-none-any.whl), [editable source](../software/engine/) and license are included in this public repository. No login, private access or author-provided file is required. It is not an R package installed with `install.packages()`.

Use Python 3.12, the version exercised on both hosted runners, and install R, with `Rscript` on your PATH. The hosted installs used R 4.6.2. Download/extract this public repository, open a terminal in its root folder, and run:

```sh
python -m venv .venv
# macOS/Linux:
source .venv/bin/activate
python -m pip install software/build_interactive_enrichment_map-0.4.1-py3-none-any.whl
Rscript --vanilla scripts/install_r_dependencies.R .Rlib
```

The installer restores the exact CRAN versions in the [release lock file](../scripts/r-dependencies.lock.tsv), preferring matching binaries on macOS. Hosted installs passed on macOS 26 arm64 and Ubuntu 24.04 x86-64. The artificial example also retains the separate archived study dependency specification and installer. The historical pins may require source compilation. [Validation checks](../evaluation/README.md) · [Historical CI environments](../evaluation/v0.1.1-ci-environments.json)

## 2. Prepare four input files

| File | Contents |
| --- | --- |
| `query.txt` | Selected genes, one unique identifier per line; no header. |
| `background.txt` | All genes eligible to be selected in the experiment, one per line; no header. Include every query gene. |
| `sets.tsv` | Complete pathway membership table, including nonsignificant/zero-hit pathways. |
| `config.json` | Analysis thresholds, graph rules and random seed. |

Use the same species and identifier namespace throughout; identifiers are case sensitive. Map identifiers and resolve duplicates before building. For expression ORA, the background is the tested eligible genes, not only significant genes. Declare how you selected the query, including direction where relevant. The artificial files use G001–G300 and require no biological data download.

`sets.tsv` has this tab-separated header:

```text
uid	source	term_id	term	source_url	genes
```

Give every pathway a unique `uid`; separate its member genes with semicolons. `source_url` may be blank. Obtain annotations from the appropriate GO, Reactome, KEGG or other provider; record species, release/download date, source URL and file checksum. The gallery used frozen Enrichr-delivered GO BP/CC/MF 2025, Reactome 2024 and KEGG 2021 Human libraries. Those delivery labels do not guarantee primary database release dates. Complete biological libraries are not included here; their reuse terms apply separately.

## 3. Build and inspect the example

With the virtual environment active, run from the repository root:

```sh
python -m build_interactive_enrichment_map build \
  --query examples/make_your_own_map/query.txt \
  --background examples/make_your_own_map/background.txt \
  --sets examples/make_your_own_map/sets.tsv \
  --config examples/make_your_own_map/config.json \
  --r-library .Rlib \
  --study "My enrichment map" \
  --out my_map
```

The backslashes continue a command in macOS and Linux shells. Windows builds are unsupported in this release. `my_map` must not already exist. Double-click `my_map/index.html` to view the map offline.

The supplied settings test pathways with 10–500 background genes, use pathway BH FDR < 0.05, and select exploratory terms at nominal P < 0.01 with at least three query hits. Edges require at least two shared query genes and hit-set Jaccard ≥ 0.15. Minimum module size is three; within-source redundancy Jaccard is 0.5; source caps are disabled. Repeated clustering uses 500 runs, seed 149 and consensus cutoff 0.8. These are study choices, not universal biological thresholds. ORA uses a one-sided hypergeometric test and pooled BH over all size-eligible pathways, including zero-hit terms.

Check `tables/all_terms.tsv`: the artificial example should contain twelve tests, nine with P ≈ 0.001540236 and q ≈ 0.002053648. Its evidence graphs contain nine links and three three-term groups. Then replace the three data files with your own and choose a fresh output directory. The [recorded example check](../examples/make_your_own_map/verification.json) includes input hashes, exact expected values and an offline browser smoke check; it used an existing R library matching the pins, rather than testing a fresh CRAN install.

The terminal and `tables/summary.json` report `total_corrected_terms` across all tests, `displayed_corrected_terms` in the Corrected support tab, and `corrected_terms_in_module_graph` in the analysis-stage module graph. The latter also appears as the legacy `strict_FDR_supported` key. The corrected tab includes isolated terms.

Keep `inputs/`, `tables/`, `provenance.json`, `analysis.log`, `community.log` and `timings.json` with the viewer. `map_data.json` stores the network; `map.svg` and `context.svg` provide static views. The HTML offers interactive focus, hover and current-view PDF export without an R server.

## The engine and the current atlas

The steps above produce a complete interactive map using the public engine. Version 0.4.1 bundles the public ORA engine and the signed GSEA viewer source in one release; the dated atlas snapshot adds subsequent study-specific rendering refinements. These include module-only displays capped at 100 terms, a separate corrected-outsider table, elliptical focus and newer label/hover handling. Installing the engine alone does not add every atlas refinement. See the [viewer guide](VIEWER_GUIDE.md) and [validation checks](../evaluation/README.md) for the distinction.

## Worked example: published heart failure GSEA

[Open the finished heart failure map](https://lrbarrall.github.io/interactive-gene-set-enrichment-maps/reheat/). This example uses ReHeaT's published human left-ventricle GSEA results for end-stage heart failure. Follow the steps below to download the data, format it for the atlas viewer, build the same HTML, and publish a link. The map builder uses the published statistics. [Study](https://doi.org/10.1161/JAHA.120.019667) · [ReHeaT data source](https://github.com/saezlab/reheat/tree/3af79e23d1ce4245f5fa6c2baf13b1a57d37e0d8/data)

### 1. Set up Python and download the results

Download or clone this repository and open a terminal at its root. Use Python 3.12 and install the public wheel. The converter for this RDS example needs R with `Rscript` on your PATH. Base R is sufficient for conversion. The signed map builder uses Python and the supplied atlas viewer files.

```sh
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
python -m pip install software/build_interactive_enrichment_map-0.4.1-py3-none-any.whl
mkdir reheat-input
curl -fL https://raw.githubusercontent.com/saezlab/reheat/3af79e23d1ce4245f5fa6c2baf13b1a57d37e0d8/data/GSEA_results.rds -o reheat-input/GSEA_results.rds
```

You can also [download the original RDS in your browser](https://raw.githubusercontent.com/saezlab/reheat/3af79e23d1ce4245f5fa6c2baf13b1a57d37e0d8/data/GSEA_results.rds) and save it in the new `reheat-input` folder. The browser download also works without curl. The source file's SHA-256 is `f686de70fa1165c72722a30a1905e7e0be8ee86f8b86919fb7094ddaae52322f`.

### 2. Format the data as a tab-separated table

```sh
Rscript --vanilla examples/published_gsea/prepare_reheat.R reheat-input/GSEA_results.rds reheat-input/reheat_results.tsv
```

The [converter](../examples/published_gsea/prepare_reheat.R) flattens the leading-edge gene list into one cell per pathway, joins collection and pathway ID into a unique key, and records the correction method and scope. It checks the published BH q values against the original family of 5,998 tests. It writes the original P, q, ES and NES at full precision for GO rows. The optional third argument `--all-collections` is for local work with the upstream file under its source terms. Published pathway IDs are retained alongside readable labels.

To bring your own already-computed GSEA, add your export to a local input folder and save a UTF-8 TSV with the following headers. Keep all reported tests with usable signed scores. For a pathway with unavailable statistics, retain its row in your original full report and document its omission from the map input. Preserve the upstream adjustment method and family.

| Columns | What to provide |
| --- | --- |
| `uid`, `source`, `term_id`, `term` | A unique key such as `Reactome::R-HSA-123`, the collection, the native pathway ID, and a readable pathway name. |
| `source_url` | An optional HTTP(S) pathway-record link. |
| `pvalue`, `adjusted_pvalue` | The original probabilities from 0 to 1. Leave an unavailable adjusted value blank. |
| `hit_genes` | The leading-edge genes in one cell separated by semicolons, such as `LUM;ASPN;FNDC1`. Use one species and one identifier namespace. Export the leading edge from your GSEA software. |
| `adjustment_method`, `correction_scope` | The original method (such as `BH`) and the family it covered (such as `Pooled across all 5,998 tested pathways in five MSigDB collections`). |
| `tool`, `tool_version` | The software that generated the results and its version. Leave the version blank if unavailable. |
| `ES`, `NES`, `set_size` | Finite native enrichment score and normalized enrichment score, plus the number of tested genes in that gene set. Keep the score signs. |

For a clusterProfiler GSEA export, `p.adjust` maps to `adjusted_pvalue`, `enrichmentScore` maps to `ES`, and the slash-delimited `core_enrichment` column maps to semicolon-delimited `hit_genes`. Use Excel or a text editor for inspection if helpful. Save as tab-separated text and keep probability values at their original precision. The viewer preserves the declared correction family after display filtering.

### 3. Build and open the interactive map

From the repository root, run the public [signed map builder](../scripts/gsea/build_map.py). In PowerShell put the command on one line.

```sh
python scripts/gsea/build_map.py \
  --results reheat-input/reheat_results.tsv \
  --study "Human end-stage heart failure | ReHeaT GSEA" \
  --reference https://doi.org/10.1161/JAHA.120.019667 \
  --positive "higher in failing hearts" \
  --negative "lower in failing hearts" \
  --out my_reheat_map
```

For another dataset, replace the results path, title, source link and positive/negative labels to match its contrast. Choose a new output folder each time. Double-click `my_reheat_map/index.html` to open the self-contained viewer. Keep `provenance.json`, `map_data.json`, the SVGs and your original results alongside the HTML for reproducibility. The build runs locally.

The atlas display uses adjusted P < 0.05 with a declared correction method and scope. Exploratory terms need nominal P < 0.05 and at least three leading-edge genes. Links require two shared genes. The default leading-edge Jaccard cutoff is 0.375 for exploratory GSEA and 0.15 for corrected GSEA. Use `--similarity overlap` for the overlap coefficient or `--min-similarity` to apply a specified cutoff to both views. Groups need at least three terms. Exploratory terms need two neighbors before and after the 100-pathway cap. Ranking uses adjusted P, nominal P, descending leading-edge count and pathway identifier.

The ReHeaT GO example gives **96 exploratory pathways, 201 links and 16 groups**. The two corrected views are empty because no pathway reached pooled BH q < 0.05. The HTML opens in **Exploratory context**. Select any pathway to inspect signed NES and its exact leading-edge genes. Use **Gene labels** to see the genes shared with connected pathways. [Expected counts and source checksums](reheat/provenance.json)

### 4. Upload the HTML and share a link

1. For a local handoff, send `my_reheat_map/index.html`. The recipient can open it in a browser.
2. For a public link, use a GitHub repository where you can publish with Pages. Upload the generated `index.html` into the publishing folder. For example, use the root of a new public repository named `my-reheat-map`. In the repository, choose **Add file → Upload files**, select the generated HTML, and commit the upload. Put only files you intend to make public in that folder.
3. In **Settings → Pages → Build and deployment**, choose **Deploy from a branch**, then select the branch containing the file (commonly `main`) and the folder (for this example, `/(root)`). Save and wait for the deployment to finish. If your Pages site is already configured, put the file in its existing publishing location. [GitHub Pages setup](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)
4. Open the published URL shown in **Settings → Pages**. A root-level project page typically opens at `https://USERNAME.github.io/my-reheat-map/`. For a file at `heart-failure/index.html` inside the publishing folder, append `heart-failure/` to the site URL. Share the Pages URL so the recipient gets the interactive viewer.

## Worked example with corrected pathways

[Open the BrainSeq caudate map](https://lrbarrall.github.io/interactive-gene-set-enrichment-maps/caudate/). The [caudate fixture](../examples/caudate/gsea_results.tsv) contains 5,707 GO and Reactome rows, with original statistics from the 6,015-test family. Leading-edge genes are included for supplied pathways with nominal or adjusted P < 0.05. Run the signed builder from the repository root:

```sh
python scripts/gsea/build_map.py \
  --results examples/caudate/gsea_results.tsv \
  --study "BrainSeq caudate | GO and Reactome GSEA" \
  --reference https://doi.org/10.1038/s41593-022-01182-7 \
  --positive "higher in schizophrenia" --negative "lower in schizophrenia" \
  --input-note "GO and Reactome rows are shown. Adjusted P values use the original 6,015-test family." \
  --out my_caudate_map
```

Expect 31 corrected pathways, 80 links and four connected groups. The separate table lists 14 additional corrected pathways. The exploratory tab shows 78 pathways, 200 links and 13 groups. The viewer reports ranked entry, the cap and both degree filters. Blue and orange encode positive and negative signed NES. [Build manifest](caudate/provenance.json) · [Fixture provenance](../examples/caudate/source.json) · [Threshold analysis](../evaluation/README.md)

## Share your map

Share the generated HTML, or host `index.html` with GitHub Pages for a public interactive link. To make all build-manifest checksums independently verifiable, publish `provenance.json`, `map_data.json`, `map.svg` and `context.svg` alongside the viewer. The public demos publish all four files listed in each manifest. Opening HTML in GitHub's file browser displays source; Pages serves the viewer. Retain the input versions, configuration, software versions, full test table and checksums for reproducibility. Attribute the studies and annotation providers used. Shared-gene links represent membership overlap; they do not establish physical interactions, direction or independent genetic effects.

## Cite the tool

If you use this software, cite Barrall and Walss-Bass (2026), **build_interactive_enrichment_map**, version **0.4.1**, [Zenodo archive](https://doi.org/10.5281/zenodo.25065676). See [citation metadata](../CITATION.cff). Record the version, configuration and repository commit used; also cite your study data, annotation providers and analysis packages.
