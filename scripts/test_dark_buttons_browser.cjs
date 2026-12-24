// Build and serve site/dist at localhost:8765, then run with Playwright.
// Issue #347: buttons keep readable text and a clear primary/secondary
// hierarchy in manual Dark and System-dark, in normal, hover and focus states.
// Issue #1841: the main button is yellow in dark mode and navy in light mode, with no hard shadow; the footer
// button is yellow in both because the footer is navy.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['127.0.0.1','localhost'].includes(new URL(origin).hostname));

function parse(rgb){const v=rgb.match(/[\d.]+/g).map(Number);return {c:v.slice(0,3),a:v.length>3?v[3]:1};}
function luminance(c){
  return c.map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4)
    .reduce((s,v,i)=>s+v*[.2126,.7152,.0722][i],0);
}
function ratio(a,b){const x=[luminance(a),luminance(b)].sort((p,q)=>q-p);return (x[0]+.05)/(x[1]+.05);}

// Text color and the background actually behind the text: the button's own
// fill, or the nearest opaque ancestor when the button is transparent.
async function colors(loc){
  return loc.evaluate(el=>{
    const fg=getComputedStyle(el).color;
    let own=getComputedStyle(el).backgroundColor,n=el,bg=own;
    while(n&&/rgba\(.*,\s*0\)$|transparent/.test(bg)){n=n.parentElement;bg=n?getComputedStyle(n).backgroundColor:'rgb(255, 255, 255)';}
    return {fg,bg,own};
  });
}

const CASES=[
  {page:'/insurance.html',sel:'.state-pick button.btn.go',name:'Start practicing',kind:'go'},
  {page:'/index.html',sel:'footer button.btn.go',name:'footer Subscribe',kind:'go'},
  {page:'/404.html',sel:'.actions a.btn:not(.ghost):not(.go)',name:'404 primary',kind:'go'},
  {page:'/404.html',sel:'.actions a.btn.ghost',name:'404 secondary',kind:'ghost'},
  {page:'/topics/property-causes-of-loss.html',sel:'a.btn.ghost',name:'topic secondary',kind:'ghost'},
];

(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
  const errors=[];
  const page=await browser.newPage({colorScheme:'light',viewport:{width:1100,height:900}});
  page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  for(const mode of ['manual-dark','system-dark']){
    await page.goto(origin+'/index.html');
    if(mode==='manual-dark'){await page.evaluate(()=>localStorage.setItem('ptl-theme','dark'));await page.emulateMedia({colorScheme:'light'});}
    else{await page.evaluate(()=>localStorage.setItem('ptl-theme','system'));await page.emulateMedia({colorScheme:'dark'});}
    for(const t of CASES){
      await page.goto(origin+t.page);
      assert.equal(await page.evaluate(()=>document.documentElement.getAttribute('data-theme')),'dark',mode+' applies dark on '+t.page);
      const btn=page.locator(t.sel).first();
      await btn.scrollIntoViewIfNeeded();
      const states={normal:async()=>{await page.mouse.move(0,0);},hover:async()=>{await btn.hover();},focus:async()=>{await page.mouse.move(0,0);await btn.focus();}};
      for(const [st,act] of Object.entries(states)){
        await act();await page.waitForTimeout(60);
        const c=await colors(btn);
        const r=ratio(parse(c.fg).c,parse(c.bg).c);
        assert.ok(r>=4.5,`${mode} ${t.name} ${st}: ${r.toFixed(2)}:1 ${JSON.stringify(c)}`);
        const own=parse(c.own);
        if(t.kind==='go') assert.ok(own.a===1&&own.c[0]>200&&own.c[1]>180&&own.c[2]<150,`${mode} ${t.name} ${st} keeps the yellow primary fill: ${c.own}`);
        if(t.kind==='ghost'){
          const body=parse(await page.evaluate(()=>getComputedStyle(document.body).backgroundColor)).c;
          assert.ok(own.a===0||luminance(own.c)<luminance(body)+.03,`${mode} ${t.name} ${st} stays outlined, not filled: ${c.own}`);
        }
      }
    }
  }
  await page.goto(origin+'/index.html');await page.evaluate(()=>localStorage.setItem('ptl-theme','light'));await page.emulateMedia({colorScheme:'light'});
  for(const t of CASES.filter(x=>x.kind==='go')){
    await page.goto(origin+t.page);await page.mouse.move(0,0);
    const btn=page.locator(t.sel).first(),c=await colors(btn),own=parse(c.own),r=ratio(parse(c.fg).c,parse(c.bg).c);
    assert.ok(r>=4.5,`light ${t.name}: ${r.toFixed(2)}:1`);
    if(t.page==='/index.html')assert.ok(own.c[0]>200&&own.c[2]<150,`light ${t.name} stays yellow on the navy footer: ${c.own}`);
    else assert.ok(own.a===1&&own.c[2]>own.c[0]+60,`light ${t.name} is navy: ${c.own}`);
    assert.equal(await btn.evaluate(el=>getComputedStyle(el).boxShadow),'none',`light ${t.name} has no hard shadow`);
  }
  await browser.close();
  assert.deepEqual(errors,[]);
  console.log('dark button contrast and hierarchy: ok');
})().catch(e=>{console.error(e);process.exit(1);});
