/* Desktop study shortcuts. Move existing state links, then restore the same nodes
   for narrow screens and print; no second mobile navigation or hidden ad changes. */
(function(){
  'use strict';
  var wide=window.matchMedia('(min-width:1080px)'),print=window.matchMedia('print');
  document.querySelectorAll('[data-study-layout]').forEach(function(layout){
    var rail=layout.querySelector('[data-study-rail]'),inner=rail&&rail.querySelector('.study-rail-inner');
    if(!inner)return;
    var printPreview=false,moved=[],state=layout.getAttribute('data-study-layout')==='state';
    if(state){
      // No facts summary here: the licensing facts table is on the page itself (issue #935).
      layout.querySelectorAll('.onpage,.xlink,#licensing .olinks,#licensing .sources').forEach(function(node){
        var marker=document.createComment('study rail return');node.parentNode.insertBefore(marker,node);
        moved.push({node:node,marker:marker});
      });
    }
    function sync(){
      var active=wide.matches&&!print.matches&&!printPreview,focused=document.activeElement;
      // Keep the existing focused link when resize/print moves its node.
      if(active){
        moved.forEach(function(item){
          if(item.node.classList.contains('onpage'))inner.insertBefore(item.node,inner.firstChild);
          else inner.appendChild(item.node);
        });
      }else moved.forEach(function(item){item.marker.parentNode.insertBefore(item.node,item.marker.nextSibling);});
      rail.hidden=!active;layout.classList.toggle('rail-ready',active);
      if(!active&&rail.contains(focused)){
        var title=layout.querySelector('h1');
        if(title){title.setAttribute('tabindex','-1');title.focus({preventScroll:true});}
      }
      if(focused&&focused!==document.activeElement&&focused.isConnected&&focused.closest('[data-study-layout]')&&(active||!rail.contains(focused)))focused.focus({preventScroll:true});
    }
    // Native print captures need the links restored synchronously before rendering.
    window.addEventListener('beforeprint',function(){printPreview=true;sync();});
    window.addEventListener('afterprint',function(){printPreview=false;sync();});
    [wide,print].forEach(function(media){if(media.addEventListener)media.addEventListener('change',sync);else media.addListener(sync);});
    sync();
    // Issue #1416: start the rail below the page's title band, not halfway into it.
    var head=layout.querySelector('.study-main > .page-head');
    function placeRail(){
      if(!head)return;
      // Line the rail up with the first block under the title band (the setup card), not 24px below it (audit 2026-12-10).
      var after=head.nextElementSibling;while(after&&!after.offsetHeight)after=after.nextElementSibling;
      var base=layout.getBoundingClientRect().top;
      var top=after?after.getBoundingClientRect().top-base:head.getBoundingClientRect().bottom-base+24;
      layout.style.setProperty('--rail-top',Math.max(0,Math.round(top))+'px');
    }
    placeRail();
    if(head&&window.ResizeObserver)new ResizeObserver(placeRail).observe(head);
    else window.addEventListener('resize',placeRail);
  });
  // Block protocol-relative URLs (//, /\) and dangerous schemes (javascript:, data:)
  function safeHref(u){var str=String(u||'').trim();return /^(\/(?![\\\/])|(?:\.\.\/)+|(?:\.\/)+|https?:\/\/|#)/i.test(str)?u:'';}
  document.querySelectorAll('[data-rail-state-form]').forEach(function(form){
    form.addEventListener('submit',function(event){
      event.preventDefault();var url=safeHref(form.querySelector('select').value);
      if(url)window.location.href=url;
    });
  });
})();
