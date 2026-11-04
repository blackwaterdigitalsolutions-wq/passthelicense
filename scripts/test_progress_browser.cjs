// Issue #245: the quiz progress bar measures answered questions; position is shown separately.
// Build first, serve site/dist on 127.0.0.1:8765. Optional: PTL_TEST_ORIGIN, PTL_TEST_BROWSER_PATH.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const openSetup=pg=>pg.evaluate(()=>document.querySelectorAll('details.setup-more:not([open])').forEach(d=>{d.open=true;})); // issue #698: options live under Customize
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname),'Run only against a local build.');
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
  const page=await browser.newPage({viewport:{width:390,height:844}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>r.request().url().startsWith(origin)?r.continue():r.abort());
  const seg=async(k,v)=>{await openSetup(page);return page.locator('.seg[data-key="'+k+'"] button[data-val="'+v+'"]').click();};
  const bar=async()=>({
    width:await page.locator('[data-r=prog]').evaluate(el=>parseFloat(el.style.width)||0),
    label:(await page.locator('[data-r=answered]').innerText()).trim(),
    pos:(await page.locator('[data-r=count]').innerText()).trim()});
  const pick=async k=>page.locator('[data-k="'+k+'"]').click();
  await page.goto(origin+'/life-health-practice-test.html');await page.evaluate(()=>localStorage.clear());await page.reload();
  await page.locator('[data-act=start]').waitFor();
  await seg('mode','exam');await seg('count','10');await seg('line','Life');await seg('timer','off');
  await page.locator('[data-act=start]').click();
  let b=await bar();
  assert.equal(b.width,0);assert.equal(b.label,'0 of 10 answered');assert.equal(b.pos,'Question 1 of 10');
  // answer Q1 only
  await pick(0);b=await bar();
  assert.equal(b.width,10);assert.equal(b.label,'1 of 10 answered');
  // jump to the last question through the grid: position says 10 of 10, progress stays at 1 answered
  await page.locator('[data-act=grid]').click();
  await page.locator('[data-go="9"]').click();
  b=await bar();
  assert.equal(b.pos,'Question 10 of 10');assert.equal(b.width,10,'jumping to the last question must not fill the bar');assert.equal(b.label,'1 of 10 answered');
  // answering the last one adds one; changing an answer does not change the count
  await pick(1);b=await bar();assert.equal(b.width,20);assert.equal(b.label,'2 of 10 answered');
  await pick(2);b=await bar();assert.equal(b.width,20,'changed answer keeps count');
  // Back and Next move position only
  await page.locator('[data-act=prev]').click();b=await bar();
  assert.equal(b.pos,'Question 9 of 10');assert.equal(b.width,20);
  await page.locator('[data-act=next]').click();b=await bar();assert.equal(b.pos,'Question 10 of 10');assert.equal(b.width,20);
  // resume keeps answered count and position
  await page.locator('[data-act=quit]').click();await page.locator('[data-act=leave-save]').click();
  await page.reload();await page.locator('[data-act=resume]').click();b=await bar();
  assert.equal(b.pos,'Question 10 of 10');assert.equal(b.width,20);assert.equal(b.label,'2 of 10 answered');
  assert.equal(await page.locator('.progress').getAttribute('aria-hidden'),'true','bar is decorative; the text label carries the meaning');
  // practice mode: counts answered, not position
  await page.locator('[data-act=quit]').click();await page.locator('[data-act=leave-discard]').click();
  await seg('mode','practice');await seg('count','10');await page.locator('[data-act=start]').click();
  b=await bar();assert.equal(b.width,0);
  await pick(0);b=await bar();assert.equal(b.width,10);assert.equal(b.label,'1 of 10 answered');
  await page.locator('[data-act=next]').click();b=await bar();assert.equal(b.pos,'Question 2 of 10');assert.equal(b.width,10);
  await page.locator('[data-act=prev]').click();b=await bar();assert.equal(b.width,10);
  assert.deepEqual(errors,[]);
  await browser.close();
  console.log('progress browser test passed');
})().catch(e=>{console.error(e);process.exit(1)});
