/* EEA/UK consent (issue #843). The consent banner itself is Google's Privacy & messaging CMP, set up in
   AdSense and injected by the AdSense loader -- nothing here draws it. This file only shows the footer
   "Privacy and cookie settings" link to visitors the consent rules apply to (the CMP reports gdprApplies),
   so they can reopen the banner and change or withdraw consent. Everyone else never sees the link.
   If the CMP never loads (ad blocker, no message published) the link simply stays hidden.
   Plain ES5, copied to assets/consent.js by the build. Nothing here sends data anywhere. */
(function(){
  var link=document.querySelector('[data-privacy-choices]');
  if(!link)return;
  var fc=window.googlefc=window.googlefc||{};
  fc.callbackQueue=fc.callbackQueue||[];

  link.addEventListener('click',function(){
    var g=window.googlefc;
    if(g&&typeof g.showRevocationMessage==='function'){g.callbackQueue.push(g.showRevocationMessage);}
  });

  /* The queue is safe to push to before the CMP script arrives; it runs once consent data is ready. */
  fc.callbackQueue.push({'CONSENT_DATA_READY':function(){
    if(typeof window.__tcfapi!=='function')return;
    try{
      window.__tcfapi('getTCData',2,function(data,ok){
        if(ok&&data&&data.gdprApplies)link.hidden=false;
      });
    }catch(e){}
  }});
})();
