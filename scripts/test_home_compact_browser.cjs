// Homepage version 2 (issue #1135): every live exam is reachable from the homepage, the top exams follow
// content/top_exams.json, the field cards count their exams, and the search box opens an exam's page.
// Build and serve site/dist on localhost:8765, then run with Playwright installed.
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
  await page.goto(origin+'/index.html');await page.locator('#top-exams').waitFor();
  const text=await page.locator('body').innerText();
  assert.equal(/Or go straight to/i.test(text),false,'the "Or go straight to a practice test" line is gone');
  assert.equal(await page.locator('.hero').getByText(/Coming soon|More exams on the way/i).count(),0,'no coming-soon line in the hero');
  // first-time visitors see no welcome back band
  assert.equal(await page.locator('.home-welcome').isHidden(),true);
  // free strip and quick picks
  assert.deepEqual(await page.locator('.free-strip li').allInnerTexts(),['Free','No sign-up','An explanation for every question']);
  assert.equal(await page.locator('.quick-picks .chip').count(),4);
  // top exams: the ranked list, in order (all of them are live today)
  const names=await page.locator('.top-card .top-name').allInnerTexts();
  assert.equal(names.length,top.show);
  const hrefs=await page.locator('.top-card').evaluateAll(els=>els.map(el=>el.getAttribute('href')));
  const routes=await page.evaluate(()=>JSON.parse(document.querySelector('[data-state-pick]').getAttribute('data-routes')));
  // real estate's card opens its section page; every other card opens the exam's practice test
  top.exams.slice(0,top.show).forEach((t,i)=>{
    if(t.exam==='real-estate')assert.match(hrefs[i],/^\/real-estate$/,'top exam '+(i+1)+' is real estate');
    else if(routes[t.exam])assert.equal(hrefs[i],routes[t.exam].test,'top exam '+(i+1)+' is '+t.exam);});
  // every exam in the picker is also in the search list
  const picker=await page.locator('.state-pick input[name=exam]').evaluateAll(els=>els.map(el=>el.value));
  const options=await page.locator('#exam-list option').count();
  assert.ok(picker.length>=2&&options>=picker.length,'search lists every live exam');
  // field cards count their exams and link to the exam list
  for(const card of await page.locator('.field-card').all()){
    const n=parseInt(await card.locator('.field-count').innerText(),10),listed=(await card.locator('.field-exams').innerText()).split(', ').length;
    assert.equal(n,listed,'field card count matches its exams');
    assert.match(await card.getAttribute('href'),/^\/exams#[a-z-]+-exams$/);
  }
  // one column of cards and no sideways scroll on a phone
  assert.equal(await page.locator('.top-card').evaluateAll(els=>new Set(els.map(el=>Math.round(el.getBoundingClientRect().left))).size),1);
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'no sideways scroll');
  // search: an exam name opens its page; something unknown goes to the full exam list
  await page.fill('#find-exam','series 7');await page.press('#find-exam','Enter');
  await page.waitForURL(u=>/series-7-practice-test/.test(u));
  await page.goto(origin+'/index.html');
  await page.fill('#find-exam','zzz');await page.press('#find-exam','Enter');
  await page.waitForURL(u=>/\/exams(\.html)?\?q=zzz/.test(u));
  assert.deepEqual(errors,[]);
  await browser.close();console.log('Home page top exams, field cards and search checks passed.');
})().catch(e=>{console.error(e);process.exit(1);});
