// Issue #700: state pages show about 5 key terms with a "Show all N" disclosure, one merged links list and one checked-on date.
// Build and serve site/dist on localhost:8765, then run with Playwright installed.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname),'Local build only.');
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
  const page=await browser.newPage({viewport:{width:390,height:844}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  await page.goto(origin+'/states/ohio-life-and-health-practice-exam.html');await page.locator('#state-cards').waitFor();
  // key terms: all in the HTML, only the first few shown, the rest behind a disclosure next to the deck button
  const total=await page.locator('#state-cards dt').count();
  assert.ok(total>5,'Ohio has more than five key terms ('+total+')');
  assert.equal(await page.locator('#state-cards dt:visible').count(),5,'five terms show by default');
  const more=page.locator('#state-cards details.fc-more');
  assert.equal(await more.count(),1);
  assert.equal(await more.evaluate(el=>el.open),false,'the rest start closed');
  assert.match(await more.locator('summary').innerText(),new RegExp('^Show all '+total+' terms$'));
  assert.equal(await page.locator('#state-cards a.btn').isVisible(),true,'deck button stays visible');
  await more.locator('summary').click();
  assert.equal(await page.locator('#state-cards dt:visible').count(),total,'opening shows every term');
  // one merged list of official links and sources, each URL once
  assert.equal(await page.locator('#licensing .sources').count(),0,'no separate Sources list');
  assert.equal(await page.locator('#licensing .olinks h3').count(),1);
  assert.match(await page.locator('#licensing .olinks h3').innerText(),/Official links and sources/);
  const urls=await page.locator('#licensing .olinks a').evaluateAll(els=>els.map(a=>a.href));
  assert.ok(urls.length>=2,'merged list has links');
  assert.equal(new Set(urls).size,urls.length,'no URL is listed twice');
  // one "checked on" date, in the page head
  const body=await page.locator('body').innerText();
  assert.equal((body.match(/checked on/gi)||[]).length,1,'one checked-on date on the page');
  assert.equal(await page.locator('.page-head .dateline').count(),1);
  // phone length: the page was about 12,700px before this change
  await more.locator('summary').click();
  const h=await page.evaluate(()=>document.documentElement.scrollHeight);
  assert.ok(h<=10000,'closed-disclosure Ohio page is at least 2,700px shorter than before ('+h+'px)');
  assert.deepEqual(errors,[]);
  await browser.close();console.log('State page key terms, merged links and single date checks passed.');
})().catch(e=>{console.error(e);process.exit(1);});
