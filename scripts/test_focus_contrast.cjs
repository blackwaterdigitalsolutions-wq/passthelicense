const {customize}=require('./test_quiz_controls.cjs');
// Issue #235: run against a local build with Playwright installed.
// Serve site/dist on port 8765. Optional PTL_TEST_ORIGIN, PTL_TEST_BROWSER_PATH,
// PTL_TEST_EVIDENCE_DIR. External requests are blocked; no forms are submitted.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
const evidence=process.env.PTL_TEST_EVIDENCE_DIR;
if(evidence)fs.mkdirSync(evidence,{recursive:true});
function luminance(rgb){
  const c=rgb.match(/[\d.]+/g).slice(0,3).map(Number).map(v=>v/255)
    .map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4);
  return c[0]*.2126+c[1]*.7152+c[2]*.0722;
}
function ratio(a,b){const x=[luminance(a),luminance(b)].sort((a,b)=>b-a);return (x[0]+.05)/(x[1]+.05);}
(async()=>{
  const report=[];
  for(const theme of ['light','dark'])for(const width of [320,1280]){
    const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
    const page=await browser.newPage({colorScheme:theme,viewport:{width,height:900}});
    const errors=[];page.on('pageerror',e=>errors.push(e.message));
    await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
    const shot=async name=>{if(evidence)await page.screenshot({path:`${evidence}/${theme}-${width}-${name}.png`});};
    // Establish keyboard modality, then inspect the actual visible focus target.
    const focus=async(selector,visibleSelector=selector)=>{
      await page.keyboard.press('Tab');
      await page.locator(selector).first().focus();
      assert.ok(await page.locator(selector).first().evaluate(el=>el.matches(':focus-visible')),selector);
      const style=await page.locator(visibleSelector).first().evaluate(el=>{
        const s=getComputedStyle(el),r=el.getBoundingClientRect();
        let clipped=false;
        for(let p=el.parentElement;p;p=p.parentElement){
          const c=getComputedStyle(p),b=p.getBoundingClientRect();
          if(/hidden|clip|auto|scroll/.test(c.overflowX)&& (r.left-6<b.left||r.right+6>b.right))clipped=true;
          if(/hidden|clip|auto|scroll/.test(c.overflowY)&& (r.top-6<b.top||r.bottom+6>b.bottom))clipped=true;
        }
        const head=document.querySelector('header.top');
        return {outline:s.outlineColor,width:s.outlineWidth,offset:s.outlineOffset,shadow:s.boxShadow,
          clipped,top:r.top,bottom:r.bottom,header:head.getBoundingClientRect().bottom,inHeader:!!el.closest('header')};
      });
      assert.equal(style.outline,'rgb(20, 27, 61)',selector);
      assert.equal(style.width,'3px',selector);assert.equal(style.offset,'3px',selector);
      assert.match(style.shadow,/rgb\(255, 255, 255\).*3px/,selector);
      assert.equal(style.clipped,false,'Clipped focus: '+selector);
      if(!style.inHeader)assert.ok(style.top-6>=style.header,'Focus under sticky header: '+selector+' '+JSON.stringify(style));
      assert.ok(style.bottom+6<=900,'Focus below viewport: '+selector);
    };
    const bubbles=async(label)=>{
      for(const state of ['right','wrong']){
        await page.waitForFunction(state=>{
          const el=document.querySelector('.choice.'+state+' .k');
          return el&&getComputedStyle(el).backgroundColor!=='rgba(0, 0, 0, 0)';
        },state);
        const s=await page.locator('.choice.'+state+' .k').first().evaluate(el=>{
          const c=getComputedStyle(el);return {fg:c.color,bg:c.backgroundColor};
        });
        const contrast=ratio(s.fg,s.bg);assert.ok(contrast>=4.5,JSON.stringify(s));
        report.push({theme,width,label,state,...s,contrast:+contrast.toFixed(2)});
      }
    };
    await page.goto(origin+'/index.html');await page.locator('[data-sample]:not([hidden]) .choice').first().waitFor();
    if(width===320){await focus('.menu-btn');await page.keyboard.press('Enter');}
    await focus('nav.main a');
    if(width===320){await focus('.menu-btn');await page.keyboard.press('Enter');}
    // #1071: nothing is picked by default, so pick Life and Health first (its state step stays visible on ArrowRight)
    await page.evaluate(()=>{const r=document.querySelector('.xpick input[value="life-health"]');r.checked=true;r.dispatchEvent(new Event('change',{bubbles:true}));});
    await focus('.xpick input:checked','.xpick input:checked + span');await shot('picker');
    await page.keyboard.press('ArrowRight');
    await focus('.state-pick select');
    await focus('.state-pick .btn.go');
    await focus('[data-sample]:not([hidden]) .choice');
    const wrong=await page.evaluate(()=>((()=>{const b=document.querySelector('[data-sample]:not([hidden])');return window.SAMPLE_QUESTIONS[b.getAttribute('data-sample')].a;})()+1)%4);
    await focus('[data-sample]:not([hidden]) [data-k="'+wrong+'"]');await page.keyboard.press('Enter');
    await page.waitForTimeout(150);await bubbles('sample');
    assert.match(await page.locator('[data-sample]:not([hidden]) .explain').innerText(),/Not quite\. The answer is [A-D]/);
    await focus('[data-sample]:not([hidden]) .after a');await shot('sample');
    await focus('.newsletter input[type=email]');await shot('newsletter');
    await focus('.newsletter button');
    await page.goto(origin+'/life-health-practice-test.html');
    await page.locator('[data-act=start]').waitFor();
    await customize(page);await focus('.seg [aria-pressed=true]');await shot('setup');
    await focus('[data-act=start]');await page.keyboard.press('Enter');
    await focus('[role=radio]');
    const k=await page.evaluate(()=>{
      const d=JSON.parse(localStorage.getItem('ptl-run:'+location.pathname)),q=d.qs[d.i];
      return (q[1].indexOf(window.QUESTIONS.find(x=>x.id===q[0]).a)+1)%4;
    });
    await focus('[data-k="'+k+'"]');await page.keyboard.press('Space');
    await page.waitForTimeout(150);await bubbles('quiz');
    await focus('[data-k="'+k+'"]');await shot('answers');
    await focus('[data-act=quit]');await page.keyboard.press('Enter');
    await focus('[data-act=leave-discard]');await page.keyboard.press('Enter');
    await customize(page);await focus('.seg[data-key=mode] [data-val=exam]');await page.keyboard.press('Enter');
    await customize(page);await focus('.seg[data-key=count] [data-val="10"]');await page.keyboard.press('Enter');
    await focus('[data-act=start]');await page.keyboard.press('Enter');
    await focus('[data-act=flag]');await page.keyboard.press('Enter');await focus('[data-act=flag]');
    await focus('[data-act=grid]');await page.keyboard.press('Enter');
    await focus('.cell.cur');await shot('grid');
    await focus('[data-act=submit]');await page.keyboard.press('Enter');
    await focus('[data-r=rtitle]');await shot('results');
    await focus('[data-act=retry]');await focus('[data-act=again]');
    await focus('[data-r=fbcard] > summary');await page.keyboard.press('Enter');await focus('[data-act=fb-bad]');await page.keyboard.press('Enter');await focus('#fb-note');
    await page.emulateMedia({forcedColors:'active'});
    await focusForcedColors();
    async function focusForcedColors(){
      await page.locator('#fb-note').focus();
      const s=await page.locator('#fb-note').evaluate(el=>{const c=getComputedStyle(el);return {style:c.outlineStyle,width:c.outlineWidth,shadow:c.boxShadow};});
      assert.equal(s.style,'solid');assert.equal(s.width,'3px');assert.equal(s.shadow,'none');
    }
    assert.deepEqual(errors,[]);await browser.close();
  }
  // The two adjacent focus bands contrast 16.75:1 with each other; one is
  // >=3:1 against every declared surface, including blue and yellow controls.
  for(const surface of ['255,255,255','238,241,248','13,19,48','20,28,65','29,43,107','24,35,90','255,225,77','255,210,31','47,68,176','59,82,200','18,54,42','61,26,28']){
    assert.ok(Math.max(ratio('20,27,61',surface),ratio('255,255,255',surface))>=3,surface);
  }
  if(evidence)fs.writeFileSync(evidence+'/contrast.json',JSON.stringify(report,null,2)+'\n');
  console.log('Focus and answer contrast checks passed in light/dark at 320/1280px.');
})().catch(e=>{console.error(e);process.exit(1);});
