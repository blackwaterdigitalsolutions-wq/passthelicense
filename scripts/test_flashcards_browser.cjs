// Flashcard study tool (issue #466). Builds its own site with the sample cards (test_flashcards.py
// --browser-fixture) and serves it, because the live card banks are empty until the first batch merges.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process'),http=require('node:http'),fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'ptl-fc-'));
const dist=execFileSync('python3',[path.join(__dirname,'test_flashcards.py'),'--browser-fixture',tmp],{encoding:'utf8'}).trim();
const types={'.html':'text/html','.js':'text/javascript','.css':'text/css','.svg':'image/svg+xml','.woff2':'font/woff2'};
const server=http.createServer((req,res)=>{
  let p=decodeURIComponent(new URL(req.url,'http://x').pathname);if(p.endsWith('/'))p+='index.html';
  let f=path.join(dist,p);if(!f.startsWith(dist)){res.writeHead(403);return res.end();}
  if(!fs.existsSync(f)&&fs.existsSync(f+'.html'))f+='.html';
  if(!fs.existsSync(f)||fs.statSync(f).isDirectory()){res.writeHead(404);return res.end();}
  res.writeHead(200,{'content-type':types[path.extname(f)]||'application/octet-stream'});res.end(fs.readFileSync(f));
});
(async()=>{
  await new Promise(r=>server.listen(0,'127.0.0.1',r));
  const origin='http://127.0.0.1:'+server.address().port,url=origin+'/flashcards/life-health/';
  const browser=await chromium.launch({headless:true,executablePath:process.env.PTL_TEST_BROWSER_PATH||chromium.executablePath(),args:['--no-sandbox']});
  try{
    const page=await browser.newPage({viewport:{width:390,height:844}}),errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
    const card=page.locator('[data-r=card]'),count=()=>page.locator('[data-r=count]').innerText();
    const front=()=>page.locator('[data-r=front]').innerText();
    const study=page.locator('[data-r=study]'),done=page.locator('[data-r=done]');
    const deck=JSON.parse(fs.readFileSync(path.join(dist,'assets/q-fc-life-health.js'),'utf8').replace(/^window\.FC_CARDS=/,'').replace(/;\s*$/,''));
    const n=deck.length;assert.ok(n>=4,'sample deck has cards');

    await page.goto(url);
    let loaded=await page.evaluate(()=>Array.isArray(window.FC_CARDS));
    assert.equal(loaded,false,'deck file loads on Start, not with the page');
    await page.locator('[data-a=start]').click();await study.waitFor({state:'visible'});
    assert.equal(await front(),deck[0].term,'term on the front by default');
    assert.equal(await count(),'0 of '+n+', 0 still learning');

    // flip: tap, then Space from the page
    assert.equal(await card.getAttribute('aria-pressed'),'false');
    await card.click();
    assert.equal(await card.getAttribute('aria-pressed'),'true','tap flips');
    assert.equal(await page.locator('.fc-back').getAttribute('aria-hidden'),'false');
    await page.locator('h1').click();await page.keyboard.press('Space');
    assert.equal(await card.getAttribute('aria-pressed'),'false','Space flips back');

    // buttons and keyboard
    await page.locator('[data-a=got]').click();
    assert.equal(await count(),'1 of '+n+', 0 still learning');
    assert.equal(await card.getAttribute('aria-pressed'),'false','next card starts on the front');
    assert.match(await page.locator('[data-r=live]').innerText(),/Got it\. 1 of/);
    await page.keyboard.press('ArrowLeft');
    assert.equal(await count(),'1 of '+n+', 1 still learning','Left arrow = still learning');
    await page.keyboard.press('z');
    assert.equal(await count(),'1 of '+n+', 0 still learning','Z undoes');
    assert.equal(await front(),deck[1].term,'undo brings the card back');

    // swipe right = got it, swipe left = still learning; a short drag does nothing
    const box=await card.boundingBox(),cx=box.x+box.width/2,cy=box.y+box.height/2;
    const swipe=async dx=>{await page.mouse.move(cx,cy);await page.mouse.down();for(let i=1;i<=6;i++)await page.mouse.move(cx+dx*i/6,cy);await page.mouse.up();};
    await swipe(30);
    assert.equal(await count(),'1 of '+n+', 0 still learning','short drag does not mark');
    assert.equal(await card.getAttribute('aria-pressed'),'false','a drag is not a tap');
    await swipe(-160);
    assert.equal(await count(),'1 of '+n+', 1 still learning','swipe left = still learning');
    await swipe(160);
    assert.equal(await count(),'2 of '+n+', 1 still learning','swipe right = got it');

    // progress survives a reload
    await page.reload();
    await page.locator('[data-r=resume]').waitFor({state:'visible'});
    assert.match(await page.locator('[data-r=resume-text]').innerText(),/2 of \d+ got it, 1 still learning/);
    assert.equal(await page.locator('[data-a=start]').isVisible(),false,'Continue or Start over, not a third button');
    await page.locator('[data-a=resume]').click();await study.waitFor({state:'visible'});
    assert.equal(await count(),'2 of '+n+', 1 still learning','progress restored');

    // still-learning cards keep coming back until every card is Got it
    const seen=[];let guard=0;
    while(await study.isVisible()&&guard++<50){seen.push(await front());await page.locator('[data-a=got]').click();}
    assert.equal(seen[seen.length-1],deck[1].term,'the still-learning card comes back at the end');
    await done.waitFor({state:'visible'});
    assert.match(await page.locator('[data-r=summary]').innerText(),new RegExp('You got all '+n+' cards\\. 1 card needed another look'));
    const drill=page.locator('[data-a=drill]');
    assert.equal(await drill.innerText(),'Drill the 1 you missed');

    // drill the missed card only
    await drill.click();await study.waitFor({state:'visible'});
    assert.equal(await count(),'0 of 1, 0 still learning','drill deck holds only missed cards');
    assert.equal(await front(),deck[1].term);
    await page.locator('[data-a=learn]').click();
    assert.equal(await front(),deck[1].term,'a still-learning card comes back');
    await page.locator('[data-a=got]').click();
    await done.waitFor({state:'visible'});

    // options: definition first
    await page.locator('[data-a=topics]').last().click();
    await page.locator('[data-r=deffirst]').check();
    await page.locator(await page.locator('[data-a=start]').isVisible()?'[data-a=start]':'[data-a=restart]').click();
    await study.waitFor({state:'visible'});
    assert.equal(await front(),deck[0].def,'definition first');

    // a topic deck holds only that topic
    await page.locator('[data-a=topics]').first().click();
    const topic=deck[deck.length-1].t,inTopic=deck.filter(c=>c.t===topic).length;
    await page.locator('[data-r=topic]').selectOption(topic);
    await page.locator('[data-a=start]').click();await study.waitFor({state:'visible'});
    assert.equal(await count(),'0 of '+inTopic+', 0 still learning','topic filter');

    // deep link opens that card first
    const target=deck[deck.length-1];
    await page.goto(url+'#'+target.id);await study.waitFor({state:'visible'});
    assert.equal(await page.locator('[data-r=card]').getAttribute('data-id'),target.id,'deep link card first');

    // storage blocked: the tool still works
    const blocked=await browser.newPage({viewport:{width:1280,height:900}});
    await blocked.addInitScript(()=>{Object.defineProperty(window,'localStorage',{get(){throw new Error('blocked');}});});
    blocked.on('pageerror',e=>errors.push(e.message));
    await blocked.goto(url);await blocked.locator('[data-a=start]').click();
    await blocked.locator('[data-r=study]').waitFor({state:'visible'});
    await blocked.keyboard.press('ArrowRight');
    assert.equal(await blocked.locator('[data-r=count]').innerText(),'1 of '+n+', 0 still learning');

    // reduced motion: the flip is instant
    await page.emulateMedia({reducedMotion:'reduce'});await page.goto(url);
    await page.locator('[data-a=resume]').click();
    await study.waitFor({state:'visible'});
    const dur=await page.evaluate(()=>getComputedStyle(document.querySelector('.fc-inner')).transitionDuration);
    assert.ok(/^0s/.test(dur),'no flip animation with reduced motion, got '+dur);

    // text contrast in light and dark themes (AA 4.5:1)
    const lum=c=>{const [r,g,b]=c.match(/[\d.]+/g).slice(0,3).map(v=>{v/=255;return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4);});return 0.2126*r+0.7152*g+0.0722*b;};
    const ratio=(a,b)=>{const x=lum(a),y=lum(b);return (Math.max(x,y)+0.05)/(Math.min(x,y)+0.05);};
    for(const theme of ['light','dark']){
      const tp=await browser.newPage({viewport:{width:390,height:844}});
      await tp.addInitScript(t=>{try{localStorage.setItem('ptl-theme',t);}catch(e){}document.documentElement.setAttribute('data-theme',t);},theme);
      await tp.goto(url);await tp.locator('[data-a=start],[data-a=resume]').filter({visible:true}).first().click();
      await tp.locator('[data-r=study]').waitFor({state:'visible'});
      for(const sel of ['.fc-got','.fc-learn','.fc-front .fc-kind','.fc-front .fc-text','[data-r=count]','[data-a=topics]']){
        const c=await tp.locator(sel).first().evaluate(el=>{let bg='rgba(0, 0, 0, 0)',n=el;
          while(n&&/rgba\(0, 0, 0, 0\)|transparent/.test(bg)){bg=getComputedStyle(n).backgroundColor;n=n.parentElement;}
          return {fg:getComputedStyle(el).color,bg};});
        const r=ratio(c.fg,c.bg);assert.ok(r>=4.5,theme+' '+sel+' contrast '+r.toFixed(2)+' '+JSON.stringify(c));
      }
      await tp.close();
    }

    assert.deepEqual(errors,[]);
    console.log('Flashcard browser checks passed');
  }finally{await browser.close();server.close();fs.rmSync(tmp,{recursive:true,force:true});}
})().catch(e=>{console.error(e);server.close();process.exit(1);});
