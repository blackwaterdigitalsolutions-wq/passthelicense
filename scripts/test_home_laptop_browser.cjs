// Homepage version 2 (issue #1135) on a 1366x768 laptop: the search box and quick picks are on the first screen,
// the top exams start one short scroll down, and the exam picker's captions stay on one line.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--single-process','--no-zygote']});
 const page=await browser.newPage({viewport:{width:1366,height:768}});
 await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
 await page.goto(origin+'/');await page.locator('[data-exam-find]').waitFor();await page.evaluate(()=>document.fonts.ready);
 const box=sel=>page.locator(sel).first().evaluate(el=>{const r=el.getBoundingClientRect();return {top:r.top,bottom:r.bottom};});
 const find=await box('[data-exam-find]'),picks=await box('.quick-picks');
 assert.ok(find.top>=0&&find.bottom<=768,'search box on the first screen: '+JSON.stringify(find));
 assert.ok(picks.bottom<=768,'quick picks on the first screen: '+JSON.stringify(picks));
 const top=await box('#top-exams h2');
 assert.ok(top.top<768*1.5,'top exams start within half a screen of scrolling: '+JSON.stringify(top));
 assert.ok(await page.locator('.home-hero').evaluate(el=>parseFloat(getComputedStyle(el).paddingTop)<=40));
 const captions=await page.locator('.state-pick .opts small').evaluateAll(els=>els.map(el=>{
  const range=document.createRange();range.selectNodeContents(el);
  return {text:el.textContent,lines:range.getClientRects().length};
 }));
 assert.ok(captions.length>1);
 for(const c of captions){assert.match(c.text,/^\d+ questions?( \+ state law)?$/);assert.equal(c.lines,1,c.text+' stays on one line');}
 // three top exam cards per row, and every field card in one row
 const rows=await page.locator('.top-card').evaluateAll(els=>new Set(els.map(el=>Math.round(el.getBoundingClientRect().top))).size);
 assert.equal(rows,Math.ceil(await page.locator('.top-card').count()/3));
 assert.equal(await page.locator('.field-card').evaluateAll(els=>new Set(els.map(el=>Math.round(el.getBoundingClientRect().top))).size),1);
 assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 await browser.close();console.log('Laptop first screen, top exam rows and picker captions passed.');
})().catch(e=>{console.error(e);process.exit(1);});
