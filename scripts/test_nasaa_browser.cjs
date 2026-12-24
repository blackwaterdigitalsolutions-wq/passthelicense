// Run against scripts/test_nasaa.py --browser-fixture DIR, never production.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
// #1838: the Missed tab shows on phones and tablets when a set has two or more topics; otherwise the answers are already open
const openReview=async p=>{const b=p.locator('[data-act=review-go]');if(await b.isVisible())await b.click();assert.equal(await p.locator('[data-r=revcard]').isVisible(),true);};
const {customize}=require('./test_quiz_controls.cjs');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8768';
assert.ok(['127.0.0.1','localhost'].includes(new URL(origin).hostname));
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),args:['--no-sandbox']});
 try{
  const page=await browser.newPage({viewport:{width:390,height:844}}),errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  const specs=JSON.parse(require('node:fs').readFileSync(require('node:path').join(__dirname,'../site/content/exams.json'))).securities_defs.filter(d=>d.shared_bank);
  const saved=()=>page.evaluate(()=>JSON.parse(localStorage.getItem('ptl-run:'+location.pathname)));
  for(const spec of specs){
   const route='/'+spec.slug+'-practice-test.html';
   await page.goto(origin+route);await page.evaluate(()=>localStorage.clear());await page.reload();
   await page.locator('[data-act=start]').waitFor();
   assert.equal(await page.locator('select[data-key=state]').count(),0);
   assert.match(await page.locator('#exam-facts').innerText(),new RegExp(spec.passing_count+' of '+spec.questions));
   assert.equal(await page.locator('.fnlist a').count(),Object.keys(spec.functions).length);
   const glossaryHref=await page.getByRole('link',{name:'Securities glossary',exact:true}).first().getAttribute('href');
   assert.equal(glossaryHref,'/glossary/securities?exam='+spec.prefix);
   await page.goto(origin+'/glossary/securities.html?exam='+spec.prefix);
   const filter=page.locator('[name=gl-exam][value="'+spec.prefix+'"]');
   assert.ok(await filter.isChecked());
   const sharedTerm=page.locator('.gl-term').filter({has:page.getByRole('link',{name:'NASAA fixture term 1',exact:true})});
   const study=sharedTerm.locator('.gl-study');
   assert.equal(await study.getAttribute('href'),'/flashcards/'+spec.slug+'#card=FC-SEC-90001');
   await page.locator('[name=gl-exam][value="S63"]').check();
   assert.equal(await study.getAttribute('href'),'/flashcards/series-63#card=FC-SEC-90001');
   await page.goto(origin+route);
   await customize(page);
   await page.locator('[data-key=mode] [data-val=exam]').click();
   await page.locator('[data-key=count] [data-val=full]').click();
   await page.locator('[data-act=start]').click();
   let run=await saved();assert.equal(run.qs.length,spec.questions);assert.equal(run.lim,spec.minutes*60);
   const ids=run.qs.map(q=>q[0]);assert.equal(new Set(ids).size,spec.questions);
   const count=await page.evaluate(ids=>{
    const c={};for(const id of ids){const q=window.QUESTIONS.find(q=>q.id===id);c[q.sec]=(c[q.sec]||0)+1;}return c;
   },ids);
   assert.deepEqual(count,Object.fromEntries(Object.entries(spec.functions).map(([s,f])=>[s,f.count])));
   await page.reload();await page.locator('[data-act=resume]').click();assert.deepEqual((await saved()).qs.map(q=>q[0]),ids);
   // Home continuation must recognize IDs tagged for more than one live exam.
   await page.goto(origin+'/');await page.locator('[data-continue] a:not([data-all-progress])').waitFor();
   assert.deepEqual(await page.evaluate(()=>window.PTL_RESUME_INDEX.ids['NASAA-001'][0]),['series-63','series-65','series-66']);
   assert.equal(await page.locator('[data-continue] a:not([data-all-progress])').getAttribute('href'),route);
   await page.locator('[data-continue] a:not([data-all-progress])').click();await page.locator('[data-act=resume]').click();
   // Fixture answers are A. Modify only the temporary saved answers, then resume.
   await page.goto(origin+'/');
   await page.evaluate(({correct,route})=>{
    const key='ptl-run:'+route,d=JSON.parse(localStorage.getItem(key));
    d.qs.forEach((q,i)=>{q[2]=q[1].indexOf(i<correct?0:1);});localStorage.setItem(key,JSON.stringify(d));
   },{correct:spec.passing_count,route});
   await page.goto(origin+route);await page.locator('[data-act=resume]').click();
   await page.locator('[data-act=grid]').click();await page.locator('[data-act=submit]').click();
   await page.locator('[data-r=rtitle]').waitFor({state:'visible'});
   assert.equal(await page.locator('[data-r=rtitle]').innerText(),'Practice threshold met');
   await page.locator('[data-r=rnotes] > summary').click();
   const results=await page.locator('[data-v=results]').innerText();
   assert.match(results,/NASAA requires/);assert.ok(!results.includes('FINRA lists a passing score'));
   assert.match(results,new RegExp(spec.passing_count+' of '+spec.questions+' correct'));
   assert.ok(!results.includes('Official pass mark'));
   assert.equal(await page.locator('[data-r=brk] a').count(),Object.keys(spec.functions).length);
   const history=await page.evaluate(()=>JSON.parse(localStorage.getItem('ptl-history')));
   assert.equal(history.at(-1).exam,spec.slug);assert.deepEqual(history.at(-1).lines,[spec.name]);
   await openReview(page);assert.ok(await page.locator('.cite a').count()>0);
   // Section practice remains scoped to this exam, with proportional timing.
   await page.goto(origin+route);
   const sectionLinks=page.locator('.fnlist a');
   const otherURL=new URL(await sectionLinks.nth(1).getAttribute('href'),page.url());
   if(!otherURL.pathname.endsWith('.html'))otherURL.pathname+='.html';
   const sectionURL=new URL(await sectionLinks.first().getAttribute('href'),page.url());
   if(!sectionURL.pathname.endsWith('.html'))sectionURL.pathname+='.html';
   await page.goto(sectionURL.href);
   await page.locator('[data-act=start]').waitFor();
   const examModeButton=page.locator('[data-key=mode] [data-val=exam]');
   if(!await examModeButton.isVisible()){
    await page.locator('[data-r=customize] > summary').click();
   }
   await examModeButton.waitFor({state:'visible'});
   await examModeButton.click();
   await page.locator('[data-act=start]').click();
   run=await saved();assert.ok(run.qs.length>0);
   assert.equal(run.lim,Math.round(run.qs.length*spec.minutes*60/spec.questions));
   const sectionKey=Object.keys(spec.functions)[0];
   assert.equal(run.history.section,sectionKey);
   assert.equal(await page.locator('.study .cite a').count(),run.qs.length);
   assert.equal(await page.locator('.ad-slot[data-ad=topic-mid] ins.adsbygoogle[data-ad-slot="7357786153"]').count(),1);
   await page.reload();await page.locator('[data-act=resume]').click();
   assert.deepEqual((await saved()).qs,run.qs);
   const sections=await page.evaluate(ids=>[...new Set(ids.map(id=>window.QUESTIONS.find(q=>q.id===id).sec))],run.qs.map(q=>q[0]));
   assert.deepEqual(sections,[sectionKey]);
   await page.locator('[data-act=grid]').click();await page.locator('[data-act=submit]').click();
   await page.locator('[data-r=rtitle]').waitFor({state:'visible'});
   await page.locator('[data-r=rnotes] > summary').click();
   assert.match(await page.locator('[data-r=rscope]').innerText(),new RegExp('Section '+sectionKey+' practice set'));
   assert.doesNotMatch(await page.locator('[data-r=rtarget]').textContent(),/Full practice threshold/);
   const scopedHistory=await page.evaluate(()=>JSON.parse(localStorage.getItem('ptl-history')).at(-1));
   assert.equal(scopedHistory.exam,spec.slug);assert.equal(scopedHistory.section,sectionKey);

   // A valid saved question stamped for one section must not resume on a different section.
   await page.evaluate(({run,wrong})=>{
    localStorage.clear();localStorage.setItem('ptl-run:'+wrong,JSON.stringify({...run,at:Date.now()}));
   },{run,wrong:otherURL.pathname});
   await page.goto(origin+'/');
   await page.waitForFunction(()=>!!window.PTL_RESUME_INDEX);
   assert.equal(await page.locator('[data-continue] a').count(),0);
   await page.goto(otherURL.href);
   await page.locator('[data-r=resume]').waitFor({state:'visible'});
   assert.match(await page.locator('[data-r=resume]').innerText(),/cannot be resumed/);
  }
  // A thin NASAA section disables a full set without borrowing from other exams.
  await page.evaluate(()=>localStorage.clear());
  await page.route('**/q-series-65.js{,?*}',async route=>{
   const response=await route.fetch(),body=await response.text(),start=body.indexOf('concat(')+7;
   const qs=JSON.parse(body.slice(start,body.lastIndexOf(');'))).filter(q=>q.sec!=='IV');
   await route.fulfill({response,body:'window.QUESTIONS='+JSON.stringify(qs)+';'});
  });
  await page.goto(origin+'/series-65-practice-test.html');await page.locator('[data-act=start]').waitFor();await customize(page);
  assert.ok(await page.locator('[data-key=count] [data-val=full]').isDisabled());
  assert.deepEqual(errors,[]);
  console.log('NASAA browser: three weighted exams, timers, resume/home continuation, raw thresholds, history, sources, scoped practice and thin pools passed.');
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exit(1);});
