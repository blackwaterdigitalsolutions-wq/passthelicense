// Issue #1413: one card style across the site. Cards and boxes are flat (1px border, no hard offset shadow) and
// section headings are plain (no highlighter stripe), in light and dark. Pressable controls keep their offset
// shadow (primary buttons, flashcard picks), as do the header and its menu (#1414) and guide articles (#1417).
// Build and serve site/dist on localhost:8765, then run with Playwright installed.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const origin=process.env.PTL_TEST_ORIGIN||'http://127.0.0.1:8765';
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname),'Local build only.');
const pages=['/index.html','/exams.html','/sie-practice-test.html','/life-health-practice-test.html',
  '/states/texas-life-and-health-practice-exam.html','/flashcards/index.html','/flashcards/life-health.html',
  '/guides/index.html','/topics.html','/paths/index.html','/paths/insurance-agent.html','/glossary/index.html','/cheat-sheets/index.html',
  '/insurance.html','/transportation.html'];  // field pages with the state picker
const exempt='.btn, .fc-btn, .fc-pick-body, .xpick span, header.top, header.top *, .ptl-pop, .guide-text *';
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-gpu','--no-zygote','--single-process']});
  const errors=[];
  const page=await browser.newPage({viewport:{width:1280,height:900}});page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  for(const scheme of ['light','dark']){
    for(const path of pages){
      await page.goto(origin+path);
      await page.evaluate(t=>document.documentElement.setAttribute('data-theme',t),scheme);
      const bad=await page.evaluate(ex=>{const out=[];
        for(const el of document.querySelectorAll('main *, .hero, .hero *')){
          if(el.matches(ex)||(el.offsetParent===null&&getComputedStyle(el).position!=='fixed'))continue;
          const s=getComputedStyle(el),m=/(-?\d+(?:\.\d+)?)px (-?\d+(?:\.\d+)?)px 0px/.exec(s.boxShadow);
          if(m&&(Math.abs(+m[1])>=2||Math.abs(+m[2])>=2))out.push('offset shadow on '+el.tagName.toLowerCase()+'.'+String(el.className).trim().replace(/\s+/g,'.'));
          if(/^H[1-3]$/.test(el.tagName)&&/linear-gradient/.test(s.backgroundImage))out.push('highlighter on '+el.tagName.toLowerCase()+' "'+el.textContent.trim().slice(0,40)+'"');
        }
        return [...new Set(out)];},exempt);
      assert.deepEqual(bad,[],scheme+' '+path);
    }
  }
  assert.deepEqual(errors,[]);
  await browser.close();console.log('Flat cards and plain headings on '+pages.length+' page types, light and dark, passed.');
})().catch(e=>{console.error(e);process.exit(1);});
