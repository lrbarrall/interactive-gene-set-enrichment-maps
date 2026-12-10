# Descriptive consensus cores on the fixed pre-module graph. No new enrichment tests.
suppressPackageStartupMessages({library(data.table);library(igraph);library(jsonlite)})
args<-commandArgs(TRUE);tables<-args[1];out<-args[2];cfg<-fromJSON(args[3]);dir.create(out,recursive=TRUE,showWarnings=FALSE)
nr<-if(is.null(cfg$stability_runs))100L else as.integer(cfg$stability_runs)
cutoff<-if(is.null(cfg$consensus_cutoff)).8 else cfg$consensus_cutoff
method<-if(length(args)>=4)args[4] else 'louvain'
all<-fread(file.path(tables,'all_terms.tsv'));audit<-fread(file.path(tables,'module_audit.tsv'))
d<-all[match(audit$uid,uid)];stopifnot(!anyNA(d$uid));n<-nrow(d)
if(!n) {
 empty<-data.table(uid=character(),source=character(),term=character(),q_global=numeric(),pvalue=numeric(),stable_core=integer(),retention_frequency=numeric(),within_core_coassignment=numeric(),best_core_coassignment=numeric(),consensus_assessed=logical())
 fwrite(empty,file.path(out,'consensus_terms.tsv'),sep='\t')
 fwrite(data.table(stable_core=integer(),term_count=integer(),representative_uid=character(),label=character(),min_pairwise_coassignment=numeric()),file.path(out,'consensus_cores.tsv'),sep='\t')
 fwrite(data.table(uid=character()),file.path(out,'coassignment.tsv'),sep='\t')
 write_json(list(algorithm=method,runs=nr,pre_module_terms=0,pre_module_edges=0,stable_cores=0,stable_core_terms=0,scope='No representative terms; no clustering performed.'),file.path(out,'protocol.json'),pretty=TRUE,auto_unbox=TRUE)
 quit(status=0)
}
hits<-lapply(strsplit(d$hits,';',fixed=TRUE),function(x)x[nzchar(x)])
edges<-list()
if(n>1)for(i in seq_len(n-1))for(j in seq.int(i+1,n)) {
 shared<-length(intersect(hits[[i]],hits[[j]]));J<-shared/length(union(hits[[i]],hits[[j]]))
 if(shared>=cfg$min_shared_genes && J>=cfg$min_jaccard)edges[[length(edges)+1L]]<-data.table(from=d$uid[i],to=d$uid[j],weight=J)
}
e<-if(length(edges))rbindlist(edges) else data.table(from=character(),to=character(),weight=numeric())
g<-graph_from_data_frame(e,directed=FALSE,vertices=d$uid)
assign_partition<-function(seed) {
 if(!n || !nrow(e))return(list(labels=seq_len(n),retained=rep(FALSE,n)))
 set.seed(seed)
 raw<-if(method=='leiden')membership(cluster_leiden(g,objective_function='modularity',weights=E(g)$weight,resolution=1,n_iterations=10)) else membership(cluster_louvain(g,weights=E(g)$weight,resolution=1))
 labels<-seq_len(n);kept<-rep(FALSE,n);m<-n
 for(k in unique(raw)) {
  ids<-which(raw==k);sg<-induced_subgraph(g,vids=V(g)[ids]);cc<-components(sg)
  for(c in seq_along(cc$csize))if(cc$csize[c]>=cfg$min_module_terms) {
   m<-m+1L;ix<-match(V(sg)$name[cc$membership==c],d$uid);labels[ix]<-m;kept[ix]<-TRUE
  }
 }
 list(labels=labels,retained=kept)
}
reference<-assign_partition(cfg$seed);C<-matrix(0,n,n,dimnames=list(d$uid,d$uid));retention<-numeric(n);runs<-list();members<-list()
ari<-function(a,b){
 if(length(a)<2)return(1)
 t<-table(a,b);choose2<-function(x)x*(x-1)/2;N<-length(a);ex<-sum(choose2(rowSums(t)))*sum(choose2(colSums(t)))/choose2(N)
 den<-(sum(choose2(rowSums(t)))+sum(choose2(colSums(t))))/2-ex
 if(abs(den)<1e-14)return(as.numeric(identical(outer(a,a,'=='),outer(b,b,'=='))))
 (sum(choose2(t))-ex)/den
}
if(nr>0)for(i in seq_len(nr)) {
 p<-assign_partition(cfg$seed+i-1L);C<-C+outer(p$labels,p$labels,'==');retention<-retention+p$retained
 runs[[i]]<-data.table(seed=cfg$seed+i-1L,algorithm=method,ARI_to_same_algorithm_seed149=ari(p$labels,reference$labels),displayed_terms=sum(p$retained),modules=length(unique(p$labels[p$retained])))
 members[[i]]<-data.table(seed=cfg$seed+i-1L,uid=d$uid,partition=p$labels,retained=p$retained)
}
if(nr>0){C<-C/nr;retention<-retention/nr}
core<-integer(n)
if(n>1 && nr>0) {
 hc<-hclust(as.dist(1-C),method='complete');cl<-cutree(hc,h=1-cutoff+1e-12);m<-0L
 for(k in unique(cl)) {
  sg<-induced_subgraph(g,vids=d$uid[cl==k]);cc<-components(sg)
  for(c in seq_along(cc$csize))if(cc$csize[c]>=cfg$min_module_terms) {
   m<-m+1L;core[match(V(sg)$name[cc$membership==c],d$uid)]<-m
  }
 }
}
result<-d[,.(uid,source,term,q_global,pvalue)];result[,`:=`(stable_core=core,retention_frequency=retention,within_core_coassignment=NA_real_,best_core_coassignment=NA_real_,consensus_assessed=nr>0)]
themes<-list()
for(k in sort(unique(core[core>0]))) {
 ids<-which(core==k);representative<-result[ids][order(q_global,pvalue,uid)][1]
 label<-paste0(representative$source,': ',representative$term)
 themes[[length(themes)+1L]]<-data.table(stable_core=k,term_count=length(ids),representative_uid=representative$uid,label=label,min_pairwise_coassignment=min(C[ids,ids][upper.tri(C[ids,ids])]))
 for(i in ids)result$within_core_coassignment[i]<-mean(C[i,setdiff(ids,i)])
}
if(any(core>0))for(i in seq_len(n))result$best_core_coassignment[i]<-max(vapply(sort(unique(core[core>0])),function(k){ids<-setdiff(which(core==k),i);if(length(ids))mean(C[i,ids]) else 0},numeric(1)))
fwrite(result,file.path(out,'consensus_terms.tsv'),sep='\t')
fwrite(if(length(themes))rbindlist(themes) else data.table(stable_core=integer(),term_count=integer(),representative_uid=character(),label=character(),min_pairwise_coassignment=numeric()),file.path(out,'consensus_cores.tsv'),sep='\t')
fwrite(as.data.table(C,keep.rownames='uid'),file.path(out,'coassignment.tsv'),sep='\t')
if(length(runs))fwrite(rbindlist(runs),file.path(out,'runs.tsv'),sep='\t')
if(length(members))fwrite(rbindlist(members),file.path(out,'memberships.tsv'),sep='\t')
write_json(list(algorithm=method,runs=nr,seed_start=cfg$seed,seed_end=cfg$seed+nr-1L,coassignment_cutoff=cutoff,consensus='Complete-linkage on 1-coassignment, cut at 0.2 by default; split by original-graph connectivity; cores need >= configured min_module_terms. Unassigned terms are uncertain, not negative biological findings.',scope='Fixed pre-module representative graph; excluded terms are individual singletons for coassignment and ARI. No biological validation or enrichment significance is assigned.',pre_module_terms=n,pre_module_edges=nrow(e),stable_cores=length(themes),stable_core_terms=sum(core>0),reference_retained_uids=d$uid[reference$retained],R=R.version.string,igraph=as.character(packageVersion('igraph'))),file.path(out,'protocol.json'),pretty=TRUE,auto_unbox=TRUE,digits=NA)
cat(method,n,'terms;',length(themes),'stable cores;',sum(core>0),'core terms\n')
