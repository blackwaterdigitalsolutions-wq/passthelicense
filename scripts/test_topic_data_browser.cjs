// Issue #302. Per-topic question data, deferred quiz scripts, and lazy resume.
// Build site/dist and serve it at localhost:8765 first (same as the other browser tests).
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['127.0.0.1','localhost'].includes(new URL(origin).hostname));
const OWN='/topics/life-annuities.html',OTHER='/topics/life-policy-types.html';
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu']});
  const context=await browser.newContext({viewport:{width:480,height:900}}),page=await context.newPage(),errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  let requests=[];
  page.on('request',r=>{const u=new URL(r.url());if(u.origin===origin&&u.pathname.startsWith('/assets/q-')&&!u.pathname.startsWith('/assets/q-fc-'))requests.push(u.pathname);/* q-fc-* is the flashcard term deck for live exams (#468), not question data */});
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  const go=async path=>{requests=[];await page.goto(origin+path);await page.locator('[data-act=start]').waitFor();};
  const key=()=>page.evaluate(()=>localStorage.getItem('ptl-run:'+location.pathname));

  // 1. Quiz and question scripts are deferred on every page type; nothing else is added inline.
  for(const path of ['/','/topics/life-annuities.html','/life-health-practice-test.html','/life-insurance-practice-test.html',
    '/states/new-york-life-and-health-practice-exam.html','/property-casualty-practice-test.html','/topics.html']){
    const res=await page.goto(origin+path);const html=await res.text();
    const tags=[...html.matchAll(/<script\b[^>]*\bsrc="(\/|\.\.\/)?(?:\.\.\/)*assets\/(?:quiz|q-[^"?]*)\.js(?:\?v=[0-9a-f]+)?"[^>]*>/g)].map(m=>m[0]);
    assert.ok(tags.some(t=>/assets\/quiz\.js/.test(t)),path+' loads quiz.js');
    for(const t of tags)assert.match(t,/\sdefer[\s>]/,path+' script not deferred: '+t);
  }

  // 2. A topic page requests only q-meta.js and its own topic file.
  await go(OWN);
  assert.deepEqual(requests.slice().sort(),['/assets/q-meta.js','/assets/q-topic-life-annuities.js']);
  assert.equal(await page.evaluate(()=>document.querySelectorAll('script[src*="assets/q-"]').length),2);
  const own=await page.evaluate(()=>window.QUESTIONS.map(q=>q.id));
  assert.ok(own.length>1);
  assert.ok(await page.evaluate(()=>window.QUESTIONS.every(q=>q.line==='Life'&&q.sec==='Annuities')),'only this topic loaded');
  assert.equal(await page.evaluate(()=>typeof window.TOPIC_URLS+typeof window.STATES),'objectobject');

  // 3. Home page sample question still works with deferred scripts.
  requests=[];await page.goto(origin+'/');await page.locator('[data-sample]:not([hidden]) .choice').first().waitFor();
  assert.equal(await page.evaluate(()=>!!window.SAMPLE_QUESTIONS&&Object.keys(window.SAMPLE_QUESTIONS).length>0),true);
  await page.locator('[data-sample]:not([hidden]) .choice').first().click();
  await page.locator('[data-sample]:not([hidden]) .explain').waitFor({state:'visible'});
  assert.deepEqual(requests,[],'home page loads no question files');

  // 4. Retry-missed on a topic page, and the topic drill on an exam test page (the drill button needs a
  // multi-topic breakdown, so it only exists there). Answer everything wrong.
  async function answerAllWrong(count){
    // In-page loop (same click handlers, no per-click Playwright waits): this used to take most of a minute.
    const done=await page.evaluate(count=>{
      for(let i=0;i<count;i++){
        const t=document.querySelector('[data-r=text]').innerText,q=window.QUESTIONS.find(x=>x.q===t);
        if(!q)return 'question not found: '+t;
        const k=[...document.querySelectorAll('.choice')].findIndex(b=>b.lastElementChild.textContent!==q.c[q.a]);
        document.querySelector('[data-k="'+k+'"]').click();
        document.querySelector('[data-act=next]').click();
      }
      return 'ok';
    },count);
    assert.equal(done,'ok');
    await page.locator('[data-v=results]').waitFor({state:'visible'});
  }
  await go(OWN);
  await page.locator('[data-act=start]').click();
  await answerAllWrong(own.length);
  assert.deepEqual(requests.slice().sort(),['/assets/q-meta.js','/assets/q-topic-life-annuities.js'],'no extra data for retry');
  await page.locator('[data-act=retry]').click();
  await page.locator('[data-v=quiz]').waitFor({state:'visible'});
  assert.match(await page.locator('[data-r=count]').innerText(),new RegExp('Question 1 of '+own.length));
  await page.evaluate(()=>localStorage.clear());
  await go('/life-health-practice-test.html');
  assert.deepEqual(requests.slice().sort(),['/assets/q-life-health.js','/assets/q-meta.js'],'test page still loads the exam file');
  await page.locator('[data-act=start]').click();
  await answerAllWrong(25);
  await page.locator('[data-act=drill]').first().click();
  await page.locator('[data-v=quiz]').waitFor({state:'visible'});
  assert.match(await page.locator('[data-r=count]').innerText(),/Question 1 of \d+/);
  await page.evaluate(()=>localStorage.clear());

  // 5. Resume a saved run that holds questions from another topic: loads the exam file lazily and completes.
  await go(OTHER);
  await page.locator('[data-act=start]').click();
  const other=await page.evaluate(()=>JSON.parse(localStorage.getItem('ptl-run:'+location.pathname)).qs.slice(0,3));
  await go(OWN);
  await page.locator('[data-act=start]').click();
  const ownRun=await page.evaluate(()=>JSON.parse(localStorage.getItem('ptl-run:'+location.pathname)));
  const ownItems=ownRun.qs.slice(0,2),items=ownItems.concat(other);
  const fixture=qs=>({...ownRun,at:Date.now(),i:0,qs});
  // Navigate away before replacing storage: pagehide saves the active OWN run.
  await page.goto(origin+'/');
  await page.evaluate(d=>localStorage.setItem('ptl-run:/topics/life-annuities.html',JSON.stringify(d)),fixture(items));
  requests=[];await go(OWN);await page.locator('[data-act=resume]').waitFor({state:'visible'});
  assert.ok(requests.includes('/assets/q-life-health.js'),'resume loads the exam file lazily: '+requests);
  assert.match(await page.locator('[data-r=resume]').innerText(),/0 of 5 answered/);
  await page.locator('[data-act=resume]').click();
  assert.match(await page.locator('[data-r=count]').innerText(),/Question 1 of 5/);
  for(let i=0;i<5;i++){await page.locator('[data-k="0"]').click();await page.locator('[data-act=next]').click();}
  await page.locator('[data-v=results]').waitFor({state:'visible'});
  assert.equal(await key(),null,'finished run is cleared');

  // 6. A saved run inside its own topic does not fetch anything extra; a removed question needs recovery.
  await go(OWN);
  await page.evaluate(d=>localStorage.setItem('ptl-run:'+location.pathname,JSON.stringify(d)),fixture(ownItems));
  requests=[];await page.reload();await page.locator('[data-act=resume]').waitFor({state:'visible'});
  assert.deepEqual(requests.slice().sort(),['/assets/q-meta.js','/assets/q-topic-life-annuities.js'],'in-topic resume loads nothing extra');
  await page.evaluate(d=>localStorage.setItem('ptl-run:'+location.pathname,JSON.stringify(d)),
    fixture([['ZZ-999-GONE',[0,1,2,3],null,0,'0000000000000000']]));
  await page.reload();await page.locator('[data-act=discard]').waitFor({state:'visible'});
  assert.ok(await key(),'removed question save stays available for recovery');
  await page.locator('[data-act=discard]').click();assert.equal(await key(),null);

  // 7. If the lazy file cannot load, the saved run is kept and a retry is offered.
  await go(OWN);
  await page.evaluate(d=>localStorage.setItem('ptl-run:'+location.pathname,JSON.stringify(d)),fixture(items));
  await page.route('**/assets/q-life-health.js{,?*}',r=>r.abort());
  await page.reload();await page.locator('[data-act=resume-retry]').waitFor({state:'visible'});
  assert.ok(await key(),'saved run kept after a failed load');
  await page.unroute('**/assets/q-life-health.js{,?*}');
  await page.locator('[data-act=resume-retry]').click();await page.locator('[data-act=resume]').waitFor({state:'visible'});

  // 8. Topic file or q-meta.js fail to load: explicit failure message, no inert Start button, no page error.
  await page.evaluate(()=>localStorage.clear());
  await page.route('**/assets/q-topic-life-annuities.js{,?*}',r=>r.abort());
  await page.goto(origin+OWN);
  await page.locator('[data-quiz] [role=alert]').waitFor();
  assert.match(await page.locator('[data-quiz]').innerText(),/questions could not load/);
  assert.equal(await page.locator('[data-act=start]').count(),0);
  await page.unroute('**/assets/q-topic-life-annuities.js{,?*}');
  await page.route('**/assets/q-meta.js{,?*}',r=>r.abort());
  await page.goto(origin+OWN);
  await page.locator('[data-act=start]').waitFor();
  await page.locator('[data-act=start]').click();
  await page.locator('[data-v=quiz]').waitFor({state:'visible'});
  await page.unroute('**/assets/q-meta.js{,?*}');

  // 9. A slow topic file: the server-rendered loading message stays until the deferred scripts have run,
  // then the quiz mounts normally.
  await page.route('**/assets/q-topic-life-annuities.js{,?*}',async r=>{await new Promise(f=>setTimeout(f,1500));r.continue();});
  const nav=page.goto(origin+OWN,{waitUntil:'commit'});
  await page.locator('[data-quiz] .quiz-loading').waitFor();
  assert.match(await page.locator('[data-quiz]').innerText(),/Loading practice test/);
  await nav;await page.locator('[data-act=start]').waitFor();
  assert.equal(await page.locator('[data-quiz] .quiz-loading').count(),0);
  await page.unroute('**/assets/q-topic-life-annuities.js{,?*}');

  assert.deepEqual(errors,[]);
  await browser.close();
  console.log('topic data browser test passed');
})().catch(e=>{console.error(e);process.exit(1);});
