# Reviewer checks and threshold analysis

The clean local run used macOS arm64, R 4.6.1, Python 3.9 and a new R package library installed directly from CRAN binaries. The wheel was installed in an empty Python environment. [R package versions](reviewer-r-macos-arm64.tsv)

- The original artificial ORA example returned 12 tests, nine corrected terms, nine links and three modules.
- The unequal-P example uses eight selected genes, a background of 40 and six size-eligible sets. One set has zero hits. Pathway memberships include genes outside the background to test exclusion. Exact Python hypergeometric probabilities, SciPy 1.13.1 survival probabilities and independently computed pooled BH agree with the engine's full test table. [Cross-check](ora-cross-check.tsv)
- The BrainSeq caudate fixture reproduces all 49 corrected pathway records from the published atlas view. At Jaccard 0.15, 34 pathways belong to four connected groups with 93 links and 15 appear in the separate corrected table. The fixture contains the corrected subset of the original 6,015-test family. Its context tab uses those supplied rows.
- The ReHeaT result uses the full upstream table of 5,998 estimates. At 0.15, 533 exploratory candidates lose 168 terms to the initial degree rule, 265 to the cap and 26 to the second degree rule. The display contains 74 terms, 185 links and nine groups.

## Jaccard sensitivity

The sweep varies only the minimum leading-edge Jaccard similarity at 0.10, 0.15, 0.20 and 0.25. Probabilities, leading edges, candidate criteria, cap ordering and postprocessing remain fixed. The two evaluations represent different evidence views. Within a view, the counts describe how the graph changes, not biological accuracy.

For caudate, increasing the threshold from 0.10 to 0.25 reduced the corrected network from 43 to 30 terms and 118 to 66 links. The largest group changed from 20 to 11 terms. In ReHeaT, 0.10 yielded a 37-term largest group, compared with 18 at 0.15. In ReHeaT, cap selection changes with the degree rule, so display size and largest group size need not be monotonic. The default 0.15 is a documented display setting. [Full sweep](jaccard_sweep.tsv)

Rebuild all checks with `bash scripts/check_examples.sh reviewer-output .Rlib-reviewer` after following the clean install instructions. For the sweep alone, run `python scripts/threshold_sweep.py --caudate examples/caudate/corrected_results.tsv --reheat reviewer-output/reheat.tsv --out sweep.tsv`.

[Feature comparison and source references](related_tools.md)
