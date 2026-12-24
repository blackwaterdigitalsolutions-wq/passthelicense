// Real estate section (#918). Serve the preview build from `python3 scripts/test_re.py --browser-fixture DIR`
// (DIR/site/dist) and set PTL_TEST_ORIGIN. Checks the vendor-aware national exam, a national + state page,
// single state exam pages, New York practice sets, and that no page throws.
const {customize}=require('./test_quiz_controls.cjs');
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8769';
assert.ok(['127.0.0.1','localhost'].includes(new URL(origin).hostname));
(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),args:['--no-sandbox']});
  try{
    const page=await browser.newPage({viewport:{width:390,height:844}}),errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
    const seg=async(k,v)=>(await customize(page),page.locator('.seg[data-key="'+k+'"] [data-val="'+v+'"]').click());
    const saved=()=>page.evaluate(()=>JSON.parse(localStorage.getItem('ptl-run:'+location.pathname)));
    const secs=()=>page.evaluate(()=>{var by={};(window.QUESTIONS||[]).forEach(function(q){by[q.id]=q;});return by;});
    const full=async(path,n)=>{
      await page.goto(origin+path);await page.locator('[data-act=start]').waitFor();
      await seg('mode','exam');await seg('count','full');
      assert.match(await page.locator('[data-r=setup-summary]').innerText(),new RegExp('Full weighted practice set: '+n+' '),path);
      await page.locator('[data-act=start]').click();
      const run=await saved();assert.equal(run.qs.length,n,path);
      assert.equal(new Set(run.qs.map(x=>x[0])).size,n,path+' no repeats');
      return run;
    };
    const tally=(run,by,line)=>{const c={};run.qs.forEach(x=>{const q=by[x[0]];if(!line||q.line===line)c[q.sec]=(c[q.sec]||0)+1;});return c;};

    // National page, no state chosen: Pearson VUE mix.
    await page.goto(origin+'/real-estate-practice-test.html');
    await page.locator('[data-re-picker]').waitFor({state:'visible'});
    assert.equal(await page.locator('[data-re-vendor-label]').innerText(),'Pearson VUE');
    let run=await full('/real-estate-practice-test.html',80),by=await secs();
    let c=tally(run,by);
    assert.equal(c['Real Estate Contracts and Agency'],16);assert.equal(c['Real Estate Math Calculations'],7);
    await page.evaluate(()=>localStorage.clear());

    // Picking a PSI state reloads with ?state= and switches to the PSI outline.
    await page.goto(origin+'/real-estate-practice-test.html');
    await page.locator('[data-re-picker] select').selectOption('OH');
    await page.waitForURL(/state=OH/);
    await page.locator('[data-act=start]').waitFor();
    assert.equal(await page.locator('[data-re-vendor-label]').innerText(),'PSI');
    assert.match(await page.locator('[data-re-note]').innerText(),/Ohio uses PSI/);
    assert.equal(await page.evaluate(()=>localStorage.getItem('ptl-re-state')),'OH');
    run=await full('/real-estate-practice-test.html?state=OH',80);by=await secs();c=tally(run,by);
    assert.equal(c['Contracts'],15);assert.equal(c['Agency'],10);assert.equal(c['Property Management'],2);
    await page.locator('[data-act=grid]').click();await page.locator('[data-act=submit]').click();
    await page.locator('[data-r=rtitle]').waitFor({state:'visible'});
    await page.locator('[data-r=rnotes] > summary').click();
    const result=await page.locator('[data-v=results]').innerText();
    assert.ok(!/FINRA|NASAA/.test(result),'No securities wording on real estate results');
    assert.match(result,/Each state sets its own passing score/);
    await page.evaluate(()=>localStorage.clear());

    // Texas: Pearson national 80 + 40 Texas, Texas topics kept for the breakdown.
    run=await full('/real-estate/texas.html',120);by=await secs();
    assert.equal(Object.values(tally(run,by,'Texas law')).reduce((a,b)=>a+b,0),40);
    assert.equal(Object.values(tally(run,by,'National')).reduce((a,b)=>a+b,0),80);
    assert.equal(tally(run,by,'National')['Real Estate Contracts and Agency'],16);
    await page.evaluate(()=>localStorage.clear());
    // Illinois: PSI national portion of 100 + 40 state.
    run=await full('/real-estate/illinois.html',140);by=await secs();
    c=tally(run,by,'National');assert.equal(c['Contracts'],19);assert.equal(c['Agency'],13);
    await page.evaluate(()=>localStorage.clear());
    // Florida: single state exam of 100, no national file.
    run=await full('/real-estate/florida.html',100);by=await secs();
    assert.ok(run.qs.every(x=>by[x[0]].line==='Florida law'));
    await page.evaluate(()=>localStorage.clear());

    // New York: count not verified, practice sets only.
    await page.goto(origin+'/real-estate/new-york.html');await page.locator('[data-act=start]').waitFor();
    await customize(page);
    assert.equal(await page.locator('.seg[data-key="count"] [data-val="full"]').count(),0);
    await page.locator('[data-act=start]').click();
    assert.equal((await saved()).qs.length,25);

    // Hub and every state page load cleanly.
    await page.goto(origin+'/real-estate.html');
    const links=await page.locator('#states .az a').evaluateAll(a=>a.map(x=>x.getAttribute('href')));
    assert.ok(links.length>=15,'hub lists every state with a page (count grows with each wave, #1011)');
    // #1794: about half its old phone height (15,300px)
    const tall=await page.evaluate(()=>document.documentElement.scrollHeight);
    assert.ok(tall<8500,'hub height on a phone: '+tall);
    for(const l of links){
      await page.goto(origin+l+'.html');
      await page.locator('[data-act=start]').waitFor();
    }
    // Cheat sheets (#1019) print on one Letter page.
    for(const sheet of ['real-estate','real-estate-math']){
      await page.goto(origin+'/cheat-sheets/'+sheet+'.html');
      const buf=await page.pdf({preferCSSPageSize:true});
      assert.equal((buf.toString('latin1').match(/\/Type\s*\/Page(?!s)/g)||[]).length,1,sheet+' prints on one page');
    }
    assert.deepEqual(errors,[],'No page errors');
    console.log('real estate browser checks passed');
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exit(1);});
