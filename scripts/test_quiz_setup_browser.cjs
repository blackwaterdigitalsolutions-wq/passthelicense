const {customize}=require('./test_quiz_controls.cjs');
// Issue #239. Build, serve site/dist at localhost:8765, then run with Playwright.
// Optional PTL_TEST_BROWSER_PATH and PTL_TEST_EVIDENCE_DIR.
const {chromium}=require('playwright'),assert=require('node:assert/strict'),fs=require('node:fs');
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
  const summary=()=>page.locator('[data-r=setup-summary]').innerText();
  const saved=()=>page.evaluate(()=>JSON.parse(localStorage.getItem('ptl-run:'+location.pathname)));
  const shot=async n=>{
    if(!evidence)return;
    await page.locator('[data-r=setup-summary]').evaluate(el=>el.scrollIntoView({block:'center'}));
    await page.screenshot({path:evidence+'/'+n+'.png'});
  };
  async function verifyStart(){
    const pre=await summary(),match=/This set: (\d+) questions \((\d+) general(?:, (\d+) [^)]+ law)?\)/.exec(pre);
    assert.ok(match,pre);
    await page.locator('[data-act=start]').click();
    await page.locator('[data-v=quiz]').waitFor({state:'visible'}); // state pages fetch the general bank on Start (issue #402)
    const run=await saved(),q=run.qs,n=+match[1],general=+match[2],state=+(match[3]||0);
    assert.equal(q.length,n,pre);
    assert.equal(q.filter(x=>x[0].startsWith('PC-NY-')||x[0].startsWith('NY-')).length,state,pre);
    assert.equal(n-state,general,pre);
    if(run.mode==='exam'&&run.lim){
      const paces=JSON.parse((await page.locator('[data-quiz]').getAttribute('data-paces'))||'{}');
      const code=await page.locator('[data-key=state]').count()?await page.locator('[data-key=state]').inputValue():await page.locator('[data-quiz]').getAttribute('data-state');
      const seconds=n*((paces[code]||{}).combined||72);
      assert.equal(run.lim,seconds);
      assert.ok(pre.includes('timed'),pre);
      const h=Math.floor(seconds/3600),m=Math.floor(seconds%3600/60),s=('0'+seconds%60).slice(-2);
      assert.ok(pre.includes(h?h+':'+('0'+m).slice(-2)+':'+s:m+':'+s),pre);
    }else assert.match(pre,/no countdown|untimed/);
    await page.locator('[data-act=quit]').click();
    await page.locator('[data-v=setup]').waitFor({state:'visible'});
  }
  // Default action is visible without scrolling; optional controls start collapsed.
  for(const viewport of [{width:1280,height:800},{width:390,height:844}]){
    await page.setViewportSize(viewport);
    for(const route of ['/states/ohio-life-and-health-practice-exam.html','/life-health-practice-test.html','/topics/life-annuities.html']){
      await go(route);
      const details=page.locator('[data-r=customize]'),start=page.locator('[data-act=start]');
      assert.equal(await details.getAttribute('open'),null);
      assert.equal(await page.locator('.seg[data-key=mode]').isVisible(),false);
      const bounds=await start.boundingBox();
      if(route.includes('/states/'))assert.ok(bounds.y>=0&&bounds.y+bounds.height<=viewport.height,JSON.stringify({route,viewport,bounds}));
      assert.equal(await page.locator('[data-act=start]').count(),1);
      await details.locator('summary').focus();await page.keyboard.press('Enter');
      assert.notEqual(await details.getAttribute('open'),null);
      await seg('count','10');
      assert.match(await start.innerText(),/Start 10 questions/);  // #1844 short label
      assert.match(await start.getAttribute('aria-label'),/10-question/);
      await details.locator('summary').click();
      await start.click();await page.locator('[data-v=quiz]').waitFor({state:'visible'});
      assert.equal((await saved()).qs.length,10);
    }
  }
  await page.setViewportSize({width:320,height:900});
  // Issue #730: state selection is a primary exam-page choice, even with
  // Customize closed. Selecting a state must affect the actual default set.
  for(const viewport of [{width:1280,height:800},{width:390,height:844}]){
    await page.setViewportSize(viewport);
    for(const route of ['/life-health-practice-test.html','/property-casualty-practice-test.html']){
      await go(route);
      const state=page.getByLabel('Add state law questions'),details=page.locator('[data-r=customize]');
      assert.equal(await details.getAttribute('open'),null);
      assert.equal(await state.isVisible(),true);
      assert.equal(await state.evaluate(el=>!!el.closest('details')),false);
      assert.equal(await state.evaluate(el=>!!(el.compareDocumentPosition(document.querySelector('[data-act=start]'))&Node.DOCUMENT_POSITION_FOLLOWING)),true);
      await state.selectOption('NY');
      await page.waitForFunction(()=>/This set:.*New York law/.test(document.querySelector('[data-r=setup-summary]').textContent));
      assert.equal(await details.getAttribute('open'),null);
      await verifyStart();
      await state.selectOption('');
      assert.ok(!(await summary()).includes('New York law'));
      assert.equal(await details.getAttribute('open'),null);
    }
    for(const route of ['/states/ohio-life-and-health-practice-exam.html','/topics/life-annuities.html','/series-6-practice-test.html']){
      await go(route);
      assert.equal(await page.locator('[data-key=state]').count(),0);
    }
  }
  await page.setViewportSize({width:320,height:900});
  await go('/states/new-york-property-and-casualty-practice-exam.html');
  await customize(page);
  assert.equal(await page.locator('.seg[data-key=content] [data-val=mix]').innerText(),
    'General + New York law');
  assert.ok(!(await page.locator('[data-v=setup]').innerText()).includes('Full exam'));
  assert.match(await summary(),/Practice mode: answers as you go, no countdown/);
  assert.equal(await page.locator('[data-r=setup-summary]').getAttribute('role'),'status');
  await shot('default-phone');
  const all=page.locator('.seg[data-key=count] [data-val=all]');
  for(const content of ['mix','state','general']){
    await seg('content',content);
    for(const count of ['10','25','50','100','all']){
      await seg('count',count);
      const pre=await summary();
      assert.match(pre,/This set: \d+ questions/);
      if(content==='state')assert.match(pre,/\(0 general, \d+ New York law\)/);
      if(content==='general')assert.match(pre,/\(\d+ general, 0 New York law\)/);
      if(count==='all')assert.ok((await all.innerText()).endsWith('('+(/This set: (\d+)/.exec(pre)||[])[1]+')'),pre);
      if(count!=='all'&&+(/This set: (\d+)/.exec(pre)||[])[1]<+count)
        assert.match(pre,new RegExp('Requested '+count+'; only \\d+ eligible'));
      await verifyStart();
    }
  }
  await seg('content','mix');await seg('count','100');
  await seg('mode','exam');
  assert.match(await summary(),/Exam mode: timed/);
  await shot('timed-phone');await verifyStart();
  await seg('timer','off');assert.match(await summary(),/Exam mode: untimed/);await verifyStart();
  await seg('line','Property');await seg('content','state');
  assert.match(await summary(),/New York law/);
  assert.ok((await all.innerText()).startsWith('All ('));
  await shot('single-line-phone');
  if(await page.locator('[data-act=start]').isDisabled())assert.match(await summary(),/No eligible New York law questions/);
  else await verifyStart();
  // General page: async state data update and keyboard-selected count.
  await go('/property-casualty-practice-test.html');
  await customize(page);await page.locator('[data-key=state]').selectOption('NY');
  await page.waitForFunction(()=>document.querySelector('[data-r="setup-summary"]').textContent.startsWith('This set:'));
  await seg('mode','exam');
  await customize(page);await page.locator('.seg[data-key=count] [data-val="50"]').focus();
  await page.keyboard.press('Enter');assert.match(await summary(),/This set: 50 questions/);
  await verifyStart();
  await customize(page);await page.locator('[data-key=state]').selectOption('');
  assert.ok(!(await summary()).includes('New York law'));
  // Failed state load cannot leave a stale concrete preview from the prior selection.
  await go('/property-casualty-practice-test.html');
  await page.route('**/assets/q-state-NY.js{,?*}',r=>r.abort());
  await customize(page);await page.locator('[data-key=state]').selectOption('NY');
  await page.locator('[data-r=loaderr]').waitFor({state:'visible'});
  assert.match(await summary(),/State questions could not load/);
  assert.ok(!(await summary()).includes('This set:'));
  assert.equal(await all.innerText(),'All (...)');
  assert.deepEqual(errors,[]);
  await browser.close();console.log('Quiz setup preview browser checks passed.');
})().catch(e=>{console.error(e);process.exit(1);});
