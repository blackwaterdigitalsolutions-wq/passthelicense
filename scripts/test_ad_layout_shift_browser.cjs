// Issue #1795: an ad arriving near the top must not push the page around (CLS under 0.1).
// Real ads never load in tests, so the ad script is replaced by a stub that sizes every unit after load: 280px like
// a display ad, 390px like the taller "Discover more" box. Also checks the held space is given back without ads.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
const PAGES=['/exams.html','/cheat-sheets/index.html','/cheat-sheets/life-health.html','/states.html','/flashcards/index.html','/real-estate.html','/cdl-practice-tests.html'];
const stub=h=>`window.adsbygoogle={loaded:true,push(){}};addEventListener('load',()=>setTimeout(()=>{
 document.querySelectorAll('ins.adsbygoogle').forEach(i=>{i.style.height='${h}px';});window.__filled=1;},300));`;
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox']});
 const open=async(path,w,h,ad)=>{
  const page=await browser.newPage({viewport:{width:w,height:h}});
  await page.route('**/*',r=>{const u=r.request().url();
   if(new URL(u).origin===origin)return r.continue();
   if(ad&&u.includes('adsbygoogle.js'))return r.fulfill({contentType:'application/javascript',body:stub(ad)});
   return r.abort();});
  await page.addInitScript(()=>{window.__cls=0;new PerformanceObserver(l=>{for(const e of l.getEntries())if(!e.hadRecentInput)window.__cls+=e.value;}).observe({type:'layout-shift',buffered:true});});
  await page.goto(origin+path);return page;};
 for(const path of PAGES)for(const [w,h] of [[390,844],[1280,800]])for(const ad of [280,390]){
  const page=await open(path,w,h,ad);
  await page.waitForFunction(()=>window.__filled);await page.waitForTimeout(250);
  const cls=await page.evaluate(()=>window.__cls);
  assert.ok(cls<0.1,`${path} at ${w}px with ${ad}px ads: layout shift ${cls.toFixed(3)}`);
  await page.close();
 }
 // blocked ad script: no empty 280px gap
 const page=await open('/cheat-sheets/life-health.html',390,844,0);
 await page.waitForFunction(()=>document.documentElement.classList.contains('no-ads'));
 assert.ok(await page.evaluate(()=>document.querySelector('.ad-slot[data-ad="page-top"]').getBoundingClientRect().height)<10,'held space is given back when ads are blocked');
 await browser.close();console.log('Top ad slots hold their space: layout shift under 0.1.');
})().catch(e=>{console.error(e);process.exit(1);});
