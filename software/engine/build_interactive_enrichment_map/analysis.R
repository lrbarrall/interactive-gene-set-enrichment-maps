# MIT licensed original analysis code. GWAS gene-list ORA is not an LD-aware test.
suppressPackageStartupMessages({library(data.table);library(igraph);library(jsonlite)})
args<-commandArgs(trailingOnly=TRUE)
stopifnot(length(args)==3L)
input<-args[[1]];output<-args[[2]];cfg<-fromJSON(args[[3]],simplifyVector=TRUE)
dir.create(output,recursive=TRUE,showWarnings=FALSE)
sets<-fread(file.path(input,'sets.tsv'),na.strings=NULL)
background<-readLines(file.path(input,'background.txt'),warn=FALSE)
query<-readLines(file.path(input,'query.txt'),warn=FALSE)
memberships<-setNames(lapply(strsplit(sets$genes,';',fixed=TRUE),function(x)intersect(x,background)),sets$uid)
sets[,genes:=vapply(memberships,paste,collapse=';',FUN.VALUE=character(1))]
sets[,set_size:=lengths(memberships)]
sets<-sets[set_size>=cfg$min_set_size & set_size<=cfg$max_set_size]
memberships<-memberships[sets$uid]

ora<-function(Q) {
  d<-copy(sets);n<-length(Q);N<-length(background)
  hit_sets<-lapply(memberships,intersect,y=Q)
  d[,hits:=vapply(hit_sets,function(x)paste(sort(x),collapse=';'),character(1))]
  d[,hit_count:=lengths(hit_sets)]
  d[,pvalue:=phyper(hit_count-1,set_size,N-set_size,n,lower.tail=FALSE)]
  d[,q_global:=p.adjust(pvalue,method='BH')]
  d[,q_within_source:=p.adjust(pvalue,method='BH'),by=source]
  d[,`:=`(background_n=N,query_n=n,expected_hits=n*set_size/N,
            strict_FDR_supported=q_global<cfg$fdr_cutoff)]
  setorder(d,q_global,pvalue,source,term)
  d
}

build_network<-function(d) {
  eligible<-d[pvalue<cfg$nominal_p_cutoff & hit_count>=cfg$min_hits]
  selected<-character();audit<-list()
  # Source order is explicit; it also determines graph vertex order.
  sources<-c(names(cfg$caps),sort(setdiff(unique(d$source),names(cfg$caps))))
  for(src in sources) {
    kept<-character();cap<-cfg$caps[[src]]
    if(is.null(cap))cap<-cfg$default_source_cap
    # Keep source/vertex ordering identical when switching budgets off.
    if(identical(cfg$apply_source_caps,FALSE))cap<-Inf
    for(id in eligible[source==src,uid]) {
      similarities<-vapply(kept,function(k)length(intersect(memberships[[id]],memberships[[k]]))/length(union(memberships[[id]],memberships[[k]])),numeric(1))
      reason<-'selected';representative<-''
      if(length(similarities) && max(similarities)>=cfg$redundancy_jaccard) {
        reason<-'redundant_full_membership';representative<-kept[which.max(similarities)]
      } else if(length(kept)>=cap)reason<-'source_cap'
      else kept<-c(kept,id)
      audit[[length(audit)+1L]]<-data.table(uid=id,source=src,decision=reason,representative_uid=representative)
    }
    selected<-c(selected,kept)
  }
  d<-eligible[uid%in%selected]
  d[,source_group:=ifelse(grepl('^GO',source),'GO',ifelse(source%in%c('KEGG','Reactome'),source,'Other'))]
  e<-data.table(from=character(),to=character(),shared_n=integer(),jaccard=numeric(),shared_genes=character(),edge_type=character())
  rows<-list()
  if(nrow(d)>1L)for(i in seq_len(nrow(d)-1L))for(j in seq.int(i+1L,nrow(d))) {
    A<-strsplit(d$hits[i],';',fixed=TRUE)[[1]];B<-strsplit(d$hits[j],';',fixed=TRUE)[[1]]
    shared<-intersect(A,B);jac<-length(shared)/length(union(A,B))
    if(length(shared)>=cfg$min_shared_genes && jac>=cfg$min_jaccard)
      rows[[length(rows)+1L]]<-data.table(from=d$uid[i],to=d$uid[j],shared_n=length(shared),jaccard=jac,
        shared_genes=paste(sort(shared),collapse=';'),edge_type=paste(sort(c(d$source_group[i],d$source_group[j])),collapse='-'))
  }
  if(length(rows))e<-rbindlist(rows)
  d[,`:=`(initial_louvain=NA_integer_,module=NA_integer_)]
  if(nrow(d) && nrow(e)) {
    g<-graph_from_data_frame(e,directed=FALSE,vertices=data.table(name=d$uid));E(g)$weight<-e$jaccard
    set.seed(cfg$seed);communities<-cluster_louvain(g,weights=E(g)$weight)
    d[,initial_louvain:=as.integer(membership(communities)[uid])]
    module_index<-0L
    for(m in sort(unique(d$initial_louvain))) {
      sg<-induced_subgraph(g,vids=d[initial_louvain==m,uid]);cc<-components(sg)
      for(k in seq_along(cc$csize))if(cc$csize[k]>=cfg$min_module_terms) {
        module_index<-module_index+1L
        d[uid%in%V(sg)$name[cc$membership==k],module:=module_index]
      }
    }
  }
  module_audit<-d[,.(uid,source,term,initial_louvain,module,
    decision=ifelse(is.na(module),'excluded_small_or_isolated_module','retained'))]
  nodes<-d[!is.na(module)];edges<-e[from%in%nodes$uid & to%in%nodes$uid]
  list(nodes=nodes,edges=edges,eligible=eligible,module_audit=module_audit,
       selection_audit=if(length(audit))rbindlist(audit) else data.table(uid=character(),source=character(),decision=character(),representative_uid=character()))
}

