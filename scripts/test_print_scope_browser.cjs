// Issue #356: study-sheet and results print modes, light and dark. Build and serve site/dist at localhost:8765, then run with Playwright.
const {chromium}=require('playwright'),assert=require('node:assert/strict'),{execFileSync}=require('node:child_process'),fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const openSetup=pg=>pg.evaluate(()=>document.querySelectorAll('details.setup-more:not([open])').forEach(d=>{d.open=true;})); // issue #698: options live under Customize
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
function pdfText(buf){
  const f=path.join(fs.mkdtempSync(path.join(os.tmpdir(),'ptl-print-')),'p.pdf');fs.writeFileSync(f,buf);
  try{return execFileSync('pdftotext',['-layout',f,'-'],{encoding:'utf8'});}catch(e){return null;}
}
const shown=(page,sel)=>page.evaluate(s=>[...document.querySelectorAll(s)].some(el=>getComputedStyle(el).display!=='none'&&el.getClientRects().length>0),sel);
(async()=>{
  const browser=await chromium.launch({headless:true,args:['--no-sandbox']});
  for(const theme of ['light','dark']){
    const page=await browser.newPage({viewport:{width:900,height:900}});
    await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
    await page.addInitScript(t=>{try{localStorage.setItem('ptl-theme',t);}catch(e){}},theme);
    // study sheet: state page
    await page.goto(origin+'/states/california-life-and-health-practice-exam.html');
    await page.emulateMedia({media:'print'});
    assert.ok(await shown(page,'#state-law .sq'),theme+': study questions print');
    assert.ok(await shown(page,'#state-law details .sq-answer, #state-law .sq details, #state-law .sq'),theme+': answers print');
    for(const sel of ['.quiz','#faqs','#keep-studying','.onpage','textarea','.xlink'])
      assert.ok(!(await shown(page,sel)),theme+': study sheet hides '+sel);
    const sheet=pdfText(await page.pdf({printBackground:true}));
    if(sheet){assert.ok(!/Keep studying/.test(sheet),theme+': no Keep studying in study sheet PDF');assert.ok(/California/.test(sheet));}
    // results: finish a test, type drafts, print
    await page.emulateMedia({media:'screen'});
    await page.goto(origin+'/life-health-practice-test.html');
    await openSetup(page);await page.locator('.seg[data-key=mode] [data-val=exam]').click();
    await page.locator('[data-act=start]').click();
    await page.locator('[data-act=grid]').click();await page.locator('[data-act=submit]').click();
    await page.locator('[data-v=results]').waitFor({state:'visible'});
    await page.evaluate(()=>{document.querySelectorAll('details.secondary').forEach(d=>d.open=true);document.querySelectorAll('textarea').forEach(t=>t.value='PRIVATE DRAFT TEXT');});
    await page.emulateMedia({media:'print'});
    assert.ok(await shown(page,'[data-r=revcard]'),theme+': review prints');
    assert.ok(await shown(page,'[data-r=review] li'),theme+': reviewed answers print');
    for(const sel of ['textarea','[data-r=fbcard]','[data-r=histcard]','.results-actions','[data-r=sharewrap]','#faqs','.page-head .lede'])
      assert.ok(!(await shown(page,sel)),theme+': results print hides '+sel);
    const res=pdfText(await page.pdf({printBackground:true}));
    if(res){assert.ok(!/PRIVATE DRAFT TEXT/.test(res),theme+': no typed drafts in results PDF');assert.ok(!/Score history/.test(res));assert.ok(!/About this practice test/.test(res));assert.ok(/Review your answers/.test(res));}
    // an active quiz prints no half-page of stems
    await page.emulateMedia({media:'screen'});
    await page.goto(origin+'/life-health-practice-test.html');
    await page.locator('[data-act=start]').click();
    await page.emulateMedia({media:'print'});
    assert.ok(!(await shown(page,'[data-v=quiz]')),theme+': active quiz is not printed');
    await page.close();
  }
  await browser.close();console.log('Study-sheet and results print scope passed in light and dark.');
})().catch(e=>{console.error(e);process.exitCode=1;});
