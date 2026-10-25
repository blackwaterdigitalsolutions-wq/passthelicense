/* Flashcard study tool (issue #466). One deck page per exam: pick a topic, flip cards, sort them into
   "Got it" and "Still learning". Still-learning cards go to the back of the line until every card is Got it.
   Progress saves on this device per deck and topic (localStorage, every access in try/catch). No accounts.
   Card data loads from /assets/q-fc-<deck>.js when a session starts. A link ending in #<card ID>
   (for example #FC-L-001) opens that card first, for glossary and quiz links (#467, #468). */
(function(){
  'use strict';
  var root=document.querySelector('[data-fc-deck]');
  if(!root)return;
  var DECK=root.getAttribute('data-fc-deck');
  var KEY='ptl-fc:'+DECK+':';
  var UNDO_MAX=50;
  function $(n){return root.querySelector('[data-r="'+n+'"]');}
  function act(n){return root.querySelectorAll('[data-a="'+n+'"]');}
  var setup=$('setup'),study=$('study'),done=$('done'),card=$('card'),live=$('live');
  var topicSel=$('topic'),defFirst=$('deffirst'),shuffleBox=$('shuffle');
  var cards=null,byId={},s=null,undo=[],flipped=false,loading=false;
  var reduce=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function load(k){try{var d=JSON.parse(localStorage.getItem(KEY+k)||'null');return d&&typeof d==='object'?d:null;}catch(e){return null;}}
  function save(){if(!s)return;try{localStorage.setItem(KEY+s.topic,JSON.stringify(s));}catch(e){}}
  function drop(k){try{localStorage.removeItem(KEY+k);}catch(e){}}

  // A saved session is used only if it still matches the deck (cards can be added or renamed between visits).
  function valid(d){
    if(!d||d.v!==1||!Array.isArray(d.ids)||!Array.isArray(d.queue)||!d.st||typeof d.st!=='object'||!Array.isArray(d.missed))return false;
    if(!d.ids.length)return false;
    for(var i=0;i<d.ids.length;i++)if(typeof d.ids[i]!=='string')return false;
    if(cards){
      for(var j=0;j<d.ids.length;j++)if(!byId[d.ids[j]])return false;
      for(var q=0;q<d.queue.length;q++)if(d.ids.indexOf(d.queue[q])<0)return false;
    }
    return true;
  }
  function counts(d){
    var got=0,learn=0;
    for(var i=0;i<d.ids.length;i++){var v=d.st[d.ids[i]];if(v==='g')got++;else if(v==='l')learn++;}
    return {got:got,learn:learn,total:d.ids.length};
  }
  function countText(d){var c=counts(d);return c.got+' of '+c.total+' got it, '+c.learn+' still learning';}

  function loadCards(cb){
    if(cards)return cb(true);
    if(loading)return;
    loading=true;
    var el=document.createElement('script');
    el.src='/assets/q-fc-'+DECK+'.js';
    el.onload=function(){loading=false;
      if(!Array.isArray(window.FC_CARDS))return cb(false);
      cards=window.FC_CARDS;for(var i=0;i<cards.length;i++)byId[cards[i].id]=cards[i];cb(true);};
    el.onerror=function(){loading=false;cb(false);};
    document.head.appendChild(el);
  }
  function showError(on){var p=$('error');p.hidden=!on;p.textContent=on?'The cards did not load. Check your connection and try again.':'';}

  function shuffled(a){a=a.slice();for(var i=a.length-1;i>0;i--){var j=Math.floor(Math.random()*(i+1));var t=a[i];a[i]=a[j];a[j]=t;}return a;}
  function topicIds(t){var out=[];for(var i=0;i<cards.length;i++)if(!t||cards[i].t===t)out.push(cards[i].id);return out;}

  function begin(topic,ids,drill){
    var order=shuffleBox.checked?shuffled(ids):ids.slice();
    s={v:1,topic:topic,ids:ids.slice(),queue:order,st:{},missed:[],defFirst:defFirst.checked,shuffle:shuffleBox.checked,drill:!!drill,t:Date.now()};
    undo=[];save();show('study');render();
  }
  function resume(d){s=d;undo=[];defFirst.checked=!!d.defFirst;shuffleBox.checked=!!d.shuffle;show('study');if(s.queue.length)render();else finish();}

  function show(which){
    setup.hidden=which!=='setup';study.hidden=which!=='study';done.hidden=which!=='done';
    root.classList.toggle('studying',which==='study');
    if(which==='study'&&root.getBoundingClientRect().top<0)root.scrollIntoView({block:'start'});
    if(which==='setup')refreshResume();
  }
  function setText(n,t){$(n).textContent=t;}

  function render(){
    var c=counts(s),id=s.queue[0],cd=byId[id];
    $('bar').style.width=(c.total?Math.round(100*c.got/c.total):0)+'%';
    setText('count',c.got+' of '+c.total+', '+c.learn+' still learning');
    act('undo')[0].disabled=!undo.length;
    if(!cd)return;
    var termFront=!s.defFirst;
    setText('front-kind',termFront?'Term':'Definition');setText('back-kind',termFront?'Definition':'Term');
    setText('front',termFront?cd.term:cd.def);setText('back',termFront?cd.def:cd.term);
    setText('aka',cd.aka&&cd.aka.length?'Also called: '+cd.aka.join(', '):'');
    card.setAttribute('data-id',cd.id);
    setFlip(false,true);
  }
  function setFlip(on,instant){
    flipped=on;
    card.setAttribute('aria-pressed',on?'true':'false');
    card.classList.toggle('instant',!!instant||reduce);
    card.classList.toggle('flipped',on);
    // only the face showing is read out
    card.querySelector('.fc-front').setAttribute('aria-hidden',on?'true':'false');
    card.querySelector('.fc-back').setAttribute('aria-hidden',on?'false':'true');
  }
  function flip(){if(s&&!study.hidden)setFlip(!flipped,false);}

  function mark(kind){
    if(!s||study.hidden||!s.queue.length)return;
    undo.push(JSON.stringify(s));if(undo.length>UNDO_MAX)undo.shift();
    var id=s.queue.shift();
    if(kind==='got'){s.st[id]='g';}
    else{s.st[id]='l';s.queue.push(id);if(s.missed.indexOf(id)<0)s.missed.push(id);}
    save();
    var c=counts(s);
    live.textContent=(kind==='got'?'Got it. ':'Still learning. ')+c.got+' of '+c.total+' got it.';
    if(!s.queue.length)return finish();
    render();
    if(swipeFrom){card.classList.add('enter-'+swipeFrom);var cl='enter-'+swipeFrom;setTimeout(function(){card.classList.remove(cl);},reduce?0:220);}
  }
  var swipeFrom='';
  function doUndo(){
    if(!undo.length||!s)return;
    s=JSON.parse(undo.pop());save();show('study');render();
    live.textContent='Undone. Back to the last card.';
  }
  function finish(){
    var c=counts(s),n=s.missed.length;
    setText('summary',n?'You got all '+c.total+' cards. '+n+(n===1?' card needed':' cards needed')+' another look before it stuck.'
      :'You got all '+c.total+' cards on the first try.');
    var drill=act('drill')[0];
    drill.hidden=!n;drill.textContent='Drill the '+n+' you missed';
    show('done');
    var h=document.getElementById('fc-done-h');if(h)h.focus();
  }

  function refreshResume(){
    var d=load(topicSel.value),box=$('resume');
    var ok=d&&valid(d)&&d.queue.length>0;
    box.hidden=!ok;
    act('start')[0].hidden=!!ok;  // with a session in progress the choice is Continue or Start over
    if(ok)setText('resume-text',countText(d)+(d.drill?' (drilling missed cards).':'.'));
  }

  function start(fresh){
    showError(false);
    loadCards(function(ok){
      if(!ok)return showError(true);
      var t=topicSel.value,d=load(t);
      if(!fresh&&d&&valid(d)&&d.queue.length)return resume(d);
      var ids=topicIds(t);
      if(!ids.length)return showError(true);
      begin(t,ids,false);
      card.focus();
    });
  }

  // Deep link: #FC-L-001 opens that card first, resuming its topic's session if the card is still in it.
  function deepLink(){
    var m=/^#(FC-[A-Z0-9-]+)$/.exec(location.hash||'');
    if(!m)return;
    loadCards(function(ok){
      var cd=ok&&byId[m[1]];
      if(!cd)return;
      for(var i=0;i<topicSel.options.length;i++)if(topicSel.options[i].value===cd.t)topicSel.selectedIndex=i;
      var d=load(cd.t);
      if(d&&valid(d)&&d.queue.indexOf(cd.id)>=0){d.queue.splice(d.queue.indexOf(cd.id),1);d.queue.unshift(cd.id);s=d;save();resume(s);}
      else{begin(cd.t,topicIds(cd.t),false);s.queue.splice(s.queue.indexOf(cd.id),1);s.queue.unshift(cd.id);save();render();}
    });
  }

  // Swipe: drag the card sideways past the threshold to mark it. A short move or a tap flips instead.
  var drag=null,moved=false;
  card.addEventListener('pointerdown',function(e){if(e.pointerType==='mouse'&&e.button!==0)return;drag={x:e.clientX,y:e.clientY,id:e.pointerId};moved=false;});
  card.addEventListener('pointermove',function(e){
    if(!drag||e.pointerId!==drag.id)return;
    var dx=e.clientX-drag.x,dy=e.clientY-drag.y;
    if(!moved&&Math.abs(dx)>10&&Math.abs(dx)>Math.abs(dy)){moved=true;try{card.setPointerCapture(e.pointerId);}catch(err){}}
    if(moved){card.style.transform='translateX('+dx+'px) rotate('+(dx/20)+'deg)';card.classList.toggle('lean-got',dx>60);card.classList.toggle('lean-learn',dx<-60);}
  });
  function endDrag(e){
    if(!drag)return;
    var dx=e.clientX-drag.x;drag=null;
    card.style.transform='';card.classList.remove('lean-got','lean-learn');
    if(moved&&Math.abs(dx)>=80){swipeFrom=dx>0?'right':'left';mark(dx>0?'got':'learn');swipeFrom='';}
  }
  card.addEventListener('pointerup',endDrag);
  card.addEventListener('pointercancel',function(){drag=null;moved=false;card.style.transform='';card.classList.remove('lean-got','lean-learn');});
  card.addEventListener('click',function(e){if(moved){moved=false;e.preventDefault();return;}flip();});

  root.addEventListener('click',function(e){
    var b=e.target.closest&&e.target.closest('[data-a]');
    if(!b||b.disabled)return;
    var a=b.getAttribute('data-a');
    if(a==='start')start(false);
    else if(a==='resume')start(false);
    else if(a==='restart'){drop(topicSel.value);start(true);}
    else if(a==='got'||a==='learn')mark(a);
    else if(a==='undo')doUndo();
    else if(a==='topics'){s=null;undo=[];show('setup');topicSel.focus();}
    else if(a==='again'){var t=s.topic;drop(t);begin(t,topicIds(t),false);card.focus();}
    else if(a==='drill'){var miss=s.missed.slice();begin(s.topic,miss,true);card.focus();}
  });
  topicSel.addEventListener('change',refreshResume);

  document.addEventListener('keydown',function(e){
    if(study.hidden||!s||e.altKey||e.ctrlKey||e.metaKey)return;
    var t=e.target,tag=t&&t.tagName;
    if(tag==='INPUT'||tag==='SELECT'||tag==='TEXTAREA')return;
    var onOtherButton=tag==='BUTTON'&&t!==card;
    if(e.key===' '||e.key==='Spacebar'){if(t===card||onOtherButton)return;e.preventDefault();flip();}
    else if(e.key==='ArrowRight'){e.preventDefault();mark('got');}
    else if(e.key==='ArrowLeft'){e.preventDefault();mark('learn');}
    else if(e.key==='z'||e.key==='Z'||e.key==='Backspace'){e.preventDefault();doUndo();}
  });

  refreshResume();
  deepLink();
  window.addEventListener('hashchange',deepLink);
})();
