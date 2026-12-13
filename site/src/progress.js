/* Pass the License: "Your progress" and "Your weak spots" on shared exam pages (issue #1132, redesign #1123).
   Everything comes from this device (no accounts):
   - a test in progress: localStorage ptl-run:<this page> (saved by quiz.js)
   - recent scores: ptl-history entries for this exam
   - weak spots: ptl-topics[exam][section] = [right, seen] (tallied by quiz.js as questions are answered)
   Mount: <section data-progress data-exam="slug" data-pass="70" data-topics='{"F1":"Name"}' hidden>
   ?topic=<section code or name> practices one weak topic: this runs before quiz.js and sets data-sec on the quiz, so
   the quiz builds from that topic only. First-time visitors see nothing here. */
(function(){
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

  if(!total&&last===null&&!weak.length)return;  // first visit: nothing to show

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
