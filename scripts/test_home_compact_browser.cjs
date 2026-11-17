// Issue #701: the home page lists each exam once in the picker and once in the cards, with compact rows on phones.
// Build and serve site/dist on localhost:8765, then run with Playwright installed.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname),'Local build only.');
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
  const page=await browser.newPage({viewport:{width:390,height:844}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  await page.goto(origin+'/index.html');await page.locator('#exams').waitFor();
  const text=await page.locator('body').innerText();
  assert.equal(/Or go straight to/i.test(text),false,'the "Or go straight to a practice test" line is gone');
  assert.equal(await page.locator('.hero').getByText(/Coming soon|More exams on the way/i).count(),0,'no coming-soon line in the hero');
  // Once every exam is live (issue #773) there is nothing left to list, and no empty coming-soon heading may remain.
  const soon=await page.locator('#exams .xsoon').count();
  assert.ok(soon>=1||(await page.locator('#exams').getByText(/Coming soon/i).count())===0,'coming-soon exams are listed once under the cards, or the section is gone');
  assert.equal(await page.locator('#exams a[href="/exams"]').count(),1,'the cards section links to the full exam list');
  // every exam in the hero picker is also reachable from the cards
  const picker=await page.locator('.state-pick input[name=exam]').evaluateAll(els=>els.map(el=>el.value));
  assert.ok(picker.length>=2,'picker lists the live exams');
  const cardLinks=await page.locator('#exams .exam:not(.dim) h4 a').evaluateAll(els=>els.map(el=>el.getAttribute('href')));
  assert.equal(cardLinks.length,picker.length,'one card per live exam ('+cardLinks.length+' cards, '+picker.length+' picker options)');
  for(const card of await page.locator('#exams .exam:not(.dim)').all()){
    const box=await card.boundingBox();
    assert.ok(box.height<=110,'phone exam row is compact ('+Math.round(box.height)+'px)');
    assert.equal(await card.locator('.exam-links a').first().innerText(),'Practice test','row keeps its Practice test link first');
    assert.equal(await card.locator('p').first().isVisible(),false,'blurb is not shown in the phone row');
  }
  // desktop keeps the full cards
  await page.setViewportSize({width:1280,height:900});
  assert.equal(await page.locator('#exams .exam:not(.dim) p').first().isVisible(),true,'desktop cards still show their description');
  assert.deepEqual(errors,[]);
  await browser.close();console.log('Home page exam list and phone rows checks passed.');
})().catch(e=>{console.error(e);process.exit(1);});
