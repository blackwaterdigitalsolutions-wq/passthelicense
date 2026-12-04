/* Pass the License: the visitor's state, remembered on this device (issue #1133, redesign #1123).
   - Saved as localStorage ptl-state = {"c":"TX","at":<ms>} when the visitor picks a state: in the header
     button's dialog, in a practice test's "Add state law questions" list, or by opening a state's page
     (<body data-page-state="TX">). Nobody is asked up front.
   - The header button ([data-state-btn]) shows the state (full name on wide screens, the code on phones) or
     "Pick your state", and opens a small dialog to change or clear it.
   - Links with data-state-href='{"TX":"/states/texas-..."}' go to the remembered state's page when they
     have one, and "go to your state" lists (the home page picker, the side column) start on it. A practice
     test's own question mix is never changed for the visitor: picking there only remembers the state.
   The state list is filled in by build.py at the STATES mark. */
(function(){
  var NAMES=/*STATES*/{};
  var KEY='ptl-state';
  function get(){try{var v=JSON.parse(localStorage.getItem(KEY)||'null');return v&&NAMES.hasOwnProperty(v.c)?v.c:'';}catch(e){return '';}}
  function set(c){
    try{if(c&&NAMES.hasOwnProperty(c))localStorage.setItem(KEY,JSON.stringify({c:c,at:Date.now()}));else localStorage.removeItem(KEY);}catch(e){}
    apply();
    try{document.dispatchEvent(new CustomEvent('ptl:state',{detail:{state:c||''}}));}catch(e){}
  }
  window.ptlState={get:get,set:set,names:NAMES};

  var pageState=document.body&&document.body.getAttribute('data-page-state');
  if(pageState&&NAMES.hasOwnProperty(pageState)&&get()!==pageState)set(pageState);

  var btn=document.querySelector('[data-state-btn]'),dlg=null,opener=null;
  function apply(){
    var c=get();
    if(btn){
      btn.querySelector('[data-state-name]').textContent=c?NAMES[c]:'Pick your state';
      btn.querySelector('[data-state-abbr]').textContent=c||'';  // phones: just the pin until a state is picked
      btn.setAttribute('aria-label',c?'Your state: '+NAMES[c]+'. Change state':'Pick your state');
    }
    document.querySelectorAll('a[data-state-href]').forEach(function(a){
      var m={};try{m=JSON.parse(a.getAttribute('data-state-href')||'{}');}catch(e){}
      if(!a.hasAttribute('data-state-base'))a.setAttribute('data-state-base',a.getAttribute('href')||'');
      a.setAttribute('href',c&&m[c]?m[c]:a.getAttribute('data-state-base'));
    });
    document.querySelectorAll('[data-state-show]').forEach(function(el){el.textContent=c?NAMES[c]:'';el.hidden=!c;});
    // Field pages (#1136): the "your state" line shows once a state is remembered, the "pick your state" line until then.
    document.querySelectorAll('[data-field-state]').forEach(function(el){el.hidden=!c;});
    document.querySelectorAll('[data-field-nostate]').forEach(function(el){el.hidden=!!c;});
  }
  function el(tag,attrs,text){var n=document.createElement(tag);for(var k in attrs)n.setAttribute(k,attrs[k]);if(text!=null)n.textContent=text;return n;}
  function open(){
    if(!dlg){
      dlg=el('dialog',{'class':'state-dlg','aria-labelledby':'state-dlg-h'});
      var f=el('form',{method:'dialog'});
      f.appendChild(el('h2',{id:'state-dlg-h'},'Your state'));
      f.appendChild(el('p',{'class':'muted'},'We open your state\'s practice tests first. It stays on this device.'));
      f.appendChild(el('label',{'for':'state-dlg-sel','class':'l'},'State'));
      var sel=el('select',{id:'state-dlg-sel','class':'select'});
      sel.appendChild(el('option',{value:''},'Choose a state'));
      Object.keys(NAMES).sort(function(a,b){return NAMES[a]<NAMES[b]?-1:1;}).forEach(function(c){sel.appendChild(el('option',{value:c},NAMES[c]));});
      f.appendChild(sel);
      var row=el('div',{'class':'state-dlg-row'});
      var save=el('button',{type:'submit','class':'btn',value:'save'},'Save');
      var clear=el('button',{type:'submit','class':'btn ghost',value:'clear'},'Clear my state');
      var close=el('button',{type:'submit','class':'linklike',value:'cancel'},'Cancel');
      row.appendChild(save);row.appendChild(clear);row.appendChild(close);f.appendChild(row);
      dlg.appendChild(f);document.body.appendChild(dlg);
      dlg.addEventListener('close',function(){
        if(dlg.returnValue==='save'&&sel.value)set(sel.value);
        else if(dlg.returnValue==='clear')set('');
        var back=opener||btn;opener=null;if(back)back.focus();
      });
    }
    dlg.querySelector('select').value=get();
    if(dlg.showModal)dlg.showModal();else dlg.setAttribute('open','');
    dlg.querySelector('select').focus();
  }
  if(btn){btn.hidden=false;btn.addEventListener('click',open);}
  // "Change state" / "Pick your state" buttons inside a page open the same dialog as the header button.
  document.addEventListener('click',function(e){
    var t=e.target&&e.target.closest?e.target.closest('[data-state-open]'):null;
    if(t){opener=t;open();}
  });
  apply();

  // A practice test's "Add state law questions" list: remember a pick (the list itself is left alone).
  document.addEventListener('change',function(e){
    var t=e.target;
    if(t&&t.matches&&t.matches('[data-quiz] select[data-key="state"]')&&t.value&&NAMES.hasOwnProperty(t.value)&&t.value!==get())set(t.value);
  });
  document.addEventListener('DOMContentLoaded',function(){
    var c=get();if(!c)return;
    // the side column's "Practice for your state" list (its options carry data-state-code)
    document.querySelectorAll('[data-rail-state-form] select').forEach(function(s){
      var o=s.querySelector('option[data-state-code="'+c+'"]');if(!s.value&&o)s.value=o.value;
    });
    // the home page "pick an exam and a state" form, when nothing is chosen yet
    document.querySelectorAll('[data-state-pick] select').forEach(function(s){
      if(!s.value&&s.querySelector('option[value="'+c+'"]'))s.value=c;
    });
  });
})();
