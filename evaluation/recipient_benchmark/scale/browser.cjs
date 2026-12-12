const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');

const root = path.resolve(process.argv[2]);
const build = JSON.parse(fs.readFileSync(path.join(root, 'build.json')));
const timeout = 90000;

function target(view) {
  const neighbours = new Map(view.nodes.map(node => [node.id, []]));
  for (const {source, target} of view.edges) {
    neighbours.get(source).push(target);
    neighbours.get(target).push(source);
  }
  return [...neighbours].sort(([a, x], [b, y]) => y.length-x.length || (a < b ? -1 : 1))[0][0];
}

async function observe(browser, entry, view, id) {
  const context = await browser.newContext({viewport:{width:1440, height:1000}, serviceWorkers:'block'});
  let requests=0;
  await context.route(/^https?:/, route => { requests++; return route.abort(); });
  const page = await context.newPage();
  const frame = page.frameLocator('#map-frame');
  let phase='render', renderMs;
  try {
    const start=performance.now();
    await page.goto(pathToFileURL(entry).href, {waitUntil:'commit', timeout});
    await frame.locator('#network').locator('.node-marker').first().waitFor({state:'attached',timeout});
    const observed=await frame.locator('#network').evaluate(svg => new Promise(resolve => {
      requestAnimationFrame(() => requestAnimationFrame(() => resolve([
        svg.querySelectorAll('.node-marker').length, svg.querySelectorAll('.edge').length
      ])));
    }), null, {timeout});
    renderMs=performance.now()-start;
    if (observed[0]!==view.nodes.length || observed[1]!==view.edges.length) {
      throw Error('Unexpected rendered counts '+observed.join(','));
    }
    phase='focus';
    const expected=view.edges.filter(e=>e.source===id||e.target===id).length;
    const label=frame.locator('#network .label-group[data-id="'+id+'"]');
    const begin=performance.now();
    await label.dispatchEvent('click', {}, {timeout});
    await frame.locator('#details table tbody tr').nth(expected-1).waitFor({state:'attached',timeout});
    const rows=await frame.locator('#details').evaluate(details => new Promise(resolve =>
      requestAnimationFrame(() => requestAnimationFrame(() =>
        resolve(details.querySelectorAll('table tbody tr').length)))), null, {timeout});
    if (rows!==expected) throw Error('Unexpected focus row count '+rows);
    return {renderMs,focusMs:performance.now()-begin,focusRows:rows,externalRequests:requests};
  } catch (error) {
    return {phase,error:String(error),renderMs,externalRequests:requests};
  } finally {
    await context.close();
  }
}

(async () => {
  const browser = await chromium.launch(process.env.BENCHMARK_CHROME ? {executablePath:process.env.BENCHMARK_CHROME} : {});
  const result={browser:browser.version(), cpuModel:os.cpus()[0]?.model, ramBytes:os.totalmem(), cases:[]};
  try {
    for (const {case: name} of build.cases) {
      const view=JSON.parse(fs.readFileSync(path.join(root,name,'map_data.json'))).views.context;
      const id=target(view);
      const samples=[];
      for(let i=0;i<3;i++) samples.push(await observe(browser,path.join(root,name,'index.html'),view,id));
      result.cases.push({case:name,pathway:id,samples});
      fs.writeFileSync(path.join(root,'browser-scale.json'),JSON.stringify(result,null,2)+'\n');
      console.log(name,samples.map(x=>x.error || [Math.round(x.renderMs),Math.round(x.focusMs)]));
    }
  } finally {
    await browser.close();
  }
})().catch(error=>{console.error(error);process.exitCode=1;});
