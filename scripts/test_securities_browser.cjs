const {customize}=require('./test_quiz_controls.cjs');
// Use test_securities.py --browser-fixture DIR and serve DIR/site/dist locally.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
// #1838: the Missed tab shows on phones and tablets when a set has two or more topics; otherwise the answers are already open
const openReview=async p=>{const b=p.locator('[data-act=review-go]');if(await b.isVisible())await b.click();assert.equal(await p.locator('[data-r=revcard]').isVisible(),true);};
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['127.0.0.1','localhost'].includes(new URL(origin).hostname));
(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),args:['--no-sandbox']});
  try{
    const page=await browser.newPage({viewport:{width:390,height:844}}),errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
    const go=async()=>{await page.goto(origin+'/series-6-practice-test.html');await page.locator('[data-act=start]').waitFor();};
    const seg=async(k,v)=>(await customize(page),page.locator('.seg[data-key="'+k+'"] [data-val="'+v+'"]').click());
    const saved=()=>page.evaluate(()=>JSON.parse(localStorage.getItem('ptl-run:'+location.pathname)));
    await go();
    assert.equal(await page.locator('select[data-key=state]').count(),0,'No insurance state selector');
    assert.ok(!(await page.locator('[data-v=setup]').innerText()).includes('State law'));
    await seg('mode','exam');await seg('count','full');
    assert.match(await page.locator('[data-r=setup-summary]').innerText(),/Full weighted practice set: 50/);
    await page.locator('[data-act=start]').click();
    let run=await saved();assert.equal(run.lim,5400);assert.equal(run.qs.length,50);
    const counts={};run.qs.forEach(q=>{const n=+q[0].slice(3),k=n<=12?'F1':n<=20?'F2':n<=45?'F3':'F4';counts[k]=(counts[k]||0)+1;});
    assert.deepEqual(counts,{F1:12,F2:8,F3:25,F4:5});
    const ids=run.qs.map(x=>x[0]);assert.equal(new Set(ids).size,50);
    await page.reload();await page.locator('[data-act=resume]').click();
    assert.deepEqual((await saved()).qs.map(x=>x[0]),ids,'Resume preserves the selected set');
    await page.locator('[data-act=grid]').click();await page.locator('[data-act=submit]').click();
    await page.locator('[data-r=rtitle]').waitFor({state:'visible'});
    await page.locator('[data-r=rnotes] > summary').click(); // #706: caveats are folded under "About this score"
    const result=await page.locator('[data-v=results]').innerText();
    assert.match(result,/not an equivalent scaled score/);
    assert.ok(!result.includes('Passing scores differ by state'));
    assert.ok(!result.includes('Official pass mark'));
    await openReview(page);
    assert.ok(await page.locator('.cite a').count()>0,'Citations remain in review');
    assert.ok((await page.locator('[data-r=brkcard]').innerText()).includes('F1'));
    // A thin function disables full sets, while shorter practice remains usable.
    await page.evaluate(()=>localStorage.clear());
    await page.route('**/q-series-6.js{,?*}',async route=>{
      const response=await route.fetch(),text=await response.text();
      const start=text.indexOf('concat(')+7,end=text.lastIndexOf(');');
      const qs=JSON.parse(text.slice(start,end)).filter(q=>q.id!=='S6-050');
      await route.fulfill({response,body:'window.QUESTIONS=(window.QUESTIONS||[]).concat('+JSON.stringify(qs)+');'});
    });
    await go();assert.ok(await page.locator('[data-key=count] [data-val=full]').isDisabled());
    await seg('count','10');await seg('mode','exam');await seg('timer','off');
    await page.locator('[data-act=start]').click();run=await saved();
    assert.equal(run.qs.length,10);assert.equal(run.lim,0);
    // Function study pages (issue #437): linked from the hub and Study topics, scoped quiz, sources in the study list.
    await page.unroute('**/q-series-6.js{,?*}');
    await page.goto(origin+'/series-6-practice-test.html');
    assert.equal(await page.locator('.fnlist a').count(),4);
    await page.goto(origin+'/topics.html');
    assert.equal(await page.locator('#series-6 .tlist a').count(),4);
    await page.goto(origin+'/topics/series-6-opening-accounts.html');await page.evaluate(()=>localStorage.clear());await page.reload();
    await page.locator('[data-act=start]').waitFor();
    assert.ok((await page.locator('.study').textContent()).includes('Source:'));
    await page.locator('[data-act=start]').click();await page.locator('[data-v=quiz]').waitFor({state:'visible'});
    assert.match(await page.locator('[data-r=count]').innerText(),/of 8$/);
    run=await saved();assert.ok(run.qs.every(a=>{const n=+a[0].slice(3);return n>=13&&n<=20;}),'F2 page drew from another function');
    // SIE uses numbered sections and its own exam facts; fixture only, never production rows.
    await page.goto(origin+'/sie-practice-test.html');
    await page.locator('[data-act=start]').waitFor();
    const facts=await page.locator('#exam-facts').innerText();
    assert.match(facts,/Not required/);assert.ok(!facts.includes('Sponsorship\nRequired.'));
    assert.match(facts,/75 scored plus 5 unscored/);assert.match(facts,/1 hour 45 minutes/);
    assert.match(await page.locator('#sections').innerText(),/outline sections/);
    await seg('mode','exam');await seg('count','full');await page.locator('[data-act=start]').click();
    run=await saved();assert.equal(run.lim,6300);assert.equal(run.qs.length,75);
    const sectionCounts={};run.qs.forEach(q=>{const n=+q[0].slice(4),s=n<=12?'1':n<=45?'2':n<=68?'3':'4';sectionCounts[s]=(sectionCounts[s]||0)+1;});
    assert.deepEqual(sectionCounts,{'1':12,'2':33,'3':23,'4':7});
    const sieIds=run.qs.map(q=>q[0]);assert.equal(new Set(sieIds).size,75);
    await page.reload();await page.locator('[data-act=resume]').click();
    assert.deepEqual((await saved()).qs.map(q=>q[0]),sieIds);
    await page.locator('[data-act=grid]').click();await page.locator('[data-act=submit]').click();
    await page.locator('[data-r=rtitle]').waitFor({state:'visible'});
    for(const section of ['1','2','3','4'])assert.ok((await page.locator('[data-r=brkcard]').innerText()).includes('SIE / '+section));
    await openReview(page);assert.ok(await page.locator('.cite a').count()>0);
    await page.evaluate(()=>localStorage.clear());
    await page.route('**/q-sie.js{,?*}',async route=>{
      const response=await route.fetch(),text=await response.text();
      const qs=JSON.parse(text.slice(text.indexOf('concat(')+7,text.lastIndexOf(');'))).filter(q=>q.id!=='SIE-075');
      await route.fulfill({response,body:'window.QUESTIONS=(window.QUESTIONS||[]).concat('+JSON.stringify(qs)+');'});
    });
    await page.goto(origin+'/sie-practice-test.html');await page.locator('[data-act=start]').waitFor();
    assert.ok(await page.locator('[data-key=count] [data-val=full]').isDisabled());
    await seg('count','10');await seg('mode','exam');await seg('timer','on');await page.locator('[data-act=start]').click();
    assert.equal((await saved()).lim,840,'10 SIE questions use the labeled proportional allowance');
    await page.unroute('**/q-sie.js{,?*}');
    // All four section routes: phone layout, keyboard start, section-only draws and reload.
    await page.goto(origin+'/sie-practice-test.html');
    const sectionRoutes=await page.locator('.fnlist a').evaluateAll(as=>as.map(a=>a.getAttribute('href')+'.html'));
    assert.equal(sectionRoutes.length,4);
    for(let i=0;i<sectionRoutes.length;i++){
      await page.goto(origin+'/'+sectionRoutes[i]);
      await page.evaluate(()=>localStorage.clear());await page.reload();
      await page.locator('[data-act=start]').waitFor();
      assert.match(await page.locator('h1').innerText(),new RegExp('SIE section '+(i+1)+':'));
      assert.match(await page.locator('.study').textContent(),/Source:/);
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Long section title overflows phone');
      if(await page.locator('[data-key="count"] [data-val="10"]').count())await seg('count','10');
      await page.locator('[data-act=start]').focus();await page.keyboard.press('Enter');
      await page.locator('[data-v=quiz]').waitFor({state:'visible'});
      const scoped=await saved(),bounds=[[1,12],[13,45],[46,68],[69,75]][i];
      assert.ok(scoped.qs.length>0);
      assert.ok(scoped.qs.every(q=>{const n=+q[0].slice(4);return n>=bounds[0]&&n<=bounds[1];}));
      await page.reload();await page.locator('[data-act=resume]').click();
      assert.deepEqual((await saved()).qs,scoped.qs);
      // Numeric sections map to the corresponding shared card and missed-topic link.
      await page.locator('.choice').first().click();
      await page.locator('.explain .ptl-term').waitFor();
      await page.locator('.explain .ptl-term').click();
      assert.equal(await page.locator('.ptl-pop a').getAttribute('href'),'/flashcards/sie#card=FC-SEC-00'+(i+1));
      await page.keyboard.press('Escape');
      // In-page loop (same click handlers, no per-click Playwright waits). Question 1 is already answered.
      assert.equal(await page.evaluate(n=>{for(let j=0;j<n;j++){
        if(j){const c=[...document.querySelectorAll('.choice')].find(b=>b.textContent.includes('Two'));if(!c)return 'no Two choice at '+j;c.click();}
        document.querySelector('[data-act=next]').click();}return 'ok';},scoped.qs.length),'ok');
      await page.locator('[data-r=rcards] a').waitFor();
      assert.equal(await page.locator('[data-r=rcards] a').first().getAttribute('href'),'/flashcards/sie#topic='+(i+1));
      await page.goto(origin+'/flashcards/sie.html#topic='+(i+1));
      await page.locator('.fc-card').waitFor();
      assert.equal((await page.locator('.fc-text').innerText()).trim(),'Fixture section '+(i+1)+' term');
    }
    await page.goto(origin+'/glossary/securities.html');
    await page.locator('input[name="gl-exam"][value="SIE"]').check();
    await page.fill('#gl-q','Fixture section 4');
    assert.equal(await page.locator('.gl-term:not([hidden])').count(),1);
    await page.locator('#gl-tab-topics').click();
    assert.deepEqual(await page.locator('.gl-group:not([hidden]) h3').allTextContents(),['SIE']);
    await page.setViewportSize({width:1280,height:900});
    await page.goto(origin+'/'+sectionRoutes[2]);
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    // Series 7 setup: actual shared engine, temporary bank, full/short clocks and progress portability.
    // Production URLs are extensionless; adapt the plain static fixture server without changing stored routes.
    await page.route('**/series-7-practice-test',async route=>{
      const response=await route.fetch({url:origin+'/series-7-practice-test.html'});
      await route.fulfill({response});
    });
    for(const width of [390,1280]){
      await page.setViewportSize({width,height:900});
      await page.goto(origin+'/series-7-practice-test');
      await page.evaluate(()=>localStorage.clear());await page.reload();
      await page.locator('[data-act=start]').waitFor();
      assert.equal(await page.locator('select[data-key=state]').count(),0);
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
      await seg('mode','exam');await seg('count','full');
      await page.locator('[data-act=start]').focus();await page.keyboard.press('Enter');
      run=await saved();assert.equal(run.lim,13500);assert.equal(run.qs.length,125);
      const s7Counts={};run.qs.forEach(q=>{const n=+q[0].slice(3),k=n<=9?'F1':n<=20?'F2':n<=111?'F3':'F4';s7Counts[k]=(s7Counts[k]||0)+1;});
      assert.deepEqual(s7Counts,{F1:9,F2:11,F3:91,F4:14});
      assert.equal(new Set(run.qs.map(q=>q[0])).size,125);
      await page.reload();await page.locator('[data-act=resume]').click();
      assert.deepEqual((await saved()).qs,run.qs);
      // Export includes the saved S7 run and missed S7 IDs; import restores the same selection.
      await page.evaluate(()=>localStorage.setItem('ptl-missed',JSON.stringify(['S7-001'])));
      await page.goto(origin+'/progress.html');
      const downloadPromise=page.waitForEvent('download');await page.locator('[data-pt-save]').click();
      const download=await downloadPromise,fs=require('node:fs');
      const exported=fs.readFileSync(await download.path(),'utf8'),progress=JSON.parse(exported);
      assert.ok(progress.missed.includes('S7-001'));
      assert.equal(progress.runs['/series-7-practice-test'].qs.length,125);
      await page.evaluate(()=>localStorage.clear());
      await page.locator('[data-pt-file]').setInputFiles({name:'progress.json',mimeType:'application/json',buffer:Buffer.from(exported)});
      await page.waitForFunction(()=>!!localStorage.getItem('ptl-run:/series-7-practice-test'));
      await page.goto(origin+'/series-7-practice-test');await page.locator('[data-act=resume]').click();
      assert.deepEqual((await saved()).qs,run.qs);
      await page.locator('[data-act=grid]').click();await page.locator('[data-act=submit]').click();
      await page.locator('[data-r=rtitle]').waitFor({state:'visible'});
      await page.locator('[data-r=rnotes] > summary').click(); // #706 fold
      assert.match(await page.locator('[data-v=results]').innerText(),/not an equivalent scaled score/);
      assert.match(await page.locator('[data-r=brkcard]').innerText(),/Series 7 \/ F4/);
      await openReview(page);assert.ok(await page.locator('.cite a').count()>0);
    }
    await page.evaluate(()=>localStorage.clear());
    await page.route('**/q-series-7.js{,?*}',async route=>{
      const response=await route.fetch(),text=await response.text();
      const qs=JSON.parse(text.slice(text.indexOf('concat(')+7,text.lastIndexOf(');'))).filter(q=>q.id!=='S7-125');
      await route.fulfill({response,body:'window.QUESTIONS=(window.QUESTIONS||[]).concat('+JSON.stringify(qs)+');'});
    });
    await page.goto(origin+'/series-7-practice-test');await page.locator('[data-act=start]').waitFor();
    assert.ok(await page.locator('[data-key=count] [data-val=full]').isDisabled());
    await seg('count','10');await seg('mode','exam');await seg('timer','on');await page.locator('[data-act=start]').click();
    assert.equal((await saved()).lim,1080);
    await page.unroute('**/q-series-7.js{,?*}');
    // #652: every S7 function uses its own pool, sources, clock and saved run.
    await page.goto(origin+'/series-7-practice-test.html');
    const s7Routes=await page.locator('.fnlist a').evaluateAll(as=>as.map(a=>a.getAttribute('href')+'.html'));
    assert.equal(s7Routes.length,4);
    for(const width of [320,1280]){
      await page.setViewportSize({width,height:900});
      for(let i=0;i<s7Routes.length;i++){
        await page.goto(origin+'/'+s7Routes[i]);
        await page.evaluate(()=>localStorage.clear());await page.reload();
        await page.locator('[data-act=start]').waitFor();
        assert.match(await page.locator('h1').innerText(),new RegExp('Series 7 F'+(i+1)+':'));
        assert.match(await page.locator('.study').textContent(),/Source:/);
        assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
        await seg('mode','exam');await seg('timer','on');
        await page.locator('[data-act=start]').focus();await page.keyboard.press('Enter');
        await page.locator('[data-v=quiz]').waitFor({state:'visible'});
        const scoped=await saved(),bounds=[[1,9],[10,20],[21,111],[112,125]][i];
        assert.ok(scoped.qs.length>0);
        assert.ok(scoped.qs.every(q=>{const n=+q[0].slice(3);return n>=bounds[0]&&n<=bounds[1];}));
        assert.equal(scoped.lim,scoped.qs.length*108);
        await page.reload();await page.locator('[data-act=resume]').click();
        assert.deepEqual((await saved()).qs,scoped.qs);
        await page.locator('[data-act=grid]').click();await page.locator('[data-act=submit]').click();
        await page.locator('[data-r=rtitle]').waitFor({state:'visible'});
        await openReview(page);
        assert.ok(await page.locator('.cite a').count()>0);
      }
    }
    // #653: S7 quiz-to-card links reuse stable global IDs after answering.
    await page.setViewportSize({width:390,height:844});
    for(let i=0;i<s7Routes.length;i++){
      await page.goto(origin+'/'+s7Routes[i]);
      await page.evaluate(()=>localStorage.clear());await page.reload();
      await page.locator('[data-act=start]').waitFor();
      if(await page.locator('[data-key=count] [data-val="10"]').count())await seg('count','10');
      await seg('mode','practice');await page.locator('[data-act=start]').click();
      assert.equal(await page.locator('.explain .ptl-term').count(),0,'No card hints before answering');
      await page.locator('.choice').filter({hasText:'Two'}).click();
      await page.locator('.explain .ptl-term').waitFor();
      await page.locator('.explain .ptl-term').click();
      assert.equal(await page.locator('.ptl-pop a').getAttribute('href'),'/flashcards/series-7#card=FC-SEC-00'+(i+1));
      await page.keyboard.press('Escape');
      const run=await saved();
      // In-page loop (same click handlers, no per-click Playwright waits). Question 1 is already answered.
      assert.equal(await page.evaluate(n=>{for(let j=0;j<n;j++){
        if(j){const c=[...document.querySelectorAll('.choice')].find(b=>b.textContent.includes('Two'));if(!c)return 'no Two choice at '+j;c.click();}
        document.querySelector('[data-act=next]').click();}return 'ok';},run.qs.length),'ok');
      await page.locator('[data-r=rcards] a').waitFor();
      assert.equal(await page.locator('[data-r=rcards] a').first().getAttribute('href'),'/flashcards/series-7#topic=f'+(i+1));
      await page.goto(origin+'/flashcards/series-7.html#topic=f'+(i+1));
      await page.locator('.fc-card').waitFor();
      assert.equal((await page.locator('.fc-text').innerText()).trim(),'Fixture section '+(i+1)+' term');
    }
    await page.goto(origin+'/glossary/securities.html');
    await page.locator('input[name="gl-exam"][value="S7"]').check();
    await page.fill('#gl-q','Fixture alias 4');
    assert.equal(await page.locator('.gl-term:not([hidden])').count(),1);
    await page.locator('#gl-tab-topics').focus();await page.keyboard.press('Enter');
    assert.deepEqual(await page.locator('.gl-group:not([hidden]) h3').allTextContents(),['Series 7']);
    await page.goto(origin+'/flashcards/series-7.html');
    await page.evaluate(()=>localStorage.clear());await page.reload();
    await page.locator('[data-act=start]').waitFor();
    await page.locator('[data-act=print-open]').click();
    await page.evaluate(()=>{window.print=()=>{};});
    await page.locator('[data-act=print-go]').click();
    assert.equal(await page.locator('#fc-print .pc-card .pc-term').count(),4);
    await page.evaluate(()=>window.dispatchEvent(new Event('afterprint')));
    await page.locator('[data-act=print-close]').click();
    await page.check('#fc-sh');await page.locator('[data-act=start]').click();
    await page.locator('.fc-card').waitFor();
    const first=await page.locator('.fc-text').innerText();
    await page.keyboard.press('ArrowRight');
    await page.waitForFunction(first=>document.querySelector('.fc-text').textContent!==first,first);
    await page.locator('[data-act=undo]').click();
    assert.equal(await page.locator('.fc-text').innerText(),first);
    // Undo is a button: move focus to the card before testing its Space shortcut.
    await page.locator('.fc-card').focus();
    await page.keyboard.press('Space');
    await page.waitForFunction(()=>/Synthetic section/.test(document.querySelector('.fc-text').textContent));
    assert.match(await page.locator('.fc-text').innerText(),/Synthetic section/);
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    assert.deepEqual(errors,[]);
    console.log('Series 6 browser: weights, 90-minute clock, resume, results, citations, function breakdown, thin pool, untimed practice and function pages passed.');
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});

