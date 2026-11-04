const {chromium}=require('playwright'),assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--single-process','--no-zygote']});
 const page=await browser.newPage();
 await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
 for(const width of [320,390,1280]){
  await page.setViewportSize({width,height:844});await page.goto(origin+'/');
  const labels=page.locator('.state-pick .xpick label');
  for(let i=0;i<await labels.count();i++){
   const label=labels.nth(i),caption=(await label.locator('small').innerText()).trim();
   assert.ok(caption);
   const name=await label.locator('input').ariaSnapshot();
   assert.ok(name.includes(caption),'Radio name includes coverage at '+width+': '+name);
   const box=await label.locator('small').boundingBox();
   assert.ok(width<=600?box.width<=1:box.width>1,'Caption layout at '+width);
  }
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 }
 await browser.close();console.log('Picker captions remain accessible on phones and visible on desktop.');
})().catch(e=>{console.error(e);process.exit(1);});
