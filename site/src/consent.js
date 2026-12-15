/* EEA/UK consent (issues #843 and #853). The consent banner itself is Google's Privacy & messaging CMP,
   set up in AdSense and injected by the AdSense loader -- nothing here draws it. This file listens to the
   CMP's TCF data and does three things for visitors the consent rules apply to (gdprApplies):
   1. Shows the footer "Privacy and cookie settings" link so they can reopen the banner and change or
      withdraw consent (#843).
   2. Tells GA4 (Google Consent Mode) whether analytics storage is allowed. The page head already set it
      to denied for those regions, so GA4 stays cookieless until this says granted (#853).
   3. Starts PostHog only once they consent, and stops it again if they withdraw (#853).
   Everyone else: the link stays hidden, GA4 has no consent default, and PostHog started in the head.
   If the CMP never loads (ad blocker, no message published) nothing here changes, so visitors held back
   in the page head stay held back. Plain ES5, copied to assets/consent.js by the build.
   Analytics consent = TCF purposes 1 (store/access information on a device) and 8 (measure content
   performance). Clicking "Consent" grants both; "Manage options" lets a visitor turn them off. */
(function(){
  var link=document.querySelector('[data-privacy-choices]');
  var fc=window.googlefc=window.googlefc||{};
  fc.callbackQueue=fc.callbackQueue||[];
  var listening=false;

  if(link){
    link.addEventListener('click',function(){
      var g=window.googlefc;
      if(g&&typeof g.showRevocationMessage==='function'){g.callbackQueue.push(g.showRevocationMessage);}
    });
  }

  function consented(data,id){
    return !!(data.purpose&&data.purpose.consents&&data.purpose.consents[id]);
  }

  function analytics(granted){
    /* Read by ngn-sim.js before it sends anonymous NCLEX answer data (#1607). */
    window.ptlAnalyticsConsent=!!granted;
    if(typeof window.gtag==='function'){
      window.gtag('consent','update',{analytics_storage:granted?'granted':'denied'});
    }
    var ph=window.posthog;
    if(granted){
      if(typeof window.ptlPosthogInit==='function')window.ptlPosthogInit();
      if(ph&&typeof ph.has_opted_out_capturing==='function'&&ph.has_opted_out_capturing()){
        ph.set_config({disable_persistence:false});
        ph.opt_in_capturing();
      }
    }else if(window.ptlPosthogStarted&&ph&&typeof ph.opt_out_capturing==='function'){
      /* Started before the CMP answered (time zone guess missed) or consent withdrawn: stop capture and
         drop the identifiers PostHog stored. */
      ph.opt_out_capturing();
      ph.set_config({disable_persistence:true});
    }
  }

  function handle(data,ok){
    if(!ok||!data)return;
    if(!data.gdprApplies){
      /* The CMP says the rules do not apply here: anyone the time zone guess held back starts now. */
      window.ptlAnalyticsConsent=true;
      if(typeof window.ptlPosthogInit==='function')window.ptlPosthogInit();
      return;
    }
    if(link)link.hidden=false;
    /* A stored choice (tcloaded) or a fresh one (useractioncomplete) decides; while the banner is up
       with no choice yet (cmpuishown) everything stays held. */
    var decided=data.eventStatus==='tcloaded'||data.eventStatus==='useractioncomplete';
    analytics(decided&&consented(data,1)&&consented(data,8));
  }

  /* The queue is safe to push to before the CMP script arrives; it runs once consent data is ready. */
  fc.callbackQueue.push({'CONSENT_DATA_READY':function(){
    if(listening||typeof window.__tcfapi!=='function')return;
    listening=true;
    try{window.__tcfapi('addEventListener',2,handle);}catch(e){}
  }});
})();
