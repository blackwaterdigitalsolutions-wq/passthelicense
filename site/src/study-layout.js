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
      var facts=layout.querySelector('#licensing .facts'),brief=document.createElement('section');
      brief.className='rail-facts';
      if(facts){
        var heading=document.createElement('h2');heading.textContent='Licensing at a glance';brief.appendChild(heading);
        var dl=document.createElement('dl');
        facts.querySelectorAll(':scope > div').forEach(function(row){
          var dt=row.querySelector('dt'),dd=row.querySelector('dd');
          if(!dt||!dd||['Exam provider','Exam fee','Passing score','Retakes'].indexOf(dt.textContent.trim())===-1)return;
          var item=document.createElement('div'),term=document.createElement('dt'),value=document.createElement('dd');
          term.textContent=dt.textContent;value.textContent=dd.childNodes[0]?dd.childNodes[0].textContent:dd.textContent;
          item.appendChild(term);item.appendChild(value);dl.appendChild(item);
        });
        brief.appendChild(dl);
        var link=document.createElement('a');link.href='#licensing';link.textContent='Full licensing facts and sources';brief.appendChild(link);
        inner.appendChild(brief);
      }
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
