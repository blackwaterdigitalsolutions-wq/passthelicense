// Issues #218, #466: the flashcard study tool. Build the fixture, serve it, then run with Playwright:
//   python3 scripts/test_flashcards.py --browser-fixture /tmp/ptl-fc-fixture
//   python3 -m http.server 8767 --bind 127.0.0.1 --directory /tmp/ptl-fc-fixture/site/dist
//   PTL_TEST_ORIGIN=http://127.0.0.1:8767 node scripts/test_flashcards_browser.cjs
// The fixture has 15 synthetic Life and Health cards (live) and a Series 6 deck left as a hidden preview.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8767';
assert.ok(['127.0.0.1','localhost'].includes(new URL(origin).hostname));
const DECK=origin+'/flashcards/life-health.html';

(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
  const page=await browser.newPage({viewport:{width:360,height:640}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  const text=async sel=>(await page.locator(sel).first().textContent()).replace(/\s+/g,' ').trim();
  const progress=()=>text('.fc-count');
  const face=async()=>({lab:await text('.fc-lab'),txt:await text('.fc-text')});
  const fresh=async()=>{await page.goto(DECK);await page.evaluate(()=>localStorage.clear());await page.reload();await page.waitForSelector('.fc-picks');};
  const start=async(topic,opts={})=>{
    if(topic)await page.check(`input[name="fc-topic"][value="${topic}"]`);
    if(opts.def)await page.check('#fc-def');
    if(opts.sh)await page.check('#fc-sh');
    await page.click('[data-act=start]');await page.waitForSelector('.fc-card');
  };
  // Wait for the card's animations (slide out, flip, undo) to finish instead of a fixed delay: the app
  // records a mark when the slide-out ends, which runs late on a busy CI machine (issue #892).
  const settle=()=>page.waitForFunction(()=>{const c=document.querySelector('.fc-card');
    return !c||c.getAnimations({subtree:true}).every(a=>a.playState!=='running');},null,{timeout:5000});
  const swipe=async dx=>{
    const b=await page.locator('.fc-card').boundingBox(),y=b.y+b.height/2,x=b.x+b.width/2;
    await page.mouse.move(x,y);await page.mouse.down();await page.mouse.move(x+dx/2,y+4,{steps:4});await page.mouse.move(x+dx,y+6,{steps:4});await page.mouse.up();
    await settle();
  };

  // ---------- setup screen ----------
  await fresh();
  assert.equal(await page.locator('input[name="fc-topic"]').count(),4,'all topics plus three topics');
  assert.equal(await text('.fc-pick:has(input[value="all"]) b'),'All topics');
  assert.match(await text('.fc-pick:has(input[value="all"]) small'),/15 cards/);
  // #1837: Start is on the first phone screen, and the picker, the tiles and Start always agree
  const vp=page.viewportSize();
  await page.setViewportSize({width:390,height:664});
  assert.ok(await page.locator('.fc-start').evaluate(b=>b.getBoundingClientRect().bottom<=innerHeight),'Start is on the first screen of a small phone');
  const topicNow=()=>page.evaluate(()=>[document.querySelector('#fc-topic-sel').value,document.querySelector('input[name="fc-topic"]:checked').value,document.querySelector('.fc-start').textContent]);
  assert.deepEqual(await topicNow(),['all','all','Start studying']);
  await page.selectOption('#fc-topic-sel','life-insurance-basics');
  assert.deepEqual(await topicNow(),['life-insurance-basics','life-insurance-basics','Start this topic'],'the picker moves the tiles');
  await page.locator('.fc-pick').last().scrollIntoViewIfNeeded();await page.locator('.fc-pick input').last().click();
  const last=await topicNow();assert.equal(last[0],last[1],'a tile moves the picker');assert.notEqual(last[0],'life-insurance-basics');
  await page.waitForFunction(()=>{const r=document.querySelector('.fc-start').getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight;});  // a tapped tile brings Start back into view
  await page.selectOption('#fc-topic-sel','all');
  await page.setViewportSize(vp);
  assert.deepEqual(await page.locator('.fc-group').allTextContents(),['Life','Health']);
  assert.ok(await page.locator('.ad-slot[data-ad="cards-below"]').count()===1,'one ad placeholder');
  assert.equal(await page.locator('.ad-slot[data-ad="cards-below"] ins.adsbygoogle[data-ad-slot="7357786153"]').count(),1,'ad slot holds the unit (#1117)');
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),true,'no sideways scroll on setup');
  assert.equal(await page.locator('.fc-resume').count(),0,'no resume banner on a first visit');

  // ---------- flip, keys, marks, undo ----------
  await start('life-insurance-basics');   // 6 cards, in deck order
  assert.equal(await page.evaluate(()=>document.documentElement.classList.contains('fc-studying')),true,'focus mode');
  assert.equal(await page.locator('.page-head').isVisible(),false,'page head steps aside while studying');
  assert.equal(await progress(),'0 of 6 learned');
  assert.deepEqual(await face(),{lab:'Term',txt:'Test term 01'});
  assert.match(await text('.fc-aka'),/Alt name 1/);
  const fit=await page.evaluate(()=>{const g=document.querySelector('.fc-got').getBoundingClientRect(),c=document.querySelector('.fc-card').getBoundingClientRect();return {gotBottom:g.bottom,cardTop:c.top,vh:innerHeight};});
  assert.ok(fit.gotBottom<=fit.vh,'card and both buttons fit on a 360x640 phone without scrolling ('+fit.gotBottom+')');
  const tap=await page.locator('.fc-got').boundingBox();
  assert.ok(tap.height>=56&&tap.width>=120,'big tap targets');
  assert.equal(await page.evaluate(()=>document.activeElement.className),'fc-card','card focused so Space works');
  await page.locator('.fc-card').click();await settle();
  assert.deepEqual(await face(),{lab:'Definition',txt:'Synthetic definition number 01 for the browser test.'});
  await page.keyboard.press('Space');await settle();
  assert.deepEqual(await face(),{lab:'Term',txt:'Test term 01'},'Space flips back once, not twice');
  await page.keyboard.press('ArrowRight');await settle();
  assert.equal(await progress(),'1 of 6 learned');
  assert.deepEqual(await face(),{lab:'Term',txt:'Test term 02'},'next card starts on the term');
  await page.keyboard.press('ArrowLeft');await settle();
  assert.equal(await progress(),'1 of 6 learned, 1 still learning');
  assert.equal((await face()).txt,'Test term 03');
  await page.keyboard.press('z');
  assert.equal(await progress(),'1 of 6 learned');
  assert.equal((await face()).txt,'Test term 02','Undo brings the card back');
  assert.equal(await page.locator('.fc-bar').getAttribute('aria-valuenow'),'1');
  assert.equal(await page.locator('.fc-bar').getAttribute('role'),'progressbar');
  await settle();                                    // let the undo animation bring the card back before swiping it

  // ---------- swipe and tap ----------
  await swipe(150);                                  // right = Got it (term 02)
  assert.equal(await progress(),'2 of 6 learned');
  await swipe(-150);                                 // left = Still learning (term 03)
  assert.equal(await progress(),'2 of 6 learned, 1 still learning');
  await swipe(30);                                   // a small drag is neither a mark nor a flip
  assert.equal(await progress(),'2 of 6 learned, 1 still learning');
  assert.equal((await face()).lab,'Term');
  // ---------- save and resume ----------
  await page.reload();await page.waitForSelector('.fc-resume');
  assert.match(await text('.fc-resume'),/Insurance Basics: 4 cards left, 2 of 6 learned/);
  await page.click('[data-act=resume]');await page.waitForSelector('.fc-card');
  assert.equal(await progress(),'2 of 6 learned, 1 still learning');
  assert.equal((await face()).txt,'Test term 04');
  await page.click('[data-act=undo]');                // undo survives a reload
  assert.equal((await face()).txt,'Test term 03');
  // ---------- rounds: missed cards come back until every card is Got it ----------
  await page.click('[data-act=learn]');await settle(); // term 03 goes back to the missed pile
  await page.click('[data-act=got]');await settle();   // term 04
  await page.click('[data-act=got]');await settle();   // term 05
  await page.click('[data-act=got]');await settle();   // term 06, queue empties
  assert.equal(await page.locator('.fc-round').isVisible(),true,'round banner');
  assert.match(await text('.fc-round'),/Round 2/);
  assert.equal((await face()).txt,'Test term 03','the missed card comes back');
  await page.click('[data-act=learn]');await settle();
  assert.match(await text('.fc-round'),/Round 3/,'still learning keeps it coming back');
  await page.click('[data-act=got]');await settle();
  // ---------- summary ----------
  assert.equal(await text('#fc-done-h'),'Round complete');
  assert.match(await text('.fc-sum'),/all 6 cards in Insurance Basics\. 1 card took more than one try/);
  assert.equal(await page.evaluate(()=>document.activeElement.id),'fc-done-h','focus moves to the summary');
  await page.click('[data-act=undo-done]');await page.waitForSelector('.fc-card');
  assert.equal((await face()).txt,'Test term 03','the last card can be undone from the summary');
  await page.click('[data-act=got]');await settle();
  await page.click('[data-act=drill]');await page.waitForSelector('.fc-card');
  assert.equal(await progress(),'0 of 1 learned','drill starts with only the missed card');
  assert.equal((await face()).txt,'Test term 03');
  await page.click('[data-act=got]');await settle();
  assert.equal(await text('#fc-done-h'),'Nice work');
  assert.match(await text('.fc-sum'),/Every one on the first try/);
  await page.click('[data-act=back]');await page.waitForSelector('.fc-picks');
  assert.equal(await page.locator('.fc-resume').count(),0,'a finished run leaves no resume banner');
  assert.match(await text('.fc-pick:has(input[value="life-insurance-basics"]) small'),/6 cards, 6 learned/,'progress is kept per topic');
  assert.match(await text('.fc-pick:has(input[value="all"]) small'),/15 cards, 6 learned/);

  // ---------- still-learning deck, definition first, shuffle, reset ----------
  await fresh();
  await start('life-policy-types');
  await page.click('[data-act=learn]');await settle();
  await page.click('[data-act=back]');await page.waitForSelector('.fc-picks');
  assert.match(await text('.fc-resume'),/4 cards left, 0 of 4 learned/,'leaving mid-run offers to continue');
  await page.click('[data-act=discard]');await page.waitForSelector('.fc-picks');
  assert.equal(await page.locator('.fc-resume').count(),0);
  const learning=page.locator('.fc-pick:has(input[value="learning"])');
  assert.match(await learning.textContent(),/Just my still-learning cards[\s\S]*1 card/);
  await page.check('input[value="learning"]');await page.check('#fc-def');
  await page.click('[data-act=start]');await page.waitForSelector('.fc-card');
  assert.equal(await progress(),'0 of 1 learned');
  assert.equal((await face()).lab,'Definition','definition first');
  await page.locator('.fc-card').click();await settle();
  assert.equal((await face()).lab,'Term','flipping shows the term');
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),true,'no sideways scroll while studying');
  await page.click('[data-act=back]');await page.waitForSelector('.fc-picks');
  assert.equal(await page.locator('#fc-def').isChecked(),true,'options are remembered');
  await page.click('[data-act=discard]').catch(()=>{});
  await page.check('input[value="all"]');await page.check('#fc-sh');await page.uncheck('#fc-def');
  await page.click('[data-act=start]');await page.waitForSelector('.fc-card');
  assert.equal(await progress(),'0 of 15 learned');
  const seen=new Set();
  for(let i=0;i<15;i++){seen.add((await face()).txt);await page.keyboard.press('ArrowRight');await settle();}
  assert.equal(seen.size,15,'a shuffled run still shows every card once');
  assert.equal(await text('#fc-done-h'),'Nice work');
  await page.click('[data-act=back]');await page.waitForSelector('.fc-picks');
  await page.click('[data-act=reset]');
  assert.match(await text('[data-act=reset]'),/Tap again/,'reset asks for a second tap');
  await page.click('[data-act=reset]');await page.waitForSelector('.fc-picks');
  assert.match(await text('.fc-pick:has(input[value="all"]) small'),/^15 cards$/,'reset clears progress');

  // ---------- deep link from the glossary: #card=ID opens that card's topic with the card first ----------
  await page.evaluate(()=>localStorage.clear());   // earlier steps left shuffle on in the saved options
  await page.goto(DECK+'?deep=1#card=FC-L-008');
  await page.waitForSelector('.fc-card');
  assert.equal((await face()).txt,'Test term 08','the linked card comes first');
  assert.equal(await progress(),'0 of 4 learned','its whole topic is the run (Policy Types has 4 cards)');
  assert.equal(await page.evaluate(()=>location.hash),'','the hash is removed so a reload does not restart it');
  assert.equal(await page.evaluate(()=>location.search),'?deep=1');
  await page.keyboard.press('ArrowRight');await settle();
  assert.equal((await face()).txt,'Test term 07','the rest of the topic follows');
  await page.evaluate(()=>{location.hash='#card=FC-L-002';});   // a link followed while the tool is already open
  await page.waitForFunction(()=>{const t=document.querySelector('.fc-text');return t&&t.textContent.trim()==='Test term 02';},null,{timeout:5000}).catch(()=>{});
  await settle();
  assert.equal((await face()).txt,'Test term 02','a #card link works on a page that is already open');
  await page.goto(DECK+'?fresh=1#card=NOPE');await page.waitForSelector('.fc-resume, .fc-picks');
  assert.equal(await page.locator('.fc-card').count(),0,'an unknown card id just shows the setup screen');
  await page.evaluate(()=>localStorage.clear());

  // ---------- pages around the tool ----------
  assert.ok(await page.locator('#in-the-deck li',{hasText:'Insurance Basics'}).count()>0,'deck list is in the page for search engines and no-JS readers');
  const robots=async u=>{await page.goto(origin+u);return page.locator('meta[name=robots]').count();};
  assert.equal(await robots('/flashcards/life-health.html'),0,'live deck is indexable');
  assert.equal(await robots('/flashcards/series-6.html'),1,'a deck that is not live yet is noindex');
  const sm=await (await page.request.get(origin+'/sitemap-all.xml')).text();
  assert.ok(sm.includes('/flashcards/life-health')&&!sm.includes('/flashcards/series-6'),'sitemap lists only live decks');
  await page.goto(origin+'/flashcards/index.html');
  assert.deepEqual(await page.locator('.exam h3').allInnerTexts(),['Life and Health','Property and Casualty','Real Estate',"Driver's Permit",'CDL General Knowledge','CDL Air Brakes','CDL Combination','CDL Doubles/Triples','CDL Tank','CDL HazMat','CDL Passenger','CDL School Bus','NMLS SAFE MLO','PTCB Pharmacy Technician (PTCE)','NCLEX-RN','NCLEX-PN'],'hub lists only live decks (real estate #919, driver permit #1205, CDL launches #1365, #1377, NMLS #1481, PTCB #1535, NCLEX #1605, #1606)');
  assert.deepEqual(await page.locator('.hub-field-h').allInnerTexts(),['Insurance','Real Estate','Transportation','Mortgage','Healthcare'],'decks grouped by field, registry order (#1137)');
  const data=await (await page.request.get(origin+'/assets/q-fc-life-health.js')).text();
  assert.ok(data.startsWith('window.FC=')&&data.includes('"Test term 15"')||data.includes('Test term 15'),'card data file');
  // Series 6 preview: sections keep their function names
  await page.goto(origin+'/flashcards/series-6.html');await page.waitForSelector('.fc-picks');
  assert.ok((await page.locator('.fc-pick b').allInnerTexts()).some(t=>/^F1: /.test(t)),'securities sections are labeled');
  assert.match(await text('#how-it-works'),/not affiliated with FINRA/);

  // ---------- dark mode and desktop ----------
  await page.evaluate(()=>localStorage.setItem('ptl-theme','dark'));
  await page.setViewportSize({width:1280,height:800});
  await page.goto(DECK);await page.waitForSelector('.fc-picks');
  await page.click('[data-act=start]');await page.waitForSelector('.fc-card');
  assert.equal(await page.evaluate(()=>document.documentElement.getAttribute('data-theme')),'dark');
  const col=await page.evaluate(()=>{const c=document.querySelector('.fc-card'),b=c.getBoundingClientRect();return {w:b.width,left:b.left,right:innerWidth-b.right};});
  assert.ok(col.w<=680&&Math.abs(col.left-col.right)<4,'desktop: card is centered and no wider than 680px');
  assert.ok(await page.locator('.fc-hint-keys').isVisible(),'desktop shows the keyboard hint');
  assert.deepEqual(errors,[],'page errors');
  await browser.close();
  console.log('Flashcard setup, flip, swipe, keys, undo, rounds, save and resume, summary, reset and page checks passed.');
})().catch(e=>{console.error(e);process.exit(1);});
