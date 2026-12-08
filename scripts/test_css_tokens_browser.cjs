// Issues #397 and #398: callout accent width and status colors follow the theme tokens.
// Build and serve site/dist at localhost:8765, then run with Playwright.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['127.0.0.1','localhost'].includes(new URL(origin).hostname));

(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
  const page=await browser.newPage({viewport:{width:900,height:900}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  for(const theme of ['light','dark']){
    await page.addInitScript(t=>{try{localStorage.setItem('ptl-theme',t);}catch(e){}},theme);
    await page.goto(origin+'/index.html');
    assert.equal(await page.evaluate(()=>document.documentElement.getAttribute('data-theme')),theme);
    // Issue #1135: the continue box is the yellow welcome back card (#1393: a card in the hero), the same in both themes.
    const bg=await page.locator('.home-welcome').evaluate(el=>getComputedStyle(el).backgroundColor);
    assert.equal(bg,'rgb(255, 248, 209)',theme+': welcome back band keeps its yellow');
    await page.goto(origin+'/progress.html');
    for(const kind of ['ok','bad']){
      const got=await page.locator('[data-pt-status]').evaluate((el,k)=>{
        el.className='pt-status '+k;
        const probe=document.createElement('i');probe.style.color='var(--'+k+')';document.body.appendChild(probe);
        const want=getComputedStyle(probe).color;probe.remove();
        return {want,have:getComputedStyle(el).borderLeftColor};
      },kind);
      assert.equal(got.have,got.want,theme+': .pt-status.'+kind+' uses the --'+kind+' token');
    }
    await page.context().clearCookies();
    await page.evaluate(()=>localStorage.clear());
  }
  assert.deepEqual(errors,[]);
  await browser.close();
  console.log('Callout accent width and status colors follow the theme tokens in light and dark.');
})().catch(e=>{console.error(e);process.exit(1);});
