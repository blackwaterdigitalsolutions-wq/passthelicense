const {customize}=require('./test_quiz_controls.cjs');
// Issue #241. Build and serve site/dist at localhost:8765 first.
const {chromium}=require('playwright'),assert=require('node:assert/strict'),fs=require('node:fs');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['127.0.0.1','localhost'].includes(new URL(origin).hostname));
const evidence=process.env.PTL_TEST_EVIDENCE_DIR;
if(evidence)fs.mkdirSync(evidence,{recursive:true});
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu']});
  const context=await browser.newContext({viewport:{width:320,height:900}}),page=await context.newPage(),errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  async function go(path){await page.goto(origin+path);await page.locator('body').waitFor();}
  const key=()=>page.evaluate(()=>localStorage.getItem('ptl-run:'+location.pathname));
  async function saveOne(path){
    await go(path);await page.locator('[data-act=start]').click();await page.locator('[data-k="0"]').click();
    await page.locator('[data-act=quit]').click();await page.locator('[data-act=leave-save]').click();
    await page.waitForFunction(()=>!!localStorage.getItem('ptl-run:'+location.pathname),null,{timeout:5000}); // the save may be followed by a navigation (#676)
    assert.ok(await key());
  }
  async function home(){await go('/');await page.locator('[data-continue] a:not([data-all-progress])').waitFor();}
  await saveOne('/states/new-york-life-and-health-practice-exam.html');
  await home();
  assert.match(await page.locator('[data-continue]').innerText(),/New York Life and Health practice exam\. Saved on this device\./);
  assert.match(await page.locator('[data-continue]').innerText(),/1 of 25 done/);  // welcome back bar (issue #1135)
  assert.equal(await page.locator('.home-welcome').isVisible(),true);
  assert.equal(await page.locator('[data-continue] a[data-all-progress]').getAttribute('href'),'progress.html');  // issue #1149
  if(evidence){await page.locator('[data-continue]').evaluate(el=>el.scrollIntoView({block:'center'}));await page.screenshot({path:evidence+'/continue-phone.png'});}
  await page.locator('[data-continue] a:not([data-all-progress])').click();
  await page.waitForURL(/new-york-life-and-health-practice-exam/);
  await page.locator('[data-act=resume]').click();await page.locator('[data-r=count]').filter({hasText:/Question 1 of 25/}).waitFor();assert.match(await page.locator('[data-r=count]').innerText(),/Question 1 of 25/);
  await page.locator('[data-act=quit]').click();await page.locator('[data-act=leave-save]').click();
  await saveOne('/property-casualty-practice-test.html');
  await home();assert.match(await page.locator('[data-continue]').innerText(),/Property and Casualty general test/);
  // The newest valid run wins; bad or expired newer entries cannot displace it.
  await page.evaluate(()=>{
    const k='ptl-run:/property-casualty-practice-test.html',d=JSON.parse(localStorage.getItem(k));
    d.qs[0][0]='PC-ZZ-999';d.at=Date.now()+1000;localStorage.setItem(k,JSON.stringify(d));
  });
  await home();assert.match(await page.locator('[data-continue]').innerText(),/New York Life and Health/);
  await page.evaluate(()=>{
    const k='ptl-run:/property-casualty-practice-test.html',d=JSON.parse(localStorage.getItem(k));
    d.qs[0][0]='PC-001';d.at=Date.now()-31*864e5;localStorage.setItem(k,JSON.stringify(d));
  });
  await home();assert.match(await page.locator('[data-continue]').innerText(),/New York Life and Health/);
  await page.locator('[data-continue] a:not([data-all-progress])').click();await page.locator('[data-act=discard]').click();
  assert.equal(await key(),null);
  await go('/');assert.ok(await page.locator('[data-continue]').isHidden());
  // Completing a run clears its discovery entry as well.
  await go('/life-health-practice-test.html');await customize(page);await page.locator('.seg[data-key=count] [data-val="10"]').click();
  await page.locator('[data-act=start]').click();
  for(let i=0;i<10;i++){await page.locator('[data-k="0"]').click();await page.locator('[data-act=next]').click();}
  await page.locator('[data-v=results]').waitFor({state:'visible'});assert.equal(await key(),null);
  await go('/');assert.ok(await page.locator('[data-continue]').isHidden());
  // Denied/quota storage: warning is live and visible, Save and leave does not claim success.
  const denied=await browser.newContext({viewport:{width:320,height:900}});
  await denied.addInitScript(()=>{const set=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(k.startsWith('ptl-run:'))throw new DOMException('quota','QuotaExceededError');return set.call(this,k,v);};});
  const p=await denied.newPage();p.on('pageerror',e=>errors.push(e.message));
  await p.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  await p.goto(origin+'/life-health-practice-test.html');await customize(p);await p.locator('.seg[data-key=count] [data-val="10"]').click();
  await p.locator('[data-act=start]').click();
  const warning=p.locator('[data-r=savewarn]');await warning.waitFor({state:'visible'});assert.equal(await warning.getAttribute('role'),'alert');
  await p.locator('[data-k="0"]').click();await p.locator('[data-act=quit]').click();
  assert.match(await p.locator('[data-r=leave-note]').innerText(),/could not save/);
  await p.locator('[data-act=leave-save]').click();await p.locator('[data-r=leave]').waitFor({state:'visible'});
  assert.ok(await warning.isVisible());
  if(evidence)await p.screenshot({path:evidence+'/storage-failure-phone.png'});
  await p.locator('[data-act=leave-cancel]').click();
  for(let i=1;i<10;i++){await p.locator('[data-act=next]').click();await p.locator('[data-k="0"]').click();}
  await p.locator('[data-act=next]').click();await p.locator('[data-v=results]').waitFor({state:'visible'});
  assert.deepEqual(errors,[]);
  await browser.close();console.log('Saved discovery, stale/expired entries, storage failure and scoring checks passed.');
})().catch(e=>{console.error(e);process.exit(1)});
