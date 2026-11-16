/* Pass the License as an installable app (issue #803): registers the service worker, warms its cache
   with what the current page loaded, and shows a quiet install link when the browser allows one.
   Plain ES5, copied to assets/pwa.js by the build. Nothing here sends data anywhere. */
(function(){
  var slot=document.querySelector('[data-pwa-install]');
  var standalone=false;
  try{standalone=(window.matchMedia&&window.matchMedia('(display-mode: standalone)').matches)||window.navigator.standalone===true;}catch(e){}
  var deferred=null;

  function show(node){
    if(!slot||standalone)return;
    slot.textContent='';
    slot.appendChild(node);
    slot.hidden=false;
  }

  /* Automated browsers (webdriver) skip the worker unless a test opts in: a worker answers requests before the
     page's own request stubs can see them, which would hide stubbed question data from existing tests. */
  var automated=navigator.webdriver===true&&!window.PTL_FORCE_SW;
  if(!automated&&'serviceWorker' in navigator && (location.protocol==='https:'||location.hostname==='localhost'||location.hostname==='127.0.0.1')){
    window.addEventListener('load',function(){
      navigator.serviceWorker.register('/sw.js').then(function(){return navigator.serviceWorker.ready;}).then(function(reg){
        var urls=[location.href];
        try{
          performance.getEntriesByType('resource').forEach(function(r){
            if(r.name.indexOf(location.origin+'/')===0&&r.name.indexOf('/api/')<0)urls.push(r.name);
          });
        }catch(e){}
        if(reg.active)reg.active.postMessage({type:'warm',urls:urls});
      }).catch(function(){});
    });
  }

  window.addEventListener('beforeinstallprompt',function(ev){
    ev.preventDefault();
    deferred=ev;
    var b=document.createElement('button');
    b.type='button';
    b.className='linklike';
    b.textContent='Install Pass the License as an app';
    b.addEventListener('click',function(){
      if(!deferred)return;
      var d=deferred;
      deferred=null;
      slot.hidden=true;
      d.prompt();
    });
    show(b);
  });
  window.addEventListener('appinstalled',function(){if(slot)slot.hidden=true;});

  var ua=navigator.userAgent||'';
  var ios=/iPad|iPhone|iPod/.test(ua)||(navigator.platform==='MacIntel'&&navigator.maxTouchPoints>1);
  var safari=/Safari/.test(ua)&&!/CriOS|FxiOS|EdgiOS|OPiOS/.test(ua);
  if(ios&&safari&&!standalone){
    var t=document.createElement('span');
    t.textContent='To install on iPhone or iPad, tap Share, then Add to Home Screen.';
    show(t);
  }
})();
