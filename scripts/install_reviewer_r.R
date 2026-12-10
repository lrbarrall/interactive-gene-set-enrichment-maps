# Compatibility entry point for the original installation command.
script <- sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE))
# Rscript encodes spaces in the script path in commandArgs(FALSE).
script <- gsub("~+~", " ", script, fixed = TRUE)
installer <- file.path(dirname(normalizePath(script)), "install_r_dependencies.R")
status <- system2(file.path(R.home("bin"), "Rscript"),
                  c("--vanilla", shQuote(installer), shQuote(commandArgs(TRUE))))
if (status == 0L) {
    library_dir <- commandArgs(TRUE)[[1]]
    report <- file.path(library_dir, "r-versions.tsv")
    if (!file.copy(report, file.path(library_dir, "reviewer-versions.tsv"),
                   overwrite = TRUE)) quit(status = 1L)
}
quit(status = status)
