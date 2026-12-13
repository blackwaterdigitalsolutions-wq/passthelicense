const {customize}=require('./test_quiz_controls.cjs');
// Issue #694 part 1: CSS cleanup from the 2026-11-03 UI audit.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['127.0.0.1','localhost'].includes(new URL(origin).hostname));
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote']});
  const errors=[];
  const open=async(w,h,path,scheme='light')=>{
    const page=await browser.newPage({viewport:{width:w,height:h},colorScheme:scheme});
    page.on('pageerror',e=>errors.push(e.message));
    await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
    await page.goto(origin+path);return page;
  };
  // Item 4, updated by #1413: section headings are plain (no highlighter stripe) and wrap as ordinary blocks.
  let page=await open(390,844,'/index.html');
  const h2=await page.evaluate(()=>{const section=document.createElement('section');section.className='block';section.style.width='12em';
    const h=document.createElement('h2');h.textContent='A deliberately long section heading that wraps on a phone';section.append(h);document.body.append(section);
    const s=getComputedStyle(h);return {height:h.getBoundingClientRect().height,lineHeight:parseFloat(s.lineHeight)||parseFloat(s.fontSize)*1.2,display:s.display,bg:s.backgroundImage};});
  assert.ok(h2.height>h2.lineHeight*1.5,'the test section heading wraps on a phone');
  assert.equal(h2.display,'block');assert.equal(h2.bg,'none','no highlighter stripe');
  // Item 14: the footer credit is readable text, not an 8px logo.
  assert.equal(await page.locator('footer.site .fine img').count(),0);
  assert.match(await page.locator('footer.site .fine').last().textContent(),/A Blackwater Digital Solutions site\./);
  await page.close();
  // Item 6: exams fill the width on desktop (no empty grid track). Since #1415 the exam list page has one
  // row per exam, so every row spans its field's list.
  page=await open(1280,900,'/exams.html');
  const rows=await page.evaluate(()=>[...document.querySelectorAll('.xlist')].map(l=>{const w=l.clientWidth;
    return [...l.querySelectorAll(':scope > .xrow')].every(r=>Math.abs(r.getBoundingClientRect().width-w)<=2);}));
  assert.ok(rows.length>=2&&rows.every(Boolean),'every exam row spans its list');
  await page.close();
  // Item 9: captioned option buttons stack as one-line rows on phones; the count row stays on one line.
  page=await open(390,844,'/states/ohio-life-and-health-practice-exam.html');
  await page.locator('[data-act=start]').waitFor();
  await customize(page);
  await page.waitForSelector('.seg button');
  const seg=await page.evaluate(()=>{
    const cap=document.querySelector('.seg:has(small) button'),cnt=[...document.querySelectorAll('.seg')].find(s=>!s.querySelector('small'));
    const tops=new Set([...cnt.querySelectorAll('button')].map(b=>Math.round(b.getBoundingClientRect().top)));
    return {capWidth:cap.getBoundingClientRect().width,rowWidth:cap.parentElement.getBoundingClientRect().width,countRows:tops.size};});
  assert.ok(seg.capWidth>seg.rowWidth-2,'captioned option is full width on a phone');
  assert.equal(seg.countRows,1,'question count buttons fit on one row');
  // Item 7: Show answer uses the site +/- marker, not the browser triangle.
  const marker=await page.evaluate(()=>{const s=document.querySelector('.sq details summary');return {list:getComputedStyle(s).listStyleType,before:getComputedStyle(s,'::before').content};});
  assert.equal(marker.list,'none');assert.match(marker.before,/^"\+"( \/ "")?$/,'plus marker, with empty alt text for screen readers (#1624)');
  await page.close();
  // Item 8: the selected flashcard topic uses the site yellow in both themes.
  for(const scheme of ['light','dark']){
    page=await open(1280,900,'/flashcards/life-health.html',scheme);
    await page.waitForSelector('.fc-pick input:checked + .fc-pick-body');
    assert.equal(await page.evaluate(()=>getComputedStyle(document.querySelector('.fc-pick input:checked + .fc-pick-body')).backgroundColor),'rgb(255, 225, 77)',scheme);
    await page.close();
  }
  assert.deepEqual(errors,[]);
  await browser.close();
  console.log('audit 694 CSS checks passed');
})().catch(e=>{console.error(e);process.exit(1);});
