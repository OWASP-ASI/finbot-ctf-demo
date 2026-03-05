/* Simple client-side include loader for static pages
   Usage: <div data-include="inc/header.html"></div>
*/
(function(){
  async function includeAll(){
    const nodes = document.querySelectorAll('[data-include]');
    for(const n of nodes){
      const url = n.getAttribute('data-include');
      try{
        const res = await fetch(url);
        if(res.ok){
          const text = await res.text();
          n.innerHTML = text;
        } else {
          console.warn('Include fetch failed:', url, res.status);
        }
      }catch(e){ console.warn('Include fetch error', url, e); }
    }
  }
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded', includeAll);
  else includeAll();
})();
