// Question images (#1164). Serve the fixture from `python3 scripts/test_dp.py --browser-fixture DIR`
// (DIR/site/dist) and set PTL_TEST_ORIGIN. The fixture's driver permit bank has one national question with a
// sign image (DP-001). Checks: the image shows above that question only, with its alt text and a fixed box
// (no layout shift), it appears in the answer review, it stays readable in dark mode, and no page throws.
const {customize}=require('./test_quiz_controls.cjs');
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8770';
assert.ok(['127.0.0.1','localhost'].includes(new URL(origin).hostname));
(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),args:['--no-sandbox']});
  try{
    for(const view of [{width:1280,height:900,scheme:'light'},{width:390,height:844,scheme:'dark'}]){
      const page=await browser.newPage({viewport:{width:view.width,height:view.height},colorScheme:view.scheme}),errors=[];
      page.on('pageerror',e=>errors.push(e.message));
      await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
      const path='/states/florida-drivers-permit-practice-exam.html';
      await page.goto(origin+path);
      await page.locator('[data-act=start]').waitFor();
      await customize(page);
      await page.locator('.seg[data-key="mode"] [data-val="practice"]').click();
      await page.locator('.seg[data-key="count"] [data-val="all"]').click();
      await page.locator('[data-act=start]').click();
      const fig=page.locator('[data-quiz] [data-r=img]');
      const run=await page.evaluate(()=>JSON.parse(localStorage.getItem('ptl-run:'+location.pathname)));
      const at=run.qs.findIndex(x=>x[0]==='DP-001');
      assert.ok(at>=0,'image question is in the run');
      let seenHidden=false;
      const answerAndNext=async()=>{  // practice mode: Next unlocks once the question is answered
        await page.locator('[data-quiz] [data-r=choices] .choice').first().click();
        await page.locator('[data-act=next]').click();
      };
      for(let i=0;i<at;i++){
        if(await fig.isHidden())seenHidden=true;
        await answerAndNext();
      }
      if(at>0)assert.ok(seenHidden,'questions without an image show no image box');
      await fig.waitFor({state:'visible'});
      const img=fig.locator('img');
      assert.equal(await img.getAttribute('alt'),'Red eight-sided sign');
      assert.equal(new URL(await img.evaluate(el=>el.src)).pathname,'/assets/q-img/stop-sign.svg');
      await page.waitForFunction(()=>{const el=document.querySelector('[data-quiz] [data-r=img] img');return el&&el.complete&&el.naturalWidth>0;});
      const box=await img.boundingBox();
      const want=view.width<=420?128:160;
      assert.equal(Math.round(box.width),want,'fixed image width');
      assert.equal(Math.round(box.height),want,'fixed image height');
      const bg=await img.evaluate(el=>getComputedStyle(el).backgroundColor);
      assert.equal(bg,'rgb(255, 255, 255)','light backing behind the sign in '+view.scheme+' mode');
      // the image sits above the question text
      const textBox=await page.locator('[data-quiz] [data-r=text]').boundingBox();
      assert.ok(box.y+box.height<=textBox.y+1,'image above the question');
      // moving on hides it again (if there is a next question without an image)
      if(at<run.qs.length-1){
        await answerAndNext();
        assert.ok(await fig.isHidden(),'image box hidden on the next question');
        await page.locator('[data-act=prev]').click();
        await fig.waitFor({state:'visible'});
      }
      // review: finish the run and show all questions
      await page.evaluate(()=>localStorage.removeItem('ptl-run:'+location.pathname));
      await page.goto(origin+path);
      await page.locator('[data-act=start]').waitFor();
      await customize(page);
      await page.locator('.seg[data-key="mode"] [data-val="exam"]').click();
      await page.locator('.seg[data-key="count"] [data-val="all"]').click();
      await page.locator('[data-act=start]').click();
      await page.locator('[data-act=grid]').click();
      await page.locator('[data-act=submit]').click();
      await page.locator('[data-v=results]').waitFor({state:'visible'});
      // #1838: the answers sit behind the second results tab on phones and tablets when a set has two or more topics
      const tab=page.locator('[data-act=review-go]');if(await tab.isVisible())await tab.click();
      const review=page.locator('[data-review="all"]');
      if(await review.count())await review.first().click();
      const rimg=page.locator('.ritem .qimg img');
      await rimg.first().waitFor({state:'attached'});
      assert.equal(await rimg.count(),1,'one image in the review list');
      assert.equal(await rimg.getAttribute('alt'),'Red eight-sided sign');
      assert.deepEqual(errors,[],'no page errors');
      await page.close();
    }
    console.log('question images browser checks passed');
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exit(1);});
