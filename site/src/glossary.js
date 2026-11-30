/* Pass the License glossary (issues #218, #467).
   The page is complete HTML without this script: every term is in the A-Z list and a topic index follows it.
   This adds instant search over terms and definitions, an exam filter (securities), letter links that gray
   out when nothing matches, and the A-Z / By topic switch. */
(function(){
  var root=document.querySelector('[data-glossary]');
  if(!root)return;
  var az=root.querySelector('#gl-az'),tp=root.querySelector('#gl-topics'),tools=root.querySelector('[data-tools]');
  var terms=[].slice.call(root.querySelectorAll('.gl-term')),letters=[].slice.call(root.querySelectorAll('.gl-letter'));
  var jumps=[].slice.call(root.querySelectorAll('.gl-jump a')),links=[].slice.call(tp.querySelectorAll('.gl-tl a'));
  var count=root.querySelector('.gl-count'),empty=root.querySelector('.gl-empty'),total=terms.length;
  var EXAMS=[];try{EXAMS=JSON.parse(root.getAttribute('data-exams')||'[]');}catch(e){}
  var q='',requested=new URLSearchParams(location.search).get('exam'),view='az';
  var exam=EXAMS.length>1&&EXAMS.some(function(x){return x.t===requested;})?requested:'';
  function esc(s){return String(s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
  terms.forEach(function(t){
    var n=t.querySelector('.gl-name'),a=t.querySelector('.gl-aka'),d=t.querySelector('dd p');
    t._text=((n?n.textContent:'')+' '+(a?a.textContent:'')+' '+(d?d.textContent:'')).toLowerCase();
    var study=t.querySelector('[data-study-exams]');
    if(study){
      t._study=study;t._studyDefault=study.getAttribute('href');
      t._studyExams=JSON.parse(study.getAttribute('data-study-exams'));
    }
    t._exams=' '+(t.getAttribute('data-exams')||'')+' ';
  });

  /* ---------- tools ---------- */
  var html='<div class="gl-search"><label for="gl-q">Search terms and definitions</label>'+
    '<input id="gl-q" type="search" autocomplete="off" spellcheck="false" placeholder="Search, like premium"></div>';
  if(EXAMS.length>1){
    html+='<fieldset class="gl-exams"><legend>Show terms for</legend><label class="gl-chip"><input type="radio" name="gl-exam" value="" checked><span>All exams</span></label>';
    EXAMS.forEach(function(x){html+='<label class="gl-chip"><input type="radio" name="gl-exam" value="'+esc(x.t)+'"><span>'+esc(x.n)+'</span></label>';});
    html+='</fieldset>';
  }
  html+='<div class="gl-tabs" role="tablist" aria-label="How to browse"><button type="button" role="tab" id="gl-tab-az" aria-controls="gl-az" aria-selected="true">A-Z</button>'+
    '<button type="button" role="tab" id="gl-tab-topics" aria-controls="gl-topics" aria-selected="false" tabindex="-1">By topic</button></div>';
  if(!tools.querySelector('#gl-q'))tools.innerHTML=html; /* the build already renders the tools (issue #968) */
  tools.hidden=false;
  var box=tools.querySelector('#gl-q'),tabA=tools.querySelector('#gl-tab-az'),tabT=tools.querySelector('#gl-tab-topics');
  [].forEach.call(tools.querySelectorAll('[name=gl-exam]'),function(input){input.checked=input.value===exam;});
  tp.querySelector('h2').hidden=true; /* the tab names this view; the heading stays for readers without scripts */

  /* ---------- filtering ---------- */
  function apply(){
    var words=q.toLowerCase().split(/\s+/).filter(Boolean),n=0;
    terms.forEach(function(t){
      var ok=(!exam||t._exams.indexOf(' '+exam+' ')!==-1)&&words.every(function(w){return t._text.indexOf(w)!==-1;});
      t.hidden=!ok;if(ok)n++;
      if(t._study)t._study.href=exam&&t._studyExams[exam]||t._studyDefault;
    });
    letters.forEach(function(s){s.hidden=!s.querySelector('.gl-term:not([hidden])');});
    jumps.forEach(function(a){
      var s=document.getElementById(a.getAttribute('href').slice(1)),off=!s||s.hidden;
      a.setAttribute('aria-disabled',off?'true':'false');a.tabIndex=off?-1:0;
    });
    links.forEach(function(a){var t=document.getElementById(a.getAttribute('href').slice(1));a.parentNode.hidden=!t||t.hidden;});
    [].forEach.call(tp.querySelectorAll('.gl-topic'),function(b){b.hidden=!b.querySelector('li:not([hidden])');});
    [].forEach.call(tp.querySelectorAll('.gl-group'),function(g){
      g.hidden=(exam&&g.getAttribute('data-exam')&&g.getAttribute('data-exam')!==exam)||!g.querySelector('.gl-topic:not([hidden])');
    });
    count.textContent=(n===total?total:n+' of '+total)+' term'+(total===1?'':'s');
    empty.hidden=n>0;
    if(words.length&&view==='topics')setView('az');
  }
  box.addEventListener('input',function(){q=box.value;apply();});
  tools.addEventListener('change',function(e){if(e.target.name==='gl-exam'){exam=e.target.value;apply();}});

  /* replaceState does not move :target, so a term reached from the topic list gets its highlight from a class */
  function mark(t){[].forEach.call(root.querySelectorAll('.gl-hit'),function(x){x.classList.remove('gl-hit');});if(t)t.classList.add('gl-hit');}
  window.addEventListener('hashchange',function(){mark(null);});

  /* ---------- A-Z / By topic ---------- */
  function setView(v,focus){
    view=v;
    az.hidden=v!=='az';tp.hidden=v!=='topics';
    tabA.setAttribute('aria-selected',String(v==='az'));tabT.setAttribute('aria-selected',String(v==='topics'));
    tabA.tabIndex=v==='az'?0:-1;tabT.tabIndex=v==='topics'?0:-1;
    if(focus)(v==='az'?tabA:tabT).focus();
  }
  tabA.addEventListener('click',function(){setView('az');});
  tabT.addEventListener('click',function(){setView('topics');});
  tools.querySelector('[role=tablist]').addEventListener('keydown',function(e){
    if(e.key==='ArrowRight'||e.key==='ArrowLeft'||e.key==='Home'||e.key==='End'){e.preventDefault();setView(e.key==='ArrowLeft'||e.key==='Home'?'az':'topics',true);}
  });
  tp.addEventListener('click',function(e){
    var a=e.target.closest?e.target.closest('a[href^="#"]'):null;
    if(!a)return;
    var t=document.getElementById(a.getAttribute('href').slice(1));
    if(!t)return;
    e.preventDefault();setView('az');
    mark(t);
    t.scrollIntoView({block:'start'});
    try{history.replaceState(null,'','#'+t.id);}catch(x){}
  });
  /* letter links still work when the browser jumps to a hash while a view is hidden */
  window.addEventListener('hashchange',function(){
    var t=document.getElementById(location.hash.slice(1));
    if(t&&az.hidden&&az.contains(t))setView('az');
  });
  setView('az');
  apply();
  if(location.hash){var h=document.getElementById(location.hash.slice(1));if(h)h.scrollIntoView({block:'start'});}
})();
