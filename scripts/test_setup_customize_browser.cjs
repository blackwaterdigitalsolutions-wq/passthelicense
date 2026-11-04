// Issue #698: on state and exam pages the set summary and Start come first and the options sit
// under a Customize disclosure that remembers being opened. Start is on the first screen.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['127.0.0.1','localhost'].includes(new URL(origin).hostname));
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote']});
  const errors=[];
  for(const [w,h] of [[1280,800],[390,844]]){
    const page=await browser.newPage({viewport:{width:w,height:h}});
    page.on('pageerror',e=>errors.push(e.message));
    await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
    await page.goto(origin+'/about.html');await page.evaluate(()=>localStorage.clear());
    for(const path of ['/states/ohio-life-and-health-practice-exam.html','/life-health-practice-test.html']){
      await page.goto(origin+path);await page.locator('[data-act=start]').waitFor();
      const bottom=await page.evaluate(()=>document.querySelector('[data-act=start]').getBoundingClientRect().bottom);
      assert.ok(bottom<=h,`${path}: Start ends at ${Math.round(bottom)}px on ${w}x${h}`);
      assert.equal(await page.locator('details.setup-more').getAttribute('open'),null,'Customize starts closed');
      assert.equal(await page.locator('.seg[data-key=mode]').isVisible(),false);
      const order=await page.evaluate(()=>{const s=document.querySelector('[data-act=start]'),m=document.querySelector('details.setup-more');return !!(s.compareDocumentPosition(m)&Node.DOCUMENT_POSITION_FOLLOWING);});
      assert.ok(order,'Start comes before Customize');
      if(path.includes('practice-test'))assert.equal(await page.locator('select[data-key=state]').isVisible(),true,'state picker stays visible on exam pages');
    }
    // Opening Customize shows the options, updates the summary, and is remembered.
    await page.goto(origin+'/states/ohio-life-and-health-practice-exam.html');await page.locator('[data-act=start]').waitFor();
    await page.locator('details.setup-more > summary').click();
    await page.locator('.seg[data-key=count] [data-val="10"]').click();
    assert.match(await page.locator('[data-r=setup-summary]').innerText(),/This set: 10 questions/);
    await page.reload();await page.locator('[data-act=start]').waitFor();
    assert.notEqual(await page.locator('details.setup-more').getAttribute('open'),null,'Customize stays open after a reload');
    await page.close();
  }
  assert.deepEqual(errors,[]);
  await browser.close();
  console.log('setup Customize checks passed');
})().catch(e=>{console.error(e);process.exit(1);});
