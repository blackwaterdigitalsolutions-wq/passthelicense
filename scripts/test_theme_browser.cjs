// Build and serve site/dist at localhost:8765, then run with Playwright.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['127.0.0.1','localhost'].includes(new URL(origin).hostname));

function luminance(rgb){
  const c=rgb.match(/[\d.]+/g).slice(0,3).map(Number).map(v=>v/255)
    .map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4);
  return c[0]*.2126+c[1]*.7152+c[2]*.0722;
}
function ratio(a,b){const x=[luminance(a),luminance(b)].sort((a,b)=>b-a);return (x[0]+.05)/(x[1]+.05);}

(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
  const page=await browser.newPage({colorScheme:'light',viewport:{width:320,height:900}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  await page.addInitScript(()=>{
    if(!sessionStorage.getItem('theme-seeded')){
      localStorage.setItem('ptl-theme','dark');sessionStorage.setItem('theme-seeded','1');
    }
  });
  await page.goto(origin+'/index.html');
  const state=()=>page.evaluate(()=>{
    const probe=document.createElement('span');probe.style.color='var(--link)';document.body.appendChild(probe);
    const link=getComputedStyle(probe).color;probe.remove();
    return {choice:document.querySelector('#theme-choice').value,
      theme:document.documentElement.getAttribute('data-theme'),bg:getComputedStyle(document.body).backgroundColor,
      ink:getComputedStyle(document.body).color,link};
  });
  let s=await state();
  assert.equal(s.choice,'dark');assert.equal(s.theme,'dark');
  assert.ok(ratio(s.ink,s.bg)>=4.5);
  assert.ok(ratio(s.link,s.bg)>=4.5);
  await page.locator('[data-sample]:not([hidden]) .choice').first().waitFor();
  const wrong=await page.evaluate(()=>((()=>{const b=document.querySelector('[data-sample]:not([hidden])');return window.SAMPLE_QUESTIONS[b.getAttribute('data-sample')].a;})()+1)%4);
  await page.locator('[data-sample]:not([hidden]) [data-k="'+wrong+'"]').click();
  await page.waitForTimeout(150); // let the answer-bubble color transition finish
  for(const kind of ['right','wrong']){
    const bubble=await page.locator('[data-sample]:not([hidden]) .choice.'+kind+' .k').evaluate(el=>{
      const style=getComputedStyle(el);return {fg:style.color,bg:style.backgroundColor};
    });
    assert.ok(ratio(bubble.fg,bubble.bg)>=4.5,kind+' answer contrast in manual dark: '+JSON.stringify(bubble));
  }
  assert.equal(await page.evaluate(()=>{
    const script=document.querySelector('script[src*="/theme.js"]');
    const css=document.querySelector('link[href*="/site.css"]');
    return !!(script.compareDocumentPosition(css)&Node.DOCUMENT_POSITION_FOLLOWING);
  }),true,'theme script runs before stylesheet and first paint');
  const openAppearance=async()=>{if(!await page.locator('.appearance-nav').evaluate(el=>el.open))await page.locator('.appearance-nav > summary').click();};
  // A native select can be changed from the keyboard and saves the choice.
  await page.locator('.menu-btn').focus();await page.keyboard.press('Enter');
  await openAppearance();await page.locator('#theme-choice').focus();
  await page.keyboard.press('Home');await page.keyboard.press('ArrowDown');
  s=await state();assert.equal(s.choice,'light');assert.equal(s.theme,'light');
  assert.equal(await page.evaluate(()=>localStorage.getItem('ptl-theme')),'light');
  await page.reload();s=await state();assert.equal(s.theme,'light');
  assert.ok(ratio(s.ink,s.bg)>=4.5);assert.ok(ratio(s.link,s.bg)>=4.5);
  await page.emulateMedia({colorScheme:'dark'});
  assert.equal((await state()).theme,'light','Manual light overrides a dark OS');
  await page.emulateMedia({colorScheme:'light'});
  await page.locator('.menu-btn').click();
  await openAppearance();await page.locator('#theme-choice').selectOption('system');
  assert.equal((await state()).theme,'light');
  await page.emulateMedia({colorScheme:'dark'});
  await page.waitForFunction(()=>document.documentElement.getAttribute('data-theme')==='dark');
  assert.equal((await state()).theme,'dark','System tracks an OS theme change');
  await page.emulateMedia({colorScheme:'light'});
  await page.waitForFunction(()=>document.documentElement.getAttribute('data-theme')==='light');
  assert.equal((await state()).theme,'light');

  // Issue #389: in light mode the checked license card is highlighter yellow, the other stays paper.
  // (#1393: the picker moved off the homepage; the insurance field page keeps it.)
  await page.goto(origin+'/insurance.html');
  const cards=page.locator('.xpick').first().locator('input');
  assert.ok(await cards.count()>=2);
  await cards.nth(1).check({force:true});
  const cardBg=i=>cards.nth(i).evaluate(el=>getComputedStyle(el.nextElementSibling).backgroundColor);
  const hl=await page.evaluate(()=>{
    const p=document.createElement('span');p.style.backgroundColor='var(--hl)';document.body.appendChild(p);
    const c=getComputedStyle(p).backgroundColor;p.remove();return c;
  });
  assert.equal(await cardBg(1),hl,'checked license card is highlighted in light mode');
  assert.notEqual(await cardBg(0),hl,'unchecked license card is not highlighted');
  await cards.nth(0).check({force:true});
  assert.equal(await cardBg(0),hl,'highlight follows the selection');
  assert.notEqual(await cardBg(1),hl);

  // The About logo follows the manual choice, even when the OS has the opposite choice.
  await page.goto(origin+'/about.html');
  await page.locator('.menu-btn').click();
  await openAppearance();await page.locator('#theme-choice').selectOption('dark');
  assert.equal(await page.locator('.about-logo .for-dark').evaluate(el=>getComputedStyle(el).display),'inline');
  assert.equal(await page.locator('.about-logo .for-light').evaluate(el=>getComputedStyle(el).display),'none');
  await page.setViewportSize({width:1280,height:900});
  await page.reload();assert.equal((await state()).theme,'dark');
  await openAppearance();await page.locator('#theme-choice').selectOption('light');
  assert.equal(await page.locator('.about-logo .for-dark').evaluate(el=>getComputedStyle(el).display),'none');
  assert.equal(await page.locator('.about-logo .for-light').evaluate(el=>getComputedStyle(el).display),'block');
  assert.deepEqual(errors,[]);
  await browser.close();
  console.log('Theme choice, persistence, system changes, keyboard selection, contrast, and logos passed.');
})().catch(e=>{console.error(e);process.exit(1);});

