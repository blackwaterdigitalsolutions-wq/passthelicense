// Build first, serve site/dist on localhost:8765, then run this with Playwright installed.
// Optional: PTL_TEST_ORIGIN, PTL_TEST_BROWSER_PATH, PTL_TEST_SCREENSHOT_DIR.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const openSetup=pg=>pg.evaluate(()=>document.querySelectorAll('details.setup-more:not([open])').forEach(d=>{d.open=true;})); // issue #698: options live under Customize
const fs=require('node:fs');
const path=require('node:path');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname),'Run only against a local build.');
const screenshotDir=process.env.PTL_TEST_SCREENSHOT_DIR;
if(screenshotDir)fs.mkdirSync(screenshotDir,{recursive:true});
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
  const page=await browser.newPage({viewport:{width:375,height:812}});
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>r.request().url().startsWith(origin)?r.continue():r.abort());
  const go=async path=>{await page.goto(origin+path);await page.locator('[data-act=start]').waitFor();};
  const seg=async(key,val)=>{await openSetup(page);return page.locator('.seg[data-key="'+key+'"] button[data-val="'+val+'"]').click();};
  const finish=async()=>{await page.locator('[data-act=grid]').click();await page.locator('[data-act=submit]').click();await page.locator('[data-v=results]').waitFor({state:'visible'});return page.evaluate(()=>JSON.parse(localStorage.getItem('ptl-history')).at(-1));};
  await go('/life-health-practice-test.html');
  await seg('mode','exam');await seg('count','10');await seg('line','Life');await seg('timer','off');
  await page.locator('[data-act=start]').click();
  let row=await finish();
  assert.deepEqual(row.lines,['Life']);assert.equal(row.n,10);assert.equal(row.content,'general');assert.equal(row.timed,false);
  // A saved run keeps its original scope despite resetting setup defaults on reload.
  await page.locator('[data-act=again]').click();await seg('timer','on');await page.locator('[data-act=start]').click();
  const original=await page.evaluate(()=>JSON.parse(localStorage.getItem('ptl-run:'+location.pathname)).history);
  await page.reload();await page.locator('[data-act=resume]').click();row=await finish();
  assert.deepEqual(row.lines,original.lines);assert.equal(row.limit,original.limit);
  await page.locator('[data-act=again]').click();await seg('mode','exam');await seg('count','10');
  await seg('line','all');await page.locator('select[data-key=state]').selectOption('TX');await page.locator('[data-act=start]').click();
  row=await finish();assert.equal(row.content,'mixed');assert.equal(row.st,'TX');assert.deepEqual(row.lines,['Life','Health']);
  assert.equal(row.mix.find(x=>x[0]==='state:TX')[1],3);assert.equal(row.mix.reduce((a,x)=>a+x[1],0),10);
  await go('/states/new-york-life-and-health-practice-exam.html');
  await seg('content','state');await seg('mode','exam');await seg('count','10');await seg('timer','off');await page.locator('[data-act=start]').click();
  row=await finish();assert.equal(row.content,'state');assert.deepEqual(row.mix,[['state:NY',10]]);
  await page.locator('[data-act=again]').click();await seg('content','general');await page.locator('[data-act=start]').click();
  row=await finish();assert.equal(row.content,'general');assert.equal(row.st,'');assert.ok(row.mix.every(x=>x[0].startsWith('general:')));
  await go('/property-casualty-practice-test.html');
  await seg('mode','exam');await seg('count','10');await seg('timer','off');
  for(const line of ['Property','Casualty','all']){
    await seg('line',line);await page.locator('[data-act=start]').click();row=await finish();
    assert.deepEqual(row.lines,line==='all'?['Property','Casualty']:[line]);
    if(line!=='all')await page.locator('[data-act=again]').click();
  }
  await go('/life-health-practice-test.html');
  const scopes=await page.evaluate(()=>JSON.parse(localStorage.getItem('ptl-history')));
  const mixed=scopes.find(x=>x.content==='mixed'),life=scopes.find(x=>x.lines.length===1);
  const health={...life,lines:['Health'],mix:[['general:Health',10]]};
  const legacy={d:'2026-10-18',exam:'life-health',st:'NY',pct:94,n:100};
  const pc={d:'2026-10-18',exam:'property-casualty',pct:70,n:25};
  const fixture=[pc,legacy,life,health,{...mixed,pct:80},{...mixed,pct:90}];
  await page.evaluate(rows=>localStorage.setItem('ptl-history',JSON.stringify(rows)),fixture);
  await page.reload();await page.locator('[data-act=start]').waitFor(); // wait for the quiz to finish drawing before reading the history box (#676)
  const box=page.locator('[data-r=hist]');
  assert.ok((await box.innerText()).includes('Average 85% across 2 matching attempts'));
  for(const width of [320,375,768,1280]){
    await page.setViewportSize({width,height:900});
    await box.scrollIntoViewIfNeeded();
    const dimensions=await box.evaluate(el=>({scroll:el.scrollWidth,client:el.clientWidth,rect:el.getBoundingClientRect().toJSON(),viewport:innerWidth}));
    assert.ok(dimensions.scroll<=dimensions.client,JSON.stringify(dimensions));
    assert.ok(dimensions.rect.right<=width+1 && dimensions.rect.left>=-1);
    await page.setViewportSize({width,height:2200});
    await box.scrollIntoViewIfNeeded();
    await page.evaluate(()=>window.scrollBy(0,document.querySelector('[data-r=hist]').getBoundingClientRect().top-100));
    if(screenshotDir)await box.screenshot({path:path.join(screenshotDir,'history-'+width+'.png')});
  }
  await page.setViewportSize({width:375,height:2200});
  await page.emulateMedia({colorScheme:'dark'});
  if(screenshotDir)await box.screenshot({path:path.join(screenshotDir,'history-dark.png')});
  await box.locator('[data-act=clearhist]').focus();await page.keyboard.press('Enter');
  await box.waitFor({state:'hidden'});
  assert.deepEqual(await page.evaluate(()=>JSON.parse(localStorage.getItem('ptl-history'))),[pc]);
  assert.equal(await box.isVisible(),false);
  assert.equal(await page.locator('[data-r=histcard]').isVisible(),false);
  await page.reload();await page.locator('[data-act=start]').waitFor();
  assert.equal(await box.isVisible(),false,'cleared family stays cleared on reload');
  await go('/property-casualty-practice-test.html');
  assert.match(await box.innerText(),/70%/,'other exam history remains visible');
  assert.equal(await box.locator('[data-act=clearhist]').innerText(),'Clear Property and Casualty history');
  await box.locator('[data-act=clearhist]').click();
  assert.equal(await page.evaluate(()=>localStorage.getItem('ptl-history')),null);
  assert.equal(await box.isVisible(),false);
  assert.deepEqual(errors,[]);

  await browser.close();
  console.log('Browser history checks passed.');
})().catch(e=>{console.error(e);process.exit(1);});

