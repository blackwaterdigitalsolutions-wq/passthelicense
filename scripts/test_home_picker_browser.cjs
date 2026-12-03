// Home exam picker (issues #612, #621) against the real built site:
//   python3 -m http.server 8765 --bind 127.0.0.1 --directory site/dist
//   node scripts/test_home_picker_browser.cjs
// Securities exams hide the state step and Start opens their test, including when the browser restores the
// checked exam without a change event (Back navigation) and when a radio is set without one.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
const state=p=>p.evaluate(()=>{const f=document.querySelector('[data-state-pick]'),s=f.querySelector('select');
  return {checked:(f.querySelector('[name=exam]:checked')||{}).value,stepHidden:[...f.querySelectorAll('[data-state-step]')].every(e=>e.hidden),
    required:s.required,disabled:s.disabled,note:f.querySelector('[data-pick-note]').textContent};});
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:390,height:844}});
  page.setDefaultTimeout(10000);
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  const routes=await (async()=>{await page.goto(origin+'/');return page.evaluate(()=>JSON.parse(document.querySelector('[data-state-pick]').getAttribute('data-routes')));})();
  for(const viewport of [{width:1280,height:800},{width:390,height:844}]){
    await page.setViewportSize(viewport);await page.goto(origin+'/');
    // Issue #1066: the career path cards fill the first screen and the picker ("Already know your exam?")
    // sits right after them; the header's Practice now link still jumps straight to it.
    assert.ok(await page.locator('.hero-paths').evaluate(el=>el.compareDocumentPosition(document.querySelector('[data-state-pick]'))&Node.DOCUMENT_POSITION_FOLLOWING));
    assert.equal(await page.locator('[data-state-pick]').getAttribute('id'),'start');
    assert.ok(await page.locator('.hero-stats').evaluate(el=>el.compareDocumentPosition(document.querySelector('[data-state-pick]'))&Node.DOCUMENT_POSITION_PRECEDING));
  }
  await page.setViewportSize({width:390,height:844});
  const secs=Object.keys(routes).filter(k=>routes[k].nostate);
  assert.ok(secs.length>=1,'at least one securities exam is in the picker');
  for(const v of secs){
    // a normal pick
    await page.goto(origin+'/');
    await page.locator(`form[data-state-pick] input[value="${v}"]`).click();
    let s=await state(page);
    assert.deepEqual([s.checked,s.stepHidden,s.required,s.disabled],[v,true,false,true],v+': state step hides on pick');
    assert.match(s.note,/no state to pick/);
    await page.locator('form[data-state-pick] [type=submit]').click();
    await page.waitForURL(u=>new URL(u).pathname===routes[v].test);
    // Back: the browser restores the checked exam without a change event (#621)
    await page.goBack();await page.waitForTimeout(400);
    s=await state(page);
    if(s.checked===v){
      assert.deepEqual([s.stepHidden,s.required],[true,false],v+': restored pick keeps the state step hidden');
      await page.locator('form[data-state-pick] [type=submit]').click();
      await page.waitForURL(u=>new URL(u).pathname===routes[v].test);
    }
    // a radio checked with no change event still starts the right test
    await page.goto(origin+'/');
    await page.evaluate(v=>{document.querySelector(`[data-state-pick] [name=exam][value="${v}"]`).checked=true;},v);
    await page.locator('form[data-state-pick] [type=submit]').click();
    await page.waitForURL(u=>new URL(u).pathname===routes[v].test);
  }
  // insurance still needs a state, and a state routes to its page
  await page.goto(origin+'/');
  await page.locator('form[data-state-pick] input[value="life-health"]').click();
  let s=await state(page);
  assert.deepEqual([s.stepHidden,s.required,s.disabled],[false,true,false],'insurance keeps the state step');
  await page.locator('form[data-state-pick] [type=submit]').click();await page.waitForTimeout(300);
  assert.equal(new URL(page.url()).pathname,'/','no state, no navigation');
  await page.selectOption('#hs','TX');
  await page.locator('form[data-state-pick] [type=submit]').click();
  await page.waitForURL(u=>new URL(u).pathname===routes['life-health'].states.TX);
  assert.deepEqual(errors,[]);
  await browser.close();console.log('Home picker: securities no-state route (pick, Back restore, no-event check) and insurance state route passed.');
})().catch(e=>{console.error(e);process.exit(1);});
