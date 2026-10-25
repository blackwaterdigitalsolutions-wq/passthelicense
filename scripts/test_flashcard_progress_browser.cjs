// Issues #218, #472: flashcard marks travel with "Move my progress". Build first, serve site/dist on
// 127.0.0.1:8765. Optional: PTL_TEST_ORIGIN, PTL_TEST_BROWSER_PATH. Needs no flashcard decks: the marks are
// plain localStorage entries written by the study tool, so the test writes them directly.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname),'Run only against a local build.');
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
  const page=await browser.newPage({viewport:{width:390,height:844}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>r.request().url().startsWith(origin)?r.continue():r.abort());
  const text=sel=>page.locator(sel).first().textContent().then(t=>t.replace(/\s+/g,' ').trim());
  const open=async()=>{await page.goto(origin+'/progress.html');await page.waitForSelector('[data-pt-count]');};
  const setMarks=async(deck,marks)=>page.evaluate(([d,m])=>localStorage.setItem('ptl-fc-marks:'+d,JSON.stringify(m)),[deck,marks]);
  const marks=deck=>page.evaluate(d=>JSON.parse(localStorage.getItem('ptl-fc-marks:'+d)||'null'),deck);
  // capture what "Save my progress" would download
  const save=async()=>{
    await page.evaluate(()=>{window.__saved=null;const o=URL.createObjectURL.bind(URL);URL.createObjectURL=b=>{window.__saved=b;return o(b);};});
    await page.click('[data-pt-save]');
    await page.waitForFunction(()=>window.__saved);
    return JSON.parse(await page.evaluate(()=>window.__saved.text()));
  };
  const load=async obj=>{
    await page.setInputFiles('[data-pt-file]',{name:'p.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(obj))});
    await page.waitForFunction(()=>document.querySelector('[data-pt-status]').textContent.trim().length>0);
    return text('[data-pt-status]');
  };

  // ---------- saving ----------
  await open();await page.evaluate(()=>localStorage.clear());await page.reload();
  assert.match(await text('[data-pt-count]'),/Nothing is saved on this device yet/);
  await setMarks('life-health',{'FC-L-001':'g','FC-L-002':'l','FC-SEC-003':'g','bad id':'g','FC-L-004':'x'});
  await setMarks('series-6',{'FC-SEC-001':'g'});
  await page.evaluate(()=>{localStorage.setItem('ptl-fc-marks:Bad Deck!',JSON.stringify({'FC-L-001':'g'}));localStorage.setItem('ptl-fc-run:life-health','{"v":1}');});
  await page.reload();await page.waitForSelector('[data-pt-count]');
  assert.match(await text('[data-pt-count]'),/On this device: 0 missed questions, 0 recent scores, 0 unfinished tests, 4 flashcards marked\./,'flashcards alone are enough to have something to save; invalid entries are not counted');
  const saved=await save();
  assert.equal(saved.format,'passthelicense-progress');assert.equal(saved.v,1);
  assert.deepEqual(saved.flashcards,{'life-health':{'FC-L-001':'g','FC-L-002':'l','FC-SEC-003':'g'},'series-6':{'FC-SEC-001':'g'}},'only valid marks for valid decks are saved');
  assert.ok(!JSON.stringify(saved).includes('ptl-fc-run'),'an unfinished flashcard run is not part of the file');
  assert.match(await text('[data-pt-status]'),/^Saved\./);

  // ---------- loading: merge, never replace ----------
  await page.evaluate(()=>localStorage.clear());await setMarks('life-health',{'FC-L-001':'l','FC-L-002':'g'});await page.reload();
  const msg=await load({format:'passthelicense-progress',v:1,missed:[],history:[],runs:{},feedback:false,
    flashcards:{'life-health':{'FC-L-001':'g','FC-L-002':'l','FC-L-003':'g','nope':'g'},'series-6':{'FC-SEC-001':'l'},'Bad Deck!':{'FC-L-001':'g'},'x':'not an object'}});
  assert.match(msg,/Loaded\. Added .*3 flashcard marks\./,msg);
  assert.deepEqual(await marks('life-health'),{'FC-L-001':'g','FC-L-002':'g','FC-L-003':'g'},'"got it" beats "still learning", existing marks are kept, new ones added');
  assert.deepEqual(await marks('series-6'),{'FC-SEC-001':'l'});
  assert.equal(await marks('Bad Deck!'),null,'a deck name that is not a plain slug is ignored');
  assert.match(await text('[data-pt-count]'),/4 flashcards marked/);
  // loading the same file again adds nothing
  assert.match(await load({format:'passthelicense-progress',v:1,flashcards:{'life-health':{'FC-L-001':'g','FC-L-003':'g'}}}),/already had everything/);
  // a file from before flashcards still loads
  assert.match(await load({format:'passthelicense-progress',v:1,missed:['L-001'],history:[],runs:{},feedback:false}),/Loaded\. Added 1 missed question/);
  // a wrong kind of file is refused and nothing changes
  assert.match(await load({format:'something-else',v:1,flashcards:{'life-health':{'FC-L-009':'g'}}}),/not a Pass the License progress file/);
  assert.equal((await marks('life-health'))['FC-L-009'],undefined);
  assert.deepEqual(errors,[],'page errors');
  await browser.close();
  console.log('Flashcard marks save, merge and validation checks passed.');
})().catch(e=>{console.error(e);process.exit(1);});
