# Recipient effort and scale measurement

This extends recipient-benchmark-protocol-v1 with measures of scripted recipient
effort and performance. Compare the same 32 pair tasks and three module tasks
in the standalone viewer and Cytoscape web application. Report files, bytes,
additional software installations beyond a browser, archive extraction, observed
web requests, and user-interface operations. Use the shortest repeatable route
available with ordinary browser controls. Count field edits, clicks, dropdown
selections and successful scroll actions separately. Keep one-time setup separate
from repeated tasks. If a task needs an internal selection call or uses evidence
tables, explicitly identify it and report those operations separately. A click may
open a table containing several answers. Record exact match, precision and recall
against the frozen reference sets. Use the same 1440 by 1000 viewport. Distinguish
text omitted by an SVG label, text clipped by the viewport, rows outside the
viewport, and exact lists retained in a detail table. The complete edge table is
the Cytoscape comparison surface when no dedicated on-link gene label is present.
This is browser automation and no person performs the tasks.

For scale use the v0.4.1 GSEA table-to-map build on this Mac and a GitHub-hosted
Ubuntu machine. Run the ReHeaT GO table at display caps of 25, 50, 100 and 250,
holding Jaccard at 0.375. Preserve the shipped cap of 100 in the release. For
controlled topology supply 25, 100, 250, 500 and 1,000 synthetic pathways in
groups of five and ten, with a shared gene block within each group. The 25-pathway
condition uses groups of five only. Synthetic rows carry nominal evidence and no
corrected significance. Each group has complete internal links and no links to
other groups. Embed the same file-generation code and pinned application version
on both machines. The harness sets the builder cap in process only. Conditions
above the shipped cap are experimental. Build times begin just before Python is
launched and end after it writes outputs. They exclude fetching dependencies and
normalizing the real input table. Record each build time, actual displayed pathway
and link counts, and uncompressed HTML bytes. Repeat builds three times.

For browser performance use the same viewport and Playwright-pinned Chromium in
both environments, a fresh browser context per observation and external requests
blocked. Measure local navigation until the expected number of pathway markers
and links is present and two animation frames have passed. Measure pathway focus
from clicking an adjacent pathway label programmatically to the expected focus
table row and two animation frames. Measure three observations per condition
and keep the samples. Use the highest-degree pathway, breaking ties by identifier,
so the focus case is specified before the run. Allow up to 90 seconds for a browser
operation and report incomplete conditions. The test measures browser completion
on headless desktop setups. It neither measures perceived usability nor defines
a generally supported graph size.
