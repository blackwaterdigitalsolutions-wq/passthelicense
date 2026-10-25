// Issue #477: the guides index has a masthead with the exam roadmap and a card with a thumbnail
// for every listed guide. Build and serve site/dist at localhost:8765, then run with Playwright.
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
  for(const [width,theme] of [[1280,'light'],[1280,'dark'],[360,'light']]){
    const label=`${width}px ${theme}`;
    errors.length=0;
    await page.setViewportSize({width,height:900});
    await page.goto(origin+'/guides/index.html');
    await page.evaluate(t=>localStorage.setItem('ptl-theme',t),theme);
    await page.reload();
    assert.equal(await page.evaluate(()=>document.documentElement.getAttribute('data-theme')),theme,label+': theme applied');
    assert.equal((await page.locator('h1').innerText()).replace(/\s+/g,' ').trim(),'Insurance exam guides',label+': h1');
    // roadmap: four numbered stops, each linking to a real guide page
    const stops=page.locator('.roadmap li');
    assert.equal(await stops.count(),4,label+': roadmap stops');
    for(let i=0;i<4;i++){
      const a=stops.nth(i).locator('a');
      assert.equal(await a.count(),1,label+': roadmap stop '+(i+1)+' links to a guide');
      const href=await a.getAttribute('href');
      const url=new URL(href,origin+'/guides/index.html');
      if(!/\.[a-z]+$/.test(url.pathname))url.pathname+='.html';  // the site uses clean URLs; the test server needs the file name
      const res=await page.request.get(url.href);
      assert.equal(res.status(),200,label+': '+href);
    }
    // every guide tile has decorative art, a title, a summary and a reading time
    const tiles=page.locator('.gtile');
    const n=await tiles.count();
    assert.ok(n>=6,label+': expected guide and tool tiles, got '+n);
    for(let i=0;i<n;i++){
      const t=tiles.nth(i);
      assert.equal(await t.locator('.gtile-art svg[aria-hidden="true"]').count(),1,label+': tile '+i+' art');
      assert.ok((await t.locator('h3').innerText()).trim().length>5,label+': tile '+i+' title');
      assert.ok((await t.locator('.gsum').innerText()).trim().length>10,label+': tile '+i+' summary');
      const box=await t.locator('.gtile-art').boundingBox();
      assert.ok(Math.abs(box.width/box.height-2)<0.05,label+': tile '+i+' art is 2:1, got '+(box.width/box.height).toFixed(2));
    }
    assert.ok(await page.locator('.gmeta',{hasText:'min read'}).count()>=4,label+': reading times');
    // no sideways scroll, nothing wider than the screen
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),label+': horizontal overflow');
    // one column on phones, two on desktop
    const cols=await page.evaluate(()=>getComputedStyle(document.querySelector('.guide-grid')).gridTemplateColumns.split(' ').length);
    assert.equal(cols,width<=700?1:2,label+': grid columns');
    assert.deepEqual(errors,[],label+': page errors');
  }
  // next and related guide cards carry a thumbnail too
  await page.setViewportSize({width:1280,height:900});
  await page.goto(origin+'/guides/insurance-exam-week-before.html');
  assert.ok(await page.locator('.next-guide .guide-card .gc-art svg').count()===1,'next guide card has a thumbnail');
  assert.ok(await page.locator('.related .guide-card .gc-art svg').count()>=1,'related guide card has a thumbnail');
  await browser.close();
  console.log('Guides index roadmap, tiles, thumbnails and layout checks passed.');
})().catch(e=>{console.error(e);process.exit(1);});
