// Issue #1791: /states is state first. Pick a state, then see every exam with a page for it.
// Build and serve site/dist on localhost:8765, then run with Playwright installed.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname),'Local build only.');
(async()=>{
  let browser;
  const launch=()=>chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
  const open=async(path,opts={})=>{  // a fresh browser each time: --single-process allows one context
    if(browser)await browser.close();
    browser=await launch();
    const ctx=await browser.newContext({viewport:{width:1280,height:900},...opts});
    const page=await ctx.newPage();
    page.errors=[];page.on('pageerror',e=>page.errors.push(e.message));
    await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
    await page.goto(origin+path);
    return page;
  };
  const names=page=>page.locator('[data-st-panel] .nm').allInnerTexts();
  let page=await open('/states.html');
  const panel=page.locator('[data-st-panel]');
  assert.equal(await page.locator('.states .st').count(),51,'a row for every state and DC');
  assert.equal(await panel.isVisible(),false,'nothing is picked for a new visitor');
  // the done-when check: Ohio shows all four state exams
  await page.selectOption('#st-sel','OH');
  assert.equal(await panel.locator('h3').innerText(),'Ohio');
  const ohio=await names(page);
  for(const x of ['Life and Health','Property and Casualty','Real Estate',"Driver's Permit"])assert.ok(ohio.includes(x),'Ohio lists '+x+': '+ohio);
  const hrefs=await panel.locator('a').evaluateAll(els=>els.map(a=>a.getAttribute('href')));
  assert.ok(hrefs.every(h=>/ohio/.test(h)),'only Ohio pages: '+hrefs);
  for(const h of hrefs)assert.equal((await page.request.get(origin+h+'.html')).status(),200,h);
  assert.match(await page.locator('[data-st-status]').innerText(),/^Ohio: \d+ pages/);
  // the pick is remembered, and the header's button follows it
  assert.equal(await page.evaluate(()=>window.ptlState.get()),'OH');
  await page.reload();
  assert.equal(await panel.locator('h3').innerText(),'Ohio','a remembered state opens by itself');
  // popular state buttons, the header dialog and clearing it
  await page.locator('#pick .jump a',{hasText:'Texas'}).click();
  assert.equal(await panel.locator('h3').innerText(),'Texas');
  assert.equal(await page.inputValue('#st-sel'),'TX');
  await page.evaluate(()=>window.ptlState.set('CA'));
  assert.equal(await panel.locator('h3').innerText(),'California');
  await page.evaluate(()=>window.ptlState.set(''));
  assert.equal(await panel.isVisible(),false);
  assert.deepEqual(page.errors,[]);
  // links straight to a state, and the old per-exam links
  page=await open('/states.html#ohio');
  assert.equal(await page.locator('[data-st-panel] h3').innerText(),'Ohio');
  assert.equal(await page.locator('#ohio').evaluate(el=>el.open),true);
  assert.equal(await page.locator('#life-health').count(),1);
  assert.equal(await page.locator('#property-casualty').count(),1);
  // phone, both narrow widths: no sideways scroll, tap targets at least 44px
  for(const width of [320,390]){
    page=await open('/states.html',{viewport:{width,height:844}});
    await page.selectOption('#st-sel','DC');
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'no sideways scroll at '+width);
    const low=await page.locator('[data-st-panel] a, .st>summary').evaluateAll(els=>Math.min(...els.map(el=>el.getBoundingClientRect().height)));
    assert.ok(low>=44,'tap targets '+low);
  }
  // no script: the list still opens
  page=await open('/states.html',{javaScriptEnabled:false});
  assert.equal(await page.locator('#st-sel').isVisible(),false);
  await page.locator('#ohio > summary').click();
  assert.ok(await page.locator('#ohio a').first().isVisible());
  await browser.close();console.log('State-first states page passed.');
})().catch(e=>{console.error(e);process.exit(1);});
