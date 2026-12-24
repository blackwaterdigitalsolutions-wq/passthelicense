/* Pass the License: the state picker on /states (issue #1791). Picking a state shows that state's row from the
   "Every state" list under the picker, and remembers it like the header button does (state.js). Without this
   script the select stays hidden and the list below still works. */
(function(){
  var root=document.querySelector('[data-states-page]');
  if(!root)return;
  var sel=root.querySelector('select'),panel=root.querySelector('[data-st-panel]'),status=root.querySelector('[data-st-status]');
  function row(c){return c?document.querySelector('.st[data-st="'+c+'"]'):null;}
  function show(c,say){
    var r=row(c);
    sel.value=r?c:'';
    panel.hidden=!r;
    panel.className=r?'st-panel':'';
    panel.textContent='';
    if(!r){status.textContent='';return;}
    var h=document.createElement('h3');
    h.textContent=r.querySelector('h3').textContent;
    panel.appendChild(h);
    panel.appendChild(r.querySelector('.st-links').cloneNode(true));
    if(say)status.textContent=h.textContent+': '+panel.querySelectorAll('a').length+' pages listed below.';
  }
  function pick(c){show(c,true);if(window.ptlState&&window.ptlState.get()!==c)window.ptlState.set(c);}
  function fromHash(){
    var id=location.hash.slice(1),r=id?document.getElementById(id):null;
    return r&&r.getAttribute('data-st')||'';
  }
  root.querySelector('[data-st-select]').hidden=false;
  sel.addEventListener('change',function(){pick(sel.value);});
  root.querySelector('.jump').addEventListener('click',function(e){
    var a=e.target.closest('a');
    if(!a)return;
    var r=document.getElementById(a.getAttribute('href').slice(1));
    if(r){e.preventDefault();pick(r.getAttribute('data-st'));}
  });
  // the header's "Your state" dialog changes this page too
  document.addEventListener('ptl:state',function(e){if(e.detail.state!==sel.value)show(e.detail.state,true);});
  var linked=fromHash();
  if(linked){row(linked).open=true;show(linked);row(linked).scrollIntoView();}
  else show(window.ptlState?window.ptlState.get():'');
})();
