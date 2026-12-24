// Issue #1488: an AdSense anchor ad must not cover the question card or the header on a phone.
// Ads never load in tests, so this pins a stand-in <ins class="adsbygoogle"> to the top or bottom of
// the screen the way an anchor ad is, and checks that ad-clear.js and quiz.js keep the test clear of it.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
const pin=([edge,h])=>{const i=document.createElement('ins');i.className='adsbygoogle adsbygoogle-noablate';
 i.setAttribute('data-anchor-status','displayed');
 i.style.cssText='display:block;position:fixed;left:0;right:0;'+edge+':0;height:'+h+'px;z-index:2147483647;background:#f0f';
 document.body.appendChild(i);};
// #1551: the live shopping anchor is not an ins.adsbygoogle: a fixed div Google appends to the body, with the ad in
// an iframe inside it. ad-clear.js must measure that too, or the phone Back/Next bar sticks behind it.
const pinDiv=([edge,h])=>{const d=document.createElement('div');d.className='zz-shopping-anchor';
 d.style.cssText='position:fixed;left:0;right:0;'+edge+':0;height:'+h+'px;z-index:2147483647;background:#0ff';
 d.innerHTML='<iframe style="width:100%;height:100%;border:0" srcdoc="ad"></iframe>';document.body.appendChild(d);};
