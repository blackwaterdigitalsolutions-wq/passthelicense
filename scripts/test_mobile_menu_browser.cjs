// Issue #399: the phone menu button says Close while open and closes on Escape and outside taps.
// Build and serve site/dist at localhost:8765, then run with Playwright.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['127.0.0.1','localhost'].includes(new URL(origin).hostname));

(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
  const page=await browser.newPage({viewport:{width:360,height:800}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  await page.goto(origin+'/index.html');
  const btn=page.locator('.menu-btn'),nav=page.locator('nav.main');
  const check=async(open,label)=>{
    assert.equal(await btn.getAttribute('aria-expanded'),String(open),label+': aria-expanded');
    assert.equal((await btn.innerText()).trim(),open?'Close':'Menu',label+': label');
    assert.equal(await nav.isVisible(),open,label+': nav visibility');
  };
  await check(false,'initial');
  await btn.click();await check(true,'after click');
  await btn.click();await check(false,'after second click');
  // Escape closes it and returns focus to the button when focus was inside the menu
  await btn.click();await nav.locator('a').first().focus();
  await page.keyboard.press('Escape');await check(false,'after Escape');
  assert.equal(await page.evaluate(()=>document.activeElement.className),'menu-btn');
  // A tap outside the header closes it; a tap inside the menu does not
  await btn.click();await nav.locator('.appearance-nav > summary').click();await nav.locator('#theme-choice').selectOption('system');await check(true,'tap inside menu');
  const box=await nav.boundingBox();
  // x=6 is the page margin, outside the homepage path cards (#1066), so the tap lands on no link
  await page.mouse.click(6,Math.min(790,box.y+box.height+20));await check(false,'tap outside');
  assert.deepEqual(errors,[]);
  await browser.close();
  console.log('Mobile menu label, Escape and outside-tap checks passed.');
})().catch(e=>{console.error(e);process.exit(1);});

