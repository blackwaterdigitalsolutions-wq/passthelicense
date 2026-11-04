// Issue #707: inner page heads are a full-bleed band in light and dark, with no sideways scroll.
// Build and serve site/dist on localhost:8765, then run with Playwright installed.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname),'Local build only.');
const topic=fs.readdirSync(__dirname+'/../site/dist/topics').find(f=>f.endsWith('.html')&&f!=='index.html');
const pages=['/states/ohio-life-and-health-practice-exam.html','/topics/'+topic,'/exams.html','/privacy.html','/contact.html'];
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
  const page=await browser.newPage();
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  for(const width of [1280,390]){
    await page.setViewportSize({width,height:800});
    for(const theme of ['light','dark']){
      for(const url of pages){
        await page.goto(origin+url);
        await page.evaluate(t=>document.documentElement.setAttribute('data-theme',t),theme);
        const info=await page.evaluate(()=>{
          const h=document.querySelector('.page-head'),cs=getComputedStyle(h);
          return {bg:cs.backgroundColor,shadow:cs.boxShadow,clip:cs.clipPath,sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth};
        });
        const label=width+'px '+theme+' '+url;
        assert.notEqual(info.bg,'rgba(0, 0, 0, 0)',label+': head has a tint');
        assert.match(info.shadow,/\d+px/,label+': tint extends past the wrap');
        assert.match(info.clip,/inset/,label+': band is clipped to its own height');
        assert.ok(info.sw<=info.cw,label+': no sideways scroll ('+info.sw+' > '+info.cw+')');
      }
    }
  }
  // the tint differs between themes and the print sheet drops it
  await page.setViewportSize({width:1280,height:800});
  await page.goto(origin+pages[0]);
  await page.evaluate(()=>document.documentElement.setAttribute('data-theme','light'));
  const light=await page.locator('.page-head').evaluate(el=>getComputedStyle(el).backgroundColor);
  await page.evaluate(()=>document.documentElement.setAttribute('data-theme','dark'));
  const dark=await page.locator('.page-head').evaluate(el=>getComputedStyle(el).backgroundColor);
  assert.notEqual(light,dark,'light and dark tints differ');
  await page.emulateMedia({media:'print'});
  assert.equal(await page.locator('.page-head').evaluate(el=>getComputedStyle(el).boxShadow),'none','print drops the band');
  assert.deepEqual(errors,[]);
  await browser.close();console.log('Page head band checks passed.');
})().catch(e=>{console.error(e);process.exit(1);});
