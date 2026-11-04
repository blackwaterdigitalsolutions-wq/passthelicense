// Issue #699: on a phone, answering in practice mode brings the explanation's first line and Next into view.
// Build and serve site/dist on localhost:8765, then run with Playwright installed.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname),'Local build only.');
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
  const errors=[];
  const page=await browser.newPage({viewport:{width:390,height:844}});
  page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  async function run(reduce){
    await page.setViewportSize({width:390,height:844});
    await page.emulateMedia({reducedMotion:reduce?'reduce':'no-preference'});
    await page.goto(origin+'/life-health-practice-test.html');await page.locator('[data-act=start]').waitFor();
    await page.locator('[data-act=start]').click();await page.locator('.choice').first().waitFor();
    for(let i=0;i<3;i++){
      await page.locator('.choice').nth(0).click();
      const ex=page.locator('[data-r=explain]');await ex.waitFor({state:'visible'});
      // smooth scrolling needs a moment to settle: wait until both targets are in view (or fail with the numbers)
      await page.waitForFunction(()=>{
        const e=document.querySelector('[data-r=explain]'),n=document.querySelector('[data-act=next]'),h=document.querySelector('header.top');
        const er=e.getBoundingClientRect(),nr=n.getBoundingClientRect(),hh=h?h.offsetHeight:0;
        return er.top>=hh&&er.top<innerHeight&&nr.top>=0&&nr.bottom<=innerHeight;
      },null,{timeout:4000}).catch(async()=>{throw new Error('explanation/Next not in view on question '+(i+1)+': '+JSON.stringify(await page.evaluate(()=>({ex:document.querySelector('[data-r=explain]').getBoundingClientRect().toJSON(),next:document.querySelector('[data-act=next]').getBoundingClientRect().toJSON(),vh:innerHeight}))));});
      assert.equal(await page.evaluate(()=>document.activeElement.getAttribute('role')),'radio','keyboard focus stays on the answer that was chosen');
      await page.locator('[data-act=next]').click();
      await page.locator('[data-r=text]').waitFor({state:'visible'});
    }
  }
  await run(true);await run(false);
  // desktop and exam mode keep their layout: no automatic scrolling
  await page.setViewportSize({width:1280,height:700});
  await page.goto(origin+'/life-health-practice-test.html');await page.locator('[data-act=start]').click();await page.locator('.choice').first().waitFor();
  await page.waitForTimeout(500);const y0=await page.evaluate(()=>scrollY);
  await page.locator('.choice').first().click();
  await page.locator('[data-r=explain]').waitFor({state:'visible'});await page.waitForTimeout(500);
  assert.equal(await page.evaluate(()=>scrollY),y0,'desktop does not scroll after an answer');
  assert.deepEqual(errors,[]);
  await browser.close();console.log('Practice mode phone scroll checks passed.');
})().catch(e=>{console.error(e);process.exit(1);});
