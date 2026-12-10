// Issue #1509: Rollbar reports only from passthelicense.com (production) and Cloudflare previews.
// A page served from a test origin must send nothing, even on an uncaught error; the same file
// served under the live hostname must still report as production.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
const LIVE='https://passthelicense.com';
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--single-process','--no-zygote']});
 const ctx=await browser.newContext(),page=await ctx.newPage(),sent=[];let host='';
 await ctx.route('**/*',async r=>{const u=new URL(r.request().url());
  if(u.hostname==='cdn.rollbar.com')return r.continue();               // the library itself
  if(/rollbar/.test(u.hostname)){sent.push({host,body:r.request().postData()||''});return r.fulfill({status:200,body:'{"err":0}'});}
  if(u.origin===origin)return r.continue();
  if(u.origin===LIVE)return r.fulfill({response:await ctx.request.fetch(origin+u.pathname)}); // local build under the live name
  return r.abort();});
 const run=async(base,label)=>{host=label;
  await page.goto(base+'/about.html');await page.waitForTimeout(800);
  await page.evaluate(()=>setTimeout(()=>{throw new Error('ptl-rollbar-test');},0));
  await page.waitForTimeout(2500);};
 await run(origin,'local');
 assert.equal(sent.filter(s=>s.host==='local').length,0,'nothing reported from a test origin');
 await run(LIVE,'prod');
 const prod=sent.filter(s=>s.host==='prod');
 assert.ok(prod.some(s=>s.body.includes('"environment":"production"')&&s.body.includes('ptl-rollbar-test')),'live hostname reports as production: '+prod.length);
 await browser.close();console.log('Rollbar reports from the live site only, not from test runs.');
})().catch(e=>{console.error(e);process.exit(1);});
