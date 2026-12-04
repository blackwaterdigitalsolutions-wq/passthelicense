// Career path homepage (issue #1066) and the no-default exam picker (issue #1071), against the real built site:
//   python3 -m http.server 8765 --bind 127.0.0.1 --directory site/dist
//   node scripts/test_home_paths_browser.cjs
// - The "Not sure which exam you need?" section (moved below the top exams in issue #1135) shows one card per career path, each linking its hub page, plus the "coming later" line.
// - Each hub page lists numbered steps with practice test links, and the paths index lists every path.
// - The picker starts with nothing picked and the state step hidden; Start with nothing picked asks for an exam.
// - A saved last-used exam (ptl-last-exam) preselects that exam (and state) and opens the sample on its field.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
const pick=p=>p.evaluate(()=>{const f=document.querySelector('[data-state-pick]'),s=f.querySelector('select');
  return {checked:(f.querySelector('[name=exam]:checked')||{}).value||null,stepHidden:[...f.querySelectorAll('[data-state-step]')].every(e=>e.hidden),
    state:s.value,note:f.querySelector('[data-pick-note]').textContent,
    tab:(document.querySelector('[data-sample-tab][aria-pressed="true"]')||{}).textContent||null};});
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox']});
  const ctx=await browser.newContext({viewport:{width:1280,height:900}});
  const page=await ctx.newPage();page.setDefaultTimeout(10000);
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  const errors=[];page.on('pageerror',e=>errors.push(e.message));

  // career path cards
  await page.goto(origin+'/');
  const cards=await page.$$eval('.home-paths .path-card',as=>as.map(a=>({href:a.getAttribute('href'),h:a.querySelector('.path-h').textContent})));
  assert.deepEqual(cards.map(c=>c.h),['Sell insurance','Become a financial advisor','Become an investment adviser','Sell real estate']);
  cards.forEach(c=>assert.match(c.href,/^\/paths\/[a-z-]+$/,c.h));
  assert.match(await page.locator('.home-paths .paths-more').innerText(),/Mortgage loan originator \(NMLS\).*coming later/);
  assert.equal(await page.locator('nav.main a',{hasText:'Paths'}).getAttribute('href'),'/paths/');

  // nothing picked, state step hidden, Start asks for an exam and stays on the page
  let s=await pick(page);
  assert.equal(s.checked,null,'no default exam');assert.equal(s.stepHidden,true,'state step hidden until an exam is picked');
  await page.evaluate(()=>{const f=document.querySelector('[data-state-pick]');f.querySelectorAll('[name=exam]').forEach(r=>r.required=false);});  // reach our own handler
  await page.locator('[data-state-pick] .btn.go').click();await page.waitForTimeout(200);
  assert.equal(new URL(page.url()).pathname,'/');
  assert.match((await pick(page)).note,/Pick an exam/);
  await page.locator('[data-state-pick] input[value="life-health"]').click();
  s=await pick(page);assert.equal(s.stepHidden,false,'insurance shows the state step');assert.doesNotMatch(s.note,/Pick an exam/);

  // last-used exam: a securities test, then an insurance state page
  const routes=await page.evaluate(()=>JSON.parse(document.querySelector('[data-state-pick]').getAttribute('data-routes')));
  const lh=routes['life-health'],code=Object.keys(lh.states)[0];
  for(const [path,want,st,tab] of [[routes['series-7'].test,'series-7','','Securities'],[lh.states[code],'life-health',code,'Insurance']]){
    await page.evaluate(p=>localStorage.setItem('ptl-last-exam',JSON.stringify({path:p,name:'x'})),path);
    await page.goto(origin+'/');await page.waitForTimeout(150);
    s=await pick(page);
    assert.equal(s.checked,want,path);assert.equal(s.tab,tab,path);
    if(st)assert.equal(s.state,st,path);
  }
  await page.evaluate(()=>localStorage.removeItem('ptl-last-exam'));

  // hub pages and the paths index
  for(const c of cards){
    await page.goto(origin+c.href+'.html');  // the local server has no clean URLs
    assert.equal(await page.locator('nav.main a[aria-current="page"]').innerText(),'Paths');
    const n=await page.locator('.path-step').count();assert.ok(n>=2,c.href+' steps');
    assert.ok(await page.locator('.path-step .path-test .btn').count()>=1,c.href+' practice links');
    assert.ok(await page.locator('.path-side-box',{hasText:'Other paths'}).locator('a').count()===3,c.href+' other paths');
  }
  await page.goto(origin+'/paths/');
  assert.equal(await page.locator('.path-index .path-card').count(),4);

  // phone: cards stack in one column
  await page.setViewportSize({width:390,height:844});await page.goto(origin+'/');
  const xs=await page.$$eval('.home-paths .path-card',as=>as.map(a=>Math.round(a.getBoundingClientRect().left)));
  assert.equal(new Set(xs).size,1,'one column on phones');
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'no sideways scroll');

  assert.deepEqual(errors,[]);
  await browser.close();
  console.log('Career path cards, hub pages, paths index and the no-default picker checks passed.');
})().catch(e=>{console.error(e);process.exit(1);});
