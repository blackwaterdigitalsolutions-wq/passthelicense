// Issues #477, #487: the guides front page is an editorial layout: a quiet masthead, a list of guides with a
// cover picture, and a side rail with the exam path, the author and four tools. Build and serve site/dist at
// localhost:8765, then run with Playwright.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['127.0.0.1','localhost'].includes(new URL(origin).hostname));

(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
  // one page for the whole run (the test browser cannot open a second page after closing one)
  const page=await browser.newPage({viewport:{width:1280,height:900}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  const reachable=async(href)=>{
    const url=new URL(href,origin+'/guides/index.html');
    if(!/\.[a-z]+$/.test(url.pathname))url.pathname+='.html';  // the site uses clean URLs; the test server needs the file name
    return (await page.request.get(url.href)).status();
  };
  for(const [width,theme] of [[1280,'light'],[1280,'dark'],[360,'light']]){
    const label=`${width}px ${theme}`;
    errors.length=0;
    await page.setViewportSize({width,height:900});
    await page.goto(origin+'/guides/index.html');
    await page.evaluate(t=>localStorage.setItem('ptl-theme',t),theme);
    await page.reload();
    assert.equal(await page.evaluate(()=>document.documentElement.getAttribute('data-theme')),theme,label+': theme applied');
    assert.equal((await page.locator('h1').innerText()).replace(/\s+/g,' ').trim(),'Licensing exam guides',label+': h1');
    // headlines use the serif and the masthead is quiet (no navy block)
    assert.match(await page.evaluate(()=>getComputedStyle(document.querySelector('h1')).fontFamily),/Source Serif 4/,label+': serif headline');
    assert.equal(await page.locator('.gf-head').evaluate(el=>getComputedStyle(el).backgroundColor),'rgba(0, 0, 0, 0)',label+': masthead has no filled block');
    // the list: every guide has a cover picture, kicker, serif title, summary and reading time, and links to a real page
    const rows=page.locator('.gf-row');
    const n=await rows.count();
    const uniq=new Set(await rows.evaluateAll(els=>els.map(a=>a.getAttribute('href')))).size;  // general guides show under each field (#1158)
    // every guide file not starting with '_' is listed
    // Licensing by state (#1760): one compact list, linking each Life and Health state page's licensing steps.
    const fs=require('node:fs'),gdir=require('node:path').join(__dirname,'..','site','content','guides');
    const want=fs.readdirSync(gdir).filter(f=>f.endsWith('.txt')&&!f.startsWith('_')).length;
    assert.equal(uniq,want,label+': all '+want+' guides listed');
    assert.equal(await page.locator('.gf-states li a').count(),51,label+': every state in the by-state list');
    assert.ok((await page.locator('.gf-states li a').evaluateAll(els=>els.map(a=>a.getAttribute('href')))).every(h=>/^(\.\.)?\/states\/.+-life-and-health-practice-exam(\.html)?#licensing$/.test(h)),label+': by-state links open the licensing steps');
    for(const a of await page.locator('.gf-states li a').all())assert.equal(await reachable(await a.getAttribute('href')),200,label+': state guide link works');
    for(let i=0;i<n;i++){
      const r=rows.nth(i);
      assert.equal(await r.locator('.gf-thumb svg[aria-hidden="true"]').count(),1,label+': row '+i+' picture');
      assert.ok((await r.locator('.gf-kick').textContent()).trim().length>3,label+': row '+i+' kicker');
      assert.ok((await r.locator('h3').textContent()).trim().length>5,label+': row '+i+' title');
      assert.ok((await r.locator('.gf-sum').textContent()).trim().length>10,label+': row '+i+' summary');
      assert.match(await r.locator('.gf-meta').textContent(),/\d+ min read/,label+': row '+i+' reading time');
      assert.equal(await reachable(await r.getAttribute('href')),200,label+': row '+i+' link');
    }
    // Issue #1158: one section per field, in registry order, each keeping the exam timeline inside it
    assert.deepEqual(await page.locator('.gf-main .hub-field-h').allTextContents(),['Insurance','Securities','Real Estate','Transportation','Mortgage','Healthcare'],label+': field sections');
    const order=['Getting started','Studying','Exam week','After the exam','How to get licensed, by state'];
    for(const sec of await page.locator('.gf-main .hub-field').all()){
      const st=await sec.locator('.gf-stage').allTextContents();
      assert.ok(st.length>=(['field-insurance','field-securities'].includes(await sec.getAttribute('id'))?3:1),label+': field keeps its timeline');  // #1749: new fields start with one stage
      assert.deepEqual(st,order.filter(x=>st.includes(x)),label+': timeline in order inside the field');
      assert.equal(await sec.locator('.field-icon').count(),1,label+': field icon heading');
    }
    assert.equal(await page.locator('.gf-main #field-insurance #stage-states').count(),1,label+': by-state list sits under insurance');
    // the rail: four path stops that link to guides, the author, and two working tools
    const stops=page.locator('.gf-path:not([hidden]) li');
    assert.equal(await stops.count(),4,label+': exam path stops');
    for(let i=0;i<4;i++)assert.equal(await reachable(await stops.nth(i).locator('a').getAttribute('href')),200,label+': path stop '+(i+1));
    assert.match(await page.locator('.gf-author').textContent(),/Trevor J\. Phillips/,label+': author block');
    const tools=page.locator('.gf-tools a');
    assert.equal(await tools.count(),4,label+': four tools (get licensed, retake rules, pass rates #1751, practice; #1051)');
    for(let i=0;i<4;i++)assert.equal(await reachable(await tools.nth(i).getAttribute('href')),200,label+': tool '+i);
    // layout: rail beside the list on desktop and below it on phones; nothing wider than the screen
    const pos=await page.evaluate(()=>{const m=document.querySelector('.gf-main').getBoundingClientRect(),r=document.querySelector('.gf-rail').getBoundingClientRect();return {beside:r.left>=m.right-1,below:r.top>=m.bottom-1};});
    if(width>900)assert.equal(pos.beside,true,label+': rail beside the list');
    else assert.equal(pos.below,true,label+': rail below the list');
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),label+': horizontal overflow');
    const thumb=await page.locator('.gf-thumb').first().boundingBox();
    assert.ok(Math.abs(thumb.width/thumb.height-1.5)<0.05,label+': cover picture is 3:2');
    assert.deepEqual(errors,[],label+': page errors');
  }
  // Issue #1064: the track toggle filters the list and swaps the exam path; #securities links straight to it
  await page.setViewportSize({width:1280,height:900});
  await page.goto(origin+'/guides/index.html');
  await page.evaluate(()=>{try{localStorage.removeItem('ptl-guides-track')}catch(e){}});
  await page.reload();
  const toggle=page.locator('.gf-tracks button');
  assert.deepEqual(await toggle.allTextContents(),['All','Insurance','Securities','Real estate','Transportation','Mortgage','Healthcare'],'track buttons');
  assert.equal(await page.locator('.gf-tracks button[aria-pressed="true"]').textContent(),'All','All pressed by default');
  const allRows=await page.locator('.gf-main li[data-track]:visible').count();
  const visTracks=()=>page.locator('.gf-main li[data-track]:visible').evaluateAll(els=>[...new Set(els.map(e=>e.dataset.track))].sort());
  const pathTrack=()=>page.locator('.gf-path:not([hidden])').getAttribute('data-track');
  for(const t of ['securities','insurance']){
    await page.locator(`.gf-tracks button[data-track="${t}"]`).click();
    assert.equal(await page.locator(`.gf-tracks button[data-track="${t}"]`).getAttribute('aria-pressed'),'true',t+': pressed');
    for(const v of await visTracks())assert.ok([t,'general'].includes(v),t+': only '+t+' guides shown, saw '+v);
    assert.ok(await page.locator('.gf-main li[data-track]:visible').count()<allRows,t+': list is filtered');
    assert.equal(await pathTrack(),t,t+': exam path follows the toggle');
    assert.equal(await page.locator('.gf-path:not([hidden]) li').count(),4,t+': four path stops');
    for(const a of await page.locator('.gf-path:not([hidden]) li a').all()){
      const href=await a.getAttribute('href');
      assert.equal(await reachable(href),200,t+': path link works');
      assert.ok(href.includes(t),t+': path stop is a '+t+' guide ('+href+')');
    }
    assert.equal(await page.locator('#stage-states').isVisible(),t==='insurance',t+': by-state list only under insurance');
    for(const sec of await page.locator('.gf-main .gf-sec:visible').all())assert.ok(await sec.locator('li[data-track]:visible, .gf-states').count()>0,t+': no empty sections');
  }
  await page.locator('.gf-tracks button[data-track="all"]').click();
  assert.equal(await page.locator('.gf-main li[data-track]:visible').count(),allRows,'All shows every guide again');
  await page.goto(origin+'/guides/index.html#securities');
  assert.equal(await pathTrack(),'securities','#securities opens the securities view');
  assert.deepEqual(errors,[],'toggle: page errors');
  // article pages: serif headings, and the next and related cards carry a cover picture
  await page.setViewportSize({width:1280,height:900});
  await page.goto(origin+'/guides/insurance-exam-week-before.html');
  assert.match(await page.evaluate(()=>getComputedStyle(document.querySelector('.guide .mast h1')).fontFamily),/Source Serif 4/,'article headline is serif');
  assert.match(await page.evaluate(()=>getComputedStyle(document.querySelector('.guide-text h2')).fontFamily),/Source Serif 4/,'article section headings are serif');
  assert.equal(await page.locator('.next-guide .guide-card .gc-art svg').count(),1,'next guide card has a picture');
  assert.ok(await page.locator('.related .guide-card .gc-art svg').count()>=1,'related guide card has a picture');
  assert.ok(await page.evaluate(()=>document.fonts.check('700 20px "Source Serif 4"')),'serif font file loads');
  await browser.close();
  console.log('Guides front page list, rail, serif headings and layout checks passed.');
})().catch(e=>{console.error(e);process.exit(1);});
