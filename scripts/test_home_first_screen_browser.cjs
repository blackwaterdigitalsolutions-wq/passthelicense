// Issue #701 (and the home part of #698): the home page lists each exam once in the hero picker and once
// in the exam cards, and the Start button lands on the first screen of a laptop and a phone.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['127.0.0.1','localhost'].includes(new URL(origin).hostname));
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote']});
  const errors=[];
  for(const [w,h] of [[1366,768],[1280,800],[390,844]]){
    const page=await browser.newPage({viewport:{width:w,height:h}});
    page.on('pageerror',e=>errors.push(e.message));
    await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
    await page.goto(origin+'/index.html');
    const bottom=await page.evaluate(()=>document.querySelector('.state-pick .btn.go').getBoundingClientRect().bottom);
    assert.ok(bottom<=h,`Start practicing ends at ${Math.round(bottom)}px on a ${w}x${h} screen`);
    const hero=await page.locator('.hero').textContent();
    assert.doesNotMatch(hero,/Or go straight/);
    assert.doesNotMatch(hero,/More exams on the way/);
    assert.equal(await page.locator('#exams a[href="/exams"]').count(),1,'exam cards end with See all exams');
    if(w<600){
      assert.equal(await page.locator('#exams .exam > p').first().isVisible(),false,'phone exam cards are compact');
      const pick=await page.evaluate(()=>[...document.querySelectorAll('.state-pick .xpick label')].map(l=>Math.round(l.getBoundingClientRect().width)));
      assert.ok(pick.every(x=>x<200),'phone picker is two columns');
    }
    await page.close();
  }
  assert.deepEqual(errors,[]);
  await browser.close();
  console.log('home first screen checks passed');
})().catch(e=>{console.error(e);process.exit(1);});
