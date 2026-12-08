// Homepage version 3 (issue #1393): every live exam is reachable from the exam directory, rows follow
// content/top_exams.json inside each field, state exams carry the remembered-state links, and the search box
// opens an exam's page. Build and serve site/dist on localhost:8765, then run with Playwright installed.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname),'Local build only.');
const top=JSON.parse(fs.readFileSync(path.join(__dirname,'..','site','content','top_exams.json'),'utf8'));
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
  const page=await browser.newPage({viewport:{width:390,height:844}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  await page.goto(origin+'/index.html');await page.locator('#start.home-dir').waitFor();
  // retired sections are gone
  for(const sel of ['#top-exams','.field-card','[data-state-pick]','.home-states'])assert.equal(await page.locator(sel).count(),0,sel+' is gone');
  assert.equal(await page.locator('.hero').getByText(/Coming soon|More exams on the way/i).count(),0,'no coming-soon line in the hero');
  // first-time visitors see the intro card, not the welcome back card
  assert.equal(await page.locator('.home-welcome').isHidden(),true);
  assert.deepEqual(await page.locator('.free-strip li').allInnerTexts(),['Free','No sign-up','An explanation for every question']);
  assert.equal(await page.locator('.quick-picks .chip').count(),4);
  // every exam in the search list is in the directory, directly or through its field's "more exams" row
  const routes=await page.evaluate(()=>JSON.parse(document.querySelector('[data-routes]').getAttribute('data-routes')));
  const dirText=await page.locator('.home-dir').innerText();
  const options=await page.locator('#exam-list option').evaluateAll(els=>els.map(o=>o.value));
  assert.ok(options.length>=2);
  for(const n of options)assert.ok(dirText.includes(n),n+' is in the directory');
  // within a field, rows follow the top exams ranking
  const rank=Object.fromEntries(top.exams.map((t,i)=>[t.exam,i]));
  const bySlug=Object.fromEntries(Object.entries(routes).map(([k,v])=>[v.test,k]));
  for(const card of await page.locator('.dir-card').all()){
    const hrefs=await card.locator('.dir-row').evaluateAll(els=>els.map(a=>a.getAttribute('href')));
    const ranks=hrefs.map(h=>rank[bySlug[h]]).filter(r=>r!==undefined);
    assert.deepEqual(ranks,[...ranks].sort((a,b)=>a-b),'rows in ranked order: '+hrefs.join(' '));
  }
  // state exams carry state links; national ones do not
  const lh=page.locator('.dir-row[data-state-href]').filter({hasText:'Life and Health'}).first();
  assert.equal(await lh.getAttribute('href'),routes['life-health'].test);
  const map=JSON.parse(await lh.getAttribute('data-state-href'));
  assert.equal(map.TX,routes['life-health'].states.TX);
  assert.equal(await page.locator('.dir-row[href="'+routes['series-7'].test+'"]').getAttribute('data-state-href'),null);
  assert.match(await lh.innerText(),/\+ state law/);
  // one column and no sideways scroll on a phone
  assert.equal(await page.locator('.dir-card').evaluateAll(els=>new Set(els.map(el=>Math.round(el.getBoundingClientRect().left))).size),1);
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'no sideways scroll');
  // a remembered state: rows open that state's page and the line names it
  await page.evaluate(()=>localStorage.setItem('ptl-state',JSON.stringify({c:'TX',at:Date.now()})));
  await page.goto(origin+'/index.html');
  assert.equal(await lh.getAttribute('href'),routes['life-health'].states.TX);
  assert.match(await lh.innerText(),/\+ Texas law/);
  assert.match(await page.locator('.home-dir .dir-note').innerText(),/Change your state/);
  await page.locator('.home-dir .dir-note button[data-state-open]').filter({visible:true}).click();
  assert.equal(await page.locator('dialog.state-dlg').isVisible(),true);
  await page.keyboard.press('Escape');
  await page.evaluate(()=>localStorage.removeItem('ptl-state'));
  // search: an exam name opens its page; something unknown goes to the full exam list
  await page.goto(origin+'/index.html');
  await page.fill('#find-exam','series 7');await page.press('#find-exam','Enter');
  await page.waitForURL(u=>/series-7-practice-test/.test(u));
  await page.goto(origin+'/index.html');
  await page.fill('#find-exam','zzz');await page.press('#find-exam','Enter');
  await page.waitForURL(u=>/\/exams(\.html)?\?q=zzz/.test(u));
  assert.deepEqual(errors,[]);
  await browser.close();console.log('Home page exam directory, state links and search checks passed.');
})().catch(e=>{console.error(e);process.exit(1);});
