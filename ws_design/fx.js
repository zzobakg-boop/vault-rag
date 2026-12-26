/* 움직이는 활동 (design: v3). 원고에 <div data-fx="이름"></div> 한 줄, 원고 곁 화면.js에 WSFX.on('이름',function(el){…}).
   사회 책상의 T27(2027 Ⅳ단원)을 옮긴 것이라 T27.on·later·won도 그대로 쓴다. 답 칸·data-id는 만들지 않는다.
   쪽을 넘길 때마다 resize가 나므로, 폭을 재어 그리는 활동은 resize에서 다시 재면 된다. */
(function(){
var X={fx:{},on:function(n,f){X.fx[n]=f},won:function(n){return Math.round(n).toLocaleString('ko-KR')+'원'}};
/* 활동을 마쳐야 여는 물음: 바로 뒤의 쓰는 칸을 숨겼다가 연다. 이미 쓴 답이 있으면 숨기지 않는다. 돌려주는 함수를 부르면 열린다 */
X.later=function(el){var L=[],s=el,had=function(p){return [].some.call(p.querySelectorAll('input,textarea'),function(i){return i.value})};
  while((s=s.nextElementSibling)&&!s.matches('.fx,h2,h3'))if(s.matches('.ws-write,.ws-say'))L.push(s);
  function set(h){L.forEach(function(p){p.hidden=h&&!had(p)})}set(true);setTimeout(function(){if(L.some(had))set(false)},900);addEventListener('beforeprint',function(){set(false)});return function(){set(false)}};
X.draw=function(){[].forEach.call(document.querySelectorAll('[data-fx]'),function(el){var k=el.dataset.fx,f=X.fx[k],n=document.createElement('div');if(!f){console.error('화면.js에 없는 활동: '+k);return}
  n.dataset.fx=k;n.className='fx';el.replaceWith(n);f(n)})};
window.WSFX=window.T27=X;document.body.classList.add('t27');
})();
