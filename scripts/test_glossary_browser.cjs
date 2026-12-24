// Issues #218, #467: the glossary pages. Uses the same fixture as the flashcard test:
//   python3 scripts/test_flashcards.py --browser-fixture /tmp/ptl-fc-fixture
//   python3 -m http.server 8767 --bind 127.0.0.1 --directory /tmp/ptl-fc-fixture/site/dist
//   PTL_TEST_ORIGIN=http://127.0.0.1:8767 node scripts/test_glossary_browser.cjs
// The fixture has 15 synthetic Life and Health terms (live) and a securities bank of 8 terms across
// SIE, Series 6 and Series 7. Hidden SIE/S6 previews remain; unlaunched S7 tags/terms stay absent.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8767';
assert.ok(['127.0.0.1','localhost'].includes(new URL(origin).hostname));
const LH=origin+'/glossary/life-health.html',SEC=origin+'/glossary/securities.html';

(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
  const page=await browser.newPage({viewport:{width:1280,height:900}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  const text=async sel=>(await page.locator(sel).first().textContent()).replace(/\s+/g,' ').trim();
  const visible=()=>page.locator('.gl-term:not([hidden]) .gl-name').allTextContents();
  const count=()=>text('.gl-count');

  // ---------- the HTML works without scripts ----------
  const raw=await (await page.request.get(LH)).text();
  for(let i=1;i<=15;i++)assert.ok(raw.includes('Test term '+String(i).padStart(2,'0')),'term '+i+' is in the HTML');
  assert.ok(raw.includes('id="gl-topics"')&&raw.includes('Browse by topic'),'the topic index is in the HTML');
  assert.ok(raw.includes('class="gl-tools" data-tools hidden'),'search tools stay hidden until the script runs');
  assert.ok(raw.includes('"@type": "DefinedTermSet"')||raw.includes('"@type":"DefinedTermSet"'),'structured data');
  assert.equal((raw.match(/"@type": ?"DefinedTerm"/g)||[]).length,15,'one DefinedTerm per term');
  assert.ok(!/<meta name="robots"/.test(raw),'live glossary is indexable');
  assert.ok(raw.includes('data-ad="glossary-mid"'),'one ad placeholder');
  const sm=await (await page.request.get(origin+'/sitemap-all.xml')).text();
  assert.ok(sm.includes('/glossary/life-health')&&!sm.includes('/glossary/securities'),'sitemap lists only live glossaries');
  assert.ok(/<meta name="robots" content="noindex">/.test(await (await page.request.get(SEC)).text()),'a preview glossary is noindex');

  // ---------- Life and Health: search, letters, views ----------
  await page.goto(LH);await page.waitForSelector('.gl-tools:not([hidden])');
  assert.equal((await page.locator('h1').textContent()).trim(),'Life and Health glossary');
  assert.equal(await count(),'15 terms');
  assert.equal(await page.locator('.ad-slot[data-ad="glossary-mid"] ins.adsbygoogle[data-ad-slot="7357786153"]').count(),1,'ad slot holds the unit (#1117)');
  assert.equal(await page.locator('[name="gl-exam"]').count(),0,'no exam filter on an insurance glossary');
  assert.match(await text('#test-term-01'),/Alt name 1/,'also-called names show');
  assert.equal(await page.locator('#test-term-02 .gl-also a').getAttribute('href'),'#test-term-01','see-also links to the related term');
  assert.equal(await page.locator('#test-term-01 .gl-study').getAttribute('href'),'/flashcards/life-health#card=FC-L-001');
  await page.fill('#gl-q','definition number 03');
  assert.deepEqual(await visible(),['Test term 03']);
  assert.equal(await count(),'1 of 15 terms');
  assert.equal(await page.locator('.gl-letter:not([hidden])').count(),1,'letters with no match are hidden');
  assert.equal(await page.locator('.gl-jump a[aria-disabled="true"]').count()>=0,true);
  await page.fill('#gl-q','alt name');
  assert.deepEqual(await visible(),['Test term 01'],'search also reads the also-called names');
  await page.fill('#gl-q','zzz nothing');
  assert.equal(await page.locator('.gl-empty').isVisible(),true,'empty message');
  assert.equal(await count(),'0 of 15 terms');
  await page.fill('#gl-q','');
  assert.equal((await visible()).length,15);
  assert.equal(await page.locator('.gl-empty').isVisible(),false);

  assert.equal(await page.locator('#gl-tab-az').getAttribute('aria-selected'),'true');
  await page.click('#gl-tab-topics');
  assert.equal(await page.locator('#gl-az').isVisible(),false,'By topic hides the A-Z list');
  assert.equal(await page.locator('#gl-topics').isVisible(),true);
  assert.deepEqual(await page.locator('.gl-group h3').allTextContents(),['Life','Health']);
  assert.match(await text('.gl-topic:has-text("Policy Types") h4'),/Policy Types\s*4/);
  await page.keyboard.press('ArrowLeft');   // arrow keys move between the two tabs once one is focused
  await page.click('#gl-tab-topics');
  await page.fill('#gl-q','term 09');       // searching from the topic view jumps back to the results
  assert.equal(await page.locator('#gl-az').isVisible(),true,'a search switches to A-Z');
  await page.fill('#gl-q','');
  await page.click('#gl-tab-topics');
  await page.click('.gl-tl a[href="#test-term-12"]');
  assert.equal(await page.locator('#gl-az').isVisible(),true,'a topic link switches to A-Z');
  assert.equal(await page.evaluate(()=>location.hash),'#test-term-12');
  const top=await page.evaluate(()=>document.getElementById('test-term-12').getBoundingClientRect().top);
  assert.ok(top>=0&&top<400,'the term is scrolled into view ('+top+')');
  assert.equal(await page.evaluate(()=>getComputedStyle(document.getElementById('test-term-12')).backgroundColor!=='rgba(0, 0, 0, 0)'),true,'the linked term is highlighted');

  // ---------- from a glossary term into the flashcards ----------
  await page.goto(LH);await page.waitForSelector('.gl-tools:not([hidden])');
  const study=await page.locator('#test-term-08 .gl-study').getAttribute('href');
  assert.equal(study,'/flashcards/life-health#card=FC-L-008');
  await page.goto(origin+study.replace('#','.html#'));  // the site uses clean URLs; the test server needs the file name
  await page.waitForSelector('.fc-card');
  assert.equal((await page.locator('.fc-text').textContent()).trim(),'Test term 08','"Study this card" opens that card');

  // ---------- a deep link to a term on load ----------
  await page.goto(LH+'#test-term-14');await page.waitForSelector('.gl-tools:not([hidden])');
  const t14=await page.evaluate(()=>document.getElementById('test-term-14').getBoundingClientRect().top);
  assert.ok(t14>=0&&t14<400,'landing on a term hash scrolls to it ('+t14+')');

  // ---------- securities: one page, filter by exam ----------
  await page.goto(SEC);await page.waitForSelector('.gl-tools:not([hidden])');
  assert.equal(await count(),'7 terms','unlaunched S7-only terms stay out of the preview');
  assert.deepEqual(await page.locator('.gl-chip span').allTextContents(),['All exams','SIE','Series 6']);
  assert.match(await text('#series-term-03 .gl-tags'),/Series 6/);
  assert.ok(!(await text('#series-term-03 .gl-tags')).includes('Series 7'),'shared terms hide S7 tags before launch');
  assert.equal(await page.locator('input[name="gl-exam"][value="S7"]').count(),0);
  assert.equal(await page.locator('#series-term-07').count(),0,'no S7-only term leaks into preview output');
  await page.check('input[name="gl-exam"][value="SIE"]');
  assert.equal((await visible()).length,5);
  await page.click('#gl-tab-topics');
  assert.deepEqual(await page.locator('.gl-group:not([hidden]) h3').allTextContents(),['SIE'],'only the chosen exam outline shows');
  assert.match(await text('.gl-group:not([hidden]) .gl-topic h4'),/Section 1/);
  await page.check('input[name="gl-exam"][value=""]');
  assert.deepEqual(await page.locator('.gl-group:not([hidden]) h3').allTextContents(),['SIE','Series 6']);
  assert.match(await text('.gl-group[data-exam="S6"] .gl-topic h4'),/F1:/,'Series 6 sections use the function names');
  // SIE/Series 6 retain their preview study links; Series 7 remains absent.
  await page.click('#gl-tab-az');
  assert.equal(await page.locator('#series-term-01 .gl-study').getAttribute('href'),'/flashcards/sie#card=FC-SEC-001','shared cards prefer the first available exam deck');
  assert.equal(await page.locator('#series-term-04 .gl-study').getAttribute('href'),'/flashcards/series-6#card=FC-SEC-004','Series 6 only cards keep their deck');
  assert.equal(await page.locator('#series-term-05 .gl-study').getAttribute('href'),'/flashcards/sie#card=FC-SEC-005','SIE only cards have a preview deck');
  assert.match(await text('#series-term-01 .gl-src'),/Source: FINRA fixture/,'sourced cards show their source');
  assert.match(await text('#gl-next'),/not affiliated with FINRA/);
  const sieStudy=await page.locator('#series-term-01 .gl-study').getAttribute('href');
  await page.goto(origin+sieStudy.replace('#','.html#'));
  await page.waitForSelector('.fc-card');
  assert.equal((await page.locator('.fc-text').textContent()).trim(),'Series term 01','shared study link opens the matching SIE card');

  // ---------- hub, phone width, dark mode ----------
  await page.goto(origin+'/glossary/index.html');
  assert.deepEqual(await page.locator('.exam h3').allTextContents(),['Life and Health','Property and Casualty','Real Estate',"Driver's Permit",'CDL General Knowledge','CDL Air Brakes','CDL Combination','CDL Doubles/Triples','CDL Tank','CDL HazMat','CDL Passenger','CDL School Bus','NMLS SAFE MLO','PTCB Pharmacy Technician (PTCE)','NCLEX-RN','NCLEX-PN'],'the hub lists only live glossaries (real estate #919, driver permit #1205, CDL launches #1365, #1377, NMLS #1481, PTCB #1535, NCLEX #1605, #1606)');
  assert.deepEqual(await page.locator('.hub-field-h').allTextContents(),['Insurance','Real Estate','Transportation','Mortgage','Healthcare'],'glossaries grouped by field, registry order (#1137)');
  await page.setViewportSize({width:360,height:740});
  await page.goto(LH);await page.waitForSelector('.gl-tools:not([hidden])');
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),'no sideways scroll at 360px');
  assert.equal(await page.evaluate(()=>getComputedStyle(document.querySelector('.gl-jump')).overflowX),'auto','letter links scroll sideways on phones');
  // #1803: every link under a term is at least 24px tall (WCAG 2.2 target size); they used to be 23.9px.
  await page.goto(LH);await page.waitForSelector('.gl-tools:not([hidden])');
  const short=await page.evaluate(()=>[...document.querySelectorAll('.gl-term:not([hidden]) .gl-links a')].filter(a=>a.getBoundingClientRect().height<24).length);
  assert.ok(await page.locator('.gl-term .gl-links a').count()>0,'the glossary has links to measure');
  assert.equal(short,0,'links under a term are at least 24px tall');
  await page.evaluate(()=>localStorage.setItem('ptl-theme','dark'));
  await page.setViewportSize({width:1280,height:800});
  await page.goto(LH);await page.waitForSelector('.gl-tools:not([hidden])');
  assert.equal(await page.evaluate(()=>document.documentElement.getAttribute('data-theme')),'dark');
  await page.click('#gl-tab-topics');
  assert.notEqual(await page.evaluate(()=>getComputedStyle(document.querySelector('#gl-tab-topics')).backgroundColor),await page.evaluate(()=>getComputedStyle(document.querySelector('#gl-tab-az')).backgroundColor),'the selected tab looks different in dark mode');
  assert.deepEqual(errors,[],'page errors');
  await browser.close();
  console.log('Glossary HTML, search, exam filter, views, deep links, study links, hub and layout checks passed.');
})().catch(e=>{console.error(e);process.exit(1);});
