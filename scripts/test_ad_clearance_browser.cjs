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
 // a full-screen vignette is ignored
 await page.evaluate(()=>document.querySelectorAll('ins.adsbygoogle').forEach(e=>e.remove()));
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
 assert.deepStrictEqual(errors,[]);
 await browser.close();console.log('Anchor ads keep clear of the header and question card.');
})().catch(e=>{console.error(e);process.exit(1);});
