const {customize}=require('./test_quiz_controls.cjs');
// Issues #218, #468: flashcard terms inside quiz explanations, and the flashcards line on the results screen.
// Uses the flashcard fixture, where Property and Casualty flashcards are live and Series 6 flashcards are not:
//   python3 scripts/test_flashcards.py --browser-fixture /tmp/ptl-fc-fixture
//   python3 -m http.server 8767 --bind 127.0.0.1 --directory /tmp/ptl-fc-fixture/site/dist
//   PTL_TEST_ORIGIN=http://127.0.0.1:8767 node scripts/test_termlinks_browser.cjs
// The cards are synthetic but their terms (peril, deductible, ...) are real words in the real question bank.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
// #1838: the Missed tab shows on phones and tablets when a set has two or more topics; otherwise the answers are already open
const openReview=async p=>{const b=p.locator('[data-act=review-go]');if(await b.isVisible())await b.click();assert.equal(await p.locator('[data-r=revcard]').isVisible(),true);};
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8767';
assert.ok(['127.0.0.1','localhost'].includes(new URL(origin).hostname));
const TOPIC=origin+'/topics/property-insurance-basics.html';

(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
  const page=await browser.newPage({viewport:{width:1024,height:900}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  // Wait on real conditions, not fixed sleeps (issue #676): the card data script must have loaded, then two frames
  // so the queued decorate() pass has run; frames() alone is for steps where the data is already loaded.
  const frames=()=>page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
  const cardsLoaded=async()=>{await page.waitForFunction(()=>!!(window.FC&&window.FC['property-casualty']),null,{timeout:10000});await frames();};
  const seg=async(k,v)=>(await customize(page),page.locator('.seg[data-key="'+k+'"] button[data-val="'+v+'"]').click());

  // ---------- an exam without live flashcards gets nothing ----------
  await page.goto(origin+'/series-6-practice-test.html');await page.waitForSelector('[data-act=start]');
  assert.equal(await page.evaluate(()=>typeof window.PTL_TERMS),'undefined','no term links when the exam has no live flashcards');
  assert.equal(await page.evaluate(()=>typeof window.PTL_TERMS_CFG),'undefined');

  // ---------- a live exam: answer a whole topic ----------
  await page.goto(TOPIC);await page.evaluate(()=>localStorage.clear());await page.reload();await page.waitForSelector('[data-act=start]');
  const cfg=await page.evaluate(()=>window.PTL_TERMS_CFG);
  // The card file URL carries its content version (issue #967).
  assert.match(cfg.src,/^\/assets\/q-fc-property-casualty\.js\?v=[0-9a-f]{10}$/);
  assert.deepEqual({...cfg,src:cfg.src.split('?')[0]},{deck:'property-casualty',src:'/assets/q-fc-property-casualty.js',study:'/flashcards/property-casualty'});
  assert.equal(await page.evaluate(()=>typeof window.PTL_TERMS),'object');
  assert.equal(await page.evaluate(()=>!!(window.FC&&window.FC['property-casualty'])),false,'card data is not fetched before it is needed');
  await seg('count','all');
  await page.locator('[data-act=start]').click();await page.waitForSelector('.choice');
  const before=await page.locator('.ptl-term').count();
  assert.equal(before,0,'nothing is underlined while a question is being answered');
  let withTerms=0,maxPer=0,firstTerm=null,n=0;
  for(let i=0;i<40;i++){
    await page.locator('.choice').first().click();
    await page.waitForSelector('.explain:not([hidden])');
    await cardsLoaded();   // the card data loads the first time an explanation is shown
    const c=await page.locator('.explain .ptl-term').count();n++;
    if(c){withTerms++;maxPer=Math.max(maxPer,c);if(!firstTerm)firstTerm=await page.locator('.explain .ptl-term').first().evaluate(el=>el.textContent);}
    if(await page.locator('[data-act=next]').textContent().then(t=>/See results/.test(t)))break;
    await page.locator('[data-act=next]').click();
    await frames();
  }
  assert.ok(withTerms>=2,'several explanations in this topic mention card terms ('+withTerms+' of '+n+')');
  assert.ok(maxPer<=3,'at most three terms per explanation ('+maxPer+')');
  assert.equal(await page.evaluate(()=>!!window.FC['property-casualty']),true,'card data loaded once it was needed');

  // ---------- the popup, on the last explanation that had a term ----------
  // go back through the questions to one with a term, using the quiz's own Previous button
  for(let i=0;i<40&&!(await page.locator('.explain .ptl-term').count());i++){await page.locator('[data-act=prev]').click();await frames();}
  const term=page.locator('.explain .ptl-term').first();
  assert.ok(await term.count(),'found an explanation with a term');
  assert.equal(await term.getAttribute('aria-expanded'),'false');
  assert.equal(await page.locator('.explain .ptl-term').first().evaluate(el=>getComputedStyle(el).textDecorationStyle),'dotted','a quiet dotted underline');
  await term.click();
  const pop=page.locator('.ptl-pop');
  assert.equal(await pop.isVisible(),true,'tapping a term opens its definition');
  assert.equal(await term.getAttribute('aria-expanded'),'true');
  assert.equal(await pop.getAttribute('role'),'dialog');
  assert.match(await pop.textContent(),/Synthetic definition of/,'the card definition is shown');
  const href=await pop.locator('a').getAttribute('href');
  assert.match(href,/^\/flashcards\/property-casualty#card=FC-[PC]-00\d$/,href);
  assert.equal(await page.evaluate(()=>document.activeElement.tagName),'A','focus moves into the popup');
  assert.ok(await page.locator('[data-v=quiz], .qpane, #main').first().isVisible(),'the quiz is still on screen');
  await page.keyboard.press('Escape');
  assert.equal(await pop.count(),0,'Escape closes it');
  assert.equal(await page.evaluate(()=>document.activeElement.className),'ptl-term','and returns focus to the term');
  await term.click();await pop.waitFor();
  await page.locator('.ptl-pop-x').click();
  assert.equal(await pop.count(),0,'Close button');
  await term.click();await pop.waitFor();
  await page.mouse.click(5,5);
  assert.equal(await pop.count(),0,'a click elsewhere closes it');
  await term.click();await pop.waitFor();
  await term.click();
  assert.equal(await pop.count(),0,'tapping the term again closes it');
  // the explanation text is unchanged apart from the underline
  const plain=await page.locator('.explain').evaluate(el=>{const c=el.cloneNode(true);c.querySelectorAll('.ptl-pop').forEach(x=>x.remove());return c.textContent;});
  assert.ok(plain.length>40&&!/undefined/.test(plain));

  // ---------- results: one quiet line to the flashcards for the missed topic ----------
  while(!(/See results/.test(await page.locator('[data-act=next]').textContent())))await page.locator('[data-act=next]').click();
  await page.locator('[data-act=next]').click();
  await page.locator('[data-v=results]').waitFor({state:'visible'});
  await page.waitForSelector('[data-r=rcards]');
  const line=page.locator('[data-r=rcards]');
  assert.equal(await line.count(),1);
  assert.match(await line.textContent(),/Review the flashcards for Insurance Basics/);
  assert.equal(await line.locator('a').first().getAttribute('href'),'/flashcards/property-casualty#topic=property-insurance-basics');
  assert.equal(await line.getAttribute('class'),'fine','it is a quiet one-liner');
  assert.ok(await page.evaluate(()=>{const a=document.querySelector('[data-v=results] .results-actions'),l=document.querySelector('[data-r=rcards]');return !!(a&&l&&a.compareDocumentPosition(l)&Node.DOCUMENT_POSITION_FOLLOWING);}),'the line sits below the results buttons (#473)');
  // ---------- and the review list is underlined too ----------
  await openReview(page);
  // The whole topic contains known terms; randomized misses need not contain one.
  await page.locator('[data-review="all"]').click();
  // #1838: a long list shows its first five; question order is random, so the terms can be behind Show more.
  const more=page.locator('[data-act=review-all]');if(await more.isVisible())await more.click();
  await page.waitForSelector('.ritem .re .ptl-term',{timeout:5000});
  assert.ok(await page.locator('.ritem .re .ptl-term').count()>=1,'review explanations carry the terms');
  // a deep link from the results lands on that topic
  await page.goto(origin+'/flashcards/property-casualty.html#topic=property-insurance-basics');
  await page.waitForSelector('.fc-card');
  assert.match((await page.locator('.fc-count').textContent()).replace(/\s+/g,' '),/0 of 2 learned/,'#topic opens that topic');
  assert.equal(await page.evaluate(()=>location.hash),'');
  // narrow screen: the popup stays inside the viewport
  await page.setViewportSize({width:360,height:740});
  await page.goto(TOPIC);await page.waitForSelector('[data-act=start]');
  await seg('count','all');await page.locator('[data-act=start]').click();await page.waitForSelector('.choice');
  for(let i=0;i<40;i++){
    await page.locator('.choice').first().click();await page.waitForSelector('.explain:not([hidden])');await cardsLoaded();
    if(await page.locator('.explain .ptl-term').count())break;
    await page.locator('[data-act=next]').click();
  }
  await page.locator('.explain .ptl-term').first().click();
  const box=await page.locator('.ptl-pop').boundingBox();
  assert.ok(box.x>=0&&box.x+box.width<=360,'popup fits a 360px screen ('+box.x+', '+box.width+')');
  assert.deepEqual(errors,[],'page errors');
  await browser.close();
  console.log('Quiz term links, popup, results flashcards line and review checks passed.');
})().catch(e=>{console.error(e);process.exit(1);});
