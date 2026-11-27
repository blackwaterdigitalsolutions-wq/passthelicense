// Issue #472: flashcards and glossary wiring (nav, footer, exams, home, topic pages, progress page).
//   python3 scripts/test_flashcards.py --browser-fixture /tmp/ptl-fc-fixture
//   python3 -m http.server 8767 --bind 127.0.0.1 --directory /tmp/ptl-fc-fixture/site/dist
//   PTL_TEST_ORIGIN=http://127.0.0.1:8767 node scripts/test_flashcards_wiring_browser.cjs
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8767';
assert.ok(['127.0.0.1','localhost'].includes(new URL(origin).hostname));
(async()=>{
  const b=await chromium.launch(),ctx=await b.newContext(),pg=await ctx.newPage();
  const hrefs=async(sel)=>pg.$$eval(sel,a=>a.map(x=>x.getAttribute('href')));
  await pg.goto(origin+'/index.html');
  let h=await hrefs('header a');
  assert.ok(h.some(x=>/flashcards\/?$/.test(x)),'nav has Flashcards: '+h);
  assert.ok(h.some(x=>/glossary\/?$/.test(x)),'nav has Glossary');
  assert.ok((await hrefs('footer a')).some(x=>/glossary\/?$/.test(x)),'footer has Glossary');
  assert.ok((await hrefs('main a, .band a')).some(x=>/flashcards\/?$/.test(x)),'home links flashcards');
  await pg.goto(origin+'/exams.html');
  h=await hrefs('main a');
  assert.ok(h.some(x=>/flashcards\/life-health/.test(x)),'exams page links the live deck');
  assert.ok(!h.some(x=>/flashcards\/series-6/.test(x)),'preview deck is not linked');
  // a topic page with cards links to them
  await pg.goto(origin+'/topics.html');
  const topics=(await hrefs('a')).filter(x=>/topics\/[a-z-]+/.test(x||''));
  let found=0;
  for(const t of [...new Set(topics)]){
    await pg.goto(origin+(t.endsWith('.html')?t:t+'.html'));
    const l=await hrefs('a.btn');
    if(l.some(x=>/flashcards\/life-health.*#topic=/.test(x))){found++;break;} // one is enough; opening every topic page was slow
  }
  assert.ok(found>0,'at least one topic page links its flashcards');
  // progress page: per-deck progress and save / load
  await pg.goto(origin+'/progress.html');
  assert.equal(await pg.isVisible('[data-fc-progress]'),false,'hidden with no marks');
  await pg.evaluate(()=>{localStorage.setItem('ptl-fc-marks:life-health',JSON.stringify({'FC-L-001':'g','FC-L-002':'l','bad id':'g','FC-L-003':'x'}));});
  await pg.reload();
  assert.equal(await pg.isVisible('[data-fc-progress]'),true);
  const txt=await pg.textContent('[data-fc-deck="life-health"]');
  assert.match(txt,/1 of 15 known, 1 still learning/);
  const [dl]=await Promise.all([pg.waitForEvent('download'),pg.click('[data-pt-save]')]);
  const saved=JSON.parse(require('fs').readFileSync(await dl.path(),'utf8'));
  assert.deepEqual(saved.fc,{'life-health':{'FC-L-001':'g','FC-L-002':'l'}},'junk marks are not exported');
  // load on a fresh device: marks added, existing marks kept
  const pg2=await (await b.newContext()).newPage();
  await pg2.goto(origin+'/progress.html');
  await pg2.evaluate(()=>localStorage.setItem('ptl-fc-marks:life-health',JSON.stringify({'FC-L-001':'l'})));
  await pg2.reload();
  await pg2.setInputFiles('[data-pt-file]',{name:'p.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(saved))});
  await pg2.waitForSelector('.pt-status.ok');
  const m=await pg2.evaluate(()=>JSON.parse(localStorage.getItem('ptl-fc-marks:life-health')));
  assert.deepEqual(m,{'FC-L-001':'l','FC-L-002':'l'},'local mark wins, new mark added');
  await b.close();
  console.log('flashcards wiring ok');
})().catch(e=>{console.error(e);process.exit(1)});
