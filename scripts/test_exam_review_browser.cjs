const {customize}=require('./test_quiz_controls.cjs');
// Issue #236: build, serve site/dist at localhost:8765, then run with Playwright.
// Optional PTL_TEST_BROWSER_PATH and PTL_TEST_EVIDENCE_DIR for screenshots.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['127.0.0.1','localhost'].includes(new URL(origin).hostname));
const evidence=process.env.PTL_TEST_EVIDENCE_DIR;
if(evidence)fs.mkdirSync(evidence,{recursive:true});
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
  const page=await browser.newPage({viewport:{width:320,height:900}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  const go=async url=>{await page.goto(origin+url);await page.evaluate(()=>localStorage.clear());await page.reload();await page.locator('[data-act=start]').waitFor();};
  const seg=async(k,v)=>(await customize(page),page.locator('.seg[data-key="'+k+'"] [data-val="'+v+'"]').click());
  const saved=()=>page.evaluate(()=>JSON.parse(localStorage.getItem('ptl-run:'+location.pathname)));
  const key=async(i,correct)=>page.evaluate(({i,correct})=>{
    const d=JSON.parse(localStorage.getItem('ptl-run:'+location.pathname)),a=d.qs[i];
    const q=window.QUESTIONS.find(x=>x.id===a[0]),k=a[1].indexOf(q.a);
    return correct?k:(k+1)%4;
  },{i,correct});
  const finish=async()=>{await page.locator('[data-act=grid]').click();await page.locator('[data-act=submit]').click();await page.locator('[data-v=results]').waitFor({state:'visible'});};
  const shot=async n=>{
    if(!evidence)return;
    await page.locator('[data-r=revcard]').evaluate(el=>el.scrollIntoView({block:'start'}));
    await page.screenshot({path:evidence+'/'+n+'.png'});
  };
  // State exam with correct, wrong and unanswered answers in a shuffled set.
  await go('/states/new-york-life-and-health-practice-exam.html');
  await seg('content','state');await seg('mode','exam');await seg('count','10');await seg('timer','off');
  await page.locator('[data-act=start]').click();
  let original=await saved();assert.equal(original.qs.length,10);
  const correctKey=await key(0,true);await page.locator('[data-k="'+correctKey+'"]').click();
  await page.locator('[data-act=next]').click();
  const wrongKey=await key(1,false);await page.locator('[data-k="'+wrongKey+'"]').click();
  const submitted=await saved();assert.equal(submitted.qs[0][2],correctKey);assert.equal(submitted.qs[1][2],wrongKey);
  // A full saved list must retain its 500-item cap while skipped exam questions join the misses.
  await page.evaluate(()=>localStorage.setItem('ptl-missed',JSON.stringify(Array.from({length:500},(_,i)=>'older-'+i))));
  await finish();
  const missedIds=await page.evaluate(()=>JSON.parse(localStorage.getItem('ptl-missed')));
  assert.equal(missedIds.length,500);
  assert.equal(missedIds.includes(submitted.qs[0][0]),false,'correct answer is not saved as missed');
  assert.equal(missedIds.includes(submitted.qs[1][0]),true,'wrong answer is saved as missed');
  for(const [id,,pick] of submitted.qs.slice(2)){
    assert.equal(pick,null);
    assert.equal(missedIds.includes(id),true,'unanswered question is saved as missed');
  }
  assert.equal(missedIds.includes('older-0'),false,'oldest entry is dropped at the cap');
  const pct=await page.locator('[data-r=pct]').innerText();
  const history=await page.evaluate(()=>localStorage.getItem('ptl-history'));
  const buttons=page.locator('[data-review]');
  assert.equal(await buttons.nth(0).innerText(),'Missed questions (9)');
  assert.equal(await buttons.nth(1).innerText(),'All questions (10)');
  assert.equal(await buttons.nth(0).getAttribute('aria-pressed'),'true');
  assert.equal(await page.locator('.review-list li').count(),9);
  assert.equal(await page.locator('.review-list li').first().getAttribute('value'),'2');
  assert.match(await page.locator('.review-list li').nth(1).innerText(),/No answer/);
  assert.equal(await page.locator('[data-act=retry]').isVisible(),true);
  // #1838: By topic is open first on phones; the Missed tab opens the answers, five at a time
  assert.equal(await page.locator('[data-r=revcard]').isVisible(),false);
  await page.locator('[data-act=review-go]').click();
  assert.equal(await page.locator('[data-r=revcard]').isVisible(),true);assert.equal(await page.locator('[data-r=brkcard]').isVisible(),false);
  assert.equal(await page.locator('.review-list li:visible').count(),5);
  assert.equal(await page.locator('[data-act=review-all]').innerText(),'Show 4 more');
  await page.locator('[data-act=review-all]').click();
  assert.equal(await page.locator('.review-list li:visible').count(),9);assert.equal(await page.locator('[data-r=revmore]').isVisible(),false);
  assert.match(await page.locator('[data-r=review-summary]').innerText(),/Showing 9 of 10/);
  assert.equal(await page.evaluate(()=>[...document.querySelectorAll('.review-list li')].indexOf(document.activeElement)),5,'focus lands on the first newly shown question');
  await shot('state-missed-phone');
  await buttons.nth(1).focus();await page.keyboard.press('Enter');
  assert.equal(await page.evaluate(()=>document.activeElement.getAttribute('data-review')),'all');
  assert.equal(await buttons.nth(1).getAttribute('aria-pressed'),'true');
  assert.equal(await buttons.nth(0).getAttribute('aria-pressed'),'false');
  assert.equal(await page.locator('.review-list li').count(),10);
  const first=page.locator('.review-list li').first();
  const firstQuestion=await page.evaluate(id=>window.QUESTIONS.find(q=>q.id===id),original.qs[0][0]);
  const firstLetter='ABCD'[correctKey];
  assert.equal(await first.locator('.ra').innerText(),'Your answer: '+firstLetter+'. '+firstQuestion.c[firstQuestion.a]);
  assert.equal(await first.locator('.rc').innerText(),'Correct answer: '+firstLetter+'. '+firstQuestion.c[firstQuestion.a]);
  assert.ok((await first.innerText()).includes(firstQuestion.e));
  assert.equal(await first.locator('.cite a').getAttribute('href'),firstQuestion.url);
  assert.equal(await first.locator('.cite a').innerText(),firstQuestion.src);
  const second=page.locator('.review-list li').nth(1),secondQuestion=await page.evaluate(id=>window.QUESTIONS.find(q=>q.id===id),original.qs[1][0]);
  assert.equal(await second.locator('.ra').innerText(),'Your answer: '+'ABCD'[wrongKey]+'. '+secondQuestion.c[original.qs[1][1][wrongKey]]);
  assert.equal(await page.locator('.review-list li').nth(2).locator('.ra').innerText(),'Your answer: No answer');
  const ax=await (await page.context().newCDPSession(page)).send('Accessibility.getFullAXTree');
  assert.ok(ax.nodes.some(n=>n.role?.value==='group'&&n.name?.value==='Answer review view'));
  assert.ok(ax.nodes.some(n=>n.role?.value==='button'&&/All questions \(10\)/.test(n.name?.value||'')&&n.properties?.some(p=>p.name==='pressed'&&p.value.value==='true')));
  const report=first.locator('button.report');
  assert.equal(await report.getAttribute('data-report'),firstQuestion.id);
  await report.focus();await page.keyboard.press('Enter');
  assert.equal(await page.locator('[data-r=report-id]').innerText(),firstQuestion.id);
  assert.equal(await page.locator('[data-r=report-note]').isVisible(),true);
  await page.locator('[data-act=report-close]').click();
  const source=first.locator('.cite a');await source.focus();
  const popup=page.waitForEvent('popup');await page.keyboard.press('Enter');const child=await popup;await child.close();
  assert.equal(await page.locator('[data-r=pct]').innerText(),pct);
  assert.equal(await page.evaluate(()=>localStorage.getItem('ptl-history')),history);
  await shot('state-all-phone');
  const dims=await page.evaluate(()=>({width:document.documentElement.scrollWidth,client:document.documentElement.clientWidth}));
  assert.ok(dims.width<=dims.client,JSON.stringify(dims));
  await page.locator('[data-act=retry]').click();
  const retry=await saved();
  assert.equal(retry.qs.length,9);
  assert.deepEqual(retry.qs.map(x=>x[0]).sort(),submitted.qs.slice(1).map(x=>x[0]).sort());
  await page.reload();await page.locator('[data-act=start]').waitFor();
  await seg('content','state');
  await page.locator('[data-act=saved]').click();
  const later=await saved();
  assert.deepEqual(later.qs.map(x=>x[0]).sort(),submitted.qs.slice(1).map(x=>x[0]).sort(),
    'Review my misses on a later visit includes skipped exam questions');
  // Perfect general exam: all answers and explanations remain accessible.
  await go('/life-health-practice-test.html');
  await seg('mode','exam');await seg('count','10');await seg('timer','off');
  await page.locator('[data-act=start]').click();
  for(let i=0;i<10;i++){
    const k=await key(i,true);await page.locator('[data-k="'+k+'"]').click();
    if(i<9)await page.locator('[data-act=next]').click();
  }
  await finish();
  assert.equal(await page.locator('[data-r=pct]').innerText(),'100%');
  assert.equal(await page.locator('[data-act=retry]').isVisible(),false);
  assert.equal(await page.locator('[data-r=nextstep]').isVisible(),false,'nothing to drill after a perfect set');
  await page.locator('[data-act=review-go]').click();
  assert.equal(await buttons.nth(1).getAttribute('aria-pressed'),'true');
  assert.equal(await page.locator('.review-list li').count(),10);
  assert.equal(await page.locator('.review-list .cite').count(),0);
  assert.equal(await page.locator('.review-list .report').count(),10);
  await buttons.nth(0).focus();await page.keyboard.press('Enter');
  assert.equal(await page.locator('.review-list li').count(),0);
  assert.match(await page.locator('[data-r=review-summary]').innerText(),/Showing 0 of 10/);
  await shot('perfect-phone');
  // A longer exam stays readable and contains the full review on a narrow screen.
  await go('/life-health-practice-test.html');
  await seg('mode','exam');await seg('count','100');await seg('timer','off');
  await page.locator('[data-act=start]').click();await finish();
  assert.equal(await page.locator('.review-list li').count(),100);
  await buttons.nth(1).focus();await page.keyboard.press('Enter');
  assert.equal(await page.locator('.review-list li').count(),100);
  assert.equal(await page.locator('.review-list li').last().getAttribute('value'),'100');
  const longDims=await page.evaluate(()=>({width:document.documentElement.scrollWidth,client:document.documentElement.clientWidth}));
  assert.ok(longDims.width<=longDims.client,JSON.stringify(longDims));
  await shot('long-exam-phone');
  await page.setViewportSize({width:1280,height:900});await shot('long-exam-desktop');
  assert.deepEqual(errors,[]);await browser.close();console.log('Exam answer review browser checks passed.');
})().catch(e=>{console.error(e);process.exit(1);});
