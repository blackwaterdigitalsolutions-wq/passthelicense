// Printable flashcards (issue #474), run against the flashcards fixture:
//   python3 scripts/test_flashcards.py --browser-fixture /tmp/ptl-fc-fixture
//   python3 -m http.server 8767 --bind 127.0.0.1 --directory /tmp/ptl-fc-fixture/site/dist
//   PTL_TEST_ORIGIN=http://127.0.0.1:8767 node scripts/test_flashcards_print_browser.cjs
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8767';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
const pages=pdf=>(pdf.toString('latin1').match(/\/Type\s*\/Page[^s]/g)||[]).length;
(async()=>{
  const browser=await chromium.launch({headless:true,args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:390,height:844}});
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  await page.addInitScript(()=>{window.__prints=0;window.print=()=>{window.__prints++;};});
  page.setDefaultTimeout(8000);
  await page.goto(origin+'/flashcards/life-health.html');
  await page.locator('[data-act=start]').waitFor();
  const open=page.locator('.fc-setup [data-act=print-open]');
  assert.equal(await open.getAttribute('aria-expanded'),'false');
  await open.click();
  assert.equal(await open.getAttribute('aria-expanded'),'true');
  const panel=page.locator('.fc-print-panel');
  assert.ok(await panel.isVisible(),'print panel opens');
  assert.equal(await page.evaluate(()=>document.activeElement.id),'fc-print-h','focus moves to the panel heading');
  assert.equal(await page.locator('input[name=fc-psize]:checked').getAttribute('value'),'4','4 per sheet is the default');
  const n=parseInt((await page.locator('#fc-print-h').innerText()).match(/\((\d+) card/)[1],10);
  assert.ok(n>8,'fixture deck has enough cards for several sheets: '+n);

  for(const size of [2,4,8]){
    await page.locator(`input[name=fc-psize][value="${size}"]`).check();
    await page.locator('[data-act=print-go]').click();
    const info=await page.evaluate(()=>{
      const box=document.getElementById('fc-print');
      const sheets=[...box.querySelectorAll('.pc-sheet')];
      const terms=s=>[...s.querySelectorAll('.pc-card')].map(c=>{const t=c.querySelector('.pc-term');return t?t.textContent:null;});
      return {cls:document.documentElement.className,prints:window.__prints,sheets:sheets.length,
        front:terms(sheets[0]),cells:sheets[0].querySelectorAll('.pc-card').length,backCells:sheets[1].querySelectorAll('.pc-card').length};
    });
    assert.match(info.cls,new RegExp('print-cards.*pc-'+size));
    // issue #1857: an unnamed @page rule (browsers without named pages) keeps margins small enough for a 10 in sheet
    assert.match(await page.evaluate(()=>{const e=document.getElementById('fc-print-page');return e?e.textContent:'';}),/@page\{margin:\.25in\}/,'unnamed page rule while printing');
    assert.equal(info.sheets,2*Math.ceil(n/size),'a front and a back sheet per block of '+size);
    assert.equal(info.cells,size);assert.equal(info.backCells,size);
    // mirrored backs: with two columns, the definition for front cell 1 sits in back cell 2 of the same row
    // print media: only the sheets print; header, footer, ads and the tool are hidden; PDF has one page per sheet
    await page.emulateMedia({media:'print'});
    const vis=await page.evaluate(()=>{const v=s=>{const e=document.querySelector(s);return !!e&&getComputedStyle(e).display!=='none';};
      return {sheets:v('#fc-print'),header:v('header.top'),footer:v('footer.site'),ad:v('.ad-slot'),tool:v('[data-flashcards]')};});
    assert.deepEqual(vis,{sheets:true,header:false,footer:false,ad:false,tool:false});
    const pdf=await page.pdf({preferCSSPageSize:true});
    assert.equal(pages(pdf),info.sheets,size+' per sheet: one PDF page per sheet');
    await page.emulateMedia({media:'screen'});
    assert.equal(await page.locator('#fc-print').isVisible(),false,'sheets never show on screen');
    await page.evaluate(()=>window.dispatchEvent(new Event('afterprint')));
    assert.equal(await page.locator('#fc-print').count(),0,'afterprint clears the sheets');
    assert.equal(await page.locator('#fc-print-page').count(),0,'afterprint removes the page rule');
    assert.doesNotMatch(await page.evaluate(()=>document.documentElement.className),/print-cards/);
  }
  assert.equal(await page.evaluate(()=>window.__prints),3);
  assert.equal(await page.evaluate(()=>localStorage.getItem('ptl-fc-print')),'8','last size is remembered');

  // mirrored back: front row [A,B] prints as back row [def B, def A]
  await page.locator('input[name=fc-psize][value="4"]').check();
  await page.locator('[data-act=print-go]').click();
  const pair=await page.evaluate(()=>{
    const s=[...document.querySelectorAll('#fc-print .pc-sheet')];
    return {front:[...s[0].querySelectorAll('.pc-term')].slice(0,2).map(x=>x.textContent),back:[...s[1].querySelectorAll('.pc-def')].slice(0,2).map(x=>x.textContent)};
  });
  await page.evaluate(()=>window.dispatchEvent(new Event('afterprint')));
  const data=await page.evaluate(()=>{for(const k in (window.FC||{}))return window.FC[k];return null;});
  assert.ok(data,'deck data is loaded');const d=t=>data.cards.find(c=>c.t===t).d;
  assert.deepEqual(pair.back,[d(pair.front[1]),d(pair.front[0])],'back row is mirrored');

  // changing the topic closes a stale panel; filtered selections print only their cards
  await page.locator('.fc-setup [data-act=print-open]').click();
  const topic=page.locator('input[name=fc-topic]').nth(1);
  await topic.check();
  assert.equal(await panel.isHidden(),true,'panel closes when the selection changes');
  const want=parseInt((await topic.locator('xpath=..').locator('small').innerText()).match(/(\d+) card/)[1],10);
  await page.locator('.fc-setup [data-act=print-open]').click();
  assert.match(await page.locator('#fc-print-h').innerText(),new RegExp('\\('+want+' card'));
  await page.locator('[data-act=print-close]').click();
  assert.equal(await panel.isHidden(),true);

  // the end-of-round screen offers the missed cards
  await page.locator('input[name=fc-topic]').nth(1).check();
  await page.locator('[data-act=start]').click();
  await page.locator('[data-act=learn]').click();
  for(let i=0;i<80;i++){
    if(await page.evaluate(()=>document.querySelector('[data-flashcards]').classList.contains('fc-done')))break;
    await page.keyboard.press('ArrowRight');await page.waitForTimeout(60);
  }
  await page.locator('.fc-done').waitFor();
  const endBtn=page.locator('.fc-done [data-act=print-open]');
  assert.match(await endBtn.innerText(),/missed/);
  await endBtn.click();
  assert.match(await page.locator('#fc-print-h').innerText(),/The ones you missed \(1 card\)/);
  await browser.close();console.log('Printable flashcards: sizes, sheets, mirroring, print scope, PDF pages and filters passed.');
})().catch(e=>{console.error(e);process.exitCode=1;});
