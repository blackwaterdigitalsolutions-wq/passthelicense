const {chromium}=require('playwright'),assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--single-process','--no-zygote']});
 const page=await browser.newPage({viewport:{width:1366,height:768}});
 await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
 await page.goto(origin+'/');await page.locator('.state-pick .btn.go').waitFor();await page.evaluate(()=>document.fonts.ready);
 for(const selector of ['.state-pick select','.state-pick .btn.go']){
  const box=await page.locator(selector).boundingBox();assert.ok(box&&box.y>=0&&box.y+box.height<=768,selector+' visible without scrolling: '+JSON.stringify(box));
 }
 const captions=await page.locator('.state-pick .opts small').evaluateAll(els=>els.map(el=>{
  const range=document.createRange();range.selectNodeContents(el);
  return {text:el.textContent,lines:range.getClientRects().length};
 }));
 assert.ok(captions.length>1);
 for(const c of captions){assert.match(c.text,/^\d+ questions?( \+ state law)?$/);assert.equal(c.lines,1,c.text+' stays on one line');}
 assert.ok(await page.locator('.exams-home .exam-meta').count()>0,'Full exam-card coverage remains');
 assert.ok(await page.locator('.exams-home').evaluateAll(els=>els.some(el=>/state law/.test(el.textContent))));
 assert.ok(await page.locator('.hero').evaluate(el=>parseFloat(getComputedStyle(el).paddingTop)<=40));
 assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 await browser.close();console.log('Laptop picker captions, first-screen controls and full card coverage passed.');
})().catch(e=>{console.error(e);process.exit(1);});
