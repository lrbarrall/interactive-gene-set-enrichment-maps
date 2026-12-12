# Scripted recipient benchmark for release 0.4.1

Protocol version 1. Freeze this file and the analysis scripts under the tag
`recipient-benchmark-protocol-v1` before generating benchmark results.
This is a developer-run artifact benchmark. It enrols no people and makes
no claim about time to complete a task, usability or statistical power.

## Inputs and comparison arms

Use the tagged v0.4.1 caudate corrected GSEA (Jaccard ≥ 0.15), ReHeaT
GO exploratory GSEA (Jaccard ≥ 0.375), and the v0.4.1 pooled caudate
GO Biological Process ORA rebuild (corrected, Jaccard ≥ 0.15).
The GSEA views are in the release's docs directories. Obtain canonical ReHeaT
results and reconstruct the frozen ORA memberships using the Zenodo v0.4.1
reproduction instructions. Verify the viewer, provenance and source hashes.
Use the original BH families for scoring provenance (6,015, 5,998 and 3,228
tests, respectively), not the number of pathways handed to the comparator.

Compare the standalone project HTML with its companion provenance JSON
against Cytoscape 3.10.5 with EnrichmentMap 3.5.0 using the Generic input and
its native Full web application export. Supply Cytoscape exactly the
pathways displayed in the chosen project view and their unmodified leading-edge
or query-hit memberships. Use stable IDs as generic names to avoid merging
pathways with the same description. Pass the original P and adjusted P
values, allow values through at 1.0, use the stated similarity cutoffs and
disable expression filtering. No metadata are manually appended to either
recipient artifact. Conditional matching isolates evidence presentation on a
shared pathway universe. It does not compare native pathway selection or a
Cytoscape workflow that starts from expression data. Earlier aPEAR, GeDi and
GeneFEAST walkthroughs are separate and are not pooled with these outcomes.

## Tasks and scoring

- Pair lookup. Independently calculate intersections and Jaccard values from
  the supplied pathway memberships. Take all eligible pairs in the shared
  universe with at least two shared genes and Jaccard at or above threshold.
  Sample up to three links in each stratum formed by Jaccard below 0.5 or
  at least 0.5, and shared gene counts below 20 or at least 20. Rank pairs
  within strata by SHA-256 of seed 20261211, dataset ID and sorted stable IDs.
  Sampled pairs unavailable in an artifact score as missing. Read the entire
  set from the rendered pathway details or browser Edge table. Report exact
  match, precision, recall and missing links. Also report total eligible-pair
  coverage from the two graph records, separately from rendered-task success.
- Module lookup. In each dataset choose a project module with at least three
  internal reference links. Prefer modules with a non-empty intersection across
  every link, then rank by descending internal edge count and ascending module
  ID. Use exactly those reference links for both arms. Read the full set from
  each link and intersect the recovered lists. A missing or incorrect link list
  fails the module task even when its intersection happens to match. Report
  whether all link lists are available together in the rendered details table
  or after selecting the module's links in the browser Edge table.
- Provenance. For each task suite identify the similarity cutoff, original
  multiple-testing family size and map builder version from the received
  artifact. The browser export's generator version identifies Cytoscape, not
  necessarily the EnrichmentMap app. Report each field found and its location.
  A field must be explicit in the delivered artifact. Provenance can be read
  from the supplied manifest or viewer evidence data. Archive README files
  and upstream input tables are outside the recipient artifact.
- Integrity. Keep an independently trusted copy of the project's manifest.
  Apply a deterministic one-byte-equivalent file edit (append a newline) to
  a copy of each viewer and its corresponding Cytoscape network data file.
  Check unchanged and altered files using the stock delivered checksum
  workflow. Report unavailable checks separately from incorrect detections.
  Also evaluate whether an explicit different cutoff in a self-consistent
  manifest is flagged against the expected cutoff, using a simulated stale
  manifest case. This tests settings comparison and is not a full rebuild.

## Burden and environment

Browser tasks run in a clean Chrome context with external HTTP(S) blocked.
If the complete Cytoscape folder fails under file URLs, record that and try
loopback HTTP separately without counting it as an offline file success.
Use the same scripts and 1440 × 1000 viewport for both arms. Programmatic
controls are permitted for repeatable retrieval. Report recorded control
operations as script operations, not estimates of user clicks. Each pair
starts with fresh selection, and module retrieval can batch edge selection.
Record required recipient files, uncompressed bytes, runtimes and external
requests for the complete three-dataset bundle, with viewing and provenance
requirements reported separately. Exclude OS-generated .DS_Store files.
Report integrity per altered file. The manifest remains separate from the
project HTML. This initial benchmark leaves multi-machine scaling, additional
competitor workflows, competitor-favored tasks and user testing for later work.

## Execution

Place each project HTML, its provenance and map data in a dataset directory,
with canonical input at the paths described by the preparation script. Run
`prepare.py` to write the frozen tasks and generic EnrichmentMap input.
Build the three networks in Cytoscape, then export Full web application and
extract it into `cy-web/web_session`. Run `browser.cjs` with Playwright and
Chrome. Finally run `score.py` to verify both artifact routes and aggregate
the matched results. Keep logs, the frozen task file and hashes in the report.