// #1787: the Ad intents strip is a fixed div attached to <html>, not <body>, floating 16px off the bottom. On desktop it is
// narrower than half the screen. late=true slides it in, so its first measured position is off the screen.
const pinStrip=([w,late])=>{const d=document.createElement('div');d.id='google-anno-sa';
 d.style.cssText='position:fixed;left:50%;margin-left:'+(-w/2)+'px;width:'+w+'px;bottom:16px;height:50px;z-index:2147483647;background:#ff0;'+
  (late?'transform:translateY(200px);transition:transform .2s':'');
 document.documentElement.appendChild(d);
 if(late){d.getBoundingClientRect();d.style.transform='none';}};
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--single-process','--no-zygote']});
 const page=await browser.newPage({viewport:{width:540,height:900}});
 await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto(origin+'/cdl-school-bus-practice-test.html');
 // top anchor shown before the test starts, then the full set
 await page.evaluate(pin,['top',140]);
 await page.waitForFunction(()=>getComputedStyle(document.documentElement).getPropertyValue('--ad-top').trim()==='140px');
 await page.click('[data-act="start"]');
 for(let q=0;q<3;q++){
  await page.waitForTimeout(150);
  const g=await page.evaluate(()=>{const h=document.querySelector('header.top').getBoundingClientRect();
   const card=document.querySelector('[data-v="quiz"] .qbar');
   const ans=document.querySelector('[data-v="quiz"] button.choice[data-k="0"]');
   return {head:h.top,headB:h.bottom,card:card&&card.getBoundingClientRect().top,ans:ans&&ans.getBoundingClientRect().top};});
  assert.ok(g.head>=139,'header sits below the top anchor: '+JSON.stringify(g));
  assert.ok(g.card!=null&&g.card>=g.headB,'question '+q+' clear of header and anchor: '+JSON.stringify(g));
  assert.ok(g.ans!=null&&g.ans>=140,'answer A clear of the anchor: '+JSON.stringify(g));
  const opt=page.locator('[data-v="quiz"] button.choice[data-k="0"]');await opt.click();await page.waitForTimeout(700);
  const ex=await page.evaluate(()=>{const e=document.querySelector('[data-r="explain"]');return e&&!e.hidden?e.getBoundingClientRect().top:null;});
  if(ex!==null)assert.ok(ex>=204,'explanation clear of the header and anchor: '+ex);
  const next=page.locator('[data-act="next"]');if(await next.count()&&await next.isEnabled())await next.click();
 }
 // an anchor that appears mid-test brings the question back into view
 await page.evaluate(()=>{document.querySelectorAll('ins.adsbygoogle').forEach(e=>e.remove());window.scrollTo(0,0);});
 await page.waitForFunction(()=>getComputedStyle(document.documentElement).getPropertyValue('--ad-top').trim()==='0px');
 await page.evaluate(pin,['top',180]);
 await page.waitForTimeout(300);
 const late=await page.evaluate(()=>{const c=document.querySelector('[data-v="quiz"] .qbar');return c.getBoundingClientRect().top;});
 assert.ok(late>=180,'question moves clear of a late anchor: '+late);
 // bottom anchor: the page ends above it, so the last control can scroll clear
 await page.evaluate(()=>document.querySelectorAll('ins.adsbygoogle').forEach(e=>e.remove()));
 await page.evaluate(pin,['bottom',100]);
 await page.waitForFunction(()=>getComputedStyle(document.documentElement).getPropertyValue('--ad-bottom').trim()==='100px');
 assert.equal(await page.evaluate(()=>getComputedStyle(document.body).paddingBottom),'100px');
 await page.evaluate(()=>window.scrollTo(0,document.documentElement.scrollHeight));
 const end=await page.evaluate(()=>document.querySelector('footer.site').getBoundingClientRect().bottom);
 assert.ok(end<=900-100+1,'footer ends above the bottom anchor: '+end);
 // #1508: going Back lands each answered question clear of a bottom anchor, not at the old scroll position.
 // Forward through Q1-Q6, then Back through Q5-Q3 after scrolling to the page end each time.
 // #1555: 1920x959 with a ~290px anchor is the live desktop case where the shortcuts / study row landed behind the ad.
 for(const [vw,vh,kind,AD] of [[540,900,'ins',130],[1024,800,'ins',130],[540,1097,'div',130],[1920,959,'ins',290]]){   // phone (sticky Back/Next bar), desktop, #1551's phone with a div anchor, #1555's tall desktop anchor
 await page.setViewportSize({width:vw,height:vh});
 await page.evaluate(()=>{try{localStorage.clear();sessionStorage.clear();}catch(e){}});
 await page.goto(origin+'/cdl-school-bus-practice-test.html');
 await page.evaluate(kind==='div'?pinDiv:pin,['bottom',AD]);
 await page.waitForFunction(ad=>getComputedStyle(document.documentElement).getPropertyValue('--ad-bottom').trim()===ad+'px',AD);
 await page.click('[data-act="start"]');await page.waitForTimeout(200);
 const geo=()=>page.evaluate(ad=>{const vh=innerHeight,q=document.querySelector('[data-v="quiz"]');
  const hb=document.querySelector('header.top').getBoundingClientRect().bottom;
  const ch=[...q.querySelectorAll('button.choice')].map(b=>b.getBoundingClientRect());
  // #1555: on desktop the sticky footer is .qfoot (Back/Next plus the shortcuts / study row); on phones only .qnav sticks
  const ft=q.querySelector('.qfoot'),wide=getComputedStyle(ft).position==='sticky';
  const nav=(wide?ft:q.querySelector('.qnav')).getBoundingClientRect(),ex=q.querySelector('[data-r="explain"]');
  const row=[...q.querySelectorAll('.hintwrap button')].filter(b=>!b.hidden).map(b=>b.getBoundingClientRect());
  const exTop=ex&&!ex.hidden&&ex.getBoundingClientRect().height?ex.getBoundingClientRect().top:null;
  return {count:q.querySelector('[data-r="count"]').textContent,top:q.querySelector('[data-r="text"]').getBoundingClientRect().top,hb,
   choicesClear:ch.every(r=>r.top>=hb&&r.bottom<=Math.min(vh-ad,nav.top)),wide,navClear:nav.top>=hb&&nav.bottom<=vh-ad,
   rowClear:row.length>0&&row.every(r=>r.top>=hb&&r.bottom<=vh-ad),exSeen:exTop===null||exTop<=nav.top-16,
   exAtTop:exTop!==null&&exTop<=hb+17,limit:vh-ad};},AD);
 const check=(g,tag)=>{
  assert.ok(g.top>=g.hb,tag+' question text clear of header: '+JSON.stringify(g));
  assert.ok(g.choicesClear,tag+' every answer clear of the bottom anchor: '+JSON.stringify(g));
  assert.ok(g.navClear||g.exAtTop,tag+' Back/Next clear of the anchor (or scrolled as far as the explanation allows): '+JSON.stringify(g));
  // #1555: on desktop the Keyboard shortcuts / Show study material row rides in the sticky footer, clear of the ad,
  // and an answered question's explanation starts above that footer.
  if(g.wide){assert.ok(g.rowClear,tag+' shortcuts / study row clear of the anchor: '+JSON.stringify(g));
   assert.ok(g.exSeen,tag+' explanation starts above the sticky footer: '+JSON.stringify(g));}};
 for(let i=1;i<=6;i++){
  await page.click('[data-v="quiz"] button.choice[data-k="'+(i%4)+'"]');await page.waitForTimeout(700);
  {const g=await geo();assert.ok(g.navClear||g.exAtTop,'forward Q'+i+' answered: Next clear of the anchor: '+JSON.stringify(g));
   if(g.wide)assert.ok(g.rowClear&&g.exSeen,vw+'px forward Q'+i+' answered: row clear and explanation above the footer: '+JSON.stringify(g));}
  if(i<6){await page.click('[data-act="next"]');await page.waitForTimeout(150);check(await geo(),vw+'px forward Q'+(i+1));}
 }
 for(const want of [5,4,3]){
  await page.evaluate(()=>window.scrollTo(0,document.documentElement.scrollHeight));await page.waitForTimeout(100);
  await page.click('[data-act="prev"]');
  const g=await geo();   // first paint after Back, no waiting for a smooth scroll
  assert.ok(g.count.includes(String(want)),'on Q'+want+': '+g.count);
  check(g,vw+'px Back to Q'+want);
 }
 }
 await page.setViewportSize({width:540,height:900});
 // a full-screen vignette is ignored
 await page.evaluate(()=>document.querySelectorAll('ins.adsbygoogle,.zz-shopping-anchor').forEach(e=>e.remove()));
 await page.evaluate(()=>{const i=document.createElement('ins');i.className='adsbygoogle';i.style.cssText='display:block;position:fixed;inset:0;';document.body.appendChild(i);});
 await page.waitForTimeout(200);
 assert.equal(await page.evaluate(()=>getComputedStyle(document.documentElement).getPropertyValue('--ad-top').trim()+'|'+getComputedStyle(document.documentElement).getPropertyValue('--ad-bottom').trim()),'0px|0px');
 // with a bottom anchor, Next shows above it after an answer (a fresh run)
 await page.evaluate(()=>{try{localStorage.clear();sessionStorage.clear();}catch(e){}});
 await page.goto(origin+'/cdl-school-bus-practice-test.html');
 await page.evaluate(pin,['bottom',120]);
 await page.waitForFunction(()=>getComputedStyle(document.documentElement).getPropertyValue('--ad-bottom').trim()==='120px');
 await page.click('[data-act="start"]');await page.waitForTimeout(200);
 await page.click('[data-v="quiz"] button.choice[data-k="1"]');await page.waitForTimeout(800);
 const nb=await page.evaluate(()=>document.querySelector('[data-act="next"]').getBoundingClientRect().bottom);
 assert.ok(nb<=900-120,'Next above the bottom anchor: '+nb);
 // #1787: Next can be tapped with the strip showing, before and after answering, on each size the audit used
 for(const [vw,vh,w,late] of [[390,844,358,false],[390,664,358,true],[360,740,328,false],[1280,800,420,false],[1280,800,420,true]]){
  const tag=vw+'x'+vh+(late?' sliding in':'');
  await page.setViewportSize({width:vw,height:vh});
  await page.evaluate(()=>{try{localStorage.clear();sessionStorage.clear();}catch(e){}});
  await page.goto(origin+'/cdl-school-bus-practice-test.html');
  await page.click('[data-act="start"]');
  await page.evaluate(pinStrip,[w,late]);
  await page.waitForFunction(()=>getComputedStyle(document.documentElement).getPropertyValue('--ad-bottom').trim()==='66px',null,{timeout:5000})
   .catch(()=>{throw new Error(tag+': the strip on <html> was not measured');});
  for(let q=1;q<=3;q++){
   await page.click('[data-v="quiz"] button.choice[data-k="1"]');await page.waitForTimeout(700);
   const hit=await page.evaluate(()=>{const b=document.querySelector('[data-act="next"]'),r=b.getBoundingClientRect();
    const e=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);return {ok:!!e&&b.contains(e),on:e&&(e.id||e.className),top:r.top,bottom:r.bottom};});
   assert.ok(hit.ok,tag+' Q'+q+': the center of Next is not covered: '+JSON.stringify(hit));
   await page.click('[data-act="next"]');await page.waitForTimeout(150);
  }
  assert.ok((await page.evaluate(()=>document.querySelector('[data-r="count"]').textContent)).includes('4'),tag+': three taps on Next moved three questions');
  assert.equal(await page.evaluate(()=>getComputedStyle(document.getElementById('google-anno-sa')).display),'block',tag+': the ad itself is untouched');
 }
 // a small floating widget away from the Back/Next bar is still ignored
 await page.evaluate(()=>{const d=document.getElementById('google-anno-sa');d.style.cssText='position:fixed;right:0;bottom:16px;width:50px;height:50px';});
 await page.waitForFunction(()=>getComputedStyle(document.documentElement).getPropertyValue('--ad-bottom').trim()==='0px');
 assert.deepStrictEqual(errors,[]);
 await browser.close();console.log('Anchor ads keep clear of the header and question card.');
})().catch(e=>{console.error(e);process.exit(1);});
