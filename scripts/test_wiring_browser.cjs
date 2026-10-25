// Issues #218, #472: where the rest of the site mentions flashcards and the glossary. Two modes:
//   default (the normal build, nothing live): the site says nothing about flashcards or the glossary anywhere
//   PTL_EXPECT_LIVE=1 against the flashcard fixture (Life and Health and Property and Casualty live,
//   Series 6 a hidden preview): the links appear, and only for live exams
// Run: PTL_TEST_ORIGIN=http://127.0.0.1:8767 PTL_EXPECT_LIVE=1 node scripts/test_wiring_browser.cjs
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const LIVE=process.env.PTL_EXPECT_LIVE==='1';
const origin=process.env.PTL_TEST_ORIGIN||(LIVE?'http://127.0.0.1:8767':'http://127.0.0.1:8765');
assert.ok(['127.0.0.1','localhost'].includes(new URL(origin).hostname));
const PAGES=['/index.html','/exams.html','/topics.html','/topics/property-insurance-basics.html','/about.html','/progress.html','/guides/index.html','/life-health-practice-test.html'];

(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
  const page=await browser.newPage({viewport:{width:1280,height:900}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  const hrefs=async(sel)=>page.locator(sel).evaluateAll(els=>els.map(a=>a.getAttribute('href')));
  const links=async re=>(await page.locator('a[href]').evaluateAll(els=>els.map(a=>a.getAttribute('href')))).filter(h=>re.test(h));

  if(!LIVE){
    for(const u of PAGES){
      await page.goto(origin+u);
      assert.deepEqual(await links(/flashcards|glossary/),[],u+': no flashcard or glossary links while nothing is live');
      assert.equal(await page.locator('nav.main a:has-text("Flashcards")').count(),0,u+': no nav item');
    }
    await page.goto(origin+'/progress.html');
    assert.ok(!(await page.locator('[data-progress-tools]').textContent()).includes('flashcards'),'the progress page does not mention flashcards');
    const sm=await (await page.request.get(origin+'/sitemap.xml')).text();
    assert.ok(!/flashcards|glossary/.test(sm),'sitemap lists no flashcard or glossary pages');
    assert.deepEqual(errors,[]);
    await browser.close();
    console.log('Nothing about flashcards or the glossary shows while no exam is live.');
    return;
  }

  // ---------- header and footer on every page ----------
  for(const u of PAGES){
    await page.goto(origin+u);
    assert.deepEqual(await hrefs('nav.main a:has-text("Flashcards")'),['/flashcards/'],u+': nav item');
    const foot=await hrefs('footer.site a');
    assert.ok(foot.includes('/flashcards/')&&foot.includes('/glossary/'),u+': footer links');
  }
  await page.setViewportSize({width:1024,height:800});
  await page.goto(origin+'/index.html');
  const nav=await page.evaluate(()=>{const n=document.querySelector('nav.main'),h=document.querySelector('header.top .wrap');return {navH:n.getBoundingClientRect().height,wrapH:h.getBoundingClientRect().height,over:document.documentElement.scrollWidth>innerWidth};});
  assert.ok(nav.wrapH<90,'the header stays one row at 1024px ('+nav.wrapH+')');
  assert.equal(nav.over,false,'no sideways scroll at 1024px');
  await page.setViewportSize({width:1280,height:900});

  // The flashcards hub is the source of truth for which decks are live; everything else must agree with it.
  await page.goto(origin+'/flashcards/index.html');
  const live=(await hrefs('.exam')).map(h=>h.replace(/^.*\//,'').replace(/\.html$/,''));
  assert.ok(live.includes('life-health'),'the fixture has Life and Health live: '+live);
  assert.ok(!live.includes('series-6'),'Series 6 is a hidden preview in the fixture');
  const glossarySlugs=live.filter(x=>x!=='series-6'&&x!=='sie'&&x!=='series-7');   // insurance decks have a glossary of the same name

  // ---------- exams page: tiles for live exams only ----------
  await page.goto(origin+'/exams.html');
  const tiles=await page.locator('section:has(h2:text("Flashcards and glossary")) .exam').evaluateAll(els=>els.map(a=>[a.getAttribute('href'),a.querySelector('.pill').textContent]));
  assert.deepEqual(tiles,[...live.map(x=>['/flashcards/'+x,'Flashcards']),...glossarySlugs.map(x=>['/glossary/'+x,'Glossary'])],'exactly the live exams, never the preview');
  const levels=await page.locator('h1, h2, h3').evaluateAll(els=>els.map(e=>Number(e.tagName[1])));
  assert.ok(levels.every((x,i)=>i===0||x-levels[i-1]<=1),'heading levels do not skip: '+levels);

  // ---------- home page ----------
  await page.goto(origin+'/index.html');
  assert.deepEqual(await hrefs('.band .note a'),['/topics',...live.map(x=>'/flashcards/'+x),'/glossary/'],'home: study-by-topic links to flashcards and the glossary');

  // ---------- topic pages: link to that topic's flashcards ----------
  await page.goto(origin+'/topics/life-insurance-basics.html');
  assert.deepEqual(await hrefs('.cards-link a'),['/flashcards/life-health#topic=life-insurance-basics']);
  assert.match((await page.locator('.cards-link a').textContent()).replace(/\s+/g,' '),/Flashcards for this topic \d+ cards/);
  await page.goto(origin+'/topics/life-annuities.html');
  assert.equal(await page.locator('.cards-link').count(),0,'a topic with no cards has no link');
  // the link works: it lands in the study tool on that topic
  await page.goto(origin+'/flashcards/life-health.html#topic=life-insurance-basics');
  await page.waitForSelector('.fc-card');
  assert.match((await page.locator('.fc-count').textContent()).replace(/\s+/g,' '),/0 of 6 learned/);

  // ---------- progress page ----------
  await page.goto(origin+'/progress.html');
  assert.match(await page.locator('[data-progress-tools]').textContent(),/the flashcards you have marked/);

  // ---------- search engines ----------
  const sm=await (await page.request.get(origin+'/sitemap.xml')).text();
  for(const u of ['/flashcards/','/glossary/',...live.map(x=>'/flashcards/'+x),...glossarySlugs.map(x=>'/glossary/'+x)])
    assert.ok(sm.includes('<loc>https://passthelicense.com'+u+'</loc>'),u+' is in the sitemap');
  assert.ok(!/flashcards\/series-6|glossary\/securities/.test(sm),'preview pages are not in the sitemap');
  assert.deepEqual(errors,[],'page errors');
  await browser.close();
  console.log('Header, footer, exams page, home page, topic pages, progress page and sitemap wiring checks passed.');
})().catch(e=>{console.error(e);process.exit(1);});
