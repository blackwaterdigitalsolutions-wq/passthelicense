// Issue #933. Build and serve site/dist; optional PTL_TEST_ORIGIN / PTL_TEST_BROWSER_PATH.
// Starting a test (and Next) lines the quiz up under the sticky header, so the question and all
// four answers are on screen on a phone and a laptop instead of sitting below the page intro.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
const pages=['/life-health-practice-test.html','/states/alabama-life-and-health-practice-exam.html','/series-7-practice-test.html'];
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
  const errors=[];
  const check=async(page,label)=>{
    const m=await page.evaluate(()=>{
      const head=document.querySelector('header.top').getBoundingClientRect().bottom;
      const quiz=document.querySelector('[data-quiz]').getBoundingClientRect().top;
      const text=document.querySelector('[data-r=text]').getBoundingClientRect();
      const nav=[document.querySelector('.qfoot'),document.querySelector('.qnav')].find(n=>n&&getComputedStyle(n).position==='sticky');const navTop=nav?nav.getBoundingClientRect().top:innerHeight;   // #1555: desktop sticks .qfoot
      const ks=[...document.querySelectorAll('[data-k]')].map(k=>k.getBoundingClientRect());
      // All four answers must show whenever the card is short enough to fit at all (a long Series 7
      // calculation question can be taller than a phone screen; then the first answer must still show).
      const room=Math.min(innerHeight,navTop)-quiz,need=ks.at(-1).bottom-quiz;
      return {head,quiz,textTop:text.top,firstBottom:ks[0].bottom,lastBottom:ks.at(-1).bottom,fits:need<=room,limit:Math.min(innerHeight,navTop)};
    });
    assert.ok(m.quiz>=m.head&&m.quiz-m.head<=16,`${label}: quiz sits just under the header (quiz ${m.quiz}, header ${m.head})`);
    assert.ok(m.textTop>=m.head,`${label}: question text clears the header`);
    assert.ok(m.firstBottom<=m.limit,`${label}: first answer is on screen`);
    if(m.fits)assert.ok(m.lastBottom<=m.limit,`${label}: last answer is on screen (${m.lastBottom} > ${m.limit})`);
  };
  // One page, resized: with --single-process a second page or a closed page ends the browser.
  const page=await browser.newPage({viewport:{width:390,height:844}});
  page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  for(const vp of [{width:390,height:844},{width:1366,height:768}]){
    await page.setViewportSize(vp);
    for(const path of pages){
      await page.goto(origin+path);
      await page.locator('[data-act=start]').click();
      await page.locator('[data-k="0"]').waitFor();
      await check(page,`${vp.width} ${path} start`);
      // Answer, read down to the explanation, then Next: the new question comes back to the top.
      await page.locator('[data-k="0"]').click();
      await page.evaluate(()=>window.scrollBy(0,400));
      await page.locator('[data-act=next]').click();
      await page.waitForFunction(()=>/Question 2 of/.test(document.querySelector('[data-quiz]').textContent));
      await check(page,`${vp.width} ${path} next`);
      await page.evaluate(()=>localStorage.clear());
    }
  }
  assert.deepEqual(errors,[]);await browser.close();
  console.log('Quiz start and Next keep the question in view on phone and laptop.');
})().catch(e=>{console.error(e);process.exit(1);});
