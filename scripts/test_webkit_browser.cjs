// Representative WebKit smoke: mobile setup, quiz selection, and theme rendering.
const {webkit}=require('playwright'),assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
(async()=>{
 const browser=await webkit.launch({headless:true});
 const page=await browser.newPage({viewport:{width:375,height:812},colorScheme:'dark'});
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
 await page.goto(origin+'/life-health-practice-test.html');
 await page.locator('[data-act=start]').click();
 await page.locator('[data-v=quiz]').waitFor({state:'visible'});
 await page.locator('.choice').first().click();
 await page.locator('[data-act=next]').click();
 assert.match(await page.locator('[data-r=count]').innerText(),/Question 2 of/);
 const metrics=await page.evaluate(()=>({width:document.documentElement.scrollWidth,viewport:document.documentElement.clientWidth,theme:document.documentElement.dataset.theme}));
 assert.ok(metrics.width<=metrics.viewport,JSON.stringify(metrics));
 assert.equal(metrics.theme,'dark');
 assert.deepEqual(errors,[]);
 await browser.close();console.log('WebKit mobile quiz and theme smoke passed.');
})().catch(e=>{console.error(e);process.exitCode=1;});
