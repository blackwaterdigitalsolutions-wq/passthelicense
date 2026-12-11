// Homepage version 3 (issue #1393) on a 1366x768 laptop: the search box and quick picks are on the first screen,
// the exam directory starts one short scroll down with the field cards in one row (or, past five fields, in even rows:
// #1534), and nothing scrolls sideways.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--single-process','--no-zygote']});
 const page=await browser.newPage({viewport:{width:1366,height:768}});
 await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
 await page.goto(origin+'/');await page.locator('[data-exam-find]').waitFor();await page.evaluate(()=>document.fonts.ready);
 const box=sel=>page.locator(sel).first().evaluate(el=>{const r=el.getBoundingClientRect();return {top:r.top,bottom:r.bottom,left:r.left};});
 const find=await box('[data-exam-find]'),picks=await box('.quick-picks');
 assert.ok(find.top>=0&&find.bottom<=768,'search box on the first screen: '+JSON.stringify(find));
 assert.ok(picks.bottom<=768,'quick picks on the first screen: '+JSON.stringify(picks));
 // the intro card sits beside the search, not under it
 const intro=await box('[data-home-intro]');
 assert.ok(intro.left>find.left+300&&intro.top<find.bottom,'intro card beside the search: '+JSON.stringify(intro));
 const dir=await box('#start h2');
 assert.ok(dir.top<768*1.5,'exam directory starts within half a screen of scrolling: '+JSON.stringify(dir));
 const rows=await page.locator('.dir-card').evaluateAll(els=>{const m={};els.forEach(el=>{const t=Math.round(el.getBoundingClientRect().top);m[t]=(m[t]||0)+1;});return Object.values(m);});
 assert.ok(rows.length===1||(rows.length===2&&rows[0]===rows[1]),'field cards in one row, or two even rows: '+JSON.stringify(rows));
 // sample question and guides side by side
 const sample=await box('.home-try .sample-wrap'),guides=await box('.home-guides-col');
 assert.ok(Math.abs(sample.top-guides.top)<4&&guides.left>sample.left,'sample and guides side by side');
 assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 // the four quick picks fit on one line beside the side card
 assert.equal(await page.locator('.quick-picks .chip').evaluateAll(els=>new Set(els.map(el=>Math.round(el.getBoundingClientRect().top))).size),1,'quick picks on one line');
 // a returning visitor (a saved test in progress) gets the welcome back card in place of the intro card
 await page.goto(origin+'/sie-practice-test.html');
 await page.getByRole('button',{name:/^Start a \d+-question/}).click();
 await page.locator('.choice').first().click();
 await page.goto(origin+'/');await page.locator('.home-welcome:not([hidden])').waitFor();
 assert.equal(await page.locator('[data-home-intro]').isHidden(),true,'intro card hidden for a returning visitor');
 const welcome=await box('.home-welcome');
 assert.ok(welcome.left>find.left+300,'welcome back card beside the search: '+JSON.stringify(welcome));
 await browser.close();console.log('Laptop first screen, directory row, side-by-side sections and welcome back card passed.');
})().catch(e=>{console.error(e);process.exit(1);});
