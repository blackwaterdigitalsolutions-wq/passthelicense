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
      await answer.tap();
      await page.waitForFunction(()=>{
        const ex=document.querySelector('[data-r=explain]').getBoundingClientRect();
        const nx=document.querySelector('[data-act=next]').getBoundingClientRect();
        const head=document.querySelector('header.top').getBoundingClientRect().bottom;
        return ex.top>=head&&ex.top+50<innerHeight&&nx.top>=head&&nx.bottom<=innerHeight;
      });
      assert.equal(await page.locator('[data-r=explain]').getAttribute('role'),'status');
      const scrolls=await page.evaluate(()=>window.practiceScrolls);
      assert.equal(scrolls.at(-1).behavior,motion==='reduce'?'instant':'smooth');
      // Let the smooth scroll to the explanation finish before tapping Next: a tap during the scroll
      // can miss on a busy CI machine, and the next answer tap then times out (issue #892).
      await page.waitForFunction(()=>new Promise(done=>{let y=scrollY,still=0;const tick=()=>{
        if(scrollY===y){if(++still>=5)return done(true);}else{y=scrollY;still=0;}requestAnimationFrame(tick);};requestAnimationFrame(tick);}));
      await page.locator('[data-act=next]').tap();
      await page.waitForFunction(()=>{const v=document.querySelector('[data-v=results]'),a=document.querySelector('[data-k="0"]');
        return (v&&!v.hidden&&v.offsetParent)||(a&&a.getAttribute('aria-disabled')!=='true');},null,{timeout:10000});
    }
    await page.locator('[data-v=results]').waitFor({state:'visible'});
    await page.evaluate(()=>localStorage.clear());
  }
  // Desktop/exam answers and mobile keyboard answers do not trigger the pointer scroll.
  for(const [width,mode] of [[1280,'practice'],[390,'exam'],[390,'practice']]){
    await page.setViewportSize({width,height:844});
    await page.goto(origin+'/life-health-practice-test.html');
    await customize();
    if(mode==='exam')await page.locator('.seg[data-key=mode] [data-val=exam]').click();
    await page.locator('[data-act=start]').click();await page.locator('[data-k="0"]').waitFor();
    await page.evaluate(()=>{window.practiceScrolls=[];const scroll=window.scrollTo.bind(window);window.scrollTo=(...args)=>{window.practiceScrolls.push(args);return scroll(...args);};});
    if(width===390&&mode==='practice'){
      await page.locator('[data-k="0"]').focus();await page.keyboard.press('Space');
      const focus=await page.locator('[data-k="0"]').evaluate(el=>({active:document.activeElement===el,top:el.getBoundingClientRect().top,header:document.querySelector('header.top').getBoundingClientRect().bottom}));
      assert.equal(focus.active,true,'Keyboard answer retains focus');
      assert.ok(focus.top-6>=focus.header,'Keyboard focus ring clears the sticky header');
    }else await page.locator('[data-k="0"]').click();
    assert.equal(await page.evaluate(()=>window.practiceScrolls.length),0);
    assert.equal(await page.locator('[data-r=explain]').isVisible(),mode==='practice');
    await page.evaluate(()=>localStorage.clear());
  }
  assert.deepEqual(errors,[]);await browser.close();
  console.log('Phone practice visibility, motion, focus and desktop/exam regressions passed.');
})().catch(e=>{console.error(e);process.exit(1);});
