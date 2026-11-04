// Issue #348: actual page lifecycle checks. Build and serve site/dist on localhost:8765.
require('./test_timer_lifecycle.cjs');
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const openSetup=pg=>pg.evaluate(()=>document.querySelectorAll('details.setup-more:not([open])').forEach(d=>{d.open=true;})); // issue #698: options live under Customize
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox']});
 let context=await browser.newContext(),page=await context.newPage();const errors=[];
 async function setup(p,time){p.on('pageerror',e=>errors.push(e.message));await p.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());await p.clock.install(time?{time:new Date(time)}:undefined);}
 await setup(page);const path='/life-health-practice-test.html';await page.goto(origin+path);
 await openSetup(page);await page.locator('.seg[data-key=mode] [data-val=exam]').click();
 assert.match(await page.locator('[data-wrap=timer]').innerText(),/Save and leave pauses it/);
 await page.locator('[data-act=start]').click();await page.locator('[data-k="0"]').click();
 const remaining=async()=>{const t=await page.locator('[data-r=timer]').innerText();const m=/(\d+):(\d+) left/.exec(t);assert.ok(m,t);return +m[1]*60 + +m[2];};
 // The fake clock keeps running in real time between steps, so a read can land one tick later than the exact value.
 const withinOneSecond=(got,want,label)=>assert.ok(got<=want&&got>=want-1,label+': expected '+want+' or '+(want-1)+' left, got '+got);
 const snapshot=()=>page.evaluate(()=>JSON.parse(localStorage.getItem('ptl-run:'+location.pathname)));
 // A second tab is foregrounded while the timed test stays open.
 const other=await context.newPage();await other.goto(origin+'/');await other.bringToFront();
 const before=await remaining();await page.clock.fastForward(30_000);await page.bringToFront();await withinOneSecond(await remaining(),before-30,'foreground');await other.close();
 await page.locator('[data-act=quit]').click();await page.locator('[data-act=leave-save]').click();
 let saved=await snapshot();await page.clock.fastForward((saved.lim+60)*1000);
 await page.locator('[data-act=resume]').click();await withinOneSecond(await remaining(),saved.lim-Math.floor(saved.el/1000),'resume');
 // Each real lifecycle stashes on pagehide and resumes after a long wall-clock gap.
 for(const life of ['navigation','reload','tab closure','browser closure']){
  if(life==='navigation'){await page.goto(origin+'/');await page.clock.fastForward(3_600_000);await page.goto(origin+path);}
  if(life==='reload'){await page.reload();await page.clock.fastForward(3_600_000);}
  if(life==='tab closure'){const clockTime=await page.evaluate(()=>Date.now());await page.close();page=await context.newPage();await setup(page,clockTime);await page.goto(origin+path);await page.clock.fastForward(3_600_000);}
  if(life==='browser closure'){
   await page.goto(origin+'/');const clockTime=await page.evaluate(()=>Date.now());const state=await context.storageState();await browser.close();
   const reopened=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox']});
   context=await reopened.newContext({storageState:state});page=await context.newPage();await setup(page,clockTime);await page.goto(origin+path);await page.clock.fastForward(3_600_000);
   // Close the replacement process after its assertions below.
   context.reopenedBrowser=reopened;
  }
  await page.locator('[data-act=resume]').waitFor();saved=await snapshot();await page.locator('[data-act=resume]').click();
  await withinOneSecond(await remaining(),saved.lim-Math.floor(saved.el/1000),life);
 }
 assert.deepEqual(errors,[]);await context.reopenedBrowser.close();console.log('Timer page lifecycle checks passed.');
})().catch(e=>{console.error(e);process.exit(1);});
