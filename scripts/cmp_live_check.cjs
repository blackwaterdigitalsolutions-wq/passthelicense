// Live check of Google's consent banner (Privacy & messaging CMP) on the real site (issue #886).
// Not a CI test: it needs the internet and reads what Google serves right now.
//
//   node scripts/cmp_live_check.cjs                       (home page, European message forced)
//   node scripts/cmp_live_check.cjs https://passthelicense.com/exams?fc=alwaysshow&fctype=gdpr
//
// "fc=alwaysshow&fctype=gdpr" is Google's documented test switch: it shows the published European
// regulations message whatever the visitor's region (AdSense Help, "Test your messages",
// https://support.google.com/adsense/answer/10924669). Without it, run from an EEA/UK IP.
//
// It reports each link in the chain, so a failure points at the right place:
//   1. AdSense loader (adsbygoogle.js) requested                        -> our page
//   2. show_ads_impl.js requested (the loader's main script)             -> Google loader
//   3. fundingchoicesmessages.google.com/i/<pub> requested (the CMP)    -> Google loader / CSP
//   4. __tcfapi defined and ping says cmpLoaded                          -> CMP running
//   5. A message was served: ping displayStatus "visible" and the
//      .fc-consent-root dialog is on screen                             -> AdSense message delivery
// If 1-4 pass and 5 fails, the page and the CMP are fine and Google is not returning a message
// for this site; that is fixed in AdSense (message site list, site status), not in our code.
// Uses HTTPS_PROXY when set. Screenshot: /tmp/ptl-cmp-check.png
const {chromium}=require('playwright');
const url=process.argv[2]||'https://passthelicense.com/?fc=alwaysshow&fctype=gdpr';

(async()=>{
  const proxy=process.env.HTTPS_PROXY||process.env.https_proxy;
  const browser=await chromium.launch(proxy?{proxy:{server:proxy}}:{});
  const page=await (await browser.newContext({viewport:{width:1280,height:900}})).newPage();
  const seen={loader:false,impl:false,cmp:false},blocked=[];
  page.on('request',r=>{
    const u=r.url();
    if(/pagead2\.googlesyndication\.com\/pagead\/js\/adsbygoogle\.js/.test(u))seen.loader=true;
    if(/\/pagead\/managed\/js\/adsense\/[^/]+\/show_ads_impl/.test(u))seen.impl=true;
    if(/fundingchoicesmessages\.google\.com\/i\//.test(u))seen.cmp=true;
  });
  page.on('console',m=>{if(/Content Security Policy|Refused to/i.test(m.text()))blocked.push(m.text().slice(0,200));});
  await page.goto(url,{waitUntil:'load',timeout:60000});
  await page.waitForTimeout(15000);
  const ping=await page.evaluate(()=>new Promise(res=>{
    if(typeof window.__tcfapi!=='function')return res(null);
    try{window.__tcfapi('ping',2,d=>res(d));}catch(e){res(null);}
    setTimeout(()=>res(null),5000);
  }));
  const dialog=await page.locator('.fc-consent-root').first().isVisible().catch(()=>false);
  await page.screenshot({path:'/tmp/ptl-cmp-check.png'});
  await browser.close();

  const rows=[
    ['AdSense loader requested',seen.loader],
    ['show_ads_impl.js requested',seen.impl],
    ['CMP script requested (fundingchoicesmessages /i/)',seen.cmp],
    ['__tcfapi defined, cmpLoaded',!!(ping&&ping.cmpLoaded)],
    ['Message shown (displayStatus visible, dialog on screen)',!!(ping&&ping.displayStatus==='visible'&&dialog)],
  ];
  console.log('URL: '+url);
  rows.forEach(([k,v],i)=>console.log(`${i+1}. ${v?'yes':'NO '}  ${k}`));
  if(ping)console.log('TCF ping: '+JSON.stringify({gdprApplies:ping.gdprApplies,cmpStatus:ping.cmpStatus,displayStatus:ping.displayStatus,cmpId:ping.cmpId}));
  if(blocked.length)console.log('CSP blocks:\n  '+blocked.join('\n  '));
  const first=rows.findIndex(r=>!r[1]);
  console.log(first<0?'Result: the banner is served and shown.':
    first===4?'Result: the page and the CMP load fine; Google returned no message for this site (check AdSense).':
    'Result: the chain stops at step '+(first+1)+'.');
})().catch(e=>{console.error(e);process.exit(1);});
