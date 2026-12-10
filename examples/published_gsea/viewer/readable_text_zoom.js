// Minimum on-screen text sizes after camera fitting. A larger drawing may scroll.
function readableTextTargets(percent){
  const t=Math.max(0,Math.min(1,(Number(percent)-100)/700));
  return {pathway:12+28*t,gene:10+14*t};
}
function readableZoomChoice(fitScale,percent,moduleSelected,genesOn,levels){
  const factor=Number(percent)/100,targets=readableTextTargets(percent);
  const pathwayFont=(moduleSelected?32:20)*factor;
  let required=Math.max(1,targets.pathway/(pathwayFont*Math.max(fitScale,1e-9)));
  if(genesOn)required=Math.max(required,targets.gene/(15*factor*Math.max(fitScale,1e-9)));
  while(levels[levels.length-1]<required*1.6)levels.push(levels[levels.length-1]*1.3);
  return levels.findIndex(value=>value>=required-1e-9);
}
