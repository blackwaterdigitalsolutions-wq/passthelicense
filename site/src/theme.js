/* Apply a saved color choice before the stylesheet and first paint. */
(function(){
  var KEY='ptl-theme';
  var choice='system';
  try{
    var saved=localStorage.getItem(KEY);
    if(saved==='light'||saved==='dark') choice=saved;
  }catch(e){}
  var media=window.matchMedia?window.matchMedia('(prefers-color-scheme: dark)'):null;
  var META_LIGHT='#ffffff', META_DARK='#0d1330';
  function resolvedTheme(){
    return choice==='system'?(media&&media.matches?'dark':'light'):choice;
  }
  function syncThemeColor(){
    /* Browsers use the first theme-color meta whose media matches, so a
       no-media override tag placed first wins whenever the user overrides
       the system setting with the Theme select. */
    var head=document.head||document.getElementsByTagName('head')[0];
    if(!head)return;
    var ov=head.querySelector('meta[name="theme-color"][data-ptl-override]');
    if(choice==='system'){
      if(ov&&ov.parentNode)ov.parentNode.removeChild(ov);
      return;
    }
    if(!ov){
      ov=document.createElement('meta');
      ov.setAttribute('name','theme-color');
      ov.setAttribute('data-ptl-override','1');
      head.insertBefore(ov,head.firstChild);
    }
    ov.setAttribute('content',resolvedTheme()==='dark'?META_DARK:META_LIGHT);
  }
  function apply(){
    document.documentElement.setAttribute('data-theme',resolvedTheme());
    syncThemeColor();
  }
  apply();
  if(media){
    if(media.addEventListener) media.addEventListener('change',function(){if(choice==='system')apply();});
    else if(media.addListener) media.addListener(function(){if(choice==='system')apply();});
  }
  document.addEventListener('DOMContentLoaded',function(){
    var select=document.getElementById('theme-choice');
    if(!select)return;
    select.value=choice;
    select.addEventListener('change',function(){
      choice=select.value;
      try{localStorage.setItem(KEY,choice);}catch(e){}
      apply();
    });
  });
})();
