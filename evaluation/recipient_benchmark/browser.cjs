const fs = require('node:fs');
const path = require('node:path');
const http = require('node:http');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');
const [directory, executablePath, mode] = process.argv.slice(2);
const measureEffort = mode === '--effort';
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
  const localFiles = new Set();
  await context.route(/^https?:/, route=>{
    const target=route.request().url();
    if(loopback && target.startsWith(loopback+'/')) return route.continue();
    external.push(target); return route.abort();
  });
  const page=await context.newPage();
  page.on('request', request => { if(request.url().startsWith('file:')) localFiles.add(request.url()); });
  try {
    await page.goto(url,{waitUntil:'load',timeout:15000});
    return {context,page,external,localFiles};
  } catch(error) { await context.close(); throw error; }
}
const tokenize = text => text.split(/[,;]\s*/).map(x=>x.trim()).filter(Boolean);
const orderedKey = (a,b) => [a,b].sort().join('|');
async function checkProject(browser,name,task) {
  const {page,context,external,localFiles}=await open(browser,fileUrl(path.join(root,name,'index.html')));
  try {
    const frame=page.frameLocator('#map-frame');
    await frame.locator('#network .node-marker').first().waitFor({timeout:7000});
    const readRow = async (locator, column) => {
      const cells=await locator.locator('td').nth(column).allTextContents();
      return cells.length===1?tokenize(cells[0]):null;
    };
    const actions={clicks:0, internal:0, scrolls:0};
    async function select(locator, fallback) {
      if (measureEffort) {
        try {
          await locator.click({timeout:900});
          actions.clicks++;
          return;
        } catch (err) {
          if (err.name !== 'TimeoutError') throw err;
        }
      }
      await locator.evaluate(fallback);
      actions.internal++;
    }
    const click = node => node.click();
    const dispatch = node => node.dispatchEvent(new MouseEvent('click',{bubbles:true}));
    const pairs={};
    for(const k of task.pairs) {
      const {a,b}=task.reference[k];
      await select(frame.locator('#reset'),click);
      await select(frame.locator(`#network .label-group[data-id="${a}"]`),dispatch);
      const row=frame.locator('#details table tbody tr').filter({
        has:frame.getByRole('button',{name:task.nodes[b].label,exact:true})
      });
      if (measureEffort && (await row.count())===1) {
        const before=await row.boundingBox();
        if (before && (before.y<0 || before.y+before.height>page.viewportSize().height)) {
          await row.scrollIntoViewIfNeeded();
          const after=await row.boundingBox();
          if (after && Math.abs(after.y-before.y)>1) actions.scrolls++;
        }
      }
      pairs[k]=await readRow(row,1);
    }
    const pairActions={...actions};
    await select(frame.locator('#reset'),click);
    const moduleLabel=frame.locator(`#network .module-label[data-module="${task.module.id}"]`);
    let module=null, moduleRows;
    if (await moduleLabel.count()===1) {
      await select(moduleLabel,dispatch);
      const rows=await frame.locator('#details table tbody tr').evaluateAll(
        rows=>rows.map(row=>[row.dataset.source,row.dataset.target,row.cells[2]?.textContent]));
      module=Object.fromEntries(rows.filter(([a,b,t])=>a&&b&&t).map(([a,b,t])=>[orderedKey(a,b),tokenize(t)]));
      if (measureEffort) moduleRows=await frame.locator('#details table tbody tr').evaluateAll(rows=>rows
        .filter(row=>row.dataset.source&&row.dataset.target)
        .map(row=>{
          const cell=row.cells[2];
          const css=getComputedStyle(cell);
          return {a:row.dataset.source,b:row.dataset.target,
            clippedInternally:css.overflowX!=='visible' && cell.scrollWidth>cell.clientWidth+1};
        }));
    }
    const moduleActions=Object.fromEntries(Object.entries(actions).map(([key,value])=>[key,value-pairActions[key]]));
    let labels, labelSetup, labelScroll;
    if (measureEffort) {
      const beforeToggle={...actions};
      const toggle=frame.locator('#show-edge-genes');
      if (!(await toggle.isChecked())) {
        await select(frame.locator('label[for="show-edge-genes"]').or(toggle.locator('..')).first(), click);
        if (!(await toggle.isChecked())) {
          await toggle.evaluate(el=>el.click());
          actions.internal++;
        }
      }
      await frame.locator('#network').evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
      labelSetup=Object.fromEntries(Object.entries(actions).map(([key,value])=>[key,value-beforeToggle[key]]));
      labels=await frame.locator('.edge-gene-label').evaluateAll(items=>items.map(item=>{
        const text=item.querySelector('text');
        const parts=[...text.querySelectorAll('tspan')].map(e=>e.textContent);
        const rect=text.getBoundingClientRect();
        let element=item;
        let shown=rect.width>0&&rect.height>0;
        while (element && shown) {
          const css=getComputedStyle(element);
          shown=css.visibility!=='hidden' && css.display!=='none' && Number(css.opacity)>0;
          element=element.parentElement;
        }
        return {
          a:item.dataset.source,b:item.dataset.target,text:parts.length?parts.join(' '):text.textContent,shown,
          rect:[rect.top,rect.right,rect.bottom,rect.left],
          viewport:[innerWidth,innerHeight],
          fontPx:parseFloat(getComputedStyle(text).fontSize)
        };
      }));
      const outerFrame=page.locator('#map-frame');
      const frameRect=await outerFrame.boundingBox();
      const viewport=page.viewportSize();
      const clipped=(l,position)=>l.shown && (
        position.y+l.rect[0]<0 || position.x+l.rect[3]<0 ||
        position.x+l.rect[1]>viewport.width || position.y+l.rect[2]>viewport.height);
      const selectedKeys=new Set(task.module.edges);
      const selectedLabels=labels.filter(l=>l.shown && selectedKeys.has(orderedKey(l.a,l.b)));
      if (selectedLabels.length) {
        const top=Math.min(...selectedLabels.map(l=>l.rect[0]))+frameRect.y;
        const bottom=Math.max(...selectedLabels.map(l=>l.rect[2]))+frameRect.y;
        const delta=await page.evaluate(y=>{
          const before=window.scrollY;
          window.scrollBy({top:y,behavior:'instant'});
          return window.scrollY-before;
        },Math.round((top+bottom-viewport.height)/2));
        const after=await outerFrame.boundingBox();
        labelScroll={scrolls:Math.abs(delta)>1 ? 1:0,delta};
        labels=labels.map(l=>({...l,browserClipped:clipped(l,frameRect),clippedAfterScroll:clipped(l,after)}));
      }
    }
    const data=await page.evaluate(view=>{
      const map=window.__enrichmentMap;
      return map.views[view].nodes.map(n=>n.correction_scope).filter(Boolean);
    },task.view);
    return {pairs,module,correctionScopes:[...new Set(data)],external,
            effort:measureEffort ? {pairActions,moduleActions,labelSetup,labelScroll,labels,moduleRows,localRequests:localFiles.size}:undefined,
            pairRoute:['reset selection','select named pathway'],moduleRoute:['reset selection','select module']};
  } finally {await context.close();}
}
async function checkCy(browser,name,task,origin) {
  const errors=[];
  for(const base of [null,origin]) {
    const {context,page,external,localFiles}=await open(browser,base?base+'/index.html':fileUrl(path.join(cyFolder,'index.html')),base);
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
      let moduleRows;
      const collect=async (keys,captureRows=false)=>{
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
        if (captureRows && measureEffort) {
          moduleRows=await rows.evaluateAll((rows,cols)=>rows.map(row=>{
            const cell=row.cells[cols.genesCol];
            const css=getComputedStyle(cell);
            return {ids:row.cells[cols.nameCol].textContent.match(/[A-Z]+_\d+/g),
              clippedInternally:css.overflowX!=='visible' && cell.scrollWidth>cell.clientWidth+1};
          }),{nameCol,genesCol});
          moduleRows=moduleRows.map(({ids,clippedInternally})=>({a:cyIds[ids[0]],b:cyIds[ids[1]],clippedInternally}));
        }
        return Object.fromEntries(observed.map(row=>{
          const ids=row[nameCol].match(/[A-Z]+_\d+/g).map(k=>cyIds[k]);
          return [orderedKey(...ids),JSON.parse(row[genesCol])];
        }));
      };
      const pairs={};
      for(const k of task.pairs) pairs[k]=(await collect([k]))[k]??null;
      const module=await collect(task.module.edges,true);
      return {entry:base?'loopback':'file',errors,external,pairs,module,coverage:coverage.map(ids=>orderedKey(...ids)),
              effort:measureEffort ? {pairActions:{clicks:0,internal:task.pairs.length},
                      moduleActions:{clicks:0,internal:1},moduleRows,localRequests:localFiles.size}:undefined,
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
    fs.writeFileSync(path.join(root,measureEffort ? 'browser-effort.json' : 'browser.json'),JSON.stringify(results,null,2)+'\n');
  } finally {await browser.close();httpServer.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
