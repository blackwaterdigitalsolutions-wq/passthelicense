const {customize}=require('./test_quiz_controls.cjs');
// Build site/dist, serve it on localhost:8765, then run with Playwright installed.
// Optional: PTL_TEST_ORIGIN, PTL_TEST_BROWSER_PATH, PTL_TEST_EVIDENCE_DIR.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname),'Local build only.');
const evidence=process.env.PTL_TEST_EVIDENCE_DIR;
if(evidence)fs.mkdirSync(evidence,{recursive:true});
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
  const page=await browser.newPage({viewport:{width:375,height:812}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  const root=page.locator('[data-quiz]'),question=root.locator('[data-r=text]'),radios=root.getByRole('radio');
  const focused=async selector=>assert.equal(await page.evaluate(s=>document.activeElement.matches(s),selector),true,'Focus: '+selector);
  const seg=async(k,v)=>(await customize(page),root.locator('.seg[data-key="'+k+'"] [data-val="'+v+'"]').click());
  const saved=()=>page.evaluate(()=>JSON.parse(localStorage.getItem('ptl-run:'+location.pathname)));
  const qIndex=async()=>{const x=await saved();return x.i;};
  const go=async url=>{await page.goto(origin+url);await root.locator('[data-act=start]').waitFor();};
  await go('/states/new-york-life-and-health-practice-exam.html');
  await seg('content','state');await seg('count','10');
  await root.locator('[data-act=start]').focus();await page.keyboard.press('Enter');
  await focused('[data-r=text]');
  assert.equal(await question.getAttribute('role'),'heading');
  assert.equal(await root.getByRole('radiogroup').getAttribute('aria-labelledby'),await question.getAttribute('id'));
  const controls=await radios.elementHandles();
  await page.keyboard.press('Tab');await focused('[role=radio][data-k="0"]');
  await page.keyboard.press('Space');
  await focused('[role=radio][data-k="0"]');
  assert.equal(await radios.nth(0).getAttribute('aria-checked'),'true');
  assert.equal(await radios.nth(0).getAttribute('aria-disabled'),'true');
  assert.equal(await controls[0].evaluate(el=>el.isConnected),true,'Selected answer DOM survives a redraw');
  assert.equal(await root.getByRole('radio',{checked:true}).count(),1);
  const source=root.locator('.source a');
  await source.focus();
  const popup=page.waitForEvent('popup');
  await page.keyboard.press('Enter');const child=await popup;await child.close();
  assert.equal(await qIndex(),0,'Source link Enter must not advance');
  const report=root.locator('button.report');
  await report.focus();await page.keyboard.press('Enter');
  assert.equal(await root.locator('[data-r=report]').isVisible(),true);
  assert.equal(await root.locator('[data-r=report-id]').innerText(),await report.getAttribute('data-report'));
  await root.locator('[data-act=report-close]').click();
  assert.equal(await qIndex(),0,'Report button Enter must not advance');
  // Native editable/form/other controls retain character keys, even inside the quiz.
  await root.evaluate(el=>{
    const box=document.createElement('div');box.id='key-probes';
    box.innerHTML='<div contenteditable="true" id="editor"><span id="editable-child">Edit</span></div><input id="probe-input"><textarea id="probe-text"></textarea><select id="probe-select"><option>A</option><option>B</option></select><button id="probe-button">Other button</button><details><summary id="probe-summary">Details</summary><p>Text</p></details>';
    el.appendChild(box);
  });
  for(const selector of ['#editor','#probe-input','#probe-text','#probe-select','#probe-button','#probe-summary']){
    await page.locator(selector).focus();await page.keyboard.press('a');await page.keyboard.press('f');
    assert.equal(await qIndex(),0);
  }
  await page.locator('#key-probes').evaluate(el=>el.remove());
  // Ordinary page navigation really activates, with the quiz position saved unchanged.
  const nav=page.locator('nav.main a').first();
  await page.setViewportSize({width:1280,height:900});
  const destination=await nav.getAttribute('href');await nav.focus();await page.keyboard.press('Enter');
  await page.waitForURL(new URL(destination,origin).href);
  await go('/states/new-york-life-and-health-practice-exam.html');
  await root.locator('[data-act=resume]').focus();await page.keyboard.press('Enter');
  await focused('[data-r=text]');assert.equal(await qIndex(),0);
  // Characters outside the component do not answer or advance.
  await page.locator('nav.main a').first().focus();await page.keyboard.press('d');await page.keyboard.press('f');
  assert.equal(await qIndex(),0);
  await question.focus();await page.keyboard.press('Enter');
  await focused('[data-r=text]');assert.equal(await qIndex(),1);
  const wrong=await page.evaluate(()=>{const d=JSON.parse(localStorage.getItem('ptl-run:'+location.pathname)),q=d.qs[d.i];return (q[1].indexOf(window.QUESTIONS.find(x=>x.id===q[0]).a)+1)%4;});
  await question.focus();await page.keyboard.press(String(wrong+1));
  await focused('[role=radio][data-k="'+wrong+'"]');
  assert.equal(await radios.nth(wrong).getAttribute('aria-checked'),'true');
  await root.locator('[data-act=prev]').focus();await page.keyboard.press('Enter');
  await focused('[data-r=text]');assert.equal(await qIndex(),0);
  // Finish practice entirely with keys, including existing locked selections.
  for(let i=0;i<10;i++){
    // #1805: Enter on the answer just picked moves on, so nobody has to go back to the question first.
    // An answer locked in earlier is not picked again by A, so its question still has the focus; Enter works there too.
    await question.focus();await page.keyboard.press('a');await page.keyboard.press('Enter');
    if(i<9)assert.equal(await qIndex(),i+1,'Answer then Enter moves on');
  }
  await focused('[data-r=rtitle]');
  await root.locator('[data-act=retry]').focus();await page.keyboard.press('Enter');
  await focused('[data-r=text]');
  await root.locator('[data-act=quit]').click();
  if(await root.locator('[data-act=leave-discard]').isVisible())await root.locator('[data-act=leave-discard]').click();
  // Fresh exam: native Enter selects; arrows wrap and update checked state.
  await go('/life-health-practice-test.html');
  await seg('mode','exam');await seg('count','10');
  await root.locator('[data-act=start]').focus();await page.keyboard.press('Enter');
  await focused('[data-r=text]');
  await page.keyboard.press('Tab');await page.keyboard.press('Enter');
  await focused('[role=radio][data-k="0"]');
  assert.equal(await qIndex(),0);
  await page.keyboard.press('ArrowLeft');await focused('[role=radio][data-k="3"]');
  assert.equal(await radios.nth(3).getAttribute('aria-checked'),'true');
  assert.equal(await radios.nth(0).getAttribute('aria-checked'),'false');
  await page.keyboard.press('1');await focused('[role=radio][data-k="0"]');
  // #1805: in exam mode Enter on the picked answer moves on; coming back, the pick is still there.
  await page.keyboard.press('Enter');await focused('[data-r=text]');assert.equal(await qIndex(),1);
  await root.locator('[data-act=prev]').focus();await page.keyboard.press('Enter');assert.equal(await qIndex(),0);
  await page.keyboard.press('Tab');await focused('[role=radio][data-k="0"]');
  await page.keyboard.press('f');
  assert.equal(await root.locator('[data-act=flag]').getAttribute('aria-pressed'),'true');
  await focused('[role=radio][data-k="0"]');
  const before=await saved();
  await root.locator('[data-act=grid]').focus();await page.keyboard.press('Enter');
  await focused('.cell.cur');
  assert.equal(await root.locator('.cell.cur').getAttribute('aria-current'),'step');
  await root.locator('[data-go="3"]').focus();await page.keyboard.press('Enter');
  await focused('[data-r=text]');assert.equal(await qIndex(),3);
  const untouched=(await saved()).qs;
  await page.locator('nav.main a').first().focus();await page.keyboard.press('d');await page.keyboard.press('f');
  await root.evaluate(el=>{const input=document.createElement('div');input.id='exam-editor';input.contentEditable='true';el.appendChild(input);});
  await page.locator('#exam-editor').focus();await page.keyboard.press('a');await page.keyboard.press('f');
  assert.equal(await page.locator('#exam-editor').innerText(),'af');
  assert.deepEqual((await saved()).qs,untouched,'Outside/editable shortcuts must not answer or flag');
  await page.locator('#exam-editor').evaluate(el=>el.remove());
  await root.locator('[data-act=quit]').focus();await page.keyboard.press('Enter');
  await focused('[data-act=leave-save]');
  await root.locator('[data-act=leave-cancel]').focus();await page.keyboard.press('Enter');
  await focused('[data-act=quit]');
  await page.keyboard.press('Enter');await root.locator('[data-act=leave-save]').focus();await page.keyboard.press('Enter');
  await focused('[data-act=resume]');
  await page.reload();await root.locator('[data-act=resume]').focus();await page.keyboard.press('Enter');
  await focused('[data-r=text]');
  const after=await saved();
  assert.equal(after.i,3);assert.equal(after.lim,before.lim);
  assert.deepEqual(after.qs.map(q=>q[0]),before.qs.map(q=>q[0]));
  assert.deepEqual(after.qs.map(q=>q[1]),before.qs.map(q=>q[1]));
  assert.equal(after.qs[0][2],before.qs[0][2]);assert.equal(after.qs[0][3],1);
  // Accessibility-tree evidence includes question position, radio group and checked state.
  await root.locator('[data-act=prev]').click();await root.locator('[data-act=prev]').click();await root.locator('[data-act=prev]').click();
  const cdp=await page.context().newCDPSession(page);
  const ax=await cdp.send('Accessibility.getFullAXTree');
  assert.ok(ax.nodes.some(n=>n.role?.value==='radiogroup'&&n.name?.value));
  assert.ok(ax.nodes.some(n=>n.role?.value==='radio'&&n.properties?.some(p=>p.name==='checked'&&p.value.value==='true')));
  const questionText=await question.innerText();
  const heading=ax.nodes.find(n=>n.role?.value==='heading'&&n.name?.value===questionText);
  assert.ok(heading?.description?.value.includes('Question 1 of 10'));
  if(evidence)fs.writeFileSync(path.join(evidence,'accessibility-tree.json'),JSON.stringify(ax,null,2));
  for(const width of [320,1280]){
    await page.setViewportSize({width,height:1000});await question.focus();
    if(evidence)await root.locator('[data-v=quiz]').screenshot({path:path.join(evidence,'quiz-'+width+'.png')});
  }
  await root.locator('[data-act=grid]').click();await root.locator('[data-act=backq]').focus();await page.keyboard.press('Enter');
  await focused('[data-r=text]');
  await root.locator('[data-act=grid]').click();await root.locator('[data-act=submit]').focus();await page.keyboard.press('Enter');
  await focused('[data-r=rtitle]');
  await root.locator('[data-act=again]').focus();await page.keyboard.press('Enter');
  await focused('[data-act=start]');
  // An already-expired saved exam goes directly to results with useful focus.
  await seg('mode','exam');
  await root.locator('[data-act=start]').click();
  await page.reload();
  await page.evaluate(()=>{const key='ptl-run:'+location.pathname,d=JSON.parse(localStorage.getItem(key));d.el=d.lim*1000+1000;localStorage.setItem(key,JSON.stringify(d));});
  await root.locator('[data-act=resume]').focus();await page.keyboard.press('Enter');
  await focused('[data-r=rtitle]');
  assert.equal(await root.locator('[data-v=quiz]').isVisible(),false);
  // Home sample still accepts pointer selection and offers its continuation link.
  await page.goto(origin+'/index.html');
  const sample=page.locator('[data-sample]:not([hidden])');
  await sample.locator('.choice').first().click();
  assert.equal(await sample.locator('.explain').isVisible(),true);
  assert.equal(await sample.locator('.after a').isVisible(),true);
  // Issue #612: one sample per field with a toggle, and exams without a state step skip the state question.
  const tabs=page.locator('[data-sample-tab]');
  if(await tabs.count()>1){
    await tabs.nth(1).click();
    assert.equal(await tabs.nth(1).getAttribute('aria-pressed'),'true');
    assert.equal(await tabs.nth(0).getAttribute('aria-pressed'),'false');
    assert.equal(await page.locator('[data-sample]:not([hidden])').count(),1);
    assert.equal(await page.locator('[data-sample]').nth(1).isVisible(),true);
    await page.locator('[data-sample]:not([hidden]) .choice').first().waitFor();
  }
  // Issue #1393: the homepage has no exam + state picker any more; the insurance field page still does.
  await page.goto(origin+'/insurance.html');
  await page.locator('input[name=exam][value="life-health"]').check({force:true});
  assert.equal(await page.locator('[data-state-pick] select').isVisible(),true);
  assert.equal(await page.locator('[data-state-pick] select').evaluate(el=>el.required),true);
  // Issue #702: desktop exam mode keeps the keyboard help behind a "Keyboard shortcuts" toggle.
  {
    await page.setViewportSize({width:1280,height:900});
    await go('/life-health-practice-test.html');
    await seg('mode','exam');await seg('count','10');await seg('timer','off');
    await root.locator('[data-act=start]').click();
    const help=root.locator('[data-r=hint]'),toggle=root.locator('[data-act=kbd]');
    await toggle.waitFor({state:'visible'});
    assert.equal(await help.isVisible(),false,'keyboard help is not shown by default');
    assert.equal(await toggle.getAttribute('aria-expanded'),'false');
    assert.equal(await toggle.getAttribute('aria-controls'),await help.getAttribute('id'));
    const describedBy=await root.getByRole('radiogroup').getAttribute('aria-describedby');
    assert.equal(describedBy,await help.getAttribute('id'),'answers stay described by the help text');
    assert.match(await help.evaluate(el=>el.textContent),/Tab enters or leaves the answers/,'help text stays in the DOM for screen readers');
    await toggle.focus();await page.keyboard.press('Enter');
    assert.equal(await help.isVisible(),true,'toggle reveals the help');
    assert.equal(await toggle.getAttribute('aria-expanded'),'true');
    await toggle.click();
    assert.equal(await help.isVisible(),false,'toggle hides it again');
    assert.equal(await toggle.getAttribute('aria-expanded'),'false');
    await page.setViewportSize({width:375,height:812});
    assert.equal(await toggle.isVisible(),false,'touch/narrow screens show no keyboard help control');
  }
  assert.deepEqual(errors,[]);
  await browser.close();console.log('Quiz accessibility browser regressions passed.');
})().catch(e=>{console.error(e);process.exit(1);});
