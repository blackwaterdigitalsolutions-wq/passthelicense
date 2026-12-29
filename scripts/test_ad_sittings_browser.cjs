// Issue #1855: ads for long sittings. Practice mode pauses every 25 questions on a break card with a progress summary and an
// ad, exam mode never does, wide desktop screens get one ad beside the question, and results carry two.
// Ads never load in tests, so a stand-in adsbygoogle marks each requested unit filled and gives it a size.
const {customize}=require('./test_quiz_controls.cjs');
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
const PAGE=origin+'/life-health-practice-test.html';
const fakeAds=()=>{window.adsRequested=0;window.adsbygoogle={loaded:true,push(){window.adsRequested++;
 const i=document.querySelector('ins.adsbygoogle:not([data-ad-status])');if(!i)throw new Error('ad requested with no empty unit');
 if(!i.offsetWidth)throw new Error('ad requested while hidden');
 i.setAttribute('data-ad-status','filled');if(!i.style.height)i.style.height=(i.offsetWidth>=728?90:280)+'px';}};};
const anchor=h=>{const i=document.createElement('ins');i.className='adsbygoogle';i.setAttribute('data-ad-status','filled');i.setAttribute('data-anchor-status','displayed');
 i.style.cssText='display:block;position:fixed;left:0;right:0;bottom:0;height:'+h+'px;z-index:99999;background:#f0f';document.body.appendChild(i);};
const box=(p,s)=>p.locator(s).first().boundingBox();
const apart=(a,b,gap,msg)=>assert.ok(a.x+a.width+gap<=b.x+1||b.x+b.width+gap<=a.x+1||a.y+a.height+gap<=b.y+1||b.y+b.height+gap<=a.y+1,msg+' '+JSON.stringify([a,b]));
const overflow=p=>p.evaluate(()=>document.documentElement.scrollWidth-document.documentElement.clientWidth);
// Answer n questions in the page (same click handlers), stopping at a break. Returns how many were answered.
const answer=(p,n)=>p.evaluate(n=>{const q=document.querySelector('[data-quiz]'),$=s=>q.querySelector(s);let i=0;
 while(i<n&&$('[data-r=pause]').hidden&&!$('[data-v=quiz]').hidden){$('[data-k="'+i%4+'"]').click();$('[data-act=next]').click();i++;}return i;},n);
const paused=p=>p.locator('[data-r=pause]').isVisible();

