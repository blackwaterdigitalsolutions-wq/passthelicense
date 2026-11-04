// Print stylesheet regression on a rendered state study list and results screen.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const openSetup=pg=>pg.evaluate(()=>document.querySelectorAll('details.setup-more:not([open])').forEach(d=>{d.open=true;})); // issue #698: options live under Customize
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
(async()=>{
 const browser=await chromium.launch({headless:true,args:['--no-sandbox']});
 const page=await browser.newPage({viewport:{width:375,height:900}});
 await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
 await page.goto(origin+'/states/california-life-and-health-practice-exam.html');
 await page.emulateMedia({media:'print'});
 assert.ok(await page.locator('.sq').count()>0,'state study questions exist');
 const state=await page.evaluate(()=>{
   const hidden=s=>getComputedStyle(document.querySelector(s)).display==='none';
   const q=document.querySelector('.sq');
   return {header:hidden('header.top'),footer:hidden('footer.site'),ads:hidden('.ad-slot'),
     questions:getComputedStyle(q).display!=='none',breakRule:getComputedStyle(q).breakInside};
 });
 assert.deepEqual([state.header,state.footer,state.ads,state.questions],[true,true,true,true]);
 assert.match(state.breakRule,/avoid/);
 await page.emulateMedia({media:'screen'});
 await page.goto(origin+'/life-health-practice-test.html');
 await openSetup(page);await page.locator('.seg[data-key=mode] [data-val=exam]').click();
 await page.locator('[data-act=start]').click();
 await page.locator('[data-act=grid]').click();await page.locator('[data-act=submit]').click();
 await page.locator('[data-v=results]').waitFor({state:'visible'});
 await page.emulateMedia({media:'print'});
 const result=await page.evaluate(()=>{
   const visible=s=>getComputedStyle(document.querySelector(s)).display!=='none';
   return {results:visible('[data-v=results]'),setup:visible('[data-v=setup]'),
     controls:visible('.results-actions'),ads:visible('[data-ad=results]'),
     review:visible('[data-r=revcard]')};
 });
 assert.deepEqual(result,{results:true,setup:false,controls:false,ads:false,review:true});
 const pdf=await page.pdf({printBackground:true});
 assert.ok(pdf.length>5000,'a printable results document is produced');
 await browser.close();console.log('State study list and results print checks passed.');
})().catch(e=>{console.error(e);process.exitCode=1;});
