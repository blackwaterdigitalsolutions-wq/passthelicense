/* Pass the License: "Your progress" and "Your weak spots" on shared exam pages (issue #1132, redesign #1123).
   Everything comes from this device (no accounts):
   - a test in progress: localStorage ptl-run:<this page> (saved by quiz.js)
   - recent scores: ptl-history entries for this exam
   - weak spots: ptl-topics[exam][section] = [right, seen] (tallied by quiz.js as questions are answered)
   - practice check (#1753): how much of the outline has been practiced and the share right, weighted by the outline.
     It reports what was measured here. It is never a readiness verdict, an official score or a prediction (#233, #297).
   Mount: <section data-progress data-exam="slug" data-pass="70" data-topics='{"F1":"Name"}' data-outline='[{"F1":9}]' hidden>
   data-outline lists one or more outlines (topic -> weight); real estate has one per exam vendor.
   ?topic=<section code or name> practices one weak topic: this runs before quiz.js and sets data-sec on the quiz, so
   the quiz builds from that topic only. First-time visitors see nothing here. */
(function(){
  var MIN=10;     // answers in a topic before it counts as practiced
  var HALF=0.5;   // share of the outline practiced before a combined figure is shown
  var REVISIT=70; // below this a topic is worth another look; the same study cue as WEAK_TOPIC in quiz.js, not a pass mark

  // Pure: outlines + right/seen counts + saved scores -> what the card shows. scripts/test_practice_check.cjs covers it.
  function check(outlines,names,tally,hist){
    function count(k){var c=tally&&tally[k];return Array.isArray(c)&&c[1]>0&&c[0]>=0?[Math.min(c[0],c[1]),c[1]]:[0,0];}
    var best=null,most=-1;
    (Array.isArray(outlines)?outlines:[]).forEach(function(o){  // the outline this visitor has practiced most
      var keys=Object.keys(o||{}).filter(function(k){return names.hasOwnProperty(k)&&o[k]>0;});
      var seen=keys.reduce(function(n,k){return n+count(k)[1];},0);
      if(keys.length&&seen>most){most=seen;best=keys.map(function(k){var c=count(k);return {k:k,name:names[k],w:+o[k],r:c[0],n:c[1]};});}
    });
    if(!best)return null;
    var all=0,done=0,sum=0,ready=0,right=0;
    best.forEach(function(t){all+=t.w;right+=t.r;t.pct=t.n?Math.round(100*t.r/t.n):null;t.enough=t.n>=MIN;
      if(t.enough){ready++;done+=t.w;sum+=t.w*t.r/t.n;}});
    var covered=Math.round(100*done/all);if(ready<best.length)covered=Math.min(covered,99);
    var out={topics:best,answered:most,right:right,practiced:ready,covered:covered,
      weighted:best.some(function(t){return t.w!==best[0].w;}),
      score:done/all>=HALF?Math.round(100*sum/done):null,recent:[],next:null};
    // One-section quizzes, and NCLEX topic quizzes and case sets, are left out: they are not a score for the whole exam.
    out.recent=(hist||[]).filter(function(x){return !x.section&&x.mode!=='quiz'&&x.mode!=='cases';}).slice(-3).map(function(x){return {pct:x.pct,n:x.n>0?x.n:0};});
    var open=best.filter(function(t){return !t.enough;}).sort(function(a,b){return b.w-a.w||b.n-a.n;});
    var low=best.filter(function(t){return t.enough&&100*t.r/t.n<REVISIT;}).sort(function(a,b){return a.r/a.n-b.r/b.n||b.w-a.w;});
    out.next=open.length?{type:'cover',topic:open[0]}:low.length?{type:'revisit',topic:low[0]}:{type:'test'};
    return out;
  }
  if(typeof module!=='undefined'&&module.exports){module.exports={check:check,MIN:MIN,REVISIT:REVISIT};return;}

  var box=document.querySelector('[data-progress]');
  if(!box)return;
  var exam=box.getAttribute('data-exam')||'',pass=parseFloat(box.getAttribute('data-pass'))||0,names={};
  try{names=JSON.parse(box.getAttribute('data-topics')||'{}')||{};}catch(e){names={};}
  var quiz=document.querySelector('[data-quiz]');
  function nf(n){return (+n).toLocaleString('en-US');}  // #1624
  function el(tag,cls,text){var n=document.createElement(tag);if(cls)n.className=cls;if(text!=null)n.textContent=text;return n;}
  function read(k,d){try{var v=JSON.parse(localStorage.getItem(k)||'null');return v==null?d:v;}catch(e){return d;}}

  // Practice one topic: ?topic=CODE (only a code this exam declares).
  var focus='';try{var tp=new URLSearchParams(location.search).get('topic');if(tp&&tp.length<=160&&names.hasOwnProperty(tp))focus=tp;}catch(e){}
  if(focus&&quiz){
    quiz.setAttribute('data-sec',focus);quiz.setAttribute('data-focus',focus);  // quiz.js saves this run apart from the full test
    var note=el('p','note practice-focus');
    note.appendChild(document.createTextNode('Practicing one topic: '+names[focus]+'. '));
    var back=el('a',null,'Back to the full test');back.href=location.pathname+'#practice';note.appendChild(back);
    quiz.parentNode.insertBefore(note,quiz);
  }

  // A test in progress on this page.
  var run=read('ptl-run:'+location.pathname,null),done=0,total=0;
  if(run&&Array.isArray(run.qs)&&run.qs.length&&Number.isFinite(run.at)&&Date.now()-run.at<=30*864e5){
    total=run.qs.length;run.qs.forEach(function(q){if(Array.isArray(q)&&q[2]!==null&&q[2]!==undefined)done++;});
  }
  // Recent scores for this exam.
  var hist=read('ptl-history',[]);if(!Array.isArray(hist))hist=[];
  hist=hist.filter(function(x){return x&&x.exam===exam&&Number.isFinite(x.pct);});
  var last=hist.length?hist[hist.length-1].pct:null;
  // Weak spots: topics seen at least 3 times, lowest share right first, at most three.
  var tally=(read('ptl-topics',{})||{})[exam]||{},weak=[];
  Object.keys(tally).forEach(function(k){var c=tally[k];
    if(names.hasOwnProperty(k)&&Array.isArray(c)&&c[1]>=3&&c[0]<c[1])weak.push({k:k,r:c[0],n:c[1],p:c[0]/c[1]});});
  weak.sort(function(a,b){return a.p-b.p||b.n-a.n;});weak=weak.slice(0,3);

  var outlines=[];try{outlines=JSON.parse(box.getAttribute('data-outline')||'[]')||[];}catch(e){outlines=[];}
  var chk=check(outlines,names,tally,hist);if(chk&&!chk.answered)chk=null;

  if(!total&&last===null&&!weak.length&&!chk)return;  // first visit: nothing to show

  var top=el('div','prog-top'),main=el('div','prog-main');
  main.appendChild(el('h2','prog-h','Your progress'));
  if(total){
    var bar=el('div','prog-bar');bar.setAttribute('role','img');bar.setAttribute('aria-label',nf(done)+' of '+nf(total)+' questions done');
    var fill=el('span');fill.style.width=Math.round(100*done/total)+'%';bar.appendChild(fill);
    var row=el('div','prog-row');row.appendChild(bar);row.appendChild(el('span','muted',nf(done)+' of '+nf(total)+' done'));main.appendChild(row);
  } else {
    main.appendChild(el('p','muted',hist.length+' practice '+(hist.length===1?'test':'tests')+' finished on this device.'));
  }
  top.appendChild(main);
  var stats=el('div','prog-stats');
  function stat(lbl,val){var s=el('div','prog-stat');s.appendChild(el('p','lbl',lbl));s.appendChild(el('p','val',val));stats.appendChild(s);}
  if(last!==null)stat('Last score',last+'%');
  if(pass)stat('Passing',pass+'%');
  if(stats.childNodes.length)top.appendChild(stats);
  var go=el('a','btn',total?'Keep going':'Take another test');go.href='#practice';top.appendChild(go);
  box.appendChild(top);

  // Practice check (#1753)
  if(chk){
    var c=el('div','prog-weak prog-check'),one=chk.topics.length===1;
    c.appendChild(el('h3',null,'Your practice check'));
    c.appendChild(el('p','muted','What your answers on this device show so far. It is not an official score and does not predict your exam result.'));
    var tiles=el('dl','check-tiles');
    var tile=function(lbl,val,sub){var d=el('div');d.appendChild(el('dt',null,lbl));d.appendChild(el('dd','val',val));if(sub)d.appendChild(el('dd','muted',sub));tiles.appendChild(d);};
    if(one){
      tile('Questions answered',nf(chk.answered));
      tile('Answered right',chk.score===null?'-':chk.score+'%',chk.score===null?'Shown after '+MIN+' answers':nf(chk.right)+' of '+nf(chk.answered));
    } else {
      tile('Outline practiced',chk.covered+'%',chk.practiced+' of '+chk.topics.length+' topics with '+MIN+' or more answers');
      tile('Answered right',chk.score===null?'-':chk.score+'%',chk.score===null?'Shown once half the outline is practiced':'Across the topics you have practiced');
    }
    if(chk.recent.length)tile('Recent scores',chk.recent.map(function(x){return x.pct+'%';}).join(', '),
      (chk.recent.length>1?'Oldest first':'Latest')+(chk.recent.every(function(x){return x.n;})?': '+chk.recent.map(function(x){return nf(x.n);}).join(', ')+' questions':''));
    c.appendChild(tiles);
    var nx=chk.next,p=el('p','check-next'),link=el('a');p.appendChild(el('b',null,'Next: '));
    if(nx.type==='test'||one){link.href='#practice';link.textContent=nx.type==='revisit'?'practice more questions':'take a full practice test';
      p.appendChild(link);p.appendChild(document.createTextNode(nx.type==='test'?one?'. You have '+chk.score+'% right so far.':'. Every topic has '+MIN+' or more answers and '+REVISIT+'% or more right.':nx.type==='cover'?'.':'. You have '+nx.topic.pct+'% right so far.'));
      if(nx.type==='cover')link.textContent='answer '+(MIN-nx.topic.n)+' more '+(MIN-nx.topic.n===1?'question':'questions');
    } else {
      link.href=location.pathname+'?topic='+encodeURIComponent(nx.topic.k)+'#practice';link.textContent='practice '+nx.topic.name;p.appendChild(link);
      p.appendChild(document.createTextNode(nx.type==='cover'?(nx.topic.n?'. You have answered '+nx.topic.n+' of the first '+MIN+' questions there.':'. You have not answered any questions there yet.')
        :'. You have '+nx.topic.pct+'% right there, your lowest topic.'));
    }
    c.appendChild(p);
    if(!one){
      var dt=el('details'),ul=el('ul','check-topics');dt.appendChild(el('summary',null,'See every topic'));
      chk.topics.forEach(function(t){var li=el('li');li.appendChild(el('span',null,t.name));
        li.appendChild(el('span','muted',t.n?nf(t.r)+' of '+nf(t.n)+' right'+(t.enough?' ('+t.pct+'%)':', '+(MIN-t.n)+' more to count'):'Not practiced yet'));ul.appendChild(li);});
      dt.appendChild(ul);c.appendChild(dt);
    }
    var how=el('details'),hu=el('ul','check-how');how.appendChild(el('summary',null,'How this is worked out'));
    var say=function(t){hu.appendChild(el('li',null,t));};
    if(one)say('Answered right is the share of your answers on this exam that were right. It shows after '+MIN+' answers.');
    else {
      say('A topic counts as practiced once you have answered '+MIN+' questions in it.');
      say(chk.weighted?'Topics count by their share of the exam outline, so a bigger topic moves both numbers more.':'Every topic counts the same in both numbers.');
      say('Answered right covers practiced topics only, and shows once they make up half the outline.');
    }
    say('Every answer counts, including questions you repeat, so repeats can raise the number.');
    if(chk.recent.length)say('Recent scores are your last '+(chk.recent.length>1?chk.recent.length+' finished tests':'finished test')+'. Tests of different lengths or settings are not directly comparable.');
    if(box.getAttribute('data-outline-note'))say(box.getAttribute('data-outline-note'));
    say('This check is worked out on your device and is not sent to us.');
    how.appendChild(hu);c.appendChild(how);
    box.appendChild(c);
  }

  if(weak.length){
    var w=el('div','prog-weak');
    w.appendChild(el('h3',null,'Your weak spots'));
    w.appendChild(el('p','muted','The topics you miss most, from the questions you have answered on this device.'));
    var list=el('ul','prog-weak-list');
    weak.forEach(function(t){
      var li=el('li');li.appendChild(el('span','prog-topic',names[t.k]));
      var b=el('div','prog-bar weak');b.setAttribute('role','img');b.setAttribute('aria-label',t.r+' of '+t.n+' right');
      var f=el('span');f.style.width=Math.round(100*t.p)+'%';b.appendChild(f);li.appendChild(b);
      li.appendChild(el('span','muted',t.r+' of '+t.n+' right'));
      var a=el('a',null,'Practice');a.href=location.pathname+'?topic='+encodeURIComponent(t.k)+'#practice';
      a.setAttribute('aria-label','Practice '+names[t.k]);li.appendChild(a);
      list.appendChild(li);
    });
    w.appendChild(list);
    var all=el('a','btn ghost','Practice my weakest topic');all.href=location.pathname+'?topic='+encodeURIComponent(weak[0].k)+'#practice';
    w.appendChild(all);
    box.appendChild(w);
  }
  box.hidden=false;
})();
