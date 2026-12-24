// Issue #1133: the remembered state and the header state button.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--single-process','--no-zygote']});
 const errors=[];
 const open=async(w)=>{const page=await browser.newPage({viewport:{width:w,height:800}});page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());return page;};
 const saved=page=>page.evaluate(()=>{try{return (JSON.parse(localStorage.getItem('ptl-state'))||{}).c||'';}catch(e){return 'bad';}});

 // No state yet: the button asks, nothing is saved, and the header still fits a phone.
 let page=await open(1280);
 await page.goto(origin+'/index.html');
 const btn=page.locator('[data-state-btn]');
 await btn.waitFor({state:'visible'});
 assert.equal((await btn.innerText()).trim(),'Pick your state');
 assert.equal(await btn.getAttribute('aria-label'),'Pick your state');
 assert.equal(await saved(page),'');

 // Opening a state's page remembers that state.
 await page.goto(origin+'/states/texas-life-and-health-practice-exam.html');
 assert.equal(await saved(page),'TX');
 assert.equal((await btn.innerText()).trim(),'Texas');
 assert.match(await btn.getAttribute('aria-label'),/Your state: Texas/);

 // The side column's state list starts on it; a practice test's own mix is left alone, and picking a state
 // there remembers that one.
 await page.goto(origin+'/life-health-practice-test.html');
 const sel=page.locator('[data-quiz] select[data-key=state]');
 await sel.waitFor();
 assert.equal(await sel.inputValue(),'','the test mix is not changed');
 assert.equal(await page.locator('#rail-state').inputValue(), await page.locator('#rail-state option[data-state-code=TX]').getAttribute('value'));
 await sel.selectOption('OH');
 await page.waitForFunction(()=>JSON.parse(localStorage.getItem('ptl-state')).c==='OH');
 assert.equal((await btn.innerText()).trim(),'Ohio');

 // The button's dialog changes and clears it; Cancel changes nothing.
 await btn.click();
 const dlg=page.locator('dialog.state-dlg');
 assert.equal(await dlg.evaluate(d=>d.open),true);
 assert.equal(await page.locator('#state-dlg-sel').inputValue(),'OH');
 await page.locator('#state-dlg-sel').selectOption('WV');
 await dlg.locator('button[value=cancel]').click();
 await page.waitForFunction(()=>!document.querySelector('dialog.state-dlg').open);await page.waitForTimeout(50);
 assert.equal(await saved(page),'OH');
 await btn.click();await page.locator('#state-dlg-sel').selectOption('WV');await dlg.locator('button[value=save]').click();
 await page.waitForFunction(()=>(JSON.parse(localStorage.getItem('ptl-state'))||{}).c==='WV');
 assert.equal((await btn.innerText()).trim(),'West Virginia');
 assert.equal(await page.evaluate(()=>document.activeElement&&document.activeElement.hasAttribute('data-state-btn')),true,'focus returns to the button');
 await btn.click();await dlg.locator('button[value=clear]').click();
 await page.waitForFunction(()=>localStorage.getItem('ptl-state')===null);
 assert.equal((await btn.innerText()).trim(),'Pick your state');

 // Phones show the code; the header row never overflows.
 const p=page;
 for(const w of [320,360,390,430]){
  for(const st of ['', 'WV']){
   await p.setViewportSize({width:w,height:800});
   await p.goto(origin+'/index.html');
   await p.evaluate(s=>{if(s)localStorage.setItem('ptl-state',JSON.stringify({c:s,at:Date.now()}));else localStorage.removeItem('ptl-state');},st);
   await p.reload();
   const b=p.locator('[data-state-btn]');await b.waitFor({state:'visible'});
   assert.equal((await b.innerText()).trim(),st||'State',`phone label at ${w}`);  // #1804: labeled pin
   const box=await b.boundingBox();assert.ok(box.height>=44&&box.width>=44,'touch target');
   assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),`no sideways scroll at ${w}px`);
  }
 }

 // Bad saved data is ignored.
 await page.setViewportSize({width:1280,height:800});
 await page.goto(origin+'/index.html');
 await page.evaluate(()=>localStorage.setItem('ptl-state','{"c":"ZZ"}'));
 await page.reload();
 assert.equal((await page.locator('[data-state-btn]').innerText()).trim(),'Pick your state');

 assert.deepEqual(errors,[]);
 await browser.close();
 console.log('state memory browser checks passed');
})().catch(e=>{console.error(e);process.exit(1);});
