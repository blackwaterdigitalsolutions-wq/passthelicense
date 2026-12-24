// Home exam search (audit 2026-12-09): common searches open a page (other names from
// site/content/search_aliases.json, single-part tests, field pages, "<state> <exam>"), anything else goes to
// exams.html?q=, which filters the list or says nothing matched. Also checks the home-top ad slot sits below the
// exam directory, so an ad loading there cannot push the directory down (CLS 0.34 on phones before).
// Build and serve site/dist on localhost:8765, then run with Playwright installed.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname),'Local build only.');
const clean=u=>new URL(u).pathname.replace(/\.html$/,'').replace(/\/(index)?$/,'');
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
  const page=await browser.newPage({viewport:{width:390,height:844}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  async function search(q){
    await page.goto(origin+'/index.html');
    await page.locator('#find-exam').fill(q);
    await Promise.all([page.waitForURL(u=>!u.toString().endsWith('/index.html'),{timeout:5000}),page.locator('#find-exam').press('Enter')]);
    return page.url();
  }
  // the ad slot comes after the directory
  await page.goto(origin+'/index.html');
  assert.equal(await page.evaluate(()=>{const d=document.querySelector('.home-dir'),a=document.querySelector('[data-ad="home-top"]');
    return !!(d&&a&&(d.compareDocumentPosition(a)&Node.DOCUMENT_POSITION_FOLLOWING));}),true,'home-top ad slot sits below the directory');
  const routes=await page.evaluate(()=>JSON.parse(document.querySelector('[data-routes]').getAttribute('data-routes')));
  const expect={'series 7':'/series-7-practice-test','series7':'/series-7-practice-test','Series 7 practice test':'/series-7-practice-test',
    'p&c':'/property-casualty-practice-test','health':'/life-health-practice-test','life insurance':'/life-insurance-practice-test',
    'insurance':'/insurance','securities':'/securities','finra':'/securities','investment adviser':'/series-65-practice-test'};
  if(routes['real-estate']){expect['realtor']='/real-estate';if(routes['real-estate'].states&&routes['real-estate'].states.TX)expect['texas real estate']=routes['real-estate'].states.TX;}
  if(routes['life-health']&&routes['life-health'].states.FL)expect['florida life and health']=routes['life-health'].states.FL;
  const hasDp=await page.locator('#exam-list option[data-href*="drivers-permit"]').count();
  if(hasDp){expect['dmv']='/drivers-permit-practice-test';expect['permit test']='/drivers-permit-practice-test';expect["driver's license"]='/drivers-permit-practice-test';}
  Object.assign(expect,{'hazmat':'/cdl-hazmat-practice-test','tank':'/cdl-tank-practice-test','school bus':'/cdl-school-bus-practice-test',
    'air brakes':'/cdl-air-brakes-practice-test','passenger':'/cdl-passenger-practice-test','doubles triples':'/cdl-doubles-triples-practice-test'});
  for(const [q,want] of Object.entries(expect))assert.equal(clean(await search(q)),want,q);
  // #1827: a state name alone opens that state's exams on the states page; every state's link has a matching row
  for(const [q,id] of [['ohio','ohio'],['New York practice test','new-york'],['west virginia','west-virginia'],['district of columbia','district-of-columbia']]){
    assert.equal(clean(await search(q)),'/states',q);
    assert.equal(await page.evaluate(()=>location.hash),'#'+id,q);
    assert.equal(await page.locator('details.st#'+id).evaluate(el=>el.open),true,q+' is open');
    assert.ok(await page.locator('details.st#'+id+' a').first().isVisible(),q+' shows its exams');
  }
  // no single page: the exam list, filtered or with a no-match note
  assert.equal(clean(await search('xyzzy nonsense')),'/exams');
  await page.goto(origin+'/exams.html?q=xyzzy%20nonsense');
  assert.match(await page.locator('.search-note').innerText(),/No exam matches "xyzzy nonsense"/);
  const all=await page.locator('.xrow:not(.dim):visible').count();
  await page.goto(origin+'/exams.html?q=series%207');
  assert.match(await page.locator('.search-note').innerText(),/1 exam matches "series 7"/);
  assert.equal(await page.locator('.xrow:not(.dim):visible').count(),1);
  await page.locator('.search-note button').click();
  assert.equal(await page.locator('.xrow:not(.dim):visible').count(),all,'Show every exam brings the list back');
  assert.equal(await page.locator('.search-note').count(),0);
  // the query is shown as text, never as markup
  await page.goto(origin+'/exams.html?q='+encodeURIComponent('<img src=x onerror=alert(1)>'));
  assert.equal(await page.locator('.search-note img').count(),0);
  assert.deepEqual(errors,[]);
  await browser.close();
  console.log('Home search routing, exam list filter and home-top ad position passed.');
})().catch(e=>{console.error(e);process.exit(1);});
