// Issue #1416: exam, state and test-taking pages. The desktop study rail starts below the title band, the rail
// steps aside while a test runs (the question gets the page), Keyboard shortcuts and Show study material share one
// left-aligned row, state law topic groups show the first topic open and the rest closed, and the phone title band
// stays short.
// Build and serve site/dist on localhost:8765, then run with Playwright installed.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname),'Local build only.');
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
  const page=await browser.newPage({viewport:{width:1280,height:900}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  const box=sel=>page.locator(sel).first().evaluate(el=>{const r=el.getBoundingClientRect();return {top:r.top+scrollY,bottom:r.bottom+scrollY,left:r.left,right:r.right};});
  for(const path of ['/sie-practice-test.html','/states/texas-life-and-health-practice-exam.html']){
    await page.goto(origin+path);await page.locator('.study-layout.rail-ready').waitFor();
    const head=await box('.study-main > .page-head'),rail=await box('[data-study-rail]');
    assert.ok(rail.top>=head.bottom,path+': rail starts below the title band '+JSON.stringify({head,rail}));
  }
  // during a test: no rail, and the two links share one left-aligned row under Back and Next
  await page.goto(origin+'/sie-practice-test.html');
  await page.getByRole('button',{name:/^Start a \d+-question/}).click();
  await page.locator('[data-v=quiz]:not([hidden])').waitFor();
  assert.equal(await page.locator('[data-study-rail]').isVisible(),false,'rail hidden during a test');
  const kbd=await box('.hintwrap [data-act=kbd]'),toggle=await box('.hintwrap [data-study-toggle]'),next=await box('[data-act=next]');
  assert.ok(Math.abs(kbd.top-toggle.top)<6,'one row');assert.ok(toggle.left>kbd.right,'toggle after shortcuts');
  assert.ok(kbd.top>next.bottom,'under Back and Next');
  const card=await box('[data-r=qpane] > .card');assert.ok(Math.abs(kbd.left-card.left)<2,'left-aligned with the question card');
  // the study toggle still shows and hides the study material
  await page.locator('[data-study-toggle]').click();
  assert.equal(await page.locator('[data-study-toggle]').getAttribute('aria-expanded'),'true');
  await page.locator('[data-study-toggle]').click();
  // state law topic groups: the first topic open, the rest closed (#1416)
  await page.goto(origin+'/states/texas-life-and-health-practice-exam.html');
  const groups=page.locator('#state-law details.sect');
  assert.ok(await groups.count()>=2);
  assert.deepEqual(await groups.evaluateAll(els=>els.map(el=>el.open)),[true,...Array(await groups.count()-1).fill(false)],'first topic open, the rest closed');
  await groups.nth(1).locator(':scope > summary').click();
  assert.equal(await groups.nth(1).evaluate(el=>el.open),true,'another topic opens on click');
  // phone: short title band, no sideways scroll
  await page.setViewportSize({width:390,height:844});
  for(const path of ['/sie-practice-test.html','/states/texas-life-and-health-practice-exam.html']){
    await page.goto(origin+path);
    const h=await page.locator('.page-head').evaluate(el=>el.offsetHeight);
    assert.ok(h<=460,path+': phone title band is '+h+'px');
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),path+': no sideways scroll');
  }
  assert.deepEqual(errors,[]);
  await browser.close();console.log('Rail placement, test screen, state law topics (first open) and phone title band passed.');
})().catch(e=>{console.error(e);process.exit(1);});
