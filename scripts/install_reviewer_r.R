# Install the reviewer environment into a clean project-local directory.
args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 1L) stop("Usage: Rscript scripts/install_reviewer_r.R R_LIBRARY")
lib <- args[[1]]
dir.create(lib, recursive = TRUE, showWarnings = FALSE)
lib <- normalizePath(lib)
.libPaths(c(lib, .Library), include.site = FALSE)
options(repos = c(CRAN = "https://cloud.r-project.org"), timeout = 300)
packages <- read.dcf("examples/make_your_own_map/dependencies.dcf")[, "Package"]
# Using release binaries on macOS avoids compilation of archived source.
# Linux GitHub runners receive prebuilt dependencies from setup-r-dependencies.
needed <- setdiff(packages, rownames(installed.packages(lib.loc = lib)))
if (length(needed)) install.packages(needed, lib = lib, dependencies = FALSE,
                                    type = if (.Platform$pkgType == "source") "source" else "binary")
for (pkg in packages) {
    if (!requireNamespace(pkg, quietly = TRUE) ||
        !length(find.package(pkg, lib.loc = lib, quiet = TRUE))) stop("Missing local package: ", pkg)
}
write.table(installed.packages(lib.loc = lib)[packages, c("Package", "Version")],
            file.path(lib, "reviewer-versions.tsv"), sep = "\t", quote = FALSE, row.names = FALSE)
