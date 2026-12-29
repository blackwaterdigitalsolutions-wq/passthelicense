// Issue #705. Build and serve site/dist; optional PTL_TEST_ORIGIN / PTL_TEST_BROWSER_PATH.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
  const page=await browser.newPage({viewport:{width:390,height:844}}),errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  const root=page.locator('[data-quiz]'),toggle=page.getByRole('button',{name:/^(Show|Hide) study material$/});
  const customize=async()=>{const summary=page.locator('[data-r=customize]:not([open]) > summary');if(await summary.count())await summary.click();};
  const start=async()=>{await root.locator('[data-act=start]').click();await root.locator('[data-k="0"]').waitFor();};
  const state=async active=>{
    assert.equal(await page.locator('body').evaluate(el=>el.classList.contains('quiz-active')),active);
    assert.equal(await toggle.isVisible(),active);
    const ids=await page.locator('[data-study-toggle]').getAttribute('aria-controls');
    assert.ok(ids);
    for(const id of ids.split(' '))assert.equal(await page.locator('[id="'+id+'"]').isVisible(),!active,id);
    assert.equal(await page.locator('footer').isVisible(),true,'Footer stays available');
  };
  for(const route of ['/states/ohio-life-and-health-practice-exam.html','/states/ohio-property-and-casualty-practice-exam.html','/life-health-practice-test.html','/topics/life-general-concepts.html','/sie-practice-test.html','/topics/sie-knowledge-of-capital-markets.html']){
    await page.goto(origin+route);await root.locator('[data-act=start]').waitFor();
    await state(false);
    const ads=await page.locator('.ad-slot:not([data-quiz] .ad-slot)').evaluateAll(els=>els.map(el=>el.outerHTML));
    await start();await state(true);
    if(route.includes('/states/')){
      await page.locator('a[href="#state-law"]').first().click();
      assert.equal(await page.locator('#state-law').isVisible(),true,'On-page navigation reveals the study target');
      assert.equal(await toggle.getAttribute('aria-expanded'),'true');
      await toggle.click();await state(true);
    }
    // The disclosure is usable by keyboard and never exposes hidden ad slots.
    await toggle.focus();await page.keyboard.press('Space');
    assert.equal(await toggle.getAttribute('aria-expanded'),'true');
    assert.equal(await page.locator('.block').last().isVisible(),true);
    await page.keyboard.press('Space');assert.equal(await toggle.getAttribute('aria-expanded'),'false');
    await root.locator('[data-act=quit]').click();await state(false); // unanswered quit
    await start();await root.locator('[data-k="0"]').click();
    await root.locator('[data-act=quit]').click();await root.locator('[data-act=leave-cancel]').click();await state(true);
    await root.locator('[data-act=quit]').click();await root.locator('[data-act=leave-save]').click();await state(false);
    await page.reload();await state(false); // saved attempt does not hide study until resumed
    await root.locator('[data-act=resume]').click();await state(true);
    await root.locator('[data-act=quit]').click();await root.locator('[data-act=leave-discard]').click();await state(false);
    await start();
    // Complete a real practice run: all answers/study sections return on results.
    // First answer through Playwright; the rest in-page (same click handlers, no per-click
    // actionability waits). Topic pages run every question in the topic, which took over a minute.
    await root.locator('[data-k="0"]').click();await root.locator('[data-act=next]').click();
    const left=await page.evaluate(()=>{
      const r=document.querySelector('[data-quiz]'),quiz=()=>{const v=r.querySelector('[data-v=quiz]');return v&&!v.hidden&&v.offsetParent;};
      let n=0;while(quiz()&&n<1000){const p=r.querySelector('[data-r=pause]');if(!p.hidden)p.querySelector('[data-act=continue]').click();r.querySelector('[data-k="0"]').click();r.querySelector('[data-act=next]').click();n++;}
      return quiz()?-1:n;
    });
    assert.ok(left>=0,'Practice run reaches results');
    await state(false);
    assert.deepEqual(await page.locator('.ad-slot:not([data-quiz] .ad-slot)').evaluateAll(els=>els.map(el=>el.outerHTML)),ads,'Ad markup preserved');
    // Issue #1117: the results slot gets its unit when the results screen opens, once.
    assert.equal(await page.locator('[data-ad=results] ins.adsbygoogle[data-ad-slot="7357786153"]').count(),1,'Results ad unit filled once');
    await page.evaluate(()=>localStorage.clear());
  }
  // Exam submission and a timed-out resume use the same cleanup path.
  await page.goto(origin+'/life-health-practice-test.html');
  await customize();
  await page.locator('.seg[data-key=mode] [data-val=exam]').click();await start();await state(true);
  await root.locator('[data-act=grid]').click();await root.locator('[data-act=submit]').click();await state(false);
  await root.locator('[data-act=again]').click();
  await start();await root.locator('[data-k="0"]').click();
  await root.locator('[data-act=quit]').click();await root.locator('[data-act=leave-save]').click();
  await page.evaluate(()=>{const key='ptl-run:'+location.pathname,s=JSON.parse(localStorage.getItem(key));s.el=s.lim*1000;localStorage.setItem(key,JSON.stringify(s));});
  await page.reload();await root.locator('[data-act=resume]').click();await state(false);
  assert.equal(await root.locator('[data-v=results]').isVisible(),true);
  assert.deepEqual(errors,[]);await browser.close();console.log('Quiz focus mode, disclosure, quit/resume/results and ad preservation passed.');
})().catch(e=>{console.error(e);process.exit(1);});
