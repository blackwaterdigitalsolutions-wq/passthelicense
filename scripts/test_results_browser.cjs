const {customize}=require('./test_quiz_controls.cjs');
// Issue #233: results screen in a real browser. Build first, serve site/dist on 127.0.0.1:8765.
// Optional: PTL_TEST_ORIGIN, PTL_TEST_BROWSER_PATH, PTL_TEST_SCREENSHOT_DIR.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname),'Run only against a local build.');
const shots=process.env.PTL_TEST_SCREENSHOT_DIR;if(shots)fs.mkdirSync(shots,{recursive:true});
const bad=/exam[- ]ready|you passed|you failed|not passing|about 70/i;
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
  const page=await browser.newPage({viewport:{width:375,height:900}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>m.type()==='error'&&!/ERR_FAILED/.test(m.text())&&errors.push(m.text()));
  await page.route('**/*',r=>r.request().url().startsWith(origin)?r.continue():r.abort());
  const go=async p=>{await page.goto(origin+p);await page.evaluate(()=>localStorage.clear());await page.reload();await page.locator('[data-act=start]').waitFor();};
  const seg=async(k,v)=>(await customize(page),page.locator('.seg[data-key="'+k+'"] button[data-val="'+v+'"]').click());
  // #706 folds the caveats into "About this score"; it starts closed, so open it before reading the text
  const text=async()=>{assert.equal(await page.locator('[data-r=rnotes]').evaluate(d=>d.open),false,'caveats start folded');await page.locator('[data-r=rnotes] > summary').click();const t={};for(const k of ['rtitle','rsub','rscope','rtarget','rofficial'])t[k]=(await page.locator('[data-r='+k+']').innerText()).trim();t.all=Object.values(t).join(' | ');t.pct=await page.locator('[data-r=pct]').innerText().catch(()=>'');await page.locator('[data-r=rnotes]').evaluate(d=>{d.open=false;});return t;};
  const submit=async()=>{await page.locator('[data-act=grid]').click();await page.locator('[data-act=submit]').click();await page.locator('[data-v=results]').waitFor({state:'visible'});};
  // Answer every question correctly by reading the bank from the page's own data when possible; otherwise leave unanswered.
  const shot=async n=>{if(shots)await page.screenshot({path:shots+'/'+n+'.png',fullPage:true});};
  // 1. short practice set, nothing answered: 0 correct, all unanswered counted wrong
  await go('/life-health-practice-test.html');
  await seg('mode','exam');await seg('count','10');await seg('line','Life');await seg('timer','off');
  await page.locator('[data-act=start]').click();await submit();
  let t=await text();
  assert.match(t.rsub,/0 of 10 correct on this practice exam\. 10 unanswered questions count as wrong\./,t.all);
  assert.match(t.rtitle,/More review will help on this practice exam/,t.all);
  assert.ok(!bad.test(t.all),t.all);assert.match(t.rtarget,/not whether you are ready/,t.all);
  assert.match(t.rscope,/general Life questions\. No state law questions were included\./,t.all);
  assert.match(t.rofficial,/Passing scores differ by state and license/,t.all);
  assert.equal(await page.locator('[data-r=seal]').isVisible().catch(()=>false),false);
  await shot('short-practice-set-unanswered');
  // 1a. issue #245: review action and answers come before topic scores, history and feedback; secondary parts are closed disclosures
  assert.equal((await page.locator('[data-act=review-go]').innerText()).trim(),'Missed (10)');
  const order=await page.evaluate(()=>{const q=s=>document.querySelector('[data-v=results] '+s);const at=el=>el.compareDocumentPosition.bind(el);
    const before=(a,b)=>!!(q(a).compareDocumentPosition(q(b))&Node.DOCUMENT_POSITION_FOLLOWING);
    return {rg_rev:before('[data-act=review-go]','[data-r=revcard]'),rev_brk:before('[data-r=revcard]','[data-r=brkcard]'),rev_hist:before('[data-r=revcard]','[data-r=histcard]'),rev_fb:before('[data-r=revcard]','[data-r=fbcard]'),
      fbTag:q('[data-r=fbcard]').tagName,fbOpen:q('[data-r=fbcard]').open,topY:Math.round(q('[data-act=review-go]').getBoundingClientRect().top-q('.score').getBoundingClientRect().top)};});
  assert.deepEqual([order.rg_rev,order.rev_brk,order.rev_hist,order.rev_fb,order.fbTag,order.fbOpen],[true,true,true,true,'DETAILS',false],JSON.stringify(order));
  assert.ok(order.topY<720,'review action is within the first phone screen below the score top: '+order.topY);
  // disclosure opens from the keyboard
  await page.locator('[data-r=fbcard] > summary').focus();await page.keyboard.press('Enter');
  assert.equal(await page.locator('[data-r=fbcard]').evaluate(el=>el.open),true);
  await page.locator('[data-r=fbcard] > summary').press('Enter');
  assert.equal(await page.locator('[data-r=fbcard]').evaluate(el=>el.open),false);
  await page.locator('[data-act=review-go]').click();
  assert.equal(await page.evaluate(()=>document.activeElement.getAttribute('data-r')),'revhead');
  // 1b. issue #297: copy my score with the clipboard denied falls back to a selected read-only box
  await page.evaluate(()=>{Object.defineProperty(Navigator.prototype,'clipboard',{configurable:true,get:()=>({writeText:()=>Promise.reject(new DOMException('denied','NotAllowedError'))})});});
  await page.locator('[data-act=copyscore]').click();
  await page.locator('[data-r=sharebox]').waitFor({state:'visible'});
  assert.equal(await page.locator('[data-r=sharebox]').inputValue(),'I scored 0% on a 10-question Life practice exam at passthelicense.com');
  assert.match(await page.locator('[data-r=copystatus]').innerText(),/Copying was blocked|Copied: /);
  assert.ok(!bad.test(await page.locator('[data-r=sharebox]').inputValue()+await page.locator('[data-r=copystatus]').innerText()));
  await shot('copy-score-clipboard-denied');
  // 1c. issue #1747: share buttons. X and Facebook links carry the page URL with no query string; the score is
  //     only in the X text. Each click sends a share_score GA4 event with the channel and no score.
  const shr=await page.evaluate(()=>{const row=document.querySelector('[data-v=results] [data-r=sharerow]');
    return {role:row.getAttribute('role'),label:row.getAttribute('aria-label'),items:[...row.querySelectorAll('[data-share]')].map(a=>({ch:a.getAttribute('data-share'),text:a.textContent,href:a.getAttribute('href'),target:a.getAttribute('target'),rel:a.getAttribute('rel'),h:Math.round(a.getBoundingClientRect().height)}))};});
  assert.equal(shr.role,'group');assert.equal(shr.label,'Share your score');
  const byCh=Object.fromEntries(shr.items.map(i=>[i.ch,i]));
  assert.ok(byCh.x&&byCh.facebook&&byCh.link,JSON.stringify(shr.items));
  const pageUrl=await page.evaluate(()=>{const c=document.querySelector('link[rel=canonical]');return c?c.href.split('?')[0]:location.origin+location.pathname;});
  assert.equal(new URL(byCh.x.href).searchParams.get('url'),pageUrl);
  assert.equal(new URL(byCh.x.href).searchParams.get('text'),'I scored 0% on a 10-question Life practice exam at passthelicense.com');
  assert.equal(new URL(byCh.facebook.href).searchParams.get('u'),pageUrl);
  assert.ok(!/\?/.test(pageUrl),'shared URL has no query string: '+pageUrl);
  for(const ch of ['x','facebook']){assert.equal(byCh[ch].target,'_blank');assert.equal(byCh[ch].rel,'noopener');}
  for(const i of shr.items)assert.ok(i.h>=24,'share target at least 24px tall: '+JSON.stringify(i));
  await page.evaluate(()=>{window.__ev=[];window.gtag=function(){window.__ev.push([].slice.call(arguments));};
    document.querySelectorAll('[data-r=sharerow] a').forEach(a=>a.addEventListener('click',e=>e.preventDefault()));});
  await page.locator('[data-r=sharerow] [data-share=x]').click();
  await page.locator('[data-r=sharerow] [data-share=link]').click();
  await page.locator('[data-r=sharerow] .share-status').filter({hasText:/Link copied|Copying was blocked/}).waitFor();
  const ev=await page.evaluate(()=>window.__ev);
  assert.deepEqual(ev.map(e=>[e[0],e[1],e[2].share_channel]),[['event','share_score','x'],['event','share_score','link']],JSON.stringify(ev));
  assert.ok(ev.every(e=>!('score' in e[2])&&!('pct' in e[2])),'no score in the event');
  await shot('share-row');
  // 2. missed-question retry from that attempt
  if(await page.locator('[data-act=retry]').isVisible()){
    await page.locator('[data-act=retry]').click();
    // PR #979: under CI load a Next click can land while the quiz realigns (#933) and not advance.
    // Answer only an unanswered question, then retry Next until the question number changes or results show.
    for(let i=0;i<10&&!(await page.locator('[data-v=results]').isVisible());i++){
      const c=page.locator('.choice').first();if(await c.isVisible()&&await c.getAttribute('aria-disabled')!=='true')await c.click();
      const was=await page.locator('[data-r=count]').innerText();
      for(let tries=0;tries<3;tries++){
        await page.locator('[data-act=next]').click();
        const moved=await page.waitForFunction(w=>!document.querySelector('[data-v=results]').hidden||document.querySelector('[data-r=count]').textContent!==w,was,{timeout:3000}).then(()=>true,()=>false);
        if(moved)break;
      }}
    await page.locator('[data-v=results]').waitFor({state:'visible'});t=await text();
    assert.match(t.rtitle,/retry set/,t.all);assert.ok(!bad.test(t.all),t.all);assert.match(t.rtarget,/not whether you are ready/,t.all);
    await shot('missed-question-retry');
  }
  // 3. California full mix at length: official 60% shown, never 70%
  await go('/states/california-life-and-health-practice-exam.html');
  assert.equal(await page.locator('[data-quiz]').getAttribute('data-pass-pct'),'60');
  await seg('mode','exam');await seg('count','100');await seg('timer','off');
  await page.locator('[data-act=start]').click();await submit();t=await text();
  assert.match(t.rofficial,/Official California life and health passing score: 60%\./,t.all);
  assert.match(t.rofficial,/Your 0% on this set is below that mark\. A practice exam does not predict a real exam result\./,t.all);
  assert.ok(!/70/.test(t.rofficial)&&!bad.test(t.all),t.all);
  assert.match(t.rtarget,/study target is 80%.*not an official passing score/,t.all);
  // issue #292: compact strip, plain numbers in reading order, nothing focusable added
  const marks=async()=>page.locator('[data-r=rmarks] > div').evaluateAll(ds=>ds.map(d=>d.querySelector('dt').textContent+'='+d.querySelector('dd').firstChild.textContent));
  assert.deepEqual(await marks(),['Official pass mark=60%','Our study target=80%']);
  assert.equal(await page.locator('[data-r=rmarks] a,[data-r=rmarks] button,[data-r=rmarks] [tabindex]').count(),0);
  await shot('california-full-mix');
  // 3b. issue #297: with the clipboard allowed the line is copied and the fallback box stays hidden
  await page.context().grantPermissions(['clipboard-read','clipboard-write'],{origin});
  await page.locator('[data-act=copyscore]').click();
  await page.locator('[data-r=copystatus]').filter({hasText:'Copied: '}).waitFor();
  const want='I scored 0% on a 100-question California Life and Health practice exam at passthelicense.com';
  assert.equal(await page.evaluate(()=>navigator.clipboard.readText()),want);
  assert.equal(await page.locator('[data-r=sharebox]').isVisible(),false);
  assert.ok(!bad.test(want));
  // 4. California narrow scope (state law only): official shown but not compared
  await page.locator('[data-act=again]').click();await seg('content','state');await seg('mode','exam');await seg('count','10');await seg('timer','off');
  await page.locator('[data-act=start]').click();await submit();t=await text();
  assert.match(t.rofficial,/60%\. Short, narrow, and review sets are not comparable/,t.all);
  assert.ok(!/below that mark|at or above/.test(t.rofficial),t.all);
  assert.match(t.rscope,/California law questions?\. No general questions were included\./,t.all);
  assert.deepEqual(await marks(),[],'short narrow set: no strip, so no official mark (#233, #1838)');
  assert.match(await page.locator('[data-r=rkey]').innerText(),/our 80% study target for longer tests, not an official score/);
  await shot('california-state-only');
  // Issue #354: a state chosen on the general route retains the same sourced
  // pass mark across save/resume; short and single-line sets stay non-comparable.
  await go('/life-health-practice-test.html');
  await customize(page);await page.locator('[data-key=state]').selectOption('CA');
  await seg('mode','exam');await seg('count','10');await seg('timer','off');
  await page.locator('[data-act=start]').click();
  await page.locator('[data-k="0"]').click();
  await page.locator('[data-act=quit]').click();await page.locator('[data-act=leave-save]').click();
  await page.reload();await page.locator('[data-act=resume]').click();
  await submit();t=await text();
  assert.match(t.rofficial,/Official California life and health passing score: 60%\./,t.all);
  assert.match(t.rofficial,/Short, narrow, and review sets are not comparable/,t.all);
  assert.ok(!/below that mark|at or above/.test(t.rofficial),t.all);
  await go('/states/california-life-and-health-practice-exam.html');
  await seg('mode','exam');await seg('count','10');await seg('timer','off');
  await page.locator('[data-act=start]').click();await submit();
  assert.equal((await text()).rofficial,t.rofficial,'equivalent short sets show the same official information');
  await go('/life-insurance-practice-test.html');
  await customize(page);await page.locator('[data-key=state]').selectOption('CA');
  await seg('mode','exam');await seg('count','25');await seg('timer','off');
  await page.locator('[data-act=start]').click();await submit();t=await text();
  assert.match(t.rofficial,/Official California life and health passing score: 60%\./,t.all);
  assert.ok(!/below that mark|at or above/.test(t.rofficial),t.all);


  // 5. state with no verified single-percentage requirement: neutral fallback
  await go('/states/alabama-life-and-health-practice-exam.html');
  assert.equal(await page.locator('[data-quiz]').getAttribute('data-pass-pct'),null);
  await seg('mode','exam');await seg('count','100');await seg('timer','off');
  await page.locator('[data-act=start]').click();await submit();t=await text();
  assert.match(t.rofficial,/Passing scores differ by state and license/,t.all);assert.ok(!bad.test(t.all),t.all);
  assert.deepEqual(await marks(),[]);
  assert.match(await page.locator('[data-r=rkey]').innerText(),/our 80% study target, not an official score/);
  await shot('unknown-threshold');
  // #706: on a 390px phone the first screen of results shows the score and the Review button
  await page.setViewportSize({width:390,height:844});
  await page.locator('[data-act=again]').click();await seg('mode','exam');await seg('count','25');await seg('timer','off'); // 25, not 10: the next step needs a topic with two questions, and 10 random ones can all differ
  await page.locator('[data-act=start]').click();await submit();
  await page.evaluate(()=>window.scrollTo(0,document.querySelector('[data-v=results]').getBoundingClientRect().top+scrollY-8));
  assert.match(await page.locator('[data-r=nextstep]').innerText(),/^Drill your weakest topic: \S/);assert.match(await page.locator('[data-act=retry]').innerText(),/^Retry 25 missed questions$/);
  // #1838: the next step, retry and the tabs all sit in the first screen, and the weakest topics in the second
  {const b=await page.locator('table.brk tbody tr').first().boundingBox();assert.ok(b&&b.y+b.height<=1688,'weakest topic within two screens: '+JSON.stringify(b));}
  for(const sel of ['[data-r=ring]','[data-r=nextstep]','[data-act=retry]','[data-act=review-go]']){const b=await page.locator(sel).boundingBox();assert.ok(b&&b.y>=0&&b.y+b.height<=844,sel+' in the first 390x844 screen: '+JSON.stringify(b));}
  // 6. layout at 320 and 1280: no horizontal overflow on results
  for(const w of [320,1280]){await page.setViewportSize({width:w,height:900});
    const d=await page.evaluate(()=>({s:document.documentElement.scrollWidth,c:document.documentElement.clientWidth}));assert.ok(d.s<=d.c,JSON.stringify(d)+' at '+w);}
  assert.deepEqual(errors,[],errors.join('\n'));
  await browser.close();console.log('results browser checks passed');
})().catch(e=>{console.error(e);process.exit(1);});
