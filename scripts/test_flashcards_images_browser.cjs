// Card images (issue #1226), run against the flashcards fixture (one Health card has a sign image):
//   python3 scripts/test_flashcards.py --browser-fixture /tmp/ptl-fc-fixture
//   python3 -m http.server 8767 --bind 127.0.0.1 --directory /tmp/ptl-fc-fixture/site/dist
//   PTL_TEST_ORIGIN=http://127.0.0.1:8767 node scripts/test_flashcards_images_browser.cjs
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8767';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
const ALT='Red eight-sided sign with the word STOP';
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:360,height:640}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  await page.addInitScript(()=>{window.print=()=>{};});
  page.setDefaultTimeout(8000);
  const settle=()=>page.waitForFunction(()=>{const c=document.querySelector('.fc-card');
    return !c||c.getAnimations({subtree:true}).every(a=>a.playState!=='running');},null,{timeout:5000});
  const pic=()=>page.evaluate(()=>{const w=document.querySelector('.fc-img'),i=w&&w.querySelector('img'),r=i&&i.getBoundingClientRect();
    return {shown:!!w&&!w.hidden&&!!r&&r.width>0,src:i&&i.getAttribute('src'),alt:i&&i.getAttribute('alt'),w:r&&Math.round(r.width),h:r&&Math.round(r.height),
      loaded:!!i&&i.complete&&i.naturalWidth>0,bg:i&&getComputedStyle(i).backgroundColor};});
  const study=async(def,theme)=>{
    await page.goto(origin+'/flashcards/life-health.html');
    await page.evaluate(t=>{localStorage.clear();if(t)localStorage.setItem('ptl-theme',t);},theme||'');await page.reload();
    await page.check('input[name="fc-topic"][value="health-plan-types-and-basics"]');
    if(def)await page.check('#fc-def');
    await page.click('[data-act=start]');await page.waitForSelector('.fc-card');
  };

  // term first: the first Health card shows its picture on the front, at a fixed size, and not on the back
  await study(false);
  assert.equal((await page.locator('.fc-text').textContent()).trim(),'Test term 11');
  let p=await pic();
  assert.ok(p.shown,'image shows on the term side');
  assert.equal(p.src,'/assets/q-img/stop-sign.svg');assert.equal(p.alt,ALT);
  assert.ok(p.loaded,'the image file was copied by the build');
  assert.deepEqual([p.w,p.h],[96,96],'fixed size on a phone');
  const fit=await page.evaluate(()=>document.querySelector('.fc-got').getBoundingClientRect().bottom<=innerHeight);
  assert.ok(fit,'card with a picture and both buttons still fit on a 360x640 phone');
  await page.locator('.fc-card').click();await settle();
  assert.equal((await page.locator('.fc-lab').textContent()).trim(),'Definition');
  assert.equal((await pic()).shown,false,'no picture on the definition side');
  // the next card has no image: nothing left over from the last card
  await page.click('[data-act=got]');await settle();
  assert.equal((await page.locator('.fc-text').textContent()).trim(),'Test term 12');
  p=await pic();assert.equal(p.shown,false);assert.equal(p.src,null);

  // definition first: the picture moves with the term to the back of the card
  await study(true);
  assert.equal((await pic()).shown,false,'definition side first, no picture');
  await page.locator('.fc-card').click();await settle();
  assert.ok((await pic()).shown,'picture appears when the term side turns up');

  // dark mode keeps a light plate behind the sign; desktop size is 120px
  await page.setViewportSize({width:1200,height:900});
  await study(false,'dark');
  assert.equal(await page.evaluate(()=>document.documentElement.getAttribute('data-theme')),'dark');
  p=await pic();
  assert.equal(p.bg,'rgb(255, 255, 255)','white plate in dark mode');
  assert.deepEqual([p.w,p.h],[120,120],'fixed size on desktop');

  // print: the picture goes on the card front only
  await page.click('[data-act=back]');await page.waitForSelector('.fc-picks');
  await page.locator('.fc-setup [data-act=print-open]').click();
  await page.locator('[data-act=print-go]').click();
  const pr=await page.evaluate(()=>{const box=document.getElementById('fc-print');
    return {front:box.querySelectorAll('.pc-front .pc-img').length,back:box.querySelectorAll('.pc-back .pc-img').length,
      alt:(box.querySelector('.pc-front .pc-img')||{}).alt};});
  assert.deepEqual(pr,{front:1,back:0,alt:ALT});

  assert.deepEqual(errors,[]);
  await browser.close();
  console.log('flashcard image browser test passed');
})().catch(e=>{console.error(e);process.exit(1);});
