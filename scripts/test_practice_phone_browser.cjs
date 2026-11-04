// Issue #699. Build and serve site/dist; optional PTL_TEST_ORIGIN / PTL_TEST_BROWSER_PATH.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
  const errors=[];
  const page=await browser.newPage({viewport:{width:390,height:844},hasTouch:true});
  page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  const customize=async()=>{const summary=page.locator('[data-r=customize]:not([open]) > summary');if(await summary.count())await summary.click();};
  for(const motion of ['no-preference','reduce']){
    await page.emulateMedia({reducedMotion:motion});
    await page.addInitScript(()=>{
      const scroll=window.scrollTo.bind(window);window.practiceScrolls=[];
      window.scrollTo=(...args)=>{window.practiceScrolls.push(args[0]);return scroll(...args);};
    });
    await page.goto(origin+'/states/ohio-life-and-health-practice-exam.html');
    await customize();
    await page.locator('.seg[data-key=content] [data-val=state]').click();
    await page.locator('.seg[data-key=count] [data-val=all]').click();
    await page.locator('[data-act=start]').click();
    const n=await page.evaluate(()=>JSON.parse(localStorage.getItem('ptl-run:'+location.pathname)).qs.length);
    // Every real Ohio explanation, including the longer source labels, must fit with Next.
    for(let i=0;i<n;i++){
      const answer=page.locator('[data-k="0"]');
      if(i===0){await answer.focus();await page.keyboard.press('Space');}
      else await answer.tap();
      await page.waitForFunction(()=>{
        const ex=document.querySelector('[data-r=explain]').getBoundingClientRect();
        const nx=document.querySelector('[data-act=next]').getBoundingClientRect();
        const head=document.querySelector('header.top').getBoundingClientRect().bottom;
        return ex.top>=head&&ex.top+50<innerHeight&&nx.top>=head&&nx.bottom<=innerHeight;
      });
      if(i===0)assert.equal(await answer.evaluate(el=>document.activeElement===el),true,'Keyboard focus remains on the selected answer');
      assert.equal(await page.locator('[data-r=explain]').getAttribute('role'),'status');
      const scrolls=await page.evaluate(()=>window.practiceScrolls);
      assert.equal(scrolls.at(-1).behavior,motion==='reduce'?'instant':'smooth');
      await page.locator('[data-act=next]').tap();
    }
    await page.locator('[data-v=results]').waitFor({state:'visible'});
    await page.evaluate(()=>localStorage.clear());
  }
  // Neither desktop practice nor mobile exam answers trigger the practice scroll.
  for(const [width,mode] of [[1280,'practice'],[390,'exam']]){
    await page.setViewportSize({width,height:844});
    await page.goto(origin+'/life-health-practice-test.html');
    await customize();
    if(mode==='exam')await page.locator('.seg[data-key=mode] [data-val=exam]').click();
    await page.locator('[data-act=start]').click();await page.locator('[data-k="0"]').waitFor();
    await page.evaluate(()=>{window.practiceScrolls=[];const scroll=window.scrollTo.bind(window);window.scrollTo=(...args)=>{window.practiceScrolls.push(args);return scroll(...args);};});
    await page.locator('[data-k="0"]').click();
    assert.equal(await page.evaluate(()=>window.practiceScrolls.length),0);
    assert.equal(await page.locator('[data-r=explain]').isVisible(),mode==='practice');
    await page.evaluate(()=>localStorage.clear());
  }
  assert.deepEqual(errors,[]);await browser.close();
  console.log('Phone practice visibility, motion, focus and desktop/exam regressions passed.');
})().catch(e=>{console.error(e);process.exit(1);});
