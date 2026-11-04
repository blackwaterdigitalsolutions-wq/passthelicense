// Issue #240. Build the site and serve site/dist on localhost:8765 first.
const {chromium}=require('playwright'),assert=require('node:assert/strict'),fs=require('node:fs');
const openSetup=pg=>pg.evaluate(()=>document.querySelectorAll('details.setup-more:not([open])').forEach(d=>{d.open=true;})); // issue #698: options live under Customize
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['127.0.0.1','localhost'].includes(new URL(origin).hostname));
const evidence=process.env.PTL_TEST_EVIDENCE_DIR;
if(evidence)fs.mkdirSync(evidence,{recursive:true});
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
  const page=await browser.newPage({viewport:{width:320,height:900}}),errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  async function go(path){await page.goto(origin+path);await page.evaluate(()=>localStorage.clear());await page.reload();await page.locator('[data-act=start]').waitFor();}
  async function choice(k,v){await openSetup(page);await page.locator('.seg[data-key="'+k+'"] [data-val="'+v+'"]').click();}
  async function state(code){await page.locator('[data-key=state]').selectOption(code);await page.waitForFunction(()=>document.querySelector('[data-r=setup-summary]').textContent.startsWith('This set:'));}
  const summary=()=>page.locator('[data-r=setup-summary]').innerText();
  const saved=()=>page.evaluate(()=>JSON.parse(localStorage.getItem('ptl-run:'+location.pathname)));
  async function shot(name){if(!evidence)return;await page.locator('[data-r=setup-summary]').evaluate(el=>el.scrollIntoView({block:'center'}));await page.screenshot({path:evidence+'/'+name+'.png'});}
  // Same NY combined exam through both entry routes: the old build gave 25:00 vs 30:00.
  await go('/states/new-york-life-and-health-practice-exam.html');await choice('mode','exam');
  assert.match(await summary(),/25:00 time allowance \(state exam pace\)/);await shot('ny-state-phone');
  await page.locator('[data-act=start]').click();await page.locator('[data-v=quiz]').waitFor({state:'visible'});assert.equal((await saved()).lim,1500);
  await go('/life-health-practice-test.html');await state('NY');await choice('mode','exam');
  assert.match(await summary(),/25:00 time allowance \(state exam pace\)/);await shot('ny-general-phone');
  await page.locator('[data-act=start]').click();await page.locator('[data-v=quiz]').waitFor({state:'visible'});assert.equal((await saved()).lim,1500);
  // Resume uses the persisted limit and elapsed time even if current setup pace changes.
  await page.locator('[data-k="0"]').click();await page.locator('[data-act=quit]').click();await page.locator('[data-act=leave-save]').click();
  await page.evaluate(()=>{const k='ptl-run:'+location.pathname,d=JSON.parse(localStorage.getItem(k));d.el=120000;localStorage.setItem(k,JSON.stringify(d));});
  await page.reload();await page.locator('[data-act=resume]').waitFor();
  await page.locator('[data-quiz]').evaluate(el=>el.setAttribute('data-paces','{"NY":{"combined":90}}'));
  await page.locator('[data-act=resume]').click();
  assert.equal((await saved()).lim,1500);await page.waitForFunction(()=>/\d\d:\d\d/.test((document.querySelector('[data-r=timer]')||{}).textContent||''),null,{timeout:5000});
  // 25:00 allowed less 2:00 already used is 23:00 remaining; the clock counts down in real time, so allow a few seconds of drift either side of the minute (#676)
  assert.match(await page.locator('[data-r=timer]').innerText(),/23:0[0-9]|22:5[5-9]/);
  // Known single-line pace differs from the combined scope for Washington.
  await go('/life-health-practice-test.html');await state('WA');await choice('line','Life');await choice('mode','exam');
  assert.match(await summary(),/37:30 time allowance \(state exam pace\)/); // 25 x 90 seconds
  await page.locator('[data-act=start]').click();await page.locator('[data-v=quiz]').waitFor({state:'visible'});assert.equal((await saved()).lim,2250);
  await go('/states/washington-life-and-health-practice-exam.html');await choice('line','Life');await choice('mode','exam');
  assert.match(await summary(),/37:30 time allowance \(state exam pace\)/);
  await page.locator('[data-act=start]').click();await page.locator('[data-v=quiz]').waitFor({state:'visible'});assert.equal((await saved()).lim,2250);
  await go('/life-insurance-practice-test.html');await state('WA');await choice('mode','exam');
  assert.match(await summary(),/37:30 time allowance \(state exam pace\)/);
  await page.locator('[data-act=start]').click();await page.locator('[data-v=quiz]').waitFor({state:'visible'});assert.equal((await saved()).lim,2250);
  // NY P&C does not supply a Property-only pace; never inherit the combined 60 seconds.
  await go('/states/new-york-property-and-casualty-practice-exam.html');await choice('line','Property');await choice('mode','exam');
  assert.match(await summary(),/30:00 time allowance \(generic practice pace\)/);await shot('single-line-fallback-phone');
  await page.locator('[data-act=start]').click();await page.locator('[data-v=quiz]').waitFor({state:'visible'});assert.equal((await saved()).lim,1800);
  // Thin state-only pool uses the actual count, not the requested 100.
  await go('/states/new-york-property-and-casualty-practice-exam.html');await choice('content','state');await choice('count','100');await choice('mode','exam');
  let pre=await summary(),n=+(/This set: (\d+)/.exec(pre)||[])[1];assert.ok(n<100&&n>0,pre);
  await page.locator('[data-act=start]').click();await page.locator('[data-v=quiz]').waitFor({state:'visible'});assert.equal((await saved()).lim,n*60);
  await go('/life-health-practice-test.html');await state('TX');await choice('mode','exam');
  assert.match(await summary(),/25:50 time allowance \(state exam pace\)/);await shot('texas-pace-phone'); // 25 x 62 seconds, issue #390
  await choice('timer','off');assert.match(await summary(),/Exam mode: untimed/);
  await page.locator('[data-act=start]').click();await page.locator('[data-v=quiz]').waitFor({state:'visible'});assert.equal((await saved()).lim,0);
  await page.setViewportSize({width:1280,height:900});await go('/life-health-practice-test.html');await state('NY');await choice('mode','exam');await shot('ny-general-desktop');
  assert.deepEqual(errors,[]);await browser.close();console.log('Quiz pace route, scope, fallback, capped count and resume checks passed.');
})().catch(e=>{console.error(e);process.exit(1)});
