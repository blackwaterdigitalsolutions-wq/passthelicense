// Issue #623: nothing in the header may run past the viewport, down to 240px, and no page may scroll sideways
// at 280px (folded phones) and up, in light and dark. Runs against the real built site:
//   python3 -m http.server 8765 --bind 127.0.0.1 --directory site/dist && node scripts/test_narrow_header_browser.cjs
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
const pages=['/','/exams.html','/topics.html','/states.html','/life-health-practice-test.html','/series-6-practice-test.html','/flashcards/','/flashcards/life-health.html','/glossary/','/states/texas-life-and-health-practice-exam.html'];
(async()=>{
  const browser=await chromium.launch({headless:true,args:['--no-sandbox']});
  const bad=[];
  for(const scheme of ['light','dark'])for(const w of [240,280,320]){
    const page=await browser.newPage({viewport:{width:w,height:700},colorScheme:scheme});
    await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
    for(const u of pages){
      const res=await page.goto(origin+u);assert.equal(res.status(),200,u);
      const r=await page.evaluate(()=>({doc:document.documentElement.scrollWidth-innerWidth,
        hdr:[...document.querySelectorAll('header.top *')].filter(e=>{const b=e.getBoundingClientRect();return b.width>0&&b.right>innerWidth+0.5;}).map(e=>e.className||e.tagName)}));
      if(r.hdr.length)bad.push(`${scheme} ${w} ${u}: header element past the edge ${r.hdr.join(',')}`);
      if(w>=280&&r.doc>0)bad.push(`${scheme} ${w} ${u}: page scrolls sideways by ${r.doc}px`);
    }
    await page.close();
  }
  assert.deepEqual(bad,[]);
  await browser.close();console.log('Narrow screens: header fits from 240px and no sideways scroll from 280px, light and dark.');
})().catch(e=>{console.error(e);process.exitCode=1;});