all<-ora(query);network<-build_network(all);nodes<-network$nodes;edges<-network$edges
modules<-nodes[,.(term_count=.N,strict_FDR_supported=sum(strict_FDR_supported)),by=module]
modules[,`:=`(theme=paste('Module',module),color=rep(c('#00C8D7','#8B5CF6','#FFD166','#06D6A0','#E11DFF','#EF476F'),length.out=.N))]
if(nrow(modules)) {
  if(nrow(modules)==3L)modules[,`:=`(center_x=c(-3.8,0,3.8),center_y=c(-.4,1,-.4))]
  else {cols<-ceiling(sqrt(nrow(modules)));modules[,`:=`(center_x=((seq_len(.N)-1L)%%cols)*4.5,center_y=-floor((seq_len(.N)-1L)/cols)*4.5)]}
}
nodes[,`:=`(x=0.,y=0.,short_id=sprintf('N%04d',seq_len(.N)))]
set.seed(cfg$seed)
if(nrow(nodes)) {
  g<-graph_from_data_frame(edges,directed=FALSE,vertices=data.table(name=nodes$uid));E(g)$weight<-edges$jaccard
  for(m in modules$module) {
    ix<-which(nodes$module==m);sg<-induced_subgraph(g,vids=nodes$uid[ix])
    xy<-layout_with_fr(sg,weights=E(sg)$weight,niter=4000,grid='nogrid')
    xy<-sweep(xy,2,colMeans(xy));xy<-xy/max(max(abs(xy)),1e-8)*1.35
    nodes[ix,`:=`(x=xy[,1]+modules[module==m,center_x],y=xy[,2]+modules[module==m,center_y])]
  }
}
nodes[,label:=vapply(paste0(ifelse(strict_FDR_supported,'* ',''),source,': ',term),function(t)paste(strwrap(t,width=25),collapse='\n'),character(1))]
for(nm in c('nodes','edges','modules'))fwrite(get(nm),file.path(output,paste0('map_',nm,'.tsv')),sep='\t')
fwrite(all,file.path(output,'all_terms.tsv'),sep='\t')
fwrite(network$selection_audit,file.path(output,'selection_audit.tsv'),sep='\t')
fwrite(network$module_audit,file.path(output,'module_audit.tsv'),sep='\t')
fwrite(network$eligible,file.path(output,'eligible_terms.tsv'),sep='\t')

