const {chromium}=require('playwright'),assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--single-process','--no-zygote']});
 const page=await browser.newPage({viewport:{width:1366,height:768}});
 await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
 await page.goto(origin+'/');await page.locator('.hero-paths .path-card').first().waitFor();await page.evaluate(()=>document.fonts.ready);
 // Issue #1066: the first screen is the career path cards (the exam picker moved just below them). The first row
 // of cards shows in full and the second row starts on screen, so every path is in view or one short scroll away.
 const cards=await page.locator('.hero-paths .path-card').evaluateAll(els=>els.map(el=>{const r=el.getBoundingClientRect();return {top:r.top,bottom:r.bottom};}));
 assert.equal(cards.length,4);
 for(const c of cards.slice(0,2))assert.ok(c.top>=0&&c.bottom<=768,'first row of path cards visible without scrolling: '+JSON.stringify(c));
 for(const c of cards.slice(2))assert.ok(c.top<768,'second row of path cards starts on the first screen: '+JSON.stringify(c));
 const captions=await page.locator('.state-pick .opts small').evaluateAll(els=>els.map(el=>{
  const range=document.createRange();range.selectNodeContents(el);
  return {text:el.textContent,lines:range.getClientRects().length};
 }));
 assert.ok(captions.length>1);
 for(const c of captions){assert.match(c.text,/^\d+ questions?( \+ state law)?$/);assert.equal(c.lines,1,c.text+' stays on one line');}
 assert.ok(await page.locator('.exams-home .exam-meta').count()>0,'Full exam-card coverage remains');
 assert.ok(await page.locator('.exams-home').evaluateAll(els=>els.some(el=>/state law/.test(el.textContent))));
 assert.ok(await page.locator('.hero').first().evaluate(el=>parseFloat(getComputedStyle(el).paddingTop)<=40));
 assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 await browser.close();console.log('Laptop path cards on the first screen, picker captions and full card coverage passed.');
})().catch(e=>{console.error(e);process.exit(1);});
