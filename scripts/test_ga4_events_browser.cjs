// Issue #1743: GA4 practice-test events from the shared quiz engine (quiz.js). Starts a short practice set on
// the SIE page, answers every question, and checks dataLayer got practice_test_start and practice_test_complete
// with exam id, mode, kind, size and a 10-point score band only (no answers, question ids or raw score).
// Issue #1836: the same finished test also sends one anonymous row of counts to /api/responses, and nothing else.
// Run against a local build: python3 -m http.server 8765 --bind 127.0.0.1 --directory site/dist
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
const ALLOWED=['exam_id','test_mode','test_kind','question_count','score_band','timed_out','exam_state'];
(async()=>{
  const browser=await chromium.launch(process.env.PTL_TEST_BROWSER_PATH?{executablePath:process.env.PTL_TEST_BROWSER_PATH}:{});
  // Same page in a European timezone with no consent given: no row may be sent (consent.js rules).
  await Promise.all([['America/Chicago',1],['Europe/Paris',0]].map(([timezoneId,rows])=>run(browser,timezoneId,rows)));
  await browser.close();
  console.log('GA4 practice_test_start and practice_test_complete fire with a score band and no answer data; one anonymous count row is sent, none without consent.');
})().catch(e=>{console.error(e);process.exit(1);});
async function run(browser,timezoneId,rows){
  const page=await browser.newPage({timezoneId,reducedMotion:'reduce'}),errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  const sent=[];
  await page.route('**/api/responses',r=>{sent.push(r.request().postDataJSON());return r.fulfill({status:200,contentType:'application/json',body:'{"ok":true}'});});
  await page.addInitScript(()=>{window.PTL_ATTEMPTS=1;Object.defineProperty(navigator,'webdriver',{get:()=>false});});
  await page.goto(origin+'/sie-practice-test.html');
  await page.locator('[data-act=start]').click();
  await page.locator('[data-k="0"]').waitFor();
  for(let i=0;i<300;i++){
    if(await page.evaluate(()=>(window.dataLayer||[]).some(a=>a&&a[0]==='event'&&a[1]==='practice_test_complete')))break;
    const go=page.locator('[data-act=continue]');if(await go.isVisible())await go.click(); // practice break every 25 questions (#1855)
    await page.locator('[data-k="0"]:visible').click();
    await page.locator('[data-act=next]:visible').click();
  }
  const ga=await page.evaluate(()=>(window.dataLayer||[]).filter(a=>a&&a[0]==='event').map(a=>[a[1],a[2]]));
  const names=ga.map(e=>e[0]);
  assert.deepEqual(names.filter(n=>/^practice_test_/.test(n)),['practice_test_start','practice_test_complete']);
  const [st,done]=ga.filter(e=>/^practice_test_/.test(e[0])).map(e=>e[1]);
  assert.equal(st.exam_id,'sie');assert.equal(st.test_mode,'practice');assert.ok(st.question_count>0);
  assert.equal(done.question_count,st.question_count);
  assert.match(done.score_band,/^(0-49|50-59|60-69|70-79|80-89|90-100)$/);
  assert.equal(done.timed_out,false);
  ga.forEach(e=>assert.deepEqual(Object.keys(e[1]).filter(k=>!ALLOWED.includes(k)),[],'only allowed fields'));
  await page.waitForTimeout(200);
  assert.equal(sent.length,rows,timezoneId+': rows sent for one finished test');
  if(rows){
    assert.deepEqual(Object.keys(sent[0]).sort(),['answered','correct','exam','kind','mode','n']);
    assert.deepEqual([sent[0].exam,sent[0].mode,sent[0].kind,sent[0].n,sent[0].answered],['sie','practice','test',st.question_count,st.question_count]);
    assert.ok(sent[0].correct>=0&&sent[0].correct<=sent[0].n);
  }
  assert.deepEqual(errors,[]);await page.close();
}
