// Issue #353. All requests are mocked locally; no report is delivered.
require('./test_report_response.cjs');
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox']});
 const page=await browser.newPage(),errors=[],pending=[];page.on('pageerror',e=>errors.push(e.message));
 await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
 await page.route('**/api/feedback',r=>pending.push(r));
 await page.goto(origin+'/life-health-practice-test.html');await page.locator('[data-act=start]').click();await page.locator('[data-k="0"]').click();
 const note=page.locator('[data-r=report-note]'),status=page.locator('[data-r=report-status]'),send=page.locator('[data-act=report-send]');
 const open=()=>page.locator('[data-r=explain] [data-report]').click();
 async function submit(text){await note.fill(text);await send.click();while(!pending.length)await page.waitForTimeout(10);return pending.shift();}
 async function reply(route,ok){await route.fulfill({status:ok?200:503,contentType:'application/json',body:JSON.stringify(ok?{ok:true}:{ok:false,error:'db_not_ready'})});await page.waitForTimeout(50);}
 for(const ok of [true,false]){
  await open();const id=await page.locator('[data-r=report-id]').innerText(),request=await submit('Report A');
  assert.equal(request.request().postDataJSON().question_id,id);
  await page.locator('[data-act=report-close]').click();await page.locator('[data-act=next]').click();await page.locator('[data-k="0"]').click();await open();await note.fill('Report B draft');
  await reply(request,ok);assert.equal(await note.inputValue(),'Report B draft');assert.equal(await status.innerText(),'');assert.equal(await send.isEnabled(),true);
  await page.locator('[data-act=report-close]').click();
 }
 // Same question, newly opened form: session identity must differ even though the ID matches.
 await open();let req=await submit('Old draft');await page.locator('[data-act=report-close]').click();await open();await note.fill('Reopened draft');
 await reply(req,true);assert.equal(await note.inputValue(),'Reopened draft');assert.equal(await status.innerText(),'');
 req=await submit('Submitted');await note.fill('Edited while sending');await reply(req,true);
 await status.filter({hasText:/received for question/}).waitFor();assert.equal(await note.inputValue(),'Edited while sending');assert.equal(await send.isEnabled(),true);
 req=await submit('Retry draft');await reply(req,false);await status.filter({hasText:/not delivered/}).waitFor();assert.equal(await note.inputValue(),'Retry draft');
 req=await submit('Retry draft');await reply(req,true);await status.filter({hasText:/received for question/}).waitFor();assert.equal(await note.inputValue(),'');
 assert.deepEqual(errors,[]);await browser.close();console.log('Delayed report UI responses and recovery passed.');
})().catch(e=>{console.error(e);process.exit(1);});
