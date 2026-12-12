# Execution record

The pre-run tag fixes the input universe, sampling, tasks, metrics and success criteria.
The first browser execution exposed a synchronization bug in the Cytoscape adapter.
The Angular Edge table could retain the previous row while its row count already
equalled the expected count for the new edge. The adapter now waits for the expected
edge identities before reading the rendered cells. The rerun preserves the frozen
tasks and scoring definitions. Dataset setup is reported separately from repeated
pair actions. The stale-settings simulation changes the recorded cutoff and checks
it against the expected cutoff while keeping the verified bytes fixed.

Mac setup used the Cytoscape 3.10.5 native command-file runner and EnrichmentMap
3.5.0. A local CyREST failure after installing the app was worked around using a
new Cytoscape instance and the same Generate Generic input and cutoff settings.
The three networks were saved together, then File → Export → Network to Web Page
→ Full web application produced the unmodified comparator bundle.
