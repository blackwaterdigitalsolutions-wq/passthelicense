// Issue #402. State pages load a small ID index of the general bank and fetch the full bank only when
// a test starts, saved misses are reviewed, or a saved run needs it. Serve site/dist on localhost:8765 first.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const openSetup=pg=>pg.evaluate(()=>document.querySelectorAll('details.setup-more:not([open])').forEach(d=>{d.open=true;})); // issue #698: options live under Customize
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['127.0.0.1','localhost'].includes(new URL(origin).hostname));
const PATH='/states/california-life-and-health-practice-exam.html',BANK='/assets/q-life-health.js';
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
  const ctx=await browser.newContext({viewport:{width:390,height:900}}),page=await ctx.newPage(),errors=[],fetched=[];
  page.on('pageerror',e=>errors.push(e.message));
  page.on('request',q=>{const u=new URL(q.url());if(u.pathname.startsWith('/assets/q-'))fetched.push(u.pathname);});
  let block=false;
  await page.route('**/*',r=>{const u=new URL(r.request().url());if(u.origin!==origin)return r.abort();if(block&&u.pathname===BANK)return r.abort();return r.continue();});
  // clear=true wipes storage after leaving the previous page, whose pagehide handler may re-save a run
  async function open(clear){if(clear){await page.goto(origin+'/about.html');await page.evaluate(()=>localStorage.clear());}
    fetched.length=0;await page.goto(origin+PATH);await page.locator('[data-act=start]').waitFor();await openSetup(page);
    await page.waitForFunction(()=>document.querySelector('[data-r=setup-summary]').textContent.startsWith('This set:'));}
  const summary=()=>page.locator('[data-r=setup-summary]').innerText();

  // 1. Setup renders from the index alone; the full bank is not downloaded.
  await open(true);
  assert.ok(fetched.includes('/assets/q-life-health-index.js'),fetched.join());
  assert.ok(!fetched.includes(BANK),'general bank loaded before Start');
  const general=await page.locator('.seg[data-key=content] [data-val=general] small').innerText();
  assert.match(general,/^[1-9]\d* questions$/);
  assert.match(await summary(),/This set: 25 questions \(\d+ general, \d+ California law\)/);

  // 2. A failed bank download keeps the user on setup with a retry message, then Start works.
  block=true;await page.locator('[data-act=start]').click();
  await page.locator('[data-r=loaderr]').waitFor({state:'visible'});
  assert.match(await page.locator('[data-r=loaderr]').innerText(),/general questions.*try again/i);
  assert.ok(await page.locator('[data-v=setup]').isVisible());
  block=false;await page.locator('[data-act=start]').click();
  await page.locator('[data-v=quiz]').waitFor({state:'visible'});
  assert.ok(fetched.includes(BANK));
  const run=await page.evaluate(p=>JSON.parse(localStorage.getItem('ptl-run:'+p)),PATH);
  assert.equal(run.qs.length,25);
  assert.ok(run.qs.some(a=>/^[LH]-\d+$/.test(a[0])),'no general questions in the set');

  // 3. A saved run with general questions resumes on a fresh visit (bank fetched for the resume).
  await page.locator('[data-k="0"]').click();
  await page.locator('[data-act=quit]').click();await page.locator('[data-act=leave-save]').click();
  await open();
  await page.locator('[data-act=resume]').waitFor();
  assert.ok(fetched.includes(BANK),'resume did not fetch the general bank');
  await page.locator('[data-act=resume]').click();
  await page.locator('[data-v=quiz]').waitFor({state:'visible'});
  await page.locator('[data-act=quit]').click();await page.locator('[data-act=leave-discard]').click();

  // 4. Saved misses are counted from the index, and reviewing them fetches the bank first.
  await page.goto(origin+'/about.html');
  await page.evaluate(()=>{localStorage.clear();localStorage.setItem('ptl-missed',JSON.stringify(['L-001','L-002']));});
  await open();
  assert.ok(!fetched.includes(BANK));
  assert.match(await page.locator('[data-r=saved]').innerText(),/2 missed questions/);
  await page.locator('[data-act=saved]').click();
  await page.locator('[data-v=quiz]').waitFor({state:'visible'});
  assert.match(await page.locator('[data-r=count]').innerText(),/of 2/);

  // 5. State-law-only sets never need the general bank.
  await open(true);
  await openSetup(page);await page.locator('.seg[data-key=content] [data-val=state]').click();
  await page.locator('[data-act=start]').click();
  await page.locator('[data-v=quiz]').waitFor({state:'visible'});
  assert.ok(!fetched.includes(BANK),'state-only set fetched the general bank');

  assert.deepEqual(errors,[]);
  await browser.close();
  console.log('Lazy general bank: index-only setup, load on Start with retry, resume, saved misses and state-only sets passed.');
})().catch(e=>{console.error(e);process.exit(1);});
