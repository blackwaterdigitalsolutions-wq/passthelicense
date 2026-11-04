// Exercise the real published Texas batch, not injected applicability fixtures.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const openSetup=pg=>pg.evaluate(()=>document.querySelectorAll('details.setup-more:not([open])').forEach(d=>{d.open=true;})); // issue #698: options live under Customize
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:375,height:900}}),errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  const expected={
    Life:['TX-001','TX-002','TX-005','TX-007','TX-008','TX-022','TX-023'],
    Health:['TX-001','TX-002','TX-016','TX-018','TX-019','TX-020','TX-022','TX-023','TX-024','TX-025'],
    Property:['PC-TX-001','PC-TX-002','PC-TX-011','PC-TX-013','PC-TX-014'],
    Casualty:['PC-TX-001','PC-TX-002','PC-TX-004','PC-TX-006','PC-TX-007','PC-TX-008']
  };
  const seg=async(k,v)=>{await openSetup(page);return page.locator('.seg[data-key="'+k+'"] [data-val="'+v+'"]').click();};
  const ids=()=>page.evaluate(()=>JSON.parse(localStorage.getItem('ptl-run:'+location.pathname)).qs.map(q=>q[0]).sort());
  const submit=async()=>{await page.locator('[data-act=grid]').click();await page.locator('[data-act=submit]').click();await page.locator('[data-v=results]').waitFor({state:'visible'});};
  for(const [line,want] of Object.entries(expected)){
    const family=['Life','Health'].includes(line)?'life-and-health':'property-and-casualty';
    await page.goto(origin+'/states/texas-'+family+'-practice-exam.html');
    await page.evaluate(()=>localStorage.clear());await page.reload();
    await page.locator('[data-act=start]').waitFor();
    await seg('line',line);await seg('content','state');await seg('count','all');await seg('mode','exam');await seg('timer','off');
    assert.match(await page.locator('[data-r=setup-summary]').innerText(),new RegExp('This set: '+want.length+' questions'));
    await page.locator('[data-act=start]').click();assert.deepEqual(await ids(),want);
    await submit();
    assert.equal(await page.locator('[data-r=review] > li').count(),want.length,'review includes exactly the eligible set');
    const drill=page.locator('[data-act=drill]').first();
    const section=await drill.getAttribute('data-sec');
    const drillIds=await page.evaluate(d=>window.QUESTIONS.filter(q=>d.want.includes(q.id)&&q.sec===d.section).map(q=>q.id).sort(),{want,section});
    await drill.click();assert.deepEqual(await ids(),drillIds,'drill keeps the same line applicability');
    await page.locator('[data-act=quit]').click();
    await seg('line',line);await seg('content','state');
    await page.locator('[data-act=saved]').click();
    assert.deepEqual(await ids(),want,'saved-miss practice uses the same eligible set');
  }
  assert.deepEqual(errors,[]);await browser.close();
  console.log('Texas published coverage: setup, started set, review, drills and saved misses agree for all four lines.');
})().catch(e=>{console.error(e);process.exit(1);});
