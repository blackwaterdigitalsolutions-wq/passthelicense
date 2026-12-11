// Printing never puts ads on paper (Trevor, 2026-12-11). Ads never load in tests, so this adds stand-ins shaped
// like each kind of Google unit -- our own slot, an Auto ads in-page box, an anchor bar whose inline style uses
// !important, and an ad iframe -- then prints a cheat sheet (the main print use) and a practice test page to PDF
// and checks no ad text reaches the paper, and that the units come back after printing.
const {chromium}=require('playwright'),assert=require('node:assert/strict'),{execFileSync}=require('node:child_process');
const fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
const addAds=()=>{
  const main=document.querySelector('main')||document.body,mk=(h,t)=>{const d=document.createElement('div');d.innerHTML=h;return d.firstElementChild;};
  main.appendChild(mk('<div class="ad-slot"><ins class="adsbygoogle" style="display:block;height:90px">ZZAD-SLOT</ins></div>'));
  main.insertBefore(mk('<div class="google-auto-placed ap_container" style="width:100%;height:auto;clear:both"><ins class="adsbygoogle adsbygoogle-noablate" style="display:block;height:250px">ZZAD-AUTO</ins></div>'),main.children[1]||null);
  document.body.appendChild(mk('<ins class="adsbygoogle adsbygoogle-noablate" data-anchor-status="displayed" style="display:block !important;position:fixed !important;left:0;right:0;bottom:0;height:100px !important">ZZAD-ANCHOR</ins>'));
  main.appendChild(mk('<iframe id="aswift_7" srcdoc="ZZAD-FRAME" style="display:block !important;width:300px;height:250px"></iframe>'));
  // #1550: an Ad intents pill, a link Google puts inside page text (this one after the footer note, where the live
  // NMLS sheet had "Get Legal Forms"), and a page element marked google-anno-skip, which must still print.
  const note=document.querySelector('.cs-foot, article + p, main p:last-of-type')||main;
  note.appendChild(mk('<a class="google-anno" style="display:inline-flex !important"><span class="google-anno-t">ZZAD-PILL</span></a>'));
  main.appendChild(mk('<p class="google-anno-skip">KEEPME-SKIP</p>'));
  // ...and a "Discover more" box: an ins element without the adsbygoogle class, as on the live NMLS sheet.
  main.appendChild(mk('<ins data-ad-format="autorelaxed" style="display:block !important"><h2>Discover more</h2><a>ZZAD-DISCOVER</a></ins>'));
};
const pdfText=(buf)=>{const f=path.join(os.tmpdir(),'ptl-print-'+process.pid+'.pdf');fs.writeFileSync(f,buf);
  try{return execFileSync('pdftotext',[f,'-'],{encoding:'utf8'});}catch(e){return null;}finally{fs.unlinkSync(f);}};  // null: no pdftotext here
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox']})  // page.pdf() needs a normal multi-process browser;
  const page=await browser.newPage({viewport:{width:1200,height:900}});
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  for(const url of ['/cheat-sheets/cdl-air-brakes.html','/cheat-sheets/nmls-safe-mlo.html','/cdl-school-bus-practice-test.html']){
    await page.goto(origin+url);await page.evaluate(addAds);await page.waitForTimeout(200);
    const shownBefore=await page.evaluate(()=>[...document.querySelectorAll('ins.adsbygoogle,iframe[id^="aswift_"]')].filter(e=>e.getBoundingClientRect().height>0).length);
    assert.equal(shownBefore,4,url+': all four stand-ins show on screen');
    assert.ok(await page.locator('a.google-anno').evaluate(e=>e.getBoundingClientRect().width>0),url+': the Ad intents pill shows on screen');
    await page.emulateMedia({media:'print'});
    await page.evaluate(()=>window.dispatchEvent(new Event('beforeprint')));
    const boxes=await page.evaluate(()=>[...document.querySelectorAll('ins.adsbygoogle,.google-auto-placed,.ad-slot,iframe[id^="aswift_"],a.google-anno')].map(e=>Math.round(e.getBoundingClientRect().height)));
    assert.ok(boxes.every(h=>h===0),url+': every ad unit has no box in print: '+boxes);
    const text=pdfText(await page.pdf({format:'Letter'}));
    if(text!==null){
      assert.ok(!/ZZAD/.test(text),url+': no ad on the printed pages: '+(text.match(/ZZAD-[A-Z]+/g)||[]));
      assert.ok(/KEEPME-SKIP/.test(text),url+': content marked google-anno-skip still prints');
      assert.ok(text.trim().length>200,url+': the page itself still prints');
    }
    await page.evaluate(()=>window.dispatchEvent(new Event('afterprint')));
    await page.emulateMedia({media:'screen'});
    const shownAfter=await page.evaluate(()=>[...document.querySelectorAll('ins.adsbygoogle,iframe[id^="aswift_"]')].filter(e=>e.getBoundingClientRect().height>0).length);
    assert.equal(shownAfter,4,url+': ads come back on screen after printing');
    assert.equal(await page.locator('a.google-anno').evaluate(e=>e.style.getPropertyValue('display')+'|'+e.style.getPropertyPriority('display')),'inline-flex|important',url+': the pill keeps its own inline style');
    const anchor=await page.evaluate(()=>{const a=document.querySelector('ins[data-anchor-status]');return a.style.getPropertyValue('display')+'|'+a.style.getPropertyPriority('display');});
    assert.equal(anchor,'block|important',url+': the anchor keeps its own inline style');
  }
  await browser.close();console.log('Printing leaves every ad off the page.');
})().catch(e=>{console.error(e);process.exit(1);});
