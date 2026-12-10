# Restore the pinned CRAN closure using base R; no development library is copied.
args<-commandArgs(trailingOnly=TRUE)
if(length(args)!=2L)stop('Usage: Rscript --vanilla scripts/install_dependencies.R dependencies.dcf /path/to/R-library')
spec<-read.dcf(args[[1]]);lib<-path.expand(args[[2]])
dir.create(lib,recursive=TRUE,showWarnings=FALSE);lib<-normalizePath(lib,winslash='/')
.libPaths(c(lib,.Library))
options(repos=c(CRAN='https://cran.r-project.org'),timeout=600)
parse_dependencies<-function(s) {
  if(is.na(s)||!nzchar(s))return(character())
  trimws(sub(' *\\(.*$','',strsplit(s,',',fixed=TRUE)[[1]]))
}
remaining<-spec[,'Package'];order<-character()
while(length(remaining)) {
  ready<-remaining[vapply(remaining,function(p) {
    row<-spec[spec[,'Package']==p,,drop=FALSE]
    deps<-unique(unlist(lapply(row[1,intersect(colnames(row),c('Depends','Imports','LinkingTo'))],parse_dependencies)))
    !length(intersect(deps,remaining))
  },logical(1))]
  if(!length(ready))stop('Dependency cycle in lock specification')
  order<-c(order,ready);remaining<-setdiff(remaining,ready)
}
available<-NULL
for(p in order) {
  wanted<-spec[spec[,'Package']==p,'Version']
  desc<-file.path(lib,p,'DESCRIPTION')
  if(file.exists(desc) && read.dcf(desc)[1,'Version']==wanted)next
  if(is.null(available))available<-available.packages(repos=getOption('repos'))
  if(p%in%rownames(available) && available[p,'Version']==wanted) {
    install.packages(p,lib=lib,dependencies=FALSE)
  } else {
    # CRAN archive fallback preserves the version when current CRAN advances.
    url<-sprintf('https://cran.r-project.org/src/contrib/Archive/%s/%s_%s.tar.gz',p,p,wanted)
    install.packages(url,lib=lib,repos=NULL,type='source')
  }
  if(!file.exists(desc) || read.dcf(desc)[1,'Version']!=wanted)stop('Pinned installation failed: ',p,' ',wanted)
}
for(p in spec[,'Package'])stopifnot(startsWith(normalizePath(find.package(p),winslash='/'),paste0(lib,'/')))
write.table(installed.packages(lib.loc=lib)[,c('Package','Version')],file.path(lib,'installed_versions.tsv'),sep='\t',quote=FALSE,row.names=FALSE)
cat('Restored',nrow(spec),'pinned packages to',lib,'\n')
