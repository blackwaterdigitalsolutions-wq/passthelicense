// Issue #1743: GA4 practice-test events from the shared quiz engine (quiz.js). Starts a short practice set on
// the SIE page, answers every question, and checks dataLayer got practice_test_start and practice_test_complete
// with exam id, mode, kind, size and a 10-point score band only (no answers, question ids or raw score).
// Run against a local build: python3 -m http.server 8765 --bind 127.0.0.1 --directory site/dist
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
const ALLOWED=['exam_id','test_mode','test_kind','question_count','score_band','timed_out','exam_state'];
(async()=>{
  const browser=await chromium.launch(process.env.PTL_TEST_BROWSER_PATH?{executablePath:process.env.PTL_TEST_BROWSER_PATH}:{});
  const page=await browser.newPage(),errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  await page.goto(origin+'/sie-practice-test.html');
  await page.locator('[data-act=start]').click();
  await page.locator('[data-k="0"]').waitFor();
  for(let i=0;i<300;i++){
    if(await page.evaluate(()=>(window.dataLayer||[]).some(a=>a&&a[0]==='event'&&a[1]==='practice_test_complete')))break;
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
  assert.deepEqual(errors,[]);await browser.close();
  console.log('GA4 practice_test_start and practice_test_complete fire with a score band and no answer data.');
})().catch(e=>{console.error(e);process.exit(1);});
