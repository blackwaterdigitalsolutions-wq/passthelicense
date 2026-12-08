// Issue #1418: a shorter footer. Exams link to each field's page plus All exams and Exams by state; Study matches the
// header's Study tools menu plus Guides; Site keeps About, Contact, Move my progress and Disclaimer. The email signup
// sits under the logo, the legal line keeps privacy, terms and the theme picker, and phone columns fold.
// Build and serve site/dist on localhost:8765, then run with Playwright installed.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname),'Local build only.');
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
  const page=await browser.newPage({viewport:{width:1280,height:900}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  await page.goto(origin+'/about.html');
  const foot=page.locator('footer.site');
  assert.deepEqual(await foot.locator('.fcol > summary').allTextContents(),['Exams','Study','Site']);
  const col=i=>foot.locator('.fcol').nth(i).locator('a').allTextContents();
  const exams=await col(0);
  assert.deepEqual(exams.slice(-2),['All exams','Exams by state']);
  assert.ok(exams.length>=4&&exams.length<=10,'one link per field, not every exam: '+exams.join(', '));
  for(const href of await foot.locator('.fcol').nth(0).locator('a').evaluateAll(as=>as.slice(0,-2).map(a=>a.getAttribute('href'))))
    assert.equal((await page.request.get(origin+href+(href.endsWith('/')||/\.\w+$/.test(href)?'':'.html'))).status(),200,href);
  // Study: the header's Study tools menu plus Guides, in the same order
  const header=await page.locator('nav.main .study-nav .nav-panel a').allTextContents();
  const study=(await col(1)).filter(t=>t!=='Recommended courses');
  assert.deepEqual(study.filter(t=>t!=='Guides'),header,'Study matches the header menu');
  assert.ok(study.includes('Guides'));
  assert.deepEqual(await col(2),['About','Contact','Move my progress','Disclaimer']);
  assert.ok(await foot.locator('a').count()<=35,'footer links: '+await foot.locator('a').count());
  // signup under the logo, legal line and theme picker kept
  assert.equal(await foot.locator('.fintro .fbrand + .newsletter [data-newsletter]').count(),1);
  assert.deepEqual(await foot.locator('.flegal a').allTextContents(),['Privacy policy','Terms of use']);
  assert.equal(await foot.locator('.flegal #theme-choice').count(),1);
  assert.match(await foot.locator('.fine').first().textContent(),/independent study aid/);
  // desktop: signup beside the link columns
  const intro=await foot.locator('.fintro').boundingBox(),cols=await foot.locator('.fcols').boundingBox();
  assert.ok(cols.x>intro.x+intro.width-1&&Math.abs(cols.y-intro.y)<40,'link columns beside the signup');
  // phone: columns fold and open on tap, nothing scrolls sideways
  await page.setViewportSize({width:390,height:844});await page.goto(origin+'/about.html');
  assert.equal(await foot.locator('details.fcol[open]').count(),0,'columns start folded on a phone');
  await foot.locator('.fcol').first().locator('summary').click();
  assert.equal(await foot.locator('.fcol').first().evaluate(el=>el.open),true);
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  assert.deepEqual(errors,[]);
  await browser.close();console.log('Footer columns, signup, legal line and phone folding passed.');
})().catch(e=>{console.error(e);process.exit(1);});
