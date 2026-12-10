# Restore the package versions verified on both hosted platforms.
args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 1L) stop("Usage: Rscript scripts/install_r_dependencies.R R_LIBRARY")
lib <- args[[1]]
dir.create(lib, recursive = TRUE, showWarnings = FALSE)
lib <- normalizePath(lib)
.libPaths(c(lib, .Library), include.site = FALSE)
repo <- "https://cloud.r-project.org"
options(repos = c(CRAN = repo), timeout = 300)

script <- sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE))
# Rscript encodes spaces in the script path in commandArgs(FALSE).
script <- gsub("~+~", " ", script, fixed = TRUE)
lock <- read.delim(file.path(dirname(normalizePath(script)), "r-dependencies.lock.tsv"),
                   colClasses = "character")
versions <- setNames(lock$Version, lock$Package)
installed <- function() setNames(installed.packages(lib.loc = lib)[, "Version"],
                                  installed.packages(lib.loc = lib)[, "Package"])
missing <- names(versions)[is.na(installed()[names(versions)]) |
                           installed()[names(versions)] != versions]
if (length(missing)) {
    type <- if (.Platform$pkgType == "source") "source" else "binary"
    available <- available.packages(type = type)
    current <- missing[missing %in% rownames(available)]
    current <- current[available[current, "Version"] == versions[current]]

    # Install dependencies first, including versions that moved to the archive.
    dependency_order <- c("cli", "glue", "rlang", "lifecycle", "magrittr",
                          "pkgconfig", "vctrs", "cpp11", "data.table", "igraph", "jsonlite")
    stopifnot(setequal(dependency_order, names(versions)))
    source_index <- NULL
    for (pkg in intersect(dependency_order, missing)) {
        if (pkg %in% current) {
            install.packages(pkg, lib = lib, dependencies = FALSE, type = type)
        } else {
            if (is.null(source_index)) source_index <- available.packages(type = "source")
            filename <- paste0(pkg, "_", versions[[pkg]], ".tar.gz")
            directory <- if (pkg %in% rownames(source_index) &&
                             source_index[pkg, "Version"] == versions[[pkg]]) {
                "src/contrib"
            } else {
                paste0("src/contrib/Archive/", pkg)
            }
            install.packages(paste(repo, directory, filename, sep = "/"), lib = lib,
                             repos = NULL, type = "source", dependencies = FALSE)
        }
        if (!identical(unname(installed()[pkg]), versions[[pkg]])) {
            stop("Could not install locked version of ", pkg, ": ", versions[[pkg]])
        }
    }
}
resolved <- installed()[names(versions)]
stopifnot(identical(resolved, versions))
for (pkg in names(versions)) {
    if (!requireNamespace(pkg, quietly = TRUE) ||
        !length(find.package(pkg, lib.loc = lib, quiet = TRUE))) stop("Missing local package: ", pkg)
}
write.table(lock, file.path(lib, "r-versions.tsv"),
            sep = "\t", quote = FALSE, row.names = FALSE)
