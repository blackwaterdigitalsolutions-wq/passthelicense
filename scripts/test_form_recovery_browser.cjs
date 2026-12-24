const {customize}=require('./test_quiz_controls.cjs');
// Build site/dist and serve it at localhost:8765. All API calls are mocked.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
(async()=>{
  // The real endpoint is exercised with a fake D1 database; no message is sent.
  const fs=require('node:fs');
  const src=fs.readFileSync('functions/api/feedback.js','utf8');
  const endpoint=await import('data:text/javascript;base64,'+Buffer.from(src).toString('base64'));
  const stored=[];
  const DB={prepare(sql){return {bind(...args){return {sql,args,run:async()=>{},first:async()=>({n:0})};}}},batch:async stmts=>{stored.push(stmts[1].args);}};
  async function api(body){
    const request=new Request('https://passthelicense.com/api/feedback',{method:'POST',
      headers:{'Origin':'https://passthelicense.com','Content-Type':'application/json'},body:JSON.stringify(body)});
    return endpoint.onRequestPost({request,env:{DB}});
  }
  let response=await api({rating:'question report',question_id:'L-073',note:'Check this answer',page:'/life-health-practice-test.html'});
  assert.equal(response.status,200);assert.equal(stored[0][1],'question report');
  assert.match(stored[0][3],/^Question ID: L-073\nCheck this answer$/);
  response=await api({rating:'question report',question_id:'PC-WA-014',note:'Check P&C source'});
  assert.equal(response.status,200);assert.match(stored[1][3],/^Question ID: PC-WA-014\n/);
  response=await api({rating:'question report',question_id:'bad id',note:'Check this answer'});
  assert.equal(response.status,400);assert.equal(stored.length,2);
  response=await api({rating:'question report',question_id:'L-073',note:'  '});
  assert.equal(response.status,400);assert.equal(stored.length,2);
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu']});
  const page=await browser.newPage({viewport:{width:375,height:850}});
  page.on('dialog',d=>d.dismiss());
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>r.request().url().startsWith(origin)?r.continue():r.abort());
  const path='/life-health-practice-test.html';
  // No engine: the server-rendered loading/recovery text is still available.
  await page.route('**/assets/quiz.js{,?*}',r=>r.abort());
  await page.goto(origin+path);
  assert.match(await page.locator('[data-quiz]').innerText(),/reload this page/);
  assert.equal(await page.locator('[data-quiz] a[href=""]').count(),1);
  await page.unroute('**/assets/quiz.js{,?*}');
  // No general bank: quiz.js renders an explicit failure instead of an inert Start button.
  await page.route('**/assets/q-life-health.js{,?*}',r=>r.abort());
  await page.reload();
  await page.locator('[data-quiz]').filter({hasText:/questions could not load/}).waitFor(); // quiz.js draws the failure after the asset request fails (#676)
  assert.match(await page.locator('[data-quiz]').innerText(),/questions could not load/);
  await page.unroute('**/assets/q-life-health.js{,?*}');
  // JavaScript disabled: an explanation appears in the page HTML.
  const off=await browser.newContext({javaScriptEnabled:false});
  const nojs=await off.newPage();await nojs.goto(origin+path);
  assert.match(await nojs.locator('[data-quiz]').innerText(),/Turn on JavaScript to take the practice test/);
  const ctx=await browser.newContext({viewport:{width:375,height:850}});
  const p=await ctx.newPage();
  p.on('pageerror',e=>errors.push(e.message));
  await p.route('**/*',r=>r.request().url().startsWith(origin)?r.continue():r.abort());
  // State asset failures retain their retry/selection guidance.
  await p.route('**/assets/q-state-CA.js{,?*}',r=>r.abort());
  await p.goto(origin+'/states/california-life-and-health-practice-exam.html');
  await p.locator('[data-act=start]').click();
  await p.locator('[data-r=loaderr]').waitFor({state:'visible'});
  assert.match(await p.locator('[data-r=loaderr]').innerText(),/try again/);
  await p.unroute('**/assets/q-state-CA.js{,?*}');
  await p.goto(origin+path);
  let feedbackMode='fail',newsletterMode='invalid',reportPayload=null;
  await p.route('**/api/feedback',async r=>{
    const body=r.request().postDataJSON();
    if(body.rating==='question report')reportPayload=body;
    if(feedbackMode==='network')return r.abort();
    const code=feedbackMode==='fail'?503:feedbackMode==='limit'?429:200;
    await r.fulfill({status:code,contentType:'application/json',body:JSON.stringify(code===200?{ok:true}:{ok:false,error:code===429?'slow_down':'db_not_ready'})});
  });
  await p.route('**/api/subscribe',async r=>{
    const code=newsletterMode==='invalid'?400:newsletterMode==='limit'?429:newsletterMode==='fail'?503:200;
    await r.fulfill({status:code,contentType:'application/json',body:JSON.stringify(code===200?{ok:true,sync:"confirm"}:{ok:false,error:code===400?'invalid_email':code===429?'slow_down':'db_not_ready'})});
  });
  const email=p.locator('[data-newsletter] input[type=email]'),nl=p.locator('[data-nl-status]');
  await email.fill('learner@example.com');await p.locator('[data-newsletter] button').click();
  await nl.filter({hasText:/valid email/}).waitFor(); // wait for the mocked 400 reply; "Signing you up..." shows first
  assert.match(await nl.innerText(),/valid email/);assert.equal(await email.inputValue(),'learner@example.com');
  newsletterMode='limit';await p.locator('[data-newsletter] button').click();await nl.filter({hasText:/Too many tries/}).waitFor();
  newsletterMode='fail';await p.locator('[data-newsletter] button').click();await nl.filter({hasText:/unavailable/}).waitFor();
  newsletterMode='ok';await p.locator('[data-newsletter] button').click();await nl.filter({hasText:/confirmation message/}).waitFor();
  assert.equal(await nl.getAttribute('aria-live'),'polite');
  await customize(p);await p.locator('.seg[data-key=mode] [data-val=exam]').click();
  await customize(p);await p.locator('.seg[data-key=count] [data-val="10"]').click();
  await customize(p);await p.locator('.seg[data-key=timer] [data-val=off]').click();
  await p.locator('[data-act=start]').click();
  await p.locator('[data-act=grid]').click();
  await p.locator('[data-act=submit]').click();
  await p.locator('[data-v=results]').waitFor({state:'visible'});
  await p.locator('[data-r=fbcard] > summary').click();
  await p.locator('[data-act=fb-good]').click();
  await p.locator('[data-r=fberr]').waitFor({state:'visible'});
  assert.match(await p.locator('[data-r=fberr]').innerText(),/could not be delivered/);
  assert.equal(await p.locator('[data-r=fbthanks]').isVisible(),false);
  assert.equal(await p.evaluate(()=>localStorage.getItem('ptl-feedback')),null);
  feedbackMode='limit';await p.locator('[data-act=fb-good]').click();
  await p.locator('[data-r=fberr]').filter({hasText:/Too many submissions/}).waitFor();
  feedbackMode='network';await p.locator('[data-act=fb-good]').click();
  await p.locator('[data-r=fberr]').filter({hasText:/could not be delivered/}).waitFor();
  feedbackMode='ok';await p.locator('[data-act=fb-good]').click();
  await p.locator('[data-r=fbthanks]').waitFor({state:'visible'});
  assert.equal(await p.evaluate(()=>localStorage.getItem('ptl-feedback')),'1');
  await p.locator('[data-act=review-go]').click(); // #1838: the answers are behind the second results tab on phones
  const report=p.locator('[data-r=review] [data-report]').first();
  const id=await report.getAttribute('data-report');await report.click();
  await p.locator('[data-r=report-id]').filter({hasText:id}).waitFor();
  assert.equal(await p.locator('[data-r=report-id]').innerText(),id);
  assert.equal(await p.locator('[data-r=report-note]').isVisible(),true);
  await p.locator('[data-r=report-note]').fill('The explanation seems unclear.');
  feedbackMode='fail';await p.locator('[data-act=report-send]').click();
  await p.locator('[data-r=report-status]').filter({hasText:/not delivered/}).waitFor();
  assert.equal(await p.locator('[data-r=report-note]').inputValue(),'The explanation seems unclear.');
  assert.equal(reportPayload.question_id,id);
  assert.match(await p.locator('[data-r=report-mail]').getAttribute('href'),new RegExp(id));
  feedbackMode='ok';await p.locator('[data-act=report-send]').click();
  await p.locator('[data-r=report-status]').filter({hasText:new RegExp('received for question '+id)}).waitFor();
  assert.deepEqual(errors,[]);
  await browser.close();
  console.log('Quiz loading, form outcomes, and question report recovery passed.');
})().catch(e=>{console.error(e);process.exit(1);});
