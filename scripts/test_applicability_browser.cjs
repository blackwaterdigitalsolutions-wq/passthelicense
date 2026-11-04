// Build site/dist, serve localhost:8765, run with Playwright installed.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const openSetup=pg=>pg.evaluate(()=>document.querySelectorAll('details.setup-more:not([open])').forEach(d=>{d.open=true;})); // issue #698: options live under Customize
const fs=require('node:fs'),path=require('node:path');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
  const page=await browser.newPage();const errors=[];page.on('pageerror',e=>errors.push(e.message));
  // P&C has no published state bank yet: append explicitly synthetic state fixtures to its local asset.
  const fixtures=[['PC-CA-901',['Property']],['PC-CA-902',['Casualty']],['PC-CA-903',['Property','Casualty']],['PC-CA-904',[]]].map(([id,lines])=>({id,lines,st:'CA',x:'property-casualty',sec:'Fixture',q:'Synthetic '+id,c:['A','B','C','D'],a:0,e:'Fixture only'}));
  await page.route('**/*',async route=>{
    const u=new URL(route.request().url());
    if(u.origin!==origin)return route.abort();
    if(u.pathname==='/assets/q-property-casualty.js'){
      const response=await route.fetch();return route.fulfill({response,body:await response.text()+'\nwindow.QUESTIONS.push(...'+JSON.stringify(fixtures)+');'});
    }
    return route.continue();
  });
  const root=page.locator('[data-quiz]'),availability=root.locator('[data-r=availability]');
  const seg=async(k,v)=>{await openSetup(page);return root.locator('.seg[data-key="'+k+'"] [data-val="'+v+'"]').click();};
  const go=async url=>{await page.goto(origin+url);await root.locator('[data-act=start]').waitFor();await openSetup(page);};
  const saved=()=>page.evaluate(()=>JSON.parse(localStorage.getItem('ptl-run:'+location.pathname)));
  const ids=async()=> (await saved()).qs.map(q=>q[0]);
  const start=async()=>{await root.locator('[data-act=start]').click();await root.locator('[data-v=quiz]').waitFor({state:'visible'});};
  const submit=async()=>{await root.locator('[data-act=grid]').click();await root.locator('[data-act=submit]').click();await root.locator('[data-v=results]').waitFor({state:'visible'});};
  const state=async code=>{await root.locator('select[data-key=state]').selectOption(code);await page.waitForFunction(()=>!document.querySelector('[data-r=availability]').textContent.includes('Loading'));};
  for(const [line,url,expected] of [
    ['Life','/life-insurance-practice-test.html',['CA-003','CA-011','CA-012','CA-013','CA-014']],
    ['Health','/health-insurance-practice-test.html',['CA-003','CA-025']],
    ['Property','/property-insurance-practice-test.html',['PC-CA-901','PC-CA-903']],
    ['Casualty','/casualty-insurance-practice-test.html',['PC-CA-902','PC-CA-903']]
  ]){
    await go(url);
    const before=await availability.innerText(); // issue #393: no state clause before a state is picked
    assert.match(before,/: \d+ general questions\./);assert.doesNotMatch(before,/eligible state|\b0 eligible/);
    await state('CA');await seg('count','all');
    assert.match(await availability.innerText(),new RegExp(expected.length+' eligible state questions'));
    await start();
    const actual=await ids();assert.deepEqual(actual.filter(id=>id.includes('CA-')).sort(),expected.sort());
    const bad=await page.evaluate(d=>{const qs=Object.fromEntries(window.QUESTIONS.map(q=>[q.id,q]));return d.ids.some(id=>!qs[id].st&&qs[id].line!==d.line);},{ids:actual,line});
    assert.equal(bad,false);
    assert.deepEqual((await saved()).scope,[line]);
  }
  // State page: line filter remains available for state-only mode; counts and actual size agree.
  await go('/states/california-life-and-health-practice-exam.html');await seg('content','state');await seg('line','Life');
  assert.equal(await root.locator('[data-wrap=line]').isVisible(),true);
  assert.match(await root.locator('[data-r=setup-summary]').innerText(),/This set: 5 questions.*Requested 25; only 5 eligible/);
  assert.equal(await root.locator('.seg[data-key=content] [data-val=state] small').innerText(),'5 eligible questions');
  await seg('mode','exam');await start();const original=await saved();
  await page.reload();await root.locator('[data-act=resume]').click();
  const resumed=await saved();assert.deepEqual(resumed.qs,original.qs);assert.deepEqual(resumed.scope,['Life']);assert.equal(resumed.lim,original.lim);
  await submit();
  // Drill uses the original resumed scope, despite setup defaults resetting to both lines.
  await root.locator('[data-act=drill]').first().click();
  assert.deepEqual((await ids()).sort(),['CA-011','CA-012','CA-013','CA-014']);
  assert.deepEqual((await saved()).scope,['Life']);
  // Saved misses use the current line/state/content scope.
  await page.evaluate(()=>localStorage.setItem('ptl-missed',JSON.stringify(['CA-003','CA-011','CA-025','TX-001','L-001','H-001'])));
  await go('/states/california-life-and-health-practice-exam.html');await seg('line','Health');await seg('content','state');
  await root.locator('[data-act=saved]').click();assert.deepEqual((await ids()).sort(),['CA-003','CA-025']);
  // Empty coverage is explicit; mixed remains general-only and state-only cannot start.
  await go('/states/new-york-life-and-health-practice-exam.html');await seg('line','Life');await seg('content','state');
  assert.equal(await root.locator('[data-act=start]').isDisabled(),true);
  assert.match(await availability.innerText(),/State law is unavailable/);
  await seg('content','mix');assert.equal(await root.locator('[data-act=start]').isEnabled(),true);await start();
  assert.ok((await ids()).every(id=>id.startsWith('L-')));
  // Combined state-only retains every published California question, including unclassified rows.
  await go('/states/california-life-and-health-practice-exam.html');await seg('content','state');await seg('count','all');await seg('mode','exam');await start();
  assert.equal((await ids()).length,25);assert.ok((await ids()).includes('CA-025'));
  await submit();const misses=await page.evaluate(()=>JSON.parse(localStorage.getItem('ptl-history')).at(-1));assert.deepEqual(misses.lines,['Life','Health']);
  await root.locator('[data-act=retry]').click();assert.equal((await ids()).length,25);
  // Pre-stamp saves cannot safely relabel answers after question edits.
  await go('/life-insurance-practice-test.html');await state('CA');
  const legacy={v:1,mode:'exam',i:0,el:12000,lim:72,at:Date.now(),qs:[['CA-025',[3,2,1,0],2,1]]};
  await page.evaluate(d=>localStorage.setItem('ptl-run:'+location.pathname,JSON.stringify(d)),legacy);
  await page.reload();await root.locator('[data-act=discard]').waitFor({state:'visible'});
  assert.match(await root.locator('[data-r=resume]').innerText(),/could not be resumed|start over|discard/i);
  assert.deepEqual((await saved()).qs,legacy.qs,'invalid save stays until the learner discards it');
  await root.locator('[data-act=discard]').click();assert.equal(await saved(),null);
  if(process.env.PTL_TEST_EVIDENCE_DIR){
    fs.mkdirSync(process.env.PTL_TEST_EVIDENCE_DIR,{recursive:true});
    await go('/states/california-life-and-health-practice-exam.html');await seg('line','Life');await seg('content','state');
    for(const width of [320,1280]){await page.setViewportSize({width,height:1100});await root.screenshot({path:path.join(process.env.PTL_TEST_EVIDENCE_DIR,'selection-'+width+'.png')});}
  }
  assert.deepEqual(errors,[]);await browser.close();console.log('Applicability browser pools, counts, review, drill, shortages and saved-resume checks passed.');
})().catch(e=>{console.error(e);process.exit(1);});
