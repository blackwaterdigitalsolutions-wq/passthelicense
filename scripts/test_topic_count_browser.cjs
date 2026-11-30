const {customize}=require('./test_quiz_controls.cjs');
// Build and serve site/dist locally. CI discovers this browser regression automatically.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:320,height:900}}),errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  for(const size of [6,10,20,25,30]){
    await page.route('**/assets/q-topic-life-annuities.js{,?*}',async route=>{
      const response=await route.fetch();
      await route.fulfill({response,body:(await response.text())+';window.QUESTIONS=Array.from({length:'+size+'},(_,i)=>Object.assign({},window.QUESTIONS[0],{id:"topic-fixture-"+i}));'});
    });
    await page.goto(origin+'/topics/life-annuities.html');
    await page.evaluate(()=>localStorage.clear());await page.reload();
    const count=page.locator('.seg[data-key=count]');
    await customize(page);await count.waitFor();
    for(const n of [10,25])assert.equal(await count.locator('[data-val="'+n+'"]').count(),n<=size?1:0);
    assert.equal(await count.locator('[data-val=all]').getAttribute('aria-pressed'),'true');
    assert.equal(await count.locator('[data-val=all]').innerText(),'All ('+size+')');
    for(const n of [10,25,'all'].filter(n=>n==='all'||n<=size)){
      const button=count.locator('[data-val="'+n+'"]');
      await button.focus();await page.keyboard.press('Enter');
      const expected=n==='all'?size:n;
      assert.match(await page.locator('[data-r=setup-summary]').innerText(),new RegExp('This set: '+expected+' questions'));
      assert.equal(await button.getAttribute('aria-pressed'),'true');
      assert.ok(await page.locator('[data-v=setup]').evaluate(el=>el.scrollWidth<=el.clientWidth),'no phone overflow');
      await page.locator('[data-act=start]').click();
      assert.match(await page.locator('[data-r=count]').innerText(),new RegExp('Question 1 of '+expected+'$'));
      assert.equal(await page.evaluate(()=>JSON.parse(localStorage.getItem('ptl-run:'+location.pathname)).qs.length),expected);
      await page.locator('[data-act=quit]').click();
    }
    await page.unroute('**/assets/q-topic-life-annuities.js{,?*}');
  }
  assert.deepEqual(errors,[]);await browser.close();
  console.log('Topic count browser checks passed: options, keyboard, summary, started/saved count and phone layout.');
})().catch(e=>{console.error(e);process.exit(1);});
