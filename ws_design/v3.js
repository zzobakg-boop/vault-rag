/* 학습지 틀 v3 (2026-12-25) — 한 쪽씩 넘기는 책. v2 자리에 들어간다(design: v3). 원고 글자·data-id·정답은 그대로 두고 화면만 짠다.
   v2 층 위에 얹는 것(v2s·v2t·gloss·linkmap·voice_avatar)이 쓰는 class(v2-sec, v2-kicker, v2-voice …)는 그대로 붙여 준다. */
(function(){
var C=document.querySelector('.container'); if(!C) return;
var D=document,H=D.documentElement,TEACH=!D.getElementById('score')&&!D.getElementById('submitBtn'),$=function(s,r){return [].slice.call((r||D).querySelectorAll(s))};
function mk(t,c,x){var e=D.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e}
function firstText(el){var w=D.createTreeWalker(el,NodeFilter.SHOW_TEXT),n;while((n=w.nextNode()))if(n.nodeValue.trim())return n;return null}
var EMO=/^[\s←-⇿⌀-⏿☀-➿⬀-⯿️‍\uD83C-􏰀-\uDFFF]+/;
function undash(s){var n=s.nextSibling;if(n&&n.nodeType===3)n.nodeValue=n.nodeValue.replace(/^\s*[—–]\s*/,' ')}
function strip(el){var n=firstText(el);if(n)n.nodeValue=n.nodeValue.replace(EMO,'').replace(/^\s+/,'')}
if(/^\s*(사회|값과 놀이)|8차시 — 법을 만드는 국회/.test(D.title)||/^\s*사회/.test((D.querySelector('.hero-title')||{}).textContent||''))H.classList.add('v3-soc');
if(TEACH)H.classList.add('v3-teach');
if(D.getElementById('ws-voice-avatar'))H.classList.add('v3-av');

/* 1. 상자마다 맡은 일 하나 */
$('blockquote',C).forEach(function(b){
  if(b.closest('.ws-saryo'))return;
  var t=b.textContent.trim();
  if(/^🎙/.test(t)){b.classList.add('v2-voice');strip(b);b.insertBefore(mk('span','v2-who','선생님 이야기'),b.firstChild)}
  else if(/^📕/.test(t)){b.classList.add('v2-task');strip(b);
    var m=b.textContent.trim().match(/^(교과서\s*[\d~·,\s쪽]*쪽[^펴]*?)\s*(펴고[^·]*)(?:·\s*배정 시간\s*(\S*분)\s*(.*))?$/);
    if(m&&!b.querySelector('input,textarea,a,button')){b.classList.add('v3-tk');b.textContent='';b.appendChild(mk('span','v3-bk',m[1].trim()));b.appendChild(mk('span','v3-how',m[2].trim()+(m[4]?' '+m[4]:'')));if(m[3])b.appendChild(mk('span','v3-min',m[3]))}}
  else if(/^💡/.test(t)){b.classList.add('v2-key');strip(b);if(!/물음|열쇳말|핵심/.test(t.slice(0,24))&&t.length>90)b.classList.add('v3-note');
    /* 머리말은 이름표로, ㉠㉡㉢은 줄마다 */
    var ks=b.firstElementChild;if(ks&&ks.tagName==='STRONG'&&firstText(b).parentNode===ks&&ks.textContent.trim().length<14){ks.classList.add('v3-kl');undash(ks);var kn=ks.nextSibling;if(kn&&kn.nodeType===3)kn.nodeValue=kn.nodeValue.replace(/^\s*:\s*/,'')}
    if(!b.querySelector('input,textarea'))$('*',b).concat(b).forEach(function(e){[].slice.call(e.childNodes).forEach(function(n){if(n.nodeType!==3||!/㉠[\s\S]*㉡/.test(n.nodeValue))return;var f=D.createDocumentFragment();n.nodeValue.split(/(?=[㉠-㉭])/).forEach(function(q){f.appendChild(/^[㉠-㉭]/.test(q)?mk('span','v3-kn',q.trim()):D.createTextNode(q))});e.replaceChild(f,n)})})}
  else if(/^⚠/.test(t)){b.classList.add('v3-warn');strip(b)}
  else if(/^(🔍|🧭|✍|💬|🔑)/.test(t)){b.classList.add('v2-ask');strip(b)}
  else strip(b);
});
$('p',C).forEach(function(p){var t=p.textContent.trim();
  if(/^💬/.test(t)){p.classList.add('v2-q');strip(p)}
  else if(/^(✍|🗣|🔜|🏠|📌|👉|📖|🎯)/.test(t)){if(/^✍/.test(t))p.classList.add('ws-write');if(/^🗣/.test(t))p.classList.add('ws-say');strip(p)}
  if(/^- /.test(t)){p.classList.add('v3-li');var n=firstText(p);n.nodeValue=n.nodeValue.replace(/^\s*-\s*/,'')}
  var s=p.firstElementChild;if(s&&s.tagName==='STRONG'&&/^[①-⑨]/.test(t)&&firstText(p).parentNode===s){p.classList.add('v3-go');undash(s)}
  if(p.textContent.indexOf('___')>=0){p.classList.add('v3-frame');var w=D.createTreeWalker(p,NodeFilter.SHOW_TEXT),a=[],x;while((x=w.nextNode()))if(x.nodeValue.indexOf('___')>=0)a.push(x);
    a.forEach(function(x){var f=D.createDocumentFragment();x.nodeValue.split(/_{3,}/).forEach(function(q,i){if(i){var g=mk('span','v3-gap');g.setAttribute('aria-label','빈자리');f.appendChild(g)}f.appendChild(D.createTextNode(q))});x.parentNode.replaceChild(f,x)})}
});
$('.ws-tb-tag,.sr-tag,.ws-fold>summary,.ws-gal-head,.ws-sw-head,h3',C).forEach(function(e){if(!e.querySelector('input'))strip(e)});

/* 2. 긴 답은 여러 줄로 보이는 칸으로 (한 줄 칸에서는 쓴 문장이 잘려 안 보였다). 이름표·data-id는 그대로 옮긴다 */
function grow(t){if(!t.offsetParent)return;t.style.height='auto';t.style.height=(t.scrollHeight+3)+'px'}
if(!TEACH)$('input.activity-input',C).forEach(function(i){
  var w=parseInt(i.style.width)||0;if(w&&w<150)return;
  var t=D.createElement('textarea');[].forEach.call(i.attributes,function(a){if(a.name!=='type'&&a.name!=='style')t.setAttribute(a.name,a.value)});
  t.rows=w>=300?2:1;t.value=i.value;t.classList.add('v3-ta');if(!t.getAttribute('aria-label'))t.setAttribute('aria-label',i.dataset.ttlel||'답 쓰는 칸');i.parentNode.replaceChild(t,i);
});
D.addEventListener('input',function(e){if(e.target.matches&&e.target.matches('textarea'))grow(e.target)});
/* Enter는 다음 칸으로. 한글을 치는 중이면 글자만 끝낸다 */
D.addEventListener('keydown',function(e){
  var t=e.target;if(e.key!=='Enter'||!t.matches||!t.matches('.blank-input'))return;
  e.stopImmediatePropagation();if(e.isComposing||e.keyCode===229)return;e.preventDefault();
  var v=$('.blank-input').filter(function(x){return x.offsetParent});var n=v[v.indexOf(t)+1];n?n.focus():t.blur();
},true);

/* 옛 글자 상자(┌─┐)는 폭이 좁으면 깨진다: 테두리 글자만 걷는다 */
$('pre',C).forEach(function(q){if(!/[┌┐└┘│║╔]/.test(q.textContent))return;var w=D.createTreeWalker(q,NodeFilter.SHOW_TEXT),n;while((n=w.nextNode()))n.nodeValue=n.nodeValue.split('\n').filter(function(l){return !/^[\s─━═┌┐└┘├┤┬┴┼│║╔╗╚╝╠╣]*$/.test(l)||!/[─━═]/.test(l)}).map(function(l){return /[│║]/.test(l)?l.replace(/[│║]/g,' ').replace(/ {2,}/g,'  ').replace(/^ +/,''):l}).join('\n')});

/* 3. 표: 폰에서 줄마다 한 장으로 */
$('table',C).forEach(function(t){
  var r=[].slice.call(t.rows);if(r.length<2||t.querySelector('[colspan],[rowspan]'))return;
  if(t.querySelector('.ox-group')){t.classList.add('v3-ox');return}
  if(!t.querySelector('input,textarea'))return;
  var h=[].map.call(r[0].cells,function(c){return c.textContent.trim()});if(r[0].querySelector('input,textarea'))return;
  if(r.some(function(x){return x.cells.length!==h.length})||h.length<2)return;
  t.classList.add('v3-stack');r[0].classList.add('v3-hd');r.slice(1).forEach(function(x){[].forEach.call(x.cells,function(c,i){c.dataset.th=h[i]})});
});

/* 4. h2마다 묶기 */
var kids=[].slice.call(C.children),secs=[],pre=[],cur=null;
var when=null,WH=[];
kids.forEach(function(el){
  /* '2교시' 제목은 앞쪽 끝이 아니라 다음 쪽 맨 위에 */
  if(el.tagName==='H1'&&/\d교시/.test(el.textContent)){when=el;el.remove();return}
  if(el.tagName==='H2'){cur=mk('section','v2-sec');C.insertBefore(cur,el);secs.push(cur);if(when){WH.push([when,cur]);when=null}}
  else if(el.matches('section.ws-do')){el.classList.add('v2-sec');secs.push(el);cur=null;if(when){WH.push([when,el]);when=null}return}
  if(cur){if(el.tagName!=='BR')cur.appendChild(el)}
  else if(!el.matches('.hero-section,.control-bar,.student-info,br,style,script'))pre.push(el);
});
$('.pk-head>span>strong:first-child',C).forEach(undash);
/* 증거·자료 카드 */
secs.forEach(function(s){
  [].slice.call(s.children).forEach(function(p){
    var b=p.tagName==='P'&&p.firstElementChild,m=b&&b.tagName==='STRONG'&&firstText(p).parentNode===b&&b.textContent.match(/^(증거|자료)\s*(\d+)\s*[·:]?\s*(.*)$/);if(!m)return;
    var c=mk('div','v3-ev');s.insertBefore(c,p);var hd=mk('div','v3-ev-h');hd.appendChild(mk('b',null,m[1]+' '+m[2]));if(m[3])hd.appendChild(mk('span',null,m[3]));c.appendChild(hd);
    var n=p.nextSibling;b.remove();var f=firstText(p);if(f)f.nodeValue=f.nodeValue.replace(/^\s*[—–-]\s*/,'');c.appendChild(p);
    while(n){var q=n.nextSibling;if(n.nodeType===1&&(/^H[23]$/.test(n.tagName)||n.matches('.v3-go,.act-table,.ws-pick,.ws-tb,.ws-fold')||(n.tagName==='P'&&/^(증거|자료)\s*\d/.test(n.textContent.trim()))))break;if(n.nodeName==='BR')n.remove();else c.appendChild(n);n=q}
  });
});
/* 증거를 다 읽은 뒤 따질 때, 자리를 잃지 않고 다시 펴 보기 */
secs.forEach(function(s){
  var ev=$('.v3-ev',s);if(ev.length<2)return;var at=ev[ev.length-1].nextElementSibling;while(at&&!at.matches('.v3-stack,.v3-frame'))at=at.nextElementSibling;if(!at)return;
  var d=mk('dialog','v3-dlg'),box=mk('div','v3-dlg-b'),x=mk('button','v3-dlg-x','닫고 이어 쓰기');x.type='button';d.setAttribute('aria-label','증거 다시 보기');d.appendChild(box);d.appendChild(x);D.body.appendChild(d);x.onclick=function(){d.close()};d.onclick=function(e){if(e.target===d)d.close()};
  var w=mk('div','v3-evb');w.appendChild(mk('span',null,'다시 보기'));ev.forEach(function(e){var b=mk('button',null,e.querySelector('.v3-ev-h').textContent.replace(/(\d)(\D)/,'$1 $2'));b.type='button';b.onclick=function(){box.textContent='';var c=e.cloneNode(true);$('a.ws-fig-zoom',c).forEach(function(a){a.removeAttribute('href')});$('img',c).forEach(function(i){i.loading='eager'});box.appendChild(c);d.showModal();box.scrollTop=0};w.appendChild(b)});
  at.parentNode.insertBefore(w,at);
});
/* 제목 */
secs.forEach(function(s,k){
  s.id=s.id||'v2s'+k;var h=s.querySelector('h2');if(!h)return;var raw=h.textContent.trim();
  var m=raw.match(/^\S*\s*(\d+)단계:\s*(⭐\s*)?(.+?)(\s+—\s+(.+))?$/),p=raw.replace(EMO,'').match(/^(\d)교시(?:\s*—\s*(.+))?$/),a=raw.replace(EMO,'').match(/^(활동\s*\d*)\s*—\s*(.+)$/);
  s.dataset.src=raw;s.dataset.lab=m?m[1]+'단계':raw.replace(/^[^\w가-힣]+/,'').split('—')[0].trim();strip(h);
  if(m&&!h.querySelector('input')){s.classList.add('step');var kk=mk('div','v2-kicker');kk.appendChild(mk('b',null,m[1]+'단계'));if(m[2])kk.appendChild(mk('span','v3-star','가장 중요한 곳'));h.parentNode.insertBefore(kk,h);
    h.textContent=m[3];if(m[5])h.appendChild(mk('span','v2-sub',m[5]));s.dataset.ttl=m[3];s.dataset.n=m[1]}
  else if(p){s.classList.add('v3-part');s.dataset.part=p[1]+'교시';var pk=mk('div','v2-kicker');pk.appendChild(mk('b',null,p[1]+'교시'));h.parentNode.insertBefore(pk,h);h.textContent=p[2]||p[1]+'교시';s.dataset.ttl='여는 이야기'}
  else if(a){var tg=s.querySelector('.ws-do-tag');if(tg)tg.textContent=a[1];h.textContent=a[2];s.dataset.ttl=a[1]+' '+a[2]}
  else{var ht=h.textContent.split(/\s+—\s+/);s.dataset.ttl=ht[0].trim();if(ht.length===2&&!h.children.length){h.textContent=ht[0].trim();h.appendChild(mk('span','v2-sub',ht[1].trim()))}}
});

var hero=C.querySelector('.hero-section'),info=C.querySelector('.student-info'),bar=C.querySelector('.control-bar');
/* 표지 판이 없던 옛 차시: 제목과 첫 그림으로 표지를 세운다 */
if(!hero){hero=mk('section','hero-section');hero.appendChild(mk('h1','hero-title',D.title));var pf=pre.map(function(e){return e.matches('img')?e:e.querySelector('img')}).filter(Boolean)[0];
  if(pf){var ni=mk('img','hero-image');ni.src=pf.getAttribute('src');ni.alt=pf.alt;hero.appendChild(ni);var ph=pre.filter(function(e){return e.contains(pf)})[0];if(ph.textContent.trim().length<160){ph.hidden=true;ph.style.display='none'}}
  pre.forEach(function(e){if(e.tagName==='H1'||(e.textContent.trim()&&D.title.replace(/\s/g,'').indexOf(e.textContent.replace(EMO,'').replace(/\s/g,''))===0)){e.hidden=true;e.style.display='none'}});C.insertBefore(hero,C.firstChild)}
pre.forEach(function(e){e.classList.add('v3-pre');strip(e)});
/* 표지 */
if(hero){
  var ht=hero.querySelector('.hero-title'),sub=hero.querySelector('.hero-subtitle'),im=hero.querySelector('.hero-image,.hero-ba,.hero-plate'),hook=hero.querySelector('.hero-hook'),kw=hero.querySelector('.hero-keywords');
  if(ht&&!ht.children.length){var T=ht.textContent.trim(),q=T.match(/^(.*?)(\d+-\d+(?:-\d+)?(?:~\d+(?:-\d+)?)?)(차시)?\s*(?:—|:)?\s*(.*)$/);
    if(q){var rest=q[4],nm=rest.match(/^["“'](.+?)["”']\s*\((.+)\)\s*$/)||null,big=rest,small='';
      if(nm){big=nm[1];small=nm[2]}else{var n2=rest.match(/^(.*?)\s*\(([^()]*)\)\s*$/);if(n2){big=n2[1];small=n2[2]}}
      ht.textContent='';var e1=mk('span','v3-code');e1.appendChild(mk('b',null,q[2]+(q[3]||'')));if(small)e1.appendChild(D.createTextNode(' '+small.replace(/\s*·\s*\d{4}학년도$/,'')));ht.appendChild(e1);ht.appendChild(mk('span','v3-title',big.replace(/^["“]|["”]$/g,'')||T));
      if(sub&&sub.textContent.replace(/["“”\s]/g,'')===big.replace(/["“”\s]/g,''))sub.hidden=true}
    else{var z=T.split(/\s+—\s+/);ht.textContent='';if(z.length>1)ht.appendChild(mk('span','v3-code',z[0]));ht.appendChild(mk('span','v3-title',z.length>1?z.slice(1).join(' — '):T))}}
  if(im)hero.insertBefore(im,hero.firstChild);else hero.classList.add('v3-noimg');
  if(hook)hero.insertBefore(hook,ht?ht.nextSibling:null);
  if(sub&&!sub.hidden&&hook)hero.insertBefore(sub,hook);
  /* 반·번호는 첫 화면에서 바로 고르게 제목 바로 아래에 둔다 */
  if(info&&ht)hero.insertBefore(info,(sub&&!sub.hidden?sub:ht).nextSibling);
  /* 저장해 둔 답이 있다는 안내는 이름 칸 바로 아래 */
  var rh=D.getElementById('ws-restore-hint');if(rh&&info&&hero.contains(info))info.after(rh);
  if(kw){var kh=mk('p','v3-kwh','다 배우면 답할 수 있는 물음');hero.insertBefore(kh,kw)}
}

/* 5. 쪽 나누기: 뒤에 붙는 층이 모두 돈 다음(DOMContentLoaded)에 */
function build(){
/* 한 쪽에 담기엔 긴 곳은 소제목에서 나눈다(글과 그림의 양으로 셈) */
function load(ns){return ns.reduce(function(a,n){return n.nodeType===1?a+n.textContent.replace(/\s+/g,'').length+$('figure,.ws-pick,.ws-gr,.ws-mapbar,table,textarea',n).length*260+(n.matches('figure,table,.ws-pick')?260:0):a},0)}
secs.slice().forEach(function(s){
  if(s.querySelector('.v3-ev')||s.querySelector('.v3-evb')||load([].slice.call(s.children))<2300)return;
  var hs=[].filter.call(s.children,function(e){return e.tagName==='H3'});if(hs.length<2)return;
  var kc=s.querySelector('.v2-kicker,.ws-do-tag'),nm=kc?kc.firstChild.textContent:'',h2=s.querySelector('h2'),ttl=s.dataset.ttl,at=s,groups=[],g=[];
  [].slice.call(s.children).forEach(function(e){if(e.tagName==='H3'&&load(g)>500){groups.push(g);g=[]}g.push(e)});groups.push(g);
  if(groups.length>1&&load(groups[groups.length-1])<250){var tail=groups.pop();groups[groups.length-1]=groups[groups.length-1].concat(tail)}
  groups.slice(1).forEach(function(q){var n=mk('section','v2-sec v3-sub'+(s.matches('.ws-do')?' ws-do':''));n.id=s.id+'-'+at.id.length+groups.indexOf(q);at.parentNode.insertBefore(n,at.nextSibling);
    n.appendChild(mk('div','v2-kicker',(nm&&!/직접/.test(nm)?nm+' ':'')+(s.dataset.n&&nm.indexOf('단계')>0?h2.firstChild.textContent:(/직접/.test(nm)||!nm?ttl:''))));
    q.forEach(function(e){n.appendChild(e)});n.dataset.ttl=q[0].textContent.trim();n.dataset.sub='1';secs.splice(secs.indexOf(at)+1,0,n);at=n});
});

var pages=[];function page(t){var p={t:t,els:[],part:''};pages.push(p);return p}
var cover=page('표지');
cover.els.push(hero);if(info&&!hero)cover.els.push(info);pre.forEach(function(e){cover.els.push(e)});
var part='',join=null;
secs.forEach(function(s){
  var r=s.dataset.src||'';if(s.dataset.part)part=s.dataset.part;
  if(/학습 목표/.test(r)&&pages.length===1){cover.els.push(s);s.classList.add('v3-goal');return}
  if(/(예고|다음 시간)/.test(r)&&pages.length>1){pages[pages.length-1].els.push(s);return}
  if(join){join.els.push(s);join.t=s.dataset.ttl;join=null;return}
  var p=page(s.dataset.ttl||'');p.sub=!!s.dataset.sub;p.part=part;p.n=s.dataset.n||'';p.els.push(s);
  if(s.dataset.part&&s.textContent.trim().length<90&&!s.querySelector('input,textarea,figure'))join=p;
});
pages.forEach(function(p){p.kind=p.els.some(function(e){return e.matches('.ws-do')})?'do':'read'});

/* 6. 마무리 쪽 */
var fin=null,fmiss,fmine,fwho;
if(!TEACH){
  fin=mk('section','v2-sec v3-fin');fin.id='v3fin';
  var fh=mk('h2',null,'마무리');fin.appendChild(fh);
  fwho=mk('p','v3-who');fin.appendChild(fwho);
  var sc=bar&&bar.querySelector('.score');if(sc){sc.classList.add('v3-score');fin.appendChild(sc)}
  fin.appendChild(mk('h3',null,'아직 빈 곳'));fmiss=mk('div','v3-miss');fin.appendChild(fmiss);
  fin.appendChild(mk('h3',null,'내가 쓴 글 다시 읽기'));fmine=mk('div','v3-mine');fin.appendChild(fmine);
  var act=mk('div','v3-act'),sb=D.getElementById('submitBtn'),rb=bar&&bar.querySelector('.btn-reset');
  if(sb)act.appendChild(sb);fin.appendChild(act);if(rb){var rz=mk('p','v3-rz');rz.appendChild(rb);fin.appendChild(rz)}
  C.appendChild(fin);var fp=page('마무리');fp.els.push(fin);fp.kind='fin';
}
pages.forEach(function(p,i){p.els.forEach(function(e){e.classList.add('v3-pg');e.dataset.pg=i})});

/* 7. 윗줄·차례·넘김 */
if(bar){bar.classList.add('v3-bar');var bt=mk('span','v3-bt',(hero&&(hero.querySelector('.v3-code')||hero.querySelector('.v3-title'))||{textContent:''}).textContent);if(!TEACH)bt.appendChild(mk('small','v3-cnt'));bar.insertBefore(bt,bar.firstChild);
  $('button,a',bar).forEach(function(b){strip(b)})}
var toc=mk('nav','v3-toc');toc.setAttribute('aria-label','차례');
var lst=mk('ol');toc.appendChild(lst);var lp='';
pages.forEach(function(p,i){if(p.part!==lp&&p.part){lst.appendChild(mk('li','v3-tp',p.part));lp=p.part}
  var li=mk('li'),b=mk('button');b.type='button';b.dataset.go=i;b.appendChild(mk('span','n',p.n||''));b.appendChild(mk('span','t',p.t));b.appendChild(mk('span','c'));li.className='k-'+p.kind+(p.sub?' sub':'');li.appendChild(b);lst.appendChild(li);p.b=b});
var md=mk('button','v3-mode');md.type='button';toc.appendChild(md);
C.appendChild(toc); /* 자리는 v3.css가 정한다. 문서 끝에 두어야 글로 자리를 찾는 층(더 생각 근거 단추)이 차례 글자를 먼저 잡지 않는다 */
var nav=mk('div','v3-nav');nav.innerHTML='<button type="button" class="v3-pv"><i></i><span>이전</span></button><button type="button" class="v3-ix" aria-expanded="false"><span class="v3-seg" aria-hidden="true"></span><b></b></button><button type="button" class="v3-nx"><span></span><i></i></button>';
C.appendChild(nav);
var seg=nav.querySelector('.v3-seg');pages.forEach(function(p,i){p.g=mk('i','k-'+p.kind+(i&&(p.kind!==pages[i-1].kind||p.part!==pages[i-1].part)?' brk':''));seg.appendChild(p.g)});
var curp=0,sv=function(k,v){try{v==null?0:sessionStorage.setItem(k,v);return sessionStorage.getItem(k)}catch(e){return null}};
var paged=TEACH?sv('v3m')==='1':sv('v3m')!=='0';
function fields(p){var a=[];p.els.forEach(function(e){a=a.concat($('.blank-input,.essay-input,.ox-input,.ox-group,.choice-group',e))});return a}
function full(x){return x.matches('.ox-group,.choice-group')?!!x.dataset.selected:!!(x.value||'').trim()}
function wrong(p){var n=0;p.els.forEach(function(e){n+=$('.blank-input.wrong,.ox-btn.wrong,.choice-btn.wrong',e).length});return n}
var cnt=bar&&bar.querySelector('.v3-cnt');
function tally(){if(cnt){var A=0,K=0;pages.forEach(function(p){var f=fields(p);A+=f.length;K+=f.filter(full).length});cnt.textContent='채운 칸 '+K+'/'+A}pages.forEach(function(p){var f=fields(p),k=f.filter(full).length,w=wrong(p);p.b.querySelector('.c').textContent=w?'틀림 '+w:(f.length?(k===f.length?'다 씀':k+'/'+f.length):'');
  [p.b,p.g].forEach(function(e){e.classList.toggle('done',f.length>0&&k===f.length);e.classList.toggle('part',k>0&&k<f.length);e.classList.toggle('bad',w>0)})})}
function finish(){if(!fin)return;tally();
  var v=function(i){var e=D.getElementById(i);return e?e.value.trim():''},c=v('si-cls'),n=v('si-num'),m=v('si-name');
  fwho.textContent='';if(c&&n&&m)fwho.appendChild(D.createTextNode(c+'반 '+n+'번 '+m));else{fwho.appendChild(D.createTextNode('제출하려면 반, 번호, 이름이 필요해. '));var g=mk('button','v3-ln','적으러 가기');g.type='button';g.onclick=function(){go(0);var x=['si-cls','si-num','si-name'].map(function(i){return D.getElementById(i)}).filter(function(x){return x&&!x.value})[0];if(x)x.focus()};fwho.appendChild(g)}
  fmiss.textContent='';var any=0;pages.forEach(function(p,i){var f=fields(p),e=f.filter(function(x){return !full(x)});if(!e.length)return;any=1;var b=mk('button',null);b.type='button';b.appendChild(mk('span',null,(p.n?p.n+'단계 ':'')+p.t));b.appendChild(mk('b',null,e.length+'칸'));b.onclick=function(){go(i);var x=e[0].matches('.ox-group,.choice-group')?e[0].querySelector('button'):e[0];x.focus({preventScroll:true});x.scrollIntoView({block:'center'})};fmiss.appendChild(b)});
  if(!any)fmiss.appendChild(mk('p',null,'빈 곳이 없어. 이제 제출해도 좋아.'));
  fmine.textContent='';var w=0;pages.forEach(function(p){var f=fields(p).filter(function(x){return x.matches('textarea')&&x.value.trim().length>1});if(!f.length)return;w=1;var d=mk('div');d.appendChild(mk('b',null,p.t));f.forEach(function(x){d.appendChild(mk('p',null,x.value.trim()))});fmine.appendChild(d)});
  if(!w)fmine.appendChild(mk('p','v3-none','활동에서 문장을 쓰면 여기에 모여.'));
}
function go(i,o){o=o||{};i=Math.max(0,Math.min(pages.length-1,i));curp=i;H.classList.remove('v3-open');nav.querySelector('.v3-ix').setAttribute('aria-expanded','false');
  pages.forEach(function(p,k){p.els.forEach(function(e){e.classList.toggle('on',k===i)});p.b.setAttribute('aria-current',k===i?'page':'false');p.g.classList.toggle('on',k===i)});
  H.dataset.v3k=pages[i].kind;if(i===0)H.dataset.v3k='cover';
  nav.querySelector('.v3-pv').disabled=i===0;var nx=nav.querySelector('.v3-nx');nx.disabled=i===pages.length-1;nx.firstChild.textContent=i===0?'시작하기':(i===pages.length-1?'끝':(pages[i+1].n?pages[i+1].n+'단계로':(pages[i+1].kind==='fin'?'마무리로':((pages[i+1].t.match(/^활동\s*\d+/)||[''])[0]||'다음'))));
  nav.querySelector('.v3-ix b').textContent='차례 '+(i+1)+'/'+pages.length;
  if(pages[i].kind==='fin')finish();
  $('textarea').forEach(grow);
  if(!o.quiet){if(paged)scrollTo(0,0);else if(!o.stay)jump(i);var h=pages[i].els[0].querySelector('h1,h2');if(h&&!o.stay){h.tabIndex=-1;h.focus({preventScroll:true})}}
  if(!o.mark)dispatchEvent(new Event('resize'));}
/* 그림이 뒤늦게 실려 자리가 밀리면 두 번 더 맞춘다 */
var jt=0;function jump(i){var e=pages[i].els[0];e.scrollIntoView();clearTimeout(jt);var n=0;(function f(){jt=setTimeout(function(){e.scrollIntoView();if(++n<3)f();else jt=0},260)})()}
['wheel','touchstart'].forEach(function(t){addEventListener(t,function(){clearTimeout(jt);jt=0},{passive:true})});
/* 이어서 볼 때는 스크롤한 자리를 차례가 따라간다 */
var tk=0;addEventListener('scroll',function(){if(paged||tk||jt)return;tk=setTimeout(function(){tk=0;var k=0;pages.forEach(function(p,i){if(p.els[0].getBoundingClientRect().top<innerHeight*.35)k=i});if(k!==curp)go(k,{quiet:1,mark:1})},120)},{passive:true});
function mode(p){paged=p;H.classList.toggle('v3-paged',p);md.textContent=p?'모두 이어서 보기':'한 쪽씩 보기';sv('v3m',p?'1':'0')}
function reveal(el){var x=el.closest&&el.closest('.v3-pg');if(paged&&x&&!x.classList.contains('on'))go(+x.dataset.pg,{stay:1,quiet:1})}
md.onclick=function(){mode(!paged);go(curp)};
lst.onclick=function(e){var b=e.target.closest('button');if(b)go(+b.dataset.go)};
nav.querySelector('.v3-pv').onclick=function(){go(curp-1)};nav.querySelector('.v3-nx').onclick=function(){go(curp+1)};
nav.querySelector('.v3-ix').onclick=function(){var o=H.classList.toggle('v3-open');this.setAttribute('aria-expanded',o);tally();if(o)pages[curp].b.focus()};
D.addEventListener('keydown',function(e){if(e.key==='Escape')H.classList.remove('v3-open');if(e.target.closest&&e.target.closest('input,textarea,select,button,.ws-zoom,[contenteditable]'))return;if(e.altKey||e.ctrlKey||e.metaKey)return;if(e.key==='ArrowRight')go(curp+1);if(e.key==='ArrowLeft')go(curp-1)});
D.addEventListener('click',function(e){if(H.classList.contains('v3-open')&&!e.target.closest('.v3-toc,.v3-ix'))H.classList.remove('v3-open');
  var a=e.target.closest('a[href^="#"]');if(a){var t=D.getElementById(decodeURIComponent(a.getAttribute('href').slice(1)));if(t)reveal(t)}
  setTimeout(tally,0)});
D.addEventListener('input',tally);
/* 화면 자판이 올라온 동안만 넘김 줄을 숨긴다(자판을 내리면 바로 돌아온다) */
if(window.visualViewport)visualViewport.addEventListener('resize',function(){H.classList.toggle('v3-typing',visualViewport.height*visualViewport.scale<innerHeight*.78)});
var siv=Element.prototype.scrollIntoView;Element.prototype.scrollIntoView=function(a){reveal(this);return siv.call(this,a)};

/* 채점 뒤 어디가 틀렸는지 알려 주기 */
if(window.check&&!TEACH){var ck=window.check;window.check=function(){ck.apply(this,arguments);tally();var g=function(i){var e=D.getElementById(i);return e?e.textContent:'0'},w=pages.reduce(function(a,p){return a+wrong(p)},0);
  var o=D.querySelector('.v3-toast');if(o)o.remove();var t=mk('div','v3-toast');t.setAttribute('role','status');t.appendChild(mk('span',null,'맞힌 답 '+g('total-score')+'개'+(w?', 다시 볼 답 '+w+'개':'')));
  if(w){var b=mk('button',null,'틀린 곳으로');b.type='button';b.onclick=function(){t.remove();var x=D.querySelector('.blank-input.wrong,.ox-btn.wrong,.choice-btn.wrong');if(x){go(+x.closest('.v3-pg').dataset.pg);x.scrollIntoView({block:'center'});x.focus({preventScroll:true})}};t.appendChild(b)}
  D.body.appendChild(t);setTimeout(function(){t.remove()},7000);if(pages[curp].kind==='fin')finish()}}
if(window.reset){var rs=window.reset;window.reset=function(){rs.apply(this,arguments);tally();if(pages[curp].kind==='fin')finish()}}
/* 뒤에 붙는 층이 새로 만든 조각은 바로 앞 조각의 쪽에 넣는다 */
function late(){var last=0;[].forEach.call(C.children,function(e){if(e.matches('.v3-pg')){last=+e.dataset.pg;return}if(e.matches('.v3-toc,.v3-nav,.v3-bar,br,style,script'))return;e.classList.add('v3-pg');e.dataset.pg=last;pages[last].els.push(e);e.classList.toggle('on',last===curp)})}
mode(paged);var h0=location.hash.match(/^#p(\d+)$/);go(h0?+h0[1]-1:0,{quiet:1});tally();
/* 다시 열면 늘 표지부터(천대현 12/26). 브라우저가 앞서 내려 둔 자리로 되돌리지 않게 한다 */
if('scrollRestoration' in history)history.scrollRestoration='manual';
setTimeout(function(){late();tally();var t=location.hash.length>1&&!h0&&D.getElementById(decodeURIComponent(location.hash.slice(1)));if(t)t.scrollIntoView()},0);
addEventListener('load',function(){late();$('textarea').forEach(grow)});
addEventListener('beforeprint',function(){$('.ws-fold',C).forEach(function(d){d.open=true})});
['si-cls','si-num'].forEach(function(i){var e=D.getElementById(i);if(e)e.addEventListener('change',function(){setTimeout(function(){tally();$('textarea').forEach(grow)},50)})});
window.WSV3={go:go,pages:pages,mode:mode};
WH.forEach(function(w){var h=w[1].querySelector('h2'),k=h&&h.previousElementSibling,b=mk('p','v3-when'),m=w[0].textContent.replace(EMO,'').match(/^(\d교시)\s*[—–:]?\s*([\s\S]*)$/);if(!h||!m)return;b.appendChild(mk('b',null,m[1]));if(m[2])b.appendChild(D.createTextNode(m[2]));h.parentNode.insertBefore(b,k&&k.matches('.v2-kicker')?k:h)});
}
if(D.readyState==='loading')D.addEventListener('DOMContentLoaded',build);else build();
})();
