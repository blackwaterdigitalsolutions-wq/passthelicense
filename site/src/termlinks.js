/* Pass the License: flashcard terms inside quiz explanations (issues #218, #468).
   Loaded only on quiz pages whose exam has flashcards turned on. build.py sets
   window.PTL_TERMS_CFG = {src: card data file, study: flashcard page}, and quiz.js calls:
     PTL_TERMS.decorate(el)            after it fills in an explanation (while answering and in the review)
     PTL_TERMS.results(questions, el)  after it draws the results screen, with the questions the person missed
   Nothing changes while a question is being answered. After answering, up to three card terms in the
   explanation get a quiet dotted underline; tapping one opens a small definition with "Study this card".
   The card data (the same file the flashcard page uses, so it is cached across both) loads the first time
   it is needed. Terms match whole words, case-insensitively, on the term or an also-called name; the first
   match of each term wins and longer terms win over shorter ones. */
(function(){
  var CFG=window.PTL_TERMS_CFG;
  if(!CFG||!CFG.src)return;
  var MAX=3,state='idle',data=null,names=[],byName={},rx=null,queue=[],resultQueue=[],pop=null,opener=null;

  function slug(s){return String(s).toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-+|-+$/g,'');}
  function esc(s){return String(s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
  // Block protocol-relative URLs starting with // or /\ (which browsers normalize to //, leading to open redirect / bypass)
  function safeHref(u){var str=String(u||'').trim();return /^(\/(?![\\\/])|(?:\.\.\/)+|(?:\.\/)+|https?:\/\/|#)/i.test(str)?u:'#';}
  function reEsc(s){return s.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');}

  /* ---------- data ---------- */
  function load(){
    if(state!=='idle')return;
    state='loading';
    if(window.FC&&window.FC[CFG.deck]){ready(window.FC[CFG.deck]);return;}
    var s=document.createElement('script');
    s.src=CFG.src;
    s.onload=function(){if(window.FC&&window.FC[CFG.deck])ready(window.FC[CFG.deck]);else state='failed';};
    s.onerror=function(){state='failed';};
    document.head.appendChild(s);
  }
  function ready(d){
    data=d;
    d.cards.forEach(function(c){
      [c.t].concat(c.a?c.a.split('; '):[]).forEach(function(n){
        var k=n.toLowerCase();
        if(n.length>=3&&!byName[k]){byName[k]=c;names.push(n);}
      });
    });
    names.sort(function(a,b){return b.length-a.length;});
    if(names.length)rx=new RegExp('(^|[^A-Za-z0-9])('+names.map(reEsc).join('|')+')(?![A-Za-z0-9])','gi');
    state='ready';
    queue.forEach(function(el){if(document.body.contains(el))run(el);});queue=[];
    resultQueue.forEach(function(r){showResults(r[0],r[1]);});resultQueue=[];
  }

  /* ---------- underlining ---------- */
  var SKIP={A:1,BUTTON:1,SCRIPT:1,STYLE:1,B:1,INPUT:1,TEXTAREA:1};
  function textNodes(el){
    var out=[];
    (function walk(n){
      for(var c=n.firstChild;c;c=c.nextSibling){
        if(c.nodeType===3){if(c.nodeValue.trim())out.push(c);}
        else if(c.nodeType===1&&!SKIP[c.tagName]&&!/\b(source|cite|after|ptl-pop)\b/.test(c.className||''))walk(c);
      }
    })(el);
    return out;
  }
  function run(el){
    if(!rx||el.querySelector('.ptl-term'))return; /* quiz.js reuses the explanation box for every question, so check its current content */
    var nodes=textNodes(el),hits=[],seen={};
    nodes.forEach(function(tn,ni){
      rx.lastIndex=0;var m;
      while((m=rx.exec(tn.nodeValue))){
        var start=m.index+m[1].length,card=byName[m[2].toLowerCase()];
        if(card&&!seen[card.i]){seen[card.i]=1;hits.push({ni:ni,start:start,len:m[2].length,card:card});}
      }
    });
    if(hits.length>MAX){ /* keep the most specific terms, then restore reading order */
      hits.sort(function(a,b){return b.len-a.len;});hits=hits.slice(0,MAX);
      hits.sort(function(a,b){return a.ni-b.ni||a.start-b.start;});
    }
    for(var ni=nodes.length-1;ni>=0;ni--){
      var mine=hits.filter(function(h){return h.ni===ni;}).sort(function(a,b){return b.start-a.start;});
      if(!mine.length)continue;
      var tn=nodes[ni],text=tn.nodeValue,frag=document.createDocumentFragment(),pos=text.length,parts=[];
      mine.forEach(function(h){
        parts.unshift({after:text.slice(h.start+h.len,pos)});
        parts.unshift({card:h.card,word:text.substr(h.start,h.len)});
        pos=h.start;
      });
      parts.unshift({after:text.slice(0,pos)});
      parts.forEach(function(p){
        if(p.card){
          var b=document.createElement('button');
          b.type='button';b.className='ptl-term';b.textContent=p.word;
          b.setAttribute('data-card',p.card.i);b.setAttribute('aria-haspopup','dialog');b.setAttribute('aria-expanded','false');
          frag.appendChild(b);
        }else if(p.after)frag.appendChild(document.createTextNode(p.after));
      });
      tn.parentNode.replaceChild(frag,tn);
    }
  }
  function decorate(el){
    if(!el)return;
    if(state==='ready'){run(el);return;}
    if(state==='failed')return;
    queue.push(el);load();
  }

  /* ---------- the definition popup ---------- */
  function cardById(id){for(var i=0;i<data.cards.length;i++)if(data.cards[i].i===id)return data.cards[i];return null;}
  function closePop(restore){
    if(!pop)return;
    pop.parentNode.removeChild(pop);pop=null;
    if(opener){opener.setAttribute('aria-expanded','false');if(restore)opener.focus();opener=null;}
  }
  function openPop(btn){
    var c=cardById(btn.getAttribute('data-card'));
    if(!c)return;
    var same=opener===btn;
    closePop(false);
    if(same)return;
    opener=btn;btn.setAttribute('aria-expanded','true');
    pop=document.createElement('div');
    pop.className='ptl-pop';pop.setAttribute('role','dialog');pop.setAttribute('aria-label','Definition of '+c.t);
    pop.innerHTML='<p class="ptl-pop-t">'+esc(c.t)+'</p><p>'+esc(c.d)+'</p>'+
      '<p class="ptl-pop-a"><a href="'+esc(safeHref(CFG.study))+'#card='+encodeURIComponent(c.i)+'">Study this card</a>'+
      '<button type="button" class="ptl-pop-x">Close</button></p>';
    document.body.appendChild(pop);
    place(btn);
    pop.querySelector('a').focus({preventScroll:true});
  }
  function place(btn){
    var r=btn.getBoundingClientRect(),w=Math.min(320,document.documentElement.clientWidth-24);
    pop.style.width=w+'px';
    var left=Math.max(12,Math.min(r.left+window.pageXOffset,window.pageXOffset+document.documentElement.clientWidth-w-12));
    pop.style.left=left+'px';
    var h=pop.offsetHeight,below=r.bottom+window.pageYOffset+8;
    pop.style.top=(r.bottom+h+16>window.innerHeight&&r.top>h+16?r.top+window.pageYOffset-h-8:below)+'px';
  }
  document.addEventListener('click',function(e){
    var t=e.target.closest?e.target.closest('.ptl-term'):null;
    if(t){e.preventDefault();openPop(t);return;}
    if(e.target.closest&&e.target.closest('.ptl-pop-x')){closePop(true);return;}
    if(pop&&!(e.target.closest&&e.target.closest('.ptl-pop')))closePop(false);
  });
  document.addEventListener('keydown',function(e){if(e.key==='Escape'&&pop){e.preventDefault();closePop(true);}});
  window.addEventListener('resize',function(){if(pop&&opener)place(opener);});

  /* ---------- results screen ---------- */
  function showResults(questions,anchor){
    var old=document.querySelector('[data-r="rcards"]');if(old)old.parentNode.removeChild(old);
    if(!anchor||!anchor.parentNode)return;
    var keys={},count={};
    data.topics.forEach(function(t){keys[t.k]=t.n;});
    questions.forEach(function(q){
      var k=q.line&&keys[slug(q.line+'-'+q.sec)]?slug(q.line+'-'+q.sec):(keys[slug(q.sec||'')]&&!q.st?slug(q.sec):'');
      if(k)count[k]=(count[k]||0)+1;
    });
    var top=Object.keys(count).sort(function(a,b){return count[b]-count[a];}).slice(0,3);
    if(!top.length)return;
    var p=document.createElement('p');
    p.className='fine';p.setAttribute('data-r','rcards');
    p.innerHTML='Want to go over what you missed? Review the flashcards for '+top.map(function(k){
      return '<a href="'+esc(safeHref(CFG.study))+'#topic='+encodeURIComponent(k)+'">'+esc(keys[k])+'</a>';
    }).join(', ')+'.';
    /* first thing under the results panels, below the topic list (#1838);
       falls back to after the guide line or the official pass mark */
    var res=anchor.closest?anchor.closest('[data-v="results"]'):null;
    var more=res&&res.querySelector('.results-more');if(more){more.insertBefore(p,more.firstChild);return;}
    var after=document.querySelector('[data-r="rguide"]')||anchor;
    after.parentNode.insertBefore(p,after.nextSibling);
  }
  function results(questions,anchor){
    if(!questions||!questions.length)return;
    if(state==='ready'){showResults(questions,anchor);return;}
    if(state==='failed')return;
    resultQueue=[[questions,anchor]];load();
  }

  window.PTL_TERMS={decorate:decorate,results:results};
})();
