const {chromium}=require('playwright'),assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--single-process','--no-zygote']});
 const page=await browser.newPage({viewport:{width:390,height:844}}),errors=[];
 page.on('pageerror',e=>errors.push(e.message));
 await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
 const go=async path=>{await page.goto(origin+path);await page.locator('[data-act=start]').waitFor();};
 const details=page.locator('[data-r=customize]'),summary=details.locator('summary');
 const open=()=>details.evaluate(el=>el.open);
 await go('/life-health-practice-test.html');assert.equal(await open(),false);
 await summary.focus();await page.keyboard.press('Enter');
 await page.waitForFunction(()=>localStorage.getItem('ptl-setup-more')==='1');
 await page.reload();await page.locator('[data-act=start]').waitFor();assert.equal(await open(),true);
 for(const path of ['/states/ohio-life-and-health-practice-exam.html','/topics/life-annuities.html']){
  await go(path);assert.equal(await open(),true,'Preference follows quiz routes');
 }
 await summary.click();await page.waitForFunction(()=>localStorage.getItem('ptl-setup-more')==='0');
 await go('/life-health-practice-test.html');assert.equal(await open(),false);
 await page.locator('[data-act=start]').click();await page.locator('[data-v=quiz]').waitFor({state:'visible'});
 await page.locator('[data-act=quit]').click();assert.equal(await open(),false);
 await page.addInitScript(()=>{
  const get=Storage.prototype.getItem,set=Storage.prototype.setItem;
  Storage.prototype.getItem=function(k){if(k==='ptl-setup-more')throw Error('Storage blocked');return get.call(this,k);};
  Storage.prototype.setItem=function(k,v){if(k==='ptl-setup-more')throw Error('Storage full');return set.call(this,k,v);};
 });
 await go('/life-health-practice-test.html');assert.equal(await open(),false);
 await summary.click();assert.equal(await open(),true);
 await page.locator('.seg[data-key=count] [data-val="10"]').click();
 await page.locator('[data-act=start]').click();await page.locator('[data-v=quiz]').waitFor({state:'visible'});
 assert.match(await page.locator('[data-r=count]').innerText(),/of 10/);
 assert.deepEqual(errors,[]);await browser.close();console.log('Customize preference: keyboard, reload/routes, close and storage failures passed.');
})().catch(e=>{console.error(e);process.exit(1);});
