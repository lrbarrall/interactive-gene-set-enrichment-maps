# Artificial starter inputs

Follow [Make your own map](../../docs/MAKE_YOUR_OWN_MAP.md). Run its commands from the repository root.

These original, MIT-licensed software examples contain artificial G001–G300 identifiers, 18 selected genes, nine overlapping process terms and three zero-hit controls. They are not study observations or biological pathway catalogues. Each process has ten eligible members and four selected hits; the nine terms form three triangles. The inputs originate from the build_interactive_enrichment_map software synthetic example.

With this configuration, the expected nine supported terms have one-sided hypergeometric P ≈ 0.001540236 and pooled BH q ≈ 0.002053648 across all twelve tests. Expect nine edges and three three-term groups in each engine evidence view. Test these values before replacing the inputs. A new output directory is required for each build.

The pinned R installer and dependency specification reproduce the study's ORA dependency closure. Installing from CRAN source archives may require the platform's R build tools. The public engine wheel is included under `software/` at the repository root; editable source is under `software/engine/`.
