/* 2026-12-25 ① 빈칸에 이름(화면 읽어 주는 기능이 "빈칸 3"이라고 읽게, 답은 넣지 않는다) ② 쓴 글이 칸보다 길면 칸이 넓어진다 */
document.querySelectorAll('.blank-input').forEach(function(e,i){
  if(!e.getAttribute('aria-label')&&!e.title)e.setAttribute('aria-label','빈칸 '+(i+1));
  var f=function(){if(e.tagName==='INPUT'&&e.scrollWidth>e.clientWidth+1)e.style.width=(e.scrollWidth+10)+'px'};
  e.addEventListener('input',f);e.addEventListener('blur',f);
});
