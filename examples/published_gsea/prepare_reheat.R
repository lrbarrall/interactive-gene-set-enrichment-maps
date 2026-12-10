# Convert published ReHeaT GSEA results to the public wheel's canonical TSV.
args <- commandArgs(trailingOnly = TRUE)
if (!length(args) %in% c(2L, 3L) ||
    (length(args) == 3L && args[3] != "--all-collections")) {
  stop("Usage: Rscript prepare_reheat.R INPUT_RDS OUTPUT_TSV [--all-collections]")
}
results <- as.data.frame(readRDS(args[1]))
scope <- sprintf("Pooled BH across all %s tested pathways in five ReHeaT MSigDB collections", nrow(results))
stopifnot(identical(results$padj, p.adjust(results$pval, method = "BH")),
          all(is.finite(results$NES)), all(is.finite(results$ES)))
labels <- c(MSIGDB_CANONICAL = "MSigDB Canonical", MSIGDB_HMARKS = "MSigDB Hallmark",
            MSIGDB_GO_CELLCOMP = "GO CC", MSIGDB_GO_BIOLPROC = "GO BP",
            MSIGDB_GO_MOLFUNC = "GO MF")
uid <- paste(results$database, results$pathway, sep = "::")
stopifnot(!anyDuplicated(uid), !anyNA(labels[results$database]))
genes <- vapply(results$leadingEdge, paste, collapse = ";", FUN.VALUE = character(1))
out <- data.frame(uid = uid, source = unname(labels[results$database]),
                  term_id = results$pathway, term = gsub("_", " ", results$pathway, fixed = TRUE),
                  source_url = "", pvalue = sprintf("%.17g", results$pval),
                  adjusted_pvalue = sprintf("%.17g", results$padj), hit_genes = genes,
                  adjustment_method = "BH", correction_scope = scope, tool = "fgsea",
                  tool_version = "1.14.0 (ReHeaT lockfile)",
                  NES = sprintf("%.17g", results$NES), ES = sprintf("%.17g", results$ES),
                  set_size = results$size, nMoreExtreme = results$nMoreExtreme)
# The distributed example uses GO annotations. The full source result is
# retrieved separately for local reproduction under the source terms.
if (length(args) == 2L) out <- out[out$source %in% c("GO BP", "GO CC", "GO MF"), ]
write.table(out, args[2], sep = "\t", row.names = FALSE, quote = FALSE)
