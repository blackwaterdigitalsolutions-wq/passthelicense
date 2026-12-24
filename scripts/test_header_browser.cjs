// Issue #586: compact shared header, native disclosures and responsive navigation.
// Issue #1414: Exams, Career paths, Study tools, Guides; the theme picker lives in the footer;
// "Back to practice" shows only for a returning visitor.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const costLive=require('../site/content/license_costs.json').live;  // calculator launch switch (#1754)
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['127.0.0.1','localhost'].includes(new URL(origin).hostname));
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote']});
  const page=await browser.newPage({viewport:{width:1280,height:900}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  await page.goto(origin+'/index.html');
  const nav=page.locator('nav.main'),study=nav.locator('.study-nav');
  const studyButton=study.locator('summary');
  assert.deepEqual(await nav.locator(':scope > a:not([hidden])').allTextContents(),['Exams','Career paths','Guides']);
  assert.equal(await studyButton.textContent(),'Study tools');
  assert.deepEqual(await study.locator('a').allTextContents(),['Study topics','Study plan','Flashcards','Glossary','Cheat sheets','Get licensed','Retake rules','Pass rates',...(costLive?['License costs']:[])]);
  assert.equal(await nav.locator('a.cta').isVisible(),false,'no practice button for a new visitor');
  assert.equal(await nav.locator('#theme-choice, .appearance-nav').count(),0,'theme picker is not in the header');
  assert.equal(await page.locator('footer #theme-choice').count(),1,'theme picker is in the footer');
  assert.equal(await nav.getByRole('link',{name:'Home',exact:true}).count(),0);
  assert.equal(await nav.getByRole('link',{name:'About',exact:true}).count(),0);
  assert.equal(await page.locator('footer').getByRole('link',{name:'About',exact:true}).count(),1);
  assert.equal(await study.locator('a').first().isVisible(),false);
  // Native summary opens from the keyboard; Tab reaches its links; Escape returns focus.
  await studyButton.focus();await page.keyboard.press('Enter');
  await page.keyboard.press('Tab');assert.equal(await study.locator('a').first().evaluate(el=>el===document.activeElement),true);
  await page.keyboard.press('Escape');assert.equal(await study.evaluate(el=>el.open),false);
  assert.equal(await studyButton.evaluate(el=>el===document.activeElement),true);
  // Focus leaving a disclosure dismisses it; outside clicks dismiss desktop panels.
  await studyButton.click();await nav.getByRole('link',{name:'Guides',exact:true}).focus();
  await page.waitForFunction(()=>!document.querySelector('.study-nav').open);
  await studyButton.click();await page.locator('h1').click();
  assert.equal(await study.evaluate(el=>el.open),false);
  // The footer theme picker switches the theme.
  await page.locator('footer #theme-choice').selectOption('dark');
  assert.equal(await page.getAttribute('html','data-theme'),'dark');
  await page.locator('footer #theme-choice').selectOption('light');
  // Study tools stays marked on each study destination, including nested pages; Guides marks guide pages.
  for(const route of ['/topics.html','/flashcards/life-health.html','/glossary/securities.html','/get-licensed.html']){
    await page.goto(origin+route);
    assert.equal(await studyButton.evaluate(el=>el.classList.contains('section-current')),true,route);
  }
  const guidesLink=nav.getByRole('link',{name:'Guides',exact:true});
  await page.goto(origin+'/guides/index.html');
  assert.equal(await guidesLink.getAttribute('aria-current'),'page');
  assert.equal(await studyButton.evaluate(el=>el.classList.contains('section-current')),false);
  await page.goto(origin+'/guides/which-securities-exam.html');
  assert.equal(await guidesLink.evaluate(el=>el.classList.contains('section-current')),true);
  // A returning visitor gets "Back to practice", pointed at the last test they opened.
  await page.evaluate(()=>localStorage.setItem('ptl-last-exam',JSON.stringify({path:'/sie-practice-test',name:'SIE practice test'})));
  await page.goto(origin+'/exams.html');
  assert.equal(await nav.locator('a.cta').isVisible(),true);
  assert.equal(await nav.locator('a.cta').getAttribute('href'),'/sie-practice-test');
  // Issue #1430: opening another test page keeps the saved exam; starting a test there takes it over,
  // and the flashcard and cheat sheet pages then point back at that test.
  const last=()=>page.evaluate(()=>JSON.parse(localStorage.getItem('ptl-last-exam')||'null'));
  await page.goto(origin+'/series-57-practice-test.html');await page.locator('[data-act=start]').waitFor();
  assert.equal((await last()).path,'/sie-practice-test','opening a test page does not replace the saved exam');
  await page.locator('[data-act=start]').click();
  assert.equal((await last()).path,'/series-57-practice-test.html','starting a test saves it');
  await page.goto(origin+'/drivers-permit-practice-test.html');
  assert.equal((await last()).path,'/series-57-practice-test.html','browsing another test page keeps the practiced exam');
  for(const route of ['/flashcards/series-57.html','/cheat-sheets/series-57.html']){
    await page.goto(origin+route);
    assert.equal(await nav.locator('a.cta').getAttribute('href'),'/series-57-practice-test.html',route);
    assert.equal(await nav.locator('a.cta').getAttribute('title'),'Series 57 practice test',route);
  }
  await page.evaluate(()=>localStorage.removeItem('ptl-last-exam'));
  await page.goto(origin+'/drivers-permit-practice-test.html');
  assert.equal((await last()).path,'/drivers-permit-practice-test.html','a first test page still fills an empty slot');
  await page.evaluate(()=>localStorage.removeItem('ptl-last-exam'));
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
    for(const toggle of [studyButton]){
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
