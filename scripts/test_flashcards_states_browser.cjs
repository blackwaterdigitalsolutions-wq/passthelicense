// Issue #471: state decks on state pages and in the flashcard tool. Same fixture as test_flashcards_browser.cjs:
//   python3 scripts/test_flashcards.py --browser-fixture /tmp/ptl-fc-fixture
//   python3 -m http.server 8767 --bind 127.0.0.1 --directory /tmp/ptl-fc-fixture/site/dist
//   PTL_TEST_ORIGIN=http://127.0.0.1:8767 node scripts/test_flashcards_states_browser.cjs
// The fixture gives Texas 4 and Ohio 2 synthetic Life and Health state cards; Florida has none.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8767';
assert.ok(['127.0.0.1','localhost'].includes(new URL(origin).hostname));
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
  const page=await browser.newPage({viewport:{width:360,height:640}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  const text=async sel=>(await page.locator(sel).first().textContent()).replace(/\s+/g,' ').trim();

  // state page with a deck: terms in the HTML, button, nothing moved
  await page.goto(origin+'/states/texas-life-and-health-practice-exam.html');
  assert.equal(await page.locator('#state-cards').count(),1);
  assert.match(await text('#state-cards h2'),/Key Texas terms/);
  assert.equal(await page.locator('#state-cards dt').count(),4);
  assert.match(await text('#state-cards dd'),/Synthetic TX definition 1/);
  const btn=await page.locator('#state-cards a.btn').getAttribute('href');
  assert.equal(btn,'/flashcards/life-health#state=TX');
  assert.equal(await page.locator('.ad-slot[data-ad="state-mid"]').count(),1);
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true,'no sideways scroll');

  // state without a deck: no section
  await page.goto(origin+'/states/florida-life-and-health-practice-exam.html');
  assert.equal(await page.locator('#state-cards').count(),0,'no empty section');

  // tool: arriving with #state=TX preselects Texas and adds its topics
  await page.goto(origin+'/flashcards/life-health.html');await page.evaluate(()=>localStorage.clear());
  await page.goto(origin+'/flashcards/life-health.html#state=TX');await page.waitForSelector('.fc-picks');
  assert.equal(await page.inputValue('#fc-st'),'TX');
  assert.equal(await text('.fc-pick:has(input[value="all"]) b'),'General + Texas');
  assert.match(await text('.fc-pick:has(input[value="all"]) small'),/19 cards/);
  assert.match(await text('.fc-pick:has(input[value="state"]) small'),/4 cards/);
  assert.ok((await page.locator('.fc-group').allTextContents()).includes('Texas state law'));
  await page.check('input[value="state"]');await page.click('[data-act=start]');await page.waitForSelector('.fc-card');
  assert.match(await text('.fc-text'),/^TX term 1$/);
  await page.keyboard.press('ArrowRight');   // the mark lands when the slide-out ends; wait for it, not a fixed delay (#892)
  await page.waitForFunction(()=>{const c=document.querySelector('.fc-card');return !c||c.getAnimations({subtree:true}).every(a=>a.playState!=='running');},null,{timeout:5000});
  assert.equal(await text('.fc-count'),'1 of 4 learned');

  // switching to Ohio and back keeps Texas progress; marks are not lost
  await page.goto(origin+'/flashcards/life-health.html');await page.waitForSelector('.fc-resume,.fc-picks');
  if(await page.locator('[data-act=discard]').count())await page.click('[data-act=discard]');
  assert.equal(await page.inputValue('#fc-st'),'TX','state choice is remembered');
  // The old state's pick card stays in the DOM until the new state renders, so wait for the text, not just the selector.
  const pickHas=(re)=>page.waitForFunction(src=>new RegExp(src).test((document.querySelector('.fc-pick:has(input[value="state"]) small')||{}).textContent||''),re.source,{timeout:10000});
  await page.selectOption('#fc-st','OH');await page.waitForSelector('.fc-pick:has(input[value="state"])');await pickHas(/2 cards/);
  assert.match(await text('.fc-pick:has(input[value="state"]) small'),/2 cards/);
  assert.match(await text('.fc-pick:has(input[value="all"]) small'),/17 cards/);
  await page.selectOption('#fc-st','TX');await page.waitForSelector('.fc-pick:has(input[value="state"])');await pickHas(/4 cards, 1 learned/);
  assert.match(await text('.fc-pick:has(input[value="state"]) small'),/4 cards, 1 learned/,'Texas mark survived');
  await page.selectOption('#fc-st','');
  assert.equal(await page.locator('input[value="state"]').count(),0);
  assert.equal(await text('.fc-pick:has(input[value="all"]) b'),'All topics');
  assert.deepEqual(errors,[]);
  await browser.close();
  console.log('flashcards state decks: ok');
})().catch(e=>{console.error(e);process.exit(1)});
