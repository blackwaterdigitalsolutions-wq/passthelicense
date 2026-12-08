// Issue #1136: field pages (/insurance, /securities, /real-estate) and Home / Field / Exam / State breadcrumbs.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--single-process','--no-zygote']});
 const errors=[];
 const open=async(w)=>{const page=await browser.newPage({viewport:{width:w,height:800}});page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());return page;};
 const crumbs=page=>page.locator('.crumbs').first().innerText().then(t=>t.replace(/\s+/g,' ').trim());

 // Field pages build, with the field's own byline and exam cards.
 let page=await open(1280);
 await page.goto(origin+'/insurance.html');
 assert.equal(await crumbs(page),'Home / Insurance');
 assert.match(await page.locator('h1').innerText(),/Insurance/);
 assert.match(await page.locator('.path-byline').innerText(),/insurance/i);
 assert.ok(await page.locator('#exams .xrow').count()>=2,'insurance exam rows');  // one row per exam (#1415)
 assert.ok(await page.locator('form[data-state-pick]').count()===1,'quick-start picker on the insurance page');
 assert.ok(await page.locator('#states .hstate').count()>=2,'insurance exams by state');
 await page.goto(origin+'/securities.html');
 assert.equal(await crumbs(page),'Home / Securities');
 assert.match(await page.locator('.path-byline').innerText(),/Series 7/);
 assert.equal(await page.locator('form[data-state-pick]').count(),0,'securities has no state step');
 await page.goto(origin+'/real-estate.html');
 assert.equal(await crumbs(page),'Home / Real Estate');
 assert.doesNotMatch(await page.locator('.path-byline').innerText(),/Licensed|Series/,'real estate shows the name only');

 // Remembered state: shown with Change state, and the link opens that state's page.
 await page.goto(origin+'/insurance.html');
 const line=page.locator('[data-field-state]'),ask=page.locator('[data-field-nostate]');
 assert.ok(await line.isHidden()&&await ask.isVisible(),'no state yet: ask');
 await page.evaluate(()=>window.ptlState.set('TX'));
 assert.ok(await line.isVisible()&&await ask.isHidden(),'state remembered: show it');
 assert.match(await line.innerText(),/Texas/);
 assert.match(await line.locator('a').first().getAttribute('href'),/texas/);
 await line.locator('[data-state-open]').click();
 await page.locator('dialog.state-dlg[open]').waitFor();
 await page.selectOption('#state-dlg-sel','OH');
 await page.locator('dialog.state-dlg button[value=save]').click();
 await page.waitForFunction(()=>window.ptlState.get()==='OH');
 assert.match(await line.innerText(),/Ohio/);

 // Breadcrumbs: Home / Field / Exam / State.
 await page.goto(origin+'/states/texas-life-and-health-practice-exam.html');
 assert.equal(await crumbs(page),'Home / Insurance / Life and Health / Texas');
 await page.goto(origin+'/series-7-practice-test.html');
 assert.equal(await crumbs(page),'Home / Securities / Series 7');
 await page.goto(origin+'/real-estate/texas.html');
 assert.equal(await crumbs(page),'Home / Real Estate / Texas');

 // Phone width: no sideways scroll on a field page.
 await page.setViewportSize({width:375,height:800});
 await page.goto(origin+'/insurance.html');
 assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1),'no horizontal scroll at 375px');
 assert.deepEqual(errors,[]);
 await browser.close();
 console.log('field pages ok');
})().catch(e=>{console.error(e);process.exit(1)});
