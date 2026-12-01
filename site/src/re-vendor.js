/* Pass the License: real estate vendor mix (issue #918).
   Runs after the question files and before quiz.js. National real estate questions carry two outline
   sections: sec (Pearson VUE) and ps (PSI). This picks the reader's exam vendor and, for PSI, swaps each
   national question's sec to its PSI section so the full practice set follows that vendor's outline.
   - State pages fix the vendor in data-re-vendor and already carry their spec in data-securities.
   - The national page lets the reader pick a state (data-re-picker). The choice is kept on this device and
     in the address (?state=TX); changing it reloads the page so a test never mixes two outlines.
   Without JavaScript nothing here runs and the page still explains both outlines. */
(function(){
  var root=document.querySelector('[data-quiz][data-re]');
  if(!root)return;
  var KEY='ptl-re-state';
  var info={},specs={};
  try{info=JSON.parse(root.getAttribute('data-re-states')||'{}');}catch(e){}
  try{specs=JSON.parse(root.getAttribute('data-re-specs')||'{}');}catch(e){}
  var vendor=root.getAttribute('data-re-vendor')||'';
  var picker=document.querySelector('[data-re-picker]');
  var code='';
  if(!vendor){
    var m=/[?&]state=([A-Za-z]{2})(?:&|$)/.exec(location.search);
    if(m&&info[m[1].toUpperCase()])code=m[1].toUpperCase();
    if(!code){try{var saved=localStorage.getItem(KEY)||'';if(info[saved])code=saved;}catch(e){}}
    var st=info[code];
    vendor=st&&(st.v==='PSI'||st.v==='Pearson VUE')?st.v:'Pearson VUE';
    if(specs[vendor])root.setAttribute('data-securities',JSON.stringify(specs[vendor]));
    if(picker){
      var sel=picker.querySelector('select');
      if(sel){
        sel.value=code;
        sel.addEventListener('change',function(){
          var c=sel.value;
          try{if(c)localStorage.setItem(KEY,c);else localStorage.removeItem(KEY);}catch(e){}
          var q=location.search.replace(/([?&])state=[^&]*&?/,'$1').replace(/[?&]$/,'');
          location.search=c?(q?q+'&':'?')+'state='+c:q;
        });
      }
      var note=picker.querySelector('[data-re-note]');
      if(note){
        note.textContent='';
        var text=st?st.note:'Showing the Pearson VUE section mix. Pick your state to match your own exam.';
        note.appendChild(document.createTextNode(text));
        if(st&&st.page&&/^\/[a-z0-9\/-]+$/.test(st.page)){
          var a=document.createElement('a');a.href=st.page;a.textContent=st.n+' practice exam';
          note.appendChild(document.createTextNode(' '));note.appendChild(a);
        }
      }
      picker.hidden=false;
    }
    var lbl=document.querySelector('[data-re-vendor-label]');
    if(lbl)lbl.textContent=vendor;
  }
  if(vendor==='PSI'){
    (window.QUESTIONS||[]).forEach(function(q){if(q.ps&&!q.pv){q.pv=q.sec;q.sec=q.ps;}});
  }
})();
