// Career path homepage (issue #1066), compact tiles since issue #1393, against the real built site:
//   python3 -m http.server 8765 --bind 127.0.0.1 --directory site/dist
//   node scripts/test_home_paths_browser.cjs
// - The "Not sure which exam you need?" section shows one tile per career path, each linking its hub page. The loan officer
//   path (NMLS, launched #1481) replaced the last "coming later" line, so none is left.
// - Each hub page lists numbered steps with practice test links, and the paths index lists every path.
// - A saved last-used exam (ptl-last-exam) opens the homepage sample question on its field.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
const tab=p=>p.evaluate(()=>(document.querySelector('[data-sample-tab][aria-pressed="true"]')||{}).textContent||null);
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox']});
  const ctx=await browser.newContext({viewport:{width:1280,height:900}});
  const page=await ctx.newPage();page.setDefaultTimeout(10000);
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  const errors=[];page.on('pageerror',e=>errors.push(e.message));

  // career path tiles
  await page.goto(origin+'/');
  const cards=await page.$$eval('.home-paths .hpath',as=>as.map(a=>({href:a.getAttribute('href'),h:a.querySelector('.hpath-h').textContent})));
  assert.deepEqual(cards.map(c=>c.h),['Sell insurance','Become a financial advisor','Become an investment adviser','Sell real estate','Become a loan officer','Become a pharmacy tech']);  // pharmacy tech: PTCB launch #1535
  cards.forEach(c=>assert.match(c.href,/^\/paths\/[a-z-]+$/,c.h));
  assert.equal(await page.locator('.home-paths .dir-note').count(),0);  // no path is still "coming later"
  assert.equal(await page.locator('nav.main a',{hasText:'Paths'}).getAttribute('href'),'/paths/');

  // last-used exam: the sample question opens on its field
  const routes=await page.evaluate(()=>JSON.parse(document.querySelector('[data-routes]').getAttribute('data-routes')));
  const lh=routes['life-health'],code=Object.keys(lh.states)[0];
  for(const [path,want] of [[routes['series-7'].test,'Securities'],[lh.states[code],'Insurance']]){
    await page.evaluate(p=>localStorage.setItem('ptl-last-exam',JSON.stringify({path:p,name:'x'})),path);
    await page.goto(origin+'/');await page.waitForTimeout(150);
    assert.equal(await tab(page),want,path);
  }
  await page.evaluate(()=>localStorage.removeItem('ptl-last-exam'));

  // hub pages and the paths index
  for(const c of cards){
    await page.goto(origin+c.href+'.html');  // the local server has no clean URLs
    assert.equal(await page.locator('nav.main a[aria-current="page"]').innerText(),'Career paths');  // #1414
    const n=await page.locator('.path-step').count();assert.ok(n>=2,c.href+' steps');
    assert.ok(await page.locator('.path-step .path-test .btn').count()>=1,c.href+' practice links');
    assert.ok(await page.locator('.path-side-box',{hasText:'Other paths'}).locator('a').count()===cards.length-1,c.href+' other paths');
  }
  await page.goto(origin+'/paths/');
  assert.equal(await page.locator('.path-index .path-card').count(),cards.length);

  // phone: cards stack in one column
  await page.setViewportSize({width:390,height:844});await page.goto(origin+'/');
  const xs=await page.$$eval('.home-paths .hpath',as=>as.map(a=>Math.round(a.getBoundingClientRect().left)));
  assert.equal(new Set(xs).size,1,'one column on phones');
  // #1839: compact rows, still full tap targets that read and link the same
  const rows=await page.$$eval('.home-paths .hpath',as=>as.map(a=>({h:a.getBoundingClientRect().height,t:a.textContent,href:a.getAttribute('href')})));
  rows.forEach((r,i)=>{assert.ok(r.h>=44&&r.h<=90,'compact row: '+JSON.stringify(r));assert.match(r.t,/See the path/);assert.equal(r.href,cards[i].href);});
  assert.ok(await page.locator('.home-paths').evaluate(e=>e.offsetHeight)<=620,'section is about half its old 1138px');
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'no sideways scroll');

  assert.deepEqual(errors,[]);
  await browser.close();
  console.log('Career path tiles, hub pages, paths index and sample field checks passed.');
})().catch(e=>{console.error(e);process.exit(1);});
