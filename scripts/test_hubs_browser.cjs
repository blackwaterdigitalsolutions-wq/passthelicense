// Issue #1415: hub pages repeat less. /exams lists one row per exam (no "Independent practice for" lead-in),
// the flashcards and glossary hubs show no "Available" badge on live decks, and the Study topics jump links
// reach every exam section on the page, not just insurance.
// Build and serve site/dist on localhost:8765, then run with Playwright installed.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname),'Local build only.');
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
  const page=await browser.newPage({viewport:{width:1280,height:900}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  // /exams: a row per live exam, each with its own Practice test button, inside one list per field
  await page.goto(origin+'/exams.html');
  const rows=page.locator('.xlist .xrow:not(.dim)');
  const n=await rows.count();assert.ok(n>=4,'exam rows: '+n);
  assert.equal(await page.locator('.xlist .xrow:not(.dim) > a.btn').count(),n,'one Practice test button per row');
  assert.equal(await page.locator('.xlist').evaluateAll(els=>els.every(el=>el.closest('.xfield'))),true);
  assert.doesNotMatch(await page.locator('.xlist').first().locator('..').locator('..').innerText(),/Independent practice for/);
  assert.equal(await page.locator('main .exam').count(),0,'no old exam cards on /exams');
  // one row per line on desktop: name, links and button share a row
  const r=await rows.first().evaluate(el=>{const b=el.querySelector(':scope > .btn').getBoundingClientRect(),m=el.querySelector('.xrow-main').getBoundingClientRect();return {b:b.left,m:m.right};});
  assert.ok(r.b>r.m,'button sits to the right of the name on desktop');
  // phone: rows stack and nothing scrolls sideways
  await page.setViewportSize({width:390,height:844});
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'no sideways scroll on a phone');
  await page.setViewportSize({width:1280,height:900});
  // flashcards and glossary hubs: no "Available" badge
  for(const hub of ['/flashcards/index.html','/glossary/index.html']){
    await page.goto(origin+hub);
    assert.ok(await page.locator('main a.exam').count()>=2,hub+' lists decks');
    assert.equal(await page.locator('main .pill',{hasText:/^Available$/}).count(),0,hub+' has no Available badge');
    assert.doesNotMatch(await page.locator('main').innerText(),/Independent practice for/,hub+' drops the shared lead-in');
  }
  // Study topics: the jump links cover every exam section on the page
  await page.goto(origin+'/topics.html');
  const ids=await page.locator('section.exam-sec[id]').evaluateAll(els=>els.map(el=>el.id));
  const jumps=await page.locator('nav.jump a').evaluateAll(els=>els.map(a=>a.getAttribute('href').slice(1)));
  assert.ok(ids.length>=3);assert.deepEqual(jumps,ids,'a jump link for every exam section, in page order');
  assert.deepEqual(errors,[]);
  await browser.close();console.log('Exams rows, hub badges and topics jump links passed.');
})().catch(e=>{console.error(e);process.exit(1);});
