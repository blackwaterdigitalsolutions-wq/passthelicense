const {customize}=require('./test_quiz_controls.cjs');
// Issue #704: responsive rails, native keyboard controls, print and live result drills.
const {chromium}=require('playwright'),assert=require('node:assert/strict'),fs=require('node:fs');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['127.0.0.1','localhost'].includes(new URL(origin).hostname));
const evidence=process.env.PTL_TEST_EVIDENCE_DIR;
if(evidence)fs.mkdirSync(evidence,{recursive:true});
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox']});
  try{
    const page=await browser.newPage({viewport:{width:1280,height:800}}),errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    await page.route('**/*',async r=>{
      const url=new URL(r.request().url());if(url.origin!==origin)return r.abort();
      // Mirror Pages' clean-URL mapping when the test server only serves .html files.
      if(r.request().isNavigationRequest()&&!url.pathname.endsWith('/')&&!url.pathname.includes('.')){
        url.pathname+='.html';const response=await r.fetch({url:url.href});return r.fulfill({response});
      }
      return r.continue();
    });
    const go=async path=>{await page.goto(origin+path);await page.locator('[data-act=start]').waitFor();};
    const rail=page.locator('[data-study-rail]');
    const shot=async name=>{if(evidence)await page.screenshot({path:evidence+'/'+name+'-1280.jpg',type:'jpeg',quality:75});};
    const beside=async(main,side)=>{
      const a=await main.boundingBox(),b=await side.boundingBox();
      assert.ok(b.x>=a.x+a.width+20,JSON.stringify({a,b}));
      assert.ok(b.x+b.width<=1280,JSON.stringify(b));
    };
    await go('/states/ohio-life-and-health-practice-exam.html');
    await rail.waitFor({state:'visible'});await beside(page.locator('.study-main'),rail);
    await page.locator('.rail-skip').focus();await page.keyboard.press('Enter');
    await page.waitForURL(url=>url.hash==='#study-shortcuts');
    await page.waitForFunction(()=>document.activeElement===document.querySelector('[data-study-rail]'));
    await page.keyboard.press('Tab');assert.ok(await rail.locator('a').first().evaluate(el=>el===document.activeElement));
    assert.equal(await page.locator('.onpage').count(),1);
    assert.equal(await rail.locator('.onpage').count(),1);
    assert.equal(await rail.locator('.xlink').count(),1);
    // The facts table is not repeated in the rail (issue #935); it stays on the page, once.
    assert.equal(await rail.locator('.rail-facts, dl').count(),0);
    assert.equal(await page.locator('#licensing .facts').count(),1);
    const sources=await rail.locator('.olinks a').count();assert.ok(sources>0);
    await page.evaluate(()=>{window.railNav=document.querySelector('.onpage');window.railSource=document.querySelector('.olinks a');});
    await shot('state');
    await page.evaluate(()=>scrollTo({top:500,behavior:'instant'}));
    assert.ok(Math.abs((await rail.boundingBox()).y-88)<2,'rail sticks below the header');
    await rail.locator('.onpage a').first().focus();
    await page.keyboard.press('Enter');await page.waitForURL(url=>url.hash==='#practice');
    // The same links return to their original parents, with focus preserved.
    await rail.locator('.onpage a').first().focus();
    await page.setViewportSize({width:1079,height:800});await rail.waitFor({state:'hidden'});
    assert.ok(await page.evaluate(()=>window.railNav===document.querySelector('.page-head .onpage')));
    assert.ok(await page.evaluate(()=>window.railSource===document.querySelector('#licensing .olinks a')));
    assert.equal(await page.locator('#licensing .olinks a').count(),sources);
    assert.ok(await page.locator('.onpage a').first().evaluate(el=>el===document.activeElement));
    for(const width of [390,1079,1080,1280]){
      await page.setViewportSize({width,height:800});
      await page.waitForFunction(active=>document.querySelector('[data-study-rail]').hidden!==active,width>=1080);
      assert.equal(await rail.isVisible(),width>=1080);
      assert.equal(await page.locator('.onpage').count(),1);
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'no horizontal overflow at '+width);
    }
    await page.evaluate(()=>addEventListener('beforeprint',()=>{window.sourcesAtPrint=document.querySelectorAll('#licensing .olinks a').length;}));
    await page.pdf({printBackground:true});
    assert.equal(await page.evaluate(()=>window.sourcesAtPrint),sources,'native print restores sources before capture');
    await page.emulateMedia({media:'print'});
    await page.waitForFunction(n=>document.querySelectorAll('#licensing .olinks a').length===n,sources);
    assert.equal(await rail.isVisible(),false);
    await page.emulateMedia({media:'screen'});
    await page.waitForFunction(n=>document.querySelectorAll('[data-study-rail] .olinks a').length===n,sources);
    await rail.waitFor({state:'visible'});
    for(const [name,path] of [['test','/life-health-practice-test.html'],['topic','/topics/life-annuities.html'],['securities','/series-6-practice-test.html']]){
      await go(path);await rail.waitFor({state:'visible'});await beside(page.locator('.study-main'),rail);
      assert.ok(await rail.locator('nav a').count()>0);
      if(name!=='securities'){
        const select=rail.locator('select');await select.selectOption({label:'Ohio'});await select.focus();
        await page.keyboard.press('Tab');assert.ok(await rail.locator('button').evaluate(el=>el===document.activeElement));
        await page.keyboard.press('Enter');await page.waitForURL(/ohio-life-and-health-practice-exam/);
        assert.match(await page.locator('h1').innerText(),/Ohio life and health practice exam/);
        await go(path);await rail.waitFor({state:'visible'});
      }
      await shot(name);
    }
    // Real result table remains in the quiz, so topic drills retain delegated handlers.
    await go('/life-health-practice-test.html');
    await customize(page);
    await page.locator('.seg[data-key=mode] [data-val=exam]').click();
    await page.locator('[data-act=start]').click();await page.locator('[data-v=quiz]').waitFor({state:'visible'});
    await page.locator('[data-act=grid]').click();await page.locator('[data-act=submit]').click();
    await page.locator('[data-v=results]').waitFor({state:'visible'});
    await beside(page.locator('.results-main'),page.locator('.results-rail'));
    assert.equal(await rail.isVisible(),false);
    assert.equal(await page.locator('[data-r=brkcard]').count(),1);await shot('results');
    await page.locator('.results-rail [data-act=drill]').first().click();
    await page.locator('[data-v=quiz]').waitFor({state:'visible'});
    assert.ok((await page.locator('[data-r=count]').innerText()).startsWith('Question 1 of'));
    for(const path of ['/privacy.html','/contact.html','/progress.html']){
      await page.goto(origin+path);const wrap=await page.locator('main > .wrap').boundingBox();
      assert.ok(Math.abs(wrap.x-(1280-wrap.width)/2)<2,'narrow content centered: '+path);
      assert.ok(wrap.width<=736,'narrow page: '+path);
    }
    assert.deepEqual(errors,[]);
  }finally{await browser.close();}
  console.log('Study rails: desktop alignment/sticky, breakpoint restoration, print, keyboard, state routes, result drills and narrow centering passed.');
})().catch(e=>{console.error(e);process.exitCode=1;});
