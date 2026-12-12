const fs = require('node:fs');
const path = require('node:path');
const http = require('node:http');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');
const [directory, executablePath] = process.argv.slice(2);
const root = path.resolve(directory);
const tasks = JSON.parse(fs.readFileSync(path.join(root,'tasks.json')));
const cyFolder = path.join(root,'cy-web/web_session');
const fileUrl = f => pathToFileURL(f).href;
const httpServer = http.createServer((request, response) => {
  const relative = new URL(request.url,'http://127.0.0.1').pathname.slice(1) || 'index.html';
  const file = path.resolve(cyFolder,relative);
  if (!file.startsWith(cyFolder+path.sep) || !fs.existsSync(file) || !fs.statSync(file).isFile()) {
    response.writeHead(404).end(); return;
  }
  const mime = {'.html':'text/html','.js':'text/javascript','.css':'text/css','.svg':'image/svg+xml'};
  response.writeHead(200,{'Content-Type':mime[path.extname(file)] || 'application/octet-stream'});
  fs.createReadStream(file).pipe(response);
});
async function open(browser, url, loopback) {
  const context=await browser.newContext({viewport:{width:1440,height:1000},serviceWorkers:'block'});
  const external=[];
  await context.route(/^https?:/, route=>{
    const target=route.request().url();
    if(loopback && target.startsWith(loopback+'/')) return route.continue();
    external.push(target); return route.abort();
  });
  const page=await context.newPage();
  try {
    await page.goto(url,{waitUntil:'load',timeout:15000});
    return {context,page,external};
  } catch(error) { await context.close(); throw error; }
}
const tokenize = text => text.split(/[,;]\s*/).map(x=>x.trim()).filter(Boolean);
const orderedKey = (a,b) => [a,b].sort().join('|');
async function checkProject(browser,name,task) {
  const {page,context,external}=await open(browser,fileUrl(path.join(root,name,'index.html')));
  try {
    const frame=page.frameLocator('#map-frame');
    await frame.locator('#network .node-marker').first().waitFor({timeout:7000});
    const readRow = async (locator, column) => {
      const cells=await locator.locator('td').nth(column).allTextContents();
      return cells.length===1?tokenize(cells[0]):null;
    };
    const pairs={};
    for(const k of task.pairs) {
      const {a,b}=task.reference[k];
      await frame.locator('#reset').evaluate(e=>e.click());
      await frame.locator(`#network .label-group[data-id="${a}"]`).evaluate(e=>e.dispatchEvent(new MouseEvent('click',{bubbles:true})));
      const row=frame.locator('#details table tbody tr').filter({
        has:frame.getByRole('button',{name:task.nodes[b].label,exact:true})
      });
      pairs[k]=await readRow(row,1);
    }
    await frame.locator('#reset').evaluate(e=>e.click());
    const moduleLabel=frame.locator(`#network .module-label[data-module="${task.module.id}"]`);
    let module=null;
    if (await moduleLabel.count()===1) {
      await moduleLabel.evaluate(e=>e.dispatchEvent(new MouseEvent('click',{bubbles:true})));
      const rows=await frame.locator('#details table tbody tr').evaluateAll(
        rows=>rows.map(row=>[row.dataset.source,row.dataset.target,row.cells[2]?.textContent]));
      module=Object.fromEntries(rows.filter(([a,b,t])=>a&&b&&t).map(([a,b,t])=>[orderedKey(a,b),tokenize(t)]));
    }
    const data=await page.evaluate(view=>{
      const map=window.__enrichmentMap;
      return map.views[view].nodes.map(n=>n.correction_scope).filter(Boolean);
    },task.view);
    return {pairs,module,correctionScopes:[...new Set(data)],external,
            pairRoute:['reset selection','select named pathway'],moduleRoute:['reset selection','select module']};
  } finally {await context.close();}
}
async function checkCy(browser,name,task,origin) {
  const errors=[];
  for(const base of [null,origin]) {
    const {context,page,external}=await open(browser,base?base+'/index.html':fileUrl(path.join(cyFolder,'index.html')),base);
    try {
      await page.locator('#network canvas').first().waitFor({timeout:6000});
      const selector=page.locator('#network-selector');
      await selector.selectOption({label:name});
      const cyIds=Object.fromEntries(Object.values(task.nodes).map(n=>[n.cy_id,n.id]));
      await page.waitForFunction(ids=>{
        const cy=window.jQuery('#network').cytoscape('get');
        return cy?.nodes().length===Object.keys(ids).length &&
               cy.nodes().some(n=>Object.hasOwn(ids,n.data('name')?.toUpperCase()));
      },cyIds);
      const coverage=await page.evaluate(ids=>{
        const cy=window.jQuery('#network').cytoscape('get');
        return cy.edges().map(e=>[e.source(),e.target()].map(n=>ids[n.data('name').toUpperCase()]));
      },cyIds);
      if(coverage.some(ids=>ids.some(x=>!x))) throw Error('Unmapped Cytoscape endpoint');
      await page.locator('[ng-click="toggleTableBrowser()"]').click();
      await page.getByText('Edge',{exact:true}).click();
      const collect=async keys=>{
        const wanted=keys.map(k=>{
          const {a,b}=task.reference[k];
          return [task.nodes[a].cy_id,task.nodes[b].cy_id].sort().join('|');
        });
        const selected=await page.evaluate(wanted=>{
          const cy=window.jQuery('#network').cytoscape('get');
          const key=e=>[e.source(),e.target()].map(n=>n.data('name').toUpperCase()).sort().join('|');
          cy.edges(':selected').unselect();
          const matches=cy.edges().filter((_,e)=>wanted.includes(key(e)));
          matches.select();
          return matches.map(e=>key(e));
        },wanted);
        const rows=page.locator('#table-view .tab-pane.active tbody tr');
        await page.waitForFunction(expected=>{
          const pane=document.querySelector('#table-view .tab-pane.active');
          const heads=[...pane.querySelectorAll('thead td')].map(td=>td.textContent.trim());
          const col=heads.indexOf('name');
          if(col<0) return false;
          const keys=[...pane.querySelectorAll('tbody tr')].map(r=>
            r.cells[col]?.textContent.match(/[A-Z]+_\d+/g)?.sort().join('|'));
          return keys.length===expected.length && keys.every(key=>expected.includes(key)) &&
                 expected.every(key=>keys.includes(key));
        },selected);
        const observed=await rows.evaluateAll(rows=>rows.map(r=>[...r.cells].map(c=>c.textContent.trim())));
        const headings=await page.locator('#table-view .tab-pane.active thead td').allTextContents();
        const nameCol=headings.indexOf('name'), genesCol=headings.indexOf('EnrichmentMap_Overlap_genes');
        if(nameCol<0||genesCol<0) throw Error('Expected native Edge table columns');
        return Object.fromEntries(observed.map(row=>{
          const ids=row[nameCol].match(/[A-Z]+_\d+/g).map(k=>cyIds[k]);
          return [orderedKey(...ids),JSON.parse(row[genesCol])];
        }));
      };
      const pairs={};
      for(const k of task.pairs) pairs[k]=(await collect([k]))[k]??null;
      const module=await collect(task.module.edges);
      return {entry:base?'loopback':'file',errors,external,pairs,module,coverage:coverage.map(ids=>orderedKey(...ids)),
              pairRoute:['clear prior selection and select target edge'],
              datasetSetup:['select dataset','show table','open Edge tab'],
              moduleRoute:['select dataset','show table','open Edge tab','select target edges in one batch']};
    } catch(error) {
      errors.push(String(error));
    } finally {await context.close();}
  }
  return {errors,pairs:{},module:null,coverage:[]};
}
(async()=>{
  const browser=await chromium.launch({executablePath,headless:true,args:['--disable-background-networking']});
  await new Promise(resolve=>httpServer.listen(0,'127.0.0.1',resolve));
  const origin='http://127.0.0.1:'+httpServer.address().port;
  try {
    const results={browser:browser.version(),platform:process.platform,datasets:{}};
    for(const [name,task] of Object.entries(tasks)) {
      const project=await checkProject(browser,name,task).catch(e=>({error:String(e),pairs:{},module:null}));
      const cytoscape=await checkCy(browser,name,task,origin);
      results.datasets[name]={project,cytoscape};
    }
    fs.writeFileSync(path.join(root,'browser.json'),JSON.stringify(results,null,2)+'\n');
  } finally {await browser.close();httpServer.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