(async()=>{
 const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox']});
 async function open(w,h,extra={}){
  const ctx=await browser.newContext({viewport:{width:w,height:h},reducedMotion:'reduce',...extra}),page=await ctx.newPage();
  page.errors=[];page.on('pageerror',e=>page.errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  await page.addInitScript(fakeAds);await page.goto(PAGE);await page.waitForSelector('[data-act=start]');return page;
 }
 async function start(p,count,mode){await customize(p);await p.click('.seg[data-key=mode] [data-val='+(mode||'practice')+']');
  await p.click('.seg[data-key=count] [data-val="'+count+'"]');await p.click('[data-act=start]');await p.waitForSelector('.choice');}
 const done=async p=>{assert.deepEqual(p.errors,[]);await p.context().close();};

 async function breaks(){
  const p=await open(390,844,{isMobile:true,hasTouch:true});await start(p,'100');
  assert.equal(await p.locator('.quiz-rail ins').count(),0,'no side ad on a phone');
  for(const at of [25,50,75]){
   assert.equal(await answer(p,99),25,'break after question '+at);
   assert.equal(await paused(p),true);assert.equal(await p.locator('[data-r=qpane]').isVisible(),false);
   const right=await p.evaluate(()=>JSON.parse(localStorage.getItem(Object.keys(localStorage).find(k=>/run/.test(k)&&/"qs"/.test(localStorage.getItem(k))))).i);
   assert.equal(right,at,'the next question is already saved');
   const t=(await p.locator('[data-r=pausesum]').innerText()).replace(/\s+/g,' ');
   assert.match(t,new RegExp('^Answered '+at+' Correct so far \\d+ \\(\\d+%\\) Remaining '+(100-at)+'$'));
   assert.equal(await p.locator('[data-ad=break] ins[data-ad-slot="7357786153"]').count(),1,'one ad per break');
   const go=await box(p,'[data-act=continue]'),ad=await box(p,'[data-ad=break] ins'),below=await box(p,'[data-ad=test-below]');
   assert.ok(ad.y-(go.y+go.height)>=32,'ad clear of the Continue button');
   assert.ok(go.y>=0&&go.y+go.height<=844,'Continue is on the first screen');
   assert.ok(below.y>=844,'the slot below the test is off the break screen: '+below.y);
   assert.ok(await p.evaluate(()=>document.activeElement.getAttribute('data-act')==='continue'),'focus lands on Continue');
   if(at===25){ // Quit, keep going: still on the break. Then Back and Next do not repeat it.
    await p.click('[data-act=quit]');assert.equal(await paused(p),false);await p.click('[data-act=leave-cancel]');assert.equal(await paused(p),true);
   }
   await p.click('[data-act=continue]');assert.equal(await paused(p),false);
   assert.match(await p.locator('[data-r=count]').innerText(),new RegExp('^Question '+(at+1)+' of 100$'));
   assert.equal(await p.locator('[data-ad=break] ins').count(),0,'the break ad is gone once the break is over');
   if(at===25){await p.click('[data-act=prev]');await p.click('[data-act=next]');assert.equal(await paused(p),false,'no second break at the same point');}
  }
  assert.equal(await answer(p,99),25);
  assert.equal(await p.locator('[data-v=results]').isVisible(),true,'no break after the last question');
  assert.ok(await p.locator('tbody[data-r=brk] tr').count()>1,'topic scores are listed');
  assert.equal(await p.locator('[data-v=results] .ad-slot ins[data-ad-status=filled]').count(),2,'two results ads');
  const a=await box(p,'[data-ad=results]'),b=await box(p,'[data-ad=results-end]'),c=await box(p,'[data-ad=test-below]');
  assert.ok(b.y-(a.y+a.height)>=200&&c.y-(b.y+b.height)>=200,'results ads are spaced out '+JSON.stringify([a,b,c]));
  assert.equal(await overflow(p),0);await done(p);
 }
 async function leaveAndShort(){
  const p=await open(390,844,{isMobile:true,hasTouch:true});await start(p,'50');
  await answer(p,99);assert.equal(await paused(p),true);
  await p.click('[data-act=quit]');await p.click('[data-act=leave-save]');await p.reload();
  await p.click('[data-act=resume]');assert.equal(await paused(p),false,'resume goes to the question');
  assert.match(await p.locator('[data-r=count]').innerText(),/^Question 26 of 50$/);
  assert.match(await p.locator('[data-r=answered]').innerText(),/^25 of 50 answered$/);
  await p.click('[data-act=quit]');await p.click('[data-act=leave-discard]');
  await start(p,'25');assert.equal(await answer(p,99),25);assert.equal(await p.locator('[data-v=results]').isVisible(),true,'a 25-question test has no break');
  await done(p);
 }
 async function examMode(){
  const p=await open(1440,900);await start(p,'100','exam');
  assert.equal(await answer(p,99),99);assert.equal(await paused(p),false,'exam mode never pauses');
  assert.match(await p.locator('[data-r=count]').innerText(),/^Question 100 of 100$/);await done(p);
 }
 async function rail(w,h,size,wrap){
  const p=await open(w,h);await start(p,'50');const r=p.locator('.quiz-rail ins');
  assert.equal(await r.count(),size?1:0,w+'x'+h+' side ad');assert.equal(await overflow(p),0,'no sideways scroll at '+w);
  if(!size){await done(p);return;}
  const chk=async tag=>{const ad=await box(p,'.quiz-rail ins');
   assert.equal(ad.width+'x'+ad.height,size,tag);assert.ok(ad.x+ad.width<=w,'on screen');
   for(const s of ['[data-r=qpane]','[data-r=pause]','[data-ad=test-below]','header.top'])if(await p.locator(s).isVisible())apart(ad,await box(p,s),s==='header.top'?0:20,tag+' side ad clear of '+s);
   return ad;};
  const at=await chk('first question');assert.ok(at.y+at.height<=h-100,'whole ad fits above a bottom anchor');
  await p.locator('.choice').first().click();await chk('answered');
  await p.evaluate(()=>window.scrollBy(0,120));await chk('scrolled');
  await p.evaluate(()=>window.scrollTo(0,0));
  await p.evaluate(anchor,100);await p.waitForSelector('html.ad-anchor-bottom');
  assert.equal(await p.locator('.quiz-rail .ad-slot').evaluate(e=>getComputedStyle(e).position),'static','one sticky ad at a time');
  await p.evaluate(()=>document.querySelector('[data-anchor-status]').remove());await p.waitForSelector('html:not(.ad-anchor-bottom)');
  assert.equal(await p.locator('.quiz-rail .ad-slot').evaluate(e=>getComputedStyle(e).position),'sticky');
  await p.click('[data-act=next]');await answer(p,99);assert.equal(await paused(p),true);await chk('break');
  await p.click('[data-act=continue]');await answer(p,99);
  assert.equal(await p.locator('[data-v=results]').isVisible(),true);assert.equal(await r.isVisible(),false,'gone on results');
  const before=await p.evaluate(()=>window.adsRequested);
  await p.click('[data-act=retry]');await p.waitForSelector('.choice');
  assert.equal(await r.count(),1);assert.equal(await p.evaluate(()=>window.adsRequested),before,'the side ad is not reloaded');
  await p.setViewportSize({width:1000,height:h});assert.equal(await r.isVisible(),false,'off when the window is made narrower');
  assert.equal(await overflow(p),0);await done(p);
 }
 async function tablet(){const p=await open(1366,1024,{isMobile:true,hasTouch:true});await start(p,'10');
  assert.equal(await p.locator('.quiz-rail ins').count(),0,'no side ad on a tablet');await done(p);}
 async function blocked(){ // no ad script: no side ad and no space held for one
  const p=await open(1440,900);await p.evaluate(()=>document.documentElement.classList.add('no-ads'));await start(p,'10');
  assert.equal(await p.locator('.quiz-rail').isVisible(),false);await done(p);}
 async function tallAnchor(){const p=await open(1440,900);await p.evaluate(anchor,290);await p.waitForSelector('html.ad-anchor-bottom');await start(p,'10');
  assert.equal(await p.locator('.quiz-rail').getAttribute('data-size'),'300x250','a tall anchor leaves room for the short ad only');await done(p);}
 // in groups, so slow runners are not swamped
 await Promise.all([breaks(),leaveAndShort(),examMode()]);
 await Promise.all([rail(1440,900,'300x600'),rail(1344,800,'300x600'),rail(1366,650,'300x250')]);
 await Promise.all([rail(1100,900,'160x600'),rail(1280,650,''),rail(1000,900,''),tablet(),blocked(),tallAnchor()]);
 await browser.close();console.log('Practice breaks, side ad, results ads, exam mode and resume checks passed.');
})().catch(e=>{console.error(e);process.exit(1);});
