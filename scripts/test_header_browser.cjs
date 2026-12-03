// Issue #586: compact shared header, native disclosures and responsive navigation.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['127.0.0.1','localhost'].includes(new URL(origin).hostname));
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote']});
  const page=await browser.newPage({viewport:{width:1280,height:900}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  await page.goto(origin+'/index.html');
  const nav=page.locator('nav.main'),study=nav.locator('.study-nav'),appearance=nav.locator('.appearance-nav');
  const studyButton=study.locator('summary'),appearanceButton=appearance.locator('summary');
  assert.deepEqual(await nav.locator(':scope > a').allTextContents(),['Paths','Exams','States','Practice now']);  // Paths: issue #1066
  assert.deepEqual(await study.locator('a').allTextContents(),['Study topics','Study plan','Flashcards','Glossary','Cheat sheets','Guides','Get licensed','Retake rules']);
  assert.equal(await nav.getByRole('link',{name:'Home',exact:true}).count(),0);
  assert.equal(await nav.getByRole('link',{name:'About',exact:true}).count(),0);
  assert.equal(await page.locator('footer').getByRole('link',{name:'About',exact:true}).count(),1);
  assert.equal(await appearanceButton.getAttribute('aria-label'),'Appearance');
  assert.equal(await study.locator('a').first().isVisible(),false);
  // Native summary opens from the keyboard; Tab reaches its links; Escape returns focus.
  await studyButton.focus();await page.keyboard.press('Enter');
  await page.keyboard.press('Tab');assert.equal(await study.locator('a').first().evaluate(el=>el===document.activeElement),true);
  await page.keyboard.press('Escape');assert.equal(await study.evaluate(el=>el.open),false);
  assert.equal(await studyButton.evaluate(el=>el===document.activeElement),true);
  await studyButton.click();await appearanceButton.click();
  await page.waitForFunction(()=>!document.querySelector('.study-nav').open);
  await page.locator('#theme-choice').selectOption('dark');
  assert.equal(await page.getAttribute('html','data-theme'),'dark');
  await page.locator('#theme-choice').selectOption('light');
  // Focus leaving a disclosure dismisses it; outside clicks dismiss desktop panels.
  await nav.locator('a.cta').focus();
  await page.waitForFunction(()=>!document.querySelector('.appearance-nav').open);
  await studyButton.click();await page.locator('h1').click();
  assert.equal(await study.evaluate(el=>el.open),false);
  // Study stays marked on each study destination, including nested pages.
  for(const route of ['/topics.html','/flashcards/life-health.html','/glossary/securities.html','/guides/index.html']){
    await page.goto(origin+route);
    assert.equal(await studyButton.evaluate(el=>el.classList.contains('section-current')),true,route);
  }
  // Mobile/narrow-tablet menu, nested Escape, breakpoint changes and no overflow.
  for(const width of [320,390,768,1080,1081,1280]){
    await page.setViewportSize({width,height:700});await page.goto(origin+'/index.html');
    const menu=page.locator('.menu-btn');
    if(width<=1080){
      await menu.click();await studyButton.click();
      await study.locator('a').first().focus();await page.keyboard.press('Escape');
      assert.equal(await nav.isVisible(),true);assert.equal(await study.evaluate(el=>el.open),false);
      await page.keyboard.press('Escape');assert.equal(await nav.isVisible(),false);
      assert.equal(await menu.evaluate(el=>el===document.activeElement),true);
      await menu.click();
    }
    for(const toggle of [studyButton,appearanceButton]){
      await toggle.click();
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true,'no horizontal overflow at '+width);
      const panel=await toggle.locator('..').locator('.nav-panel').boundingBox();
      assert.ok(panel.x>=0&&panel.x+panel.width<=width,'panel fits at '+width);
      await page.keyboard.press('Escape');
    }
  }
  await page.setViewportSize({width:390,height:700});
  await page.locator('.menu-btn').click();await studyButton.click();await study.locator('a').first().focus();
  await page.setViewportSize({width:1280,height:900});
  await page.waitForFunction(()=>!document.querySelector('.study-nav').open);
  await page.setViewportSize({width:390,height:700});
  assert.equal(await nav.isVisible(),false);
  assert.equal(await page.locator('.menu-btn').getAttribute('aria-expanded'),'false');
  // Without JS, the mobile links remain available and native Study still works.
  const plain=await browser.newContext({javaScriptEnabled:false,viewport:{width:320,height:800}});
  await plain.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  const nojs=await plain.newPage();await nojs.goto(origin+'/index.html');
  assert.equal(await nojs.locator('nav.main').isVisible(),true);
  await nojs.locator('.study-nav > summary').click();
  assert.equal(await nojs.locator('.study-nav a').first().isVisible(),true);
  assert.equal(await nojs.locator('.logo').getAttribute('href'),'/');
  assert.deepEqual(errors,[]);
  await browser.close();console.log('Compact header, keyboard, responsive, theme and no-JS navigation passed.');
})().catch(e=>{console.error(e);process.exit(1);});
