// Issue #708: dark inner pages have lifted card surfaces, 1px borders, plain h2s (#1413) and AA text on them.
// Build and serve site/dist on localhost:8765, then run with Playwright installed.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname),'Local build only.');
const rgb=s=>s.match(/[\d.]+/g).slice(0,3).map(Number);
const lum=c=>{const [r,g,b]=c.map(v=>{v/=255;return v<=0.03928?v/12.92:((v+0.055)/1.055)**2.4;});return 0.2126*r+0.7152*g+0.0722*b;};
const ratio=(a,b)=>{const [x,y]=[lum(a),lum(b)].sort((p,q)=>q-p);return (x+0.05)/(y+0.05);};
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
  const page=await browser.newPage({viewport:{width:1280,height:900}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  await page.goto(origin+'/states/ohio-life-and-health-practice-exam.html');
  await page.evaluate(()=>document.documentElement.setAttribute('data-theme','dark'));
  const info=await page.evaluate(()=>{
    const cs=(sel,prop)=>{const el=document.querySelector(sel);return el?getComputedStyle(el)[prop]:null;};
    const facts=document.querySelector('.facts');
    return {
      factsBg:cs('.facts','backgroundColor'),factsBorder:cs('.facts','borderTopWidth'),factsShadow:cs('.facts','boxShadow'),
      cardBg:cs('.card','backgroundColor'),cardBorder:cs('.card','borderTopWidth'),
      h2:cs('section.block > h2','backgroundImage'),
      head:cs('.page-head','boxShadow'),
      ink:getComputedStyle(facts.querySelector('dt')).color,muted:getComputedStyle(document.querySelector('.callout')||facts).color,
      link:getComputedStyle(document.querySelector('.facts a')||document.querySelector('a')).color,
    };
  });
  assert.equal(info.factsBg,'rgb(19, 26, 63)','facts panel uses the lifted surface');
  assert.equal(info.factsBorder,'1px');
  assert.equal(info.factsShadow,'none');
  assert.equal(info.cardBg,'rgb(19, 26, 63)','quiz card uses the lifted surface');
  assert.equal(info.cardBorder,'1px');
  assert.equal(info.h2,'none','section headings are plain in dark mode (#1413)');
  assert.match(info.head,/rgba\(255, 225, 77/,'page head has a soft yellow rule');
  const surface=rgb(info.factsBg);
  for(const k of ['ink','link']) assert.ok(ratio(rgb(info[k]),surface)>=4.5,k+' on the card surface meets AA');
  assert.ok(ratio([166,174,203],surface)>=4.5,'muted text on the card surface meets AA');
  // light mode is unchanged
  await page.evaluate(()=>document.documentElement.setAttribute('data-theme','light'));
  assert.deepEqual(await page.locator('.facts').evaluate(el=>{const s=getComputedStyle(el);return [s.borderTopWidth,s.boxShadow];}),['1px','none'],'light cards use the flat 1px card style (#1413)');
  assert.deepEqual(errors,[]);
  await browser.close();console.log('Dark mode depth checks passed.');
})().catch(e=>{console.error(e);process.exit(1);});