# Regional support and deletion sensitivity are optional descriptive diagnostics.
locus_file<-file.path(input,'gene_loci.tsv')
if(file.exists(locus_file)) {
  loci<-fread(locus_file,na.strings=NULL);mapping<-setNames(loci$locus,loci$gene)
  audit_dir<-file.path(output,'locus_audit');dir.create(audit_dir)
  supports<-function(values) {
    values<-values[nzchar(values)];loc<-unname(mapping[values]);counts<-table(loc)
    list(distinct_loci=length(counts),largest_locus_gene_count=if(length(counts))max(counts) else 0L,
         contributing_loci=paste(sort(names(counts)),collapse=';'))
  }
  term_support<-rbindlist(lapply(seq_len(nrow(nodes)),function(i)cbind(nodes[i,.(uid,term,hit_count)],as.data.table(supports(strsplit(nodes$hits[i],';',fixed=TRUE)[[1]])))) )
  edge_support<-rbindlist(lapply(seq_len(nrow(edges)),function(i)cbind(edges[i,.(from,to,shared_n)],as.data.table(supports(strsplit(edges$shared_genes[i],';',fixed=TRUE)[[1]])))) )
  if(!nrow(nodes))term_support<-data.table(uid=character(),term=character(),hit_count=integer(),distinct_loci=integer(),largest_locus_gene_count=integer(),contributing_loci=character())
  if(!nrow(edges))edge_support<-data.table(from=character(),to=character(),shared_n=integer(),distinct_loci=integer(),largest_locus_gene_count=integer(),contributing_loci=character())
  fwrite(term_support,file.path(audit_dir,'term_locus_support.tsv'),sep='\t');fwrite(edge_support,file.path(audit_dir,'edge_locus_support.tsv'),sep='\t')
  details<-list();sums<-list()
  for(loc in sort(unique(unname(mapping[query])))) {
    removed<-query[mapping[query]==loc];ret<-ora(setdiff(query,removed));rebuilt<-build_network(ret)
    accepted<-ret[match(nodes$uid,uid)]
    details[[length(details)+1L]]<-accepted[,.(removed_locus=loc,uid,hit_count,pvalue,q_global,
      retained_nominal=pvalue<cfg$nominal_p_cutoff & hit_count>=cfg$min_hits,
      retained_FDR=q_global<cfg$fdr_cutoff,retained_reconstructed=uid%in%rebuilt$nodes$uid)]
    sums[[length(sums)+1L]]<-data.table(removed_locus=loc,removed_genes=paste(removed,collapse=';'),
      removed_n=length(removed),retained_query_n=length(query)-length(removed),
      rebuilt_terms=nrow(rebuilt$nodes),rebuilt_edges=nrow(rebuilt$edges),
      accepted_nominal=sum(accepted$pvalue<cfg$nominal_p_cutoff & accepted$hit_count>=cfg$min_hits),
      accepted_FDR=sum(accepted$q_global<cfg$fdr_cutoff))
  }
  fwrite(rbindlist(sums),file.path(audit_dir,'leave_one_locus_out.tsv'),sep='\t')
  fwrite(rbindlist(details),file.path(audit_dir,'term_leave_out.tsv'),sep='\t')
}
summary<-list(tested_terms=nrow(all),eligible_terms=nrow(network$eligible),displayed_terms=nrow(nodes),
  edges=nrow(edges),modules=nrow(modules),module_sizes=unname(as.list(modules$term_count)),
  total_corrected_terms=sum(all$strict_FDR_supported),
  corrected_terms_in_module_graph=sum(nodes$strict_FDR_supported),
  strict_FDR_supported=sum(nodes$strict_FDR_supported),query_n=length(query),background_n=length(background),
  R_version=R.version.string,packages=setNames(lapply(c('data.table','igraph','jsonlite'),function(p)as.character(packageVersion(p))),c('data.table','igraph','jsonlite')))
write_json(summary,file.path(output,'summary.json'),pretty=TRUE,auto_unbox=TRUE,digits=NA)
writeLines(capture.output(sessionInfo()),file.path(output,'R_session_info.txt'))
cat(toJSON(summary,auto_unbox=TRUE),'\n')
