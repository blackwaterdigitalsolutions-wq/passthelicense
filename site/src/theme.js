/* Apply a saved color choice before the stylesheet and first paint. */
(function(){
  var KEY='ptl-theme';
  var choice='system';
  try{
    var saved=localStorage.getItem(KEY);
    if(saved==='light'||saved==='dark') choice=saved;
  }catch(e){}
  var media=window.matchMedia?window.matchMedia('(prefers-color-scheme: dark)'):null;
  function apply(){
    document.documentElement.setAttribute('data-theme',choice==='system'?(media&&media.matches?'dark':'light'):choice);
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
