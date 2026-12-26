#!/usr/bin/env python3
"""lesson_verify — 발행 전 차시 검증 (메인 책상이 돌린다 · 2026-10-04 천대현 «세 레인이 검증·검토하며 진행»).

한 차시의 학생용 개념편 HTML 하나를 받아, 지금까지 사고로 정해진 기계 점검을 한 번에 돌린다.
판정은 🔴(규칙 위반·고쳐야 함)과 ⚠️(사람이 볼 것)로 나눈다. 대조표인 lesson_lint 결과는 그대로 붙인다.

  🔴 R3 «교과서 원문»이 학생 화면에 남음(빈칸 든 줄 제외)        — 코어 룰 11
  🔴 «[!원문]- 교과서 N쪽 원문» 접기가 학생 화면에 있음              — 코어 룰 11 (10/13 추가)
  🔴 키워드 카드가 있는데 채점 전 잠금이 없음                      — 게이트 -1.02
  🔴 정답편 HTML이 git에 추적됨                                    — 게이트 -1.01
  🔴 data-id 중복                                                  — 채점·저장 밀림
  🔴 폰 390px에서 가로 밀림                                         — 게이트 -0.93
  🔴 허브 주소(정답편 카드로 가는 문)가 학생 파일에 있음            — 게이트 -1.0
  ⚠️ 빈칸 답이 그 빈칸보다 앞의 «보이는» 글에 그대로 있음(카드·접기 밖) — 누출 후보 · 지도막대·연표시소·그래프 자료(var D)도 그 자리 글로 읽음 (11/14)
  🔴 «빈칸 언제나» 말풍선(교사용 교과서 보충) 글에 제 빈칸 답 · ⚠️ 말풍선 글에 다른 빈칸 답 (11/13 추가)
  ⚠️ 빈칸 답이 같은 단계의 그림 캡션·접기 제목·그림 alt·그림 속 글자(OCR)에 있음 — 앞뒤 무관 (10/16 추가)
  ⚠️ 정답편이 교사 iCloud 사본에 아직 없음                          — 30초 자동 동기화 대기일 수 있음
  ⚠️ 교과서 슬롯 답의 낱말이 슬롯 뒤 학생 글(입담·카드·OX)에 처음 나옴 — --md 때만 · 판정은 사람

사용: python3 ~/vault-rag/lesson_verify.py worksheets/<id>_개념편.html [--md <개념편.md>]
"""
import html, json, os, re, subprocess, sys

VR = os.path.expanduser("~/vault-rag")
ICLOUD = os.path.expanduser("~/Library/Mobile Documents/com~apple~CloudDocs/2026 동성여중/정답편 (교사용)")
args = sys.argv[1:]
if not args:
    print(__doc__); sys.exit(1)
md = None
if "--md" in args:
    i = args.index("--md"); md = args[i + 1]; del args[i:i + 2]
path = args[0] if os.path.isabs(args[0]) else os.path.join(VR, args[0])
s = open(path, encoding="utf-8").read()
body = s.split("<body", 1)[-1]
red, warn, ok = [], [], []

# R3
r3 = [m.group(1) for m in re.finditer(r"<blockquote[^>]*>(.*?)</blockquote>", body, re.S)
      if re.sub(r"<[^>]+>", "", m.group(1)).strip().startswith("(교과서 원문")]
r3_bad = [b for b in r3 if "blank-input" not in b]
(red if r3_bad else ok).append(f"R3 인용 학생 화면 {len(r3_bad)}건" + (f" (빈칸 든 것 {len(r3)-len(r3_bad)}건 별도)" if len(r3) > len(r3_bad) else ""))
# R3 접기 — '> [!원문]- 교과서 N쪽 원문' 은 <details class="ws-fold ws-fold-원문"> 로 나간다. 위 검사는 «(교과서 원문» 인용 줄만 봐서
#   이 접기를 못 잡았다(2026-10-13 역사가 사회 7-1에서 발견). 접혀 있어도 학생 화면에 교과서 본문이 실린다 — 코어 룰 11.
r3fold = len(re.findall(r'class="ws-fold ws-fold-원문"', body))   # 복습용도 공개 Pages — R3 제외는 학생용·복습용 공통(9/30)
(red if r3fold else ok).append(f"교과서 원문 접기 학생 화면 {r3fold}건")

# 카드 잠금
has_card = 'class="hero-card"' in body
has_check = 'onclick="check()">채점하기' in body
if has_card and has_check and "복습용" not in path:   # 복습용은 «답 보기» 판이라 잠그지 않는다(9/30 합의)
    (ok if "window.HERO_LOCK = true" in s else red).append("키워드 카드 채점 전 잠금")

# data-id
ids = re.findall(r'data-id="([^"]+)"', body)
dup = sorted({i for i in ids if ids.count(i) > 1})
(red if dup else ok).append(f"data-id {len(ids)}개 · 중복 {dup or 0}")

# 깨진 그림 — 상대 경로가 실제 파일로 이어지나(10/4 사회 8-1: «images/images/» 이중 경로를 폰 화면에서야 찾았다)
base = os.path.dirname(path)
srcs = re.findall(r'<img[^>]*\bsrc="([^"]+)"', body) + re.findall(r'data-src="([^"]+)"', body)
broken = sorted({x for x in srcs if not re.match(r"(https?:|data:|//)", x)
                 and not os.path.exists(os.path.join(base, html.unescape(x).split("?")[0].split("#")[0]))})
(red if broken else ok).append(f"그림 경로 {len(srcs)}개 · 깨짐 {len(broken)}" + (f" {broken[:3]}" if broken else ""))

# 허브 주소
(red if 'github.io/worksheets/"' in s and "복습용" not in path else ok).append("허브 주소 없음" if 'github.io/worksheets/"' not in s else "허브 주소 있음")

# 정답편 추적·사본
ak = os.path.basename(path).replace(".html", "_정답.html")
tracked = subprocess.run(["git", "-C", VR, "ls-files", "--error-unmatch", f"worksheets/{ak}"], capture_output=True).returncode == 0
(red if tracked else ok).append(f"정답편 git 추적 {'됨' if tracked else '안 됨'}")
if os.path.exists(os.path.join(VR, "worksheets", ak)):
    (ok if os.path.exists(os.path.join(ICLOUD, ak)) else warn).append(f"교사 iCloud 사본 {'있음' if os.path.exists(os.path.join(ICLOUD, ak)) else '아직 없음'}")

# 누출 후보 — 카드·접기·스크립트 밖의 보이는 글에서, 빈칸보다 앞에 답이 그대로
vis = re.sub(r'<div class="hero-card".*?</div></div>', "", body, flags=re.S)
# 블록 스크립트의 «var D=…» 자료(지도막대 카드·연표시소 설명·그래프 이름)는 화면에 뜨는 글이다 — 그 자리에 글자로 남긴다
#   (2026-11-14 역사 5단원 시각 보강 계획 — 스크립트를 통째로 빼면 지도막대·연표시소 카드 속 답을 못 본다).
def _block_text(m):
    k = m.group(0).find("var D=")
    try:
        d, _ = json.JSONDecoder().raw_decode(m.group(0)[k + 6:])
    except Exception:
        return ""
    out = []
    def walk(x):
        if isinstance(x, str): out.append(x)
        elif isinstance(x, dict): [walk(v) for v in x.values()]
        elif isinstance(x, list): [walk(v) for v in x]
    walk(d)
    return " " + html.escape(" ".join(out)) + " "
vis = re.sub(r"<script>\(function\(\)\{var D=.*?</script>", _block_text, vis, flags=re.S)
vis = re.sub(r"<details.*?</details>|<script.*?</script>|<style.*?</style>", "", vis, flags=re.S)
leaks = []
for m in re.finditer(r'<input[^>]*data-answer="([^"]+)"[^>]*data-id="(\d+)"', vis):
    a = html.unescape(m.group(1)).strip()
    if len(a) < 2:
        continue
    before = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r'data-answer="[^"]*"', "", vis[:m.start()])))
    if a in before:
        k = before.rfind(a)
        leaks.append(f"빈칸 {m.group(2)}={a} ← «…{before[max(0,k-18):k+len(a)].strip()}»")
(warn if leaks else ok).append(f"누출 후보 {len(leaks)}건")

# 말풍선 글(gl-data JSON) ↔ 빈칸 답 (2026-11-13 역사 제안 — 위 누출 검사는 스크립트를 통째로 빼서 :::개념 잇기 보충 글을 못 본다).
#   «빈칸»(맞힌 뒤 열림)은 제 빈칸 답이 들어 있어도 된다. «빈칸 언제나»(교사용 교과서 보충)는 처음부터 열 수 있어 제 답이 들면 🔴.
#   그 밖에 다른 빈칸의 답이 들어 있으면 ⚠️ — 그 빈칸보다 뒤에 있는 말풍선이면 무해할 수 있어 사람이 본다.
gl_red, gl_warn = [], []
gm = re.search(r'<script[^>]*id="gl-data"[^>]*>(.*?)</script>', s, re.S)
if gm:
    try:
        gl = json.loads(gm.group(1))
    except Exception:
        gl = []
    gans = {}
    for x in re.findall(r'<input[^>]*class="blank-input"[^>]*>', body):
        a, i = re.search(r'data-answer="([^"]+)"', x), re.search(r'data-id="([^"]+)"', x)
        if a and i and len(html.unescape(a.group(1)).strip()) >= 2:
            gans[i.group(1)] = html.unescape(a.group(1)).strip()
    for g in gl or []:
        txt = f"{g.get('word', '')} {g.get('text', '')}"
        own = str(g.get("blank")) if g.get("kind") == "blank" else None
        for k, a in gans.items():
            if a not in txt:
                continue
            tag = f"{g.get('id')}({g.get('word', '')}) 안에 빈칸 {k}={a}"
            if k == own:
                if g.get("always"):
                    gl_red.append(tag + " — 언제나 열리는 보충에 제 답")
            elif own and not g.get("always") and k.isdigit() and own.isdigit() and int(k) < int(own):
                continue   # 맞힌 뒤 열리는 말풍선 속 «앞» 빈칸 답은 이미 지나온 것(9-3~4 ⑤ 생산비 말풍선의 «임금»)
            else:
                gl_warn.append(tag)
    if gl_red:
        red.append(f"말풍선 글에 제 빈칸 답 {len(gl_red)}건")
    (warn if gl_warn else ok).append(f"말풍선 {len(gl or [])}개 글 · 다른 빈칸 답 {len(gl_warn)}건")

# 빈칸 답 ↔ 같은 단계의 그림 캡션·접기 제목·그림 속 글자 (10/16 역사 제안 — 3-3-5에서 빈칸 ⑥ 바로 아래 그림 속 «지동설»,
#   빈칸 ② 아래 접기 제목 «'인문주의'라는 이름은…»이 🔴0으로 통과했다. 위 누출 검사는 빈칸 «앞»만 보고 접기를 통째로 뺀다.)
#   같은 h2 단계 안이면 앞뒤를 가리지 않는다. 그림 글자는 macOS Vision OCR(~/scripts/bin/vision_ocr) — 파일 mtime으로 캐시.
OCR_BIN = os.path.expanduser("~/scripts/bin/vision_ocr")
OCR_CACHE = os.path.expanduser("~/.cache/lesson_verify_ocr.json")
try:
    import json; ocache = json.load(open(OCR_CACHE))
except Exception:
    ocache = {}
def ocr(fp):
    if not os.path.exists(OCR_BIN) or not os.path.exists(fp):
        return ""
    k = f"{fp}|{os.path.getmtime(fp)}"
    if k not in ocache:
        try:
            ocache[k] = subprocess.run([OCR_BIN, fp], capture_output=True, text=True, timeout=60).stdout
        except Exception:
            ocache[k] = ""
    return ocache[k]
def plain(t):
    return html.unescape(re.sub(r"<[^>]+>", " ", t))
nos = lambda t: re.sub(r"\s+", "", t)
cut = [m.start() for m in re.finditer(r"<h2[ >]", body)] + [len(body)]
side, side_after = [], []
for m in re.finditer(r'<input[^>]*data-answer="([^"]+)"[^>]*data-id="(\d+)"', body):
    a = html.unescape(m.group(1)).strip()
    if len(a) < 2:
        continue
    lo = max([c for c in cut if c <= m.start()] or [0]); hi = min(c for c in cut if c > m.start())
    sec = body[lo:hi]
    texts = [("캡션", plain(x.group(1)), lo + x.start()) for x in re.finditer(r"<figcaption[^>]*>(.*?)</figcaption>", sec, re.S)]
    texts += [("접기 제목", plain(x.group(1)), lo + x.start()) for x in re.finditer(r"<summary[^>]*>(.*?)</summary>", sec, re.S)]
    texts += [("그림 설명", html.unescape(x.group(1)), lo + x.start()) for x in re.finditer(r'<img[^>]*\balt="([^"]+)"', sec)]
    for x in re.finditer(r'<img[^>]*\bsrc="([^"]+)"', sec):
        if not re.match(r"(https?:|data:|//)", x.group(1)):
            texts.append((f"그림 속 글자({os.path.basename(x.group(1))[:30]})", ocr(os.path.join(base, html.unescape(x.group(1)).split("?")[0])), lo + x.start()))
    for kind, t, pos in texts:
        if nos(a) in nos(t):
            k = nos(t).find(nos(a))
            (side if pos < m.start() else side_after).append(f"빈칸 {m.group(2)}={a} ← {kind} «…{nos(t)[max(0, k-12):k+len(nos(a))+8]}…»")
            break
try:
    os.makedirs(os.path.dirname(OCR_CACHE), exist_ok=True); json.dump(ocache, open(OCR_CACHE, "w"), ensure_ascii=False)
except Exception:
    pass
# 빈칸보다 «위»면 ⚠️(답을 먼저 보여 준다). «아래»는 ℹ️ — 정리 자료(규칙 -0.97 «도식은 표 뒤»)면 통과지만,
#   바로 아래 그림이 답을 말하는 경우(3-3-5 ⑥ 지동설)도 있어 지우지 않고 낮은 등급으로 보여 준다(10/16 사회 제안).
(warn if side else ok).append(f"빈칸 위 캡션·접기 제목·그림 글자 겹침 {len(side)}건" + (f" · 아래 {len(side_after)}건(ℹ️ 정리 자료면 통과)" if side_after else ""))

# 디자인 v2 키 ↔ 발행본 (2026-10-28 천대현 «앞으로 학습지 제작은 현재 디자인대로» — 원고에 키가 있는데 재생성을 안 하면 옛 모양으로 나간다)
if md and os.path.exists(md):
    _v2key = bool(re.search(r'^design:[ \t]*["\']?v2["\']?[ \t]*$', open(md, encoding="utf-8").read()[:3000], re.M))
    _v2html = 'id="ws-design-v2-js"' in s
    if 'id="ws-design-v3-js"' in s:   # 12/26부터 학생 판은 모두 v3(원고 값과 상관없이)
        ok.append("디자인 v3 입힘"); _v2key = _v2html = False
    if _v2key or _v2html:
        (ok if _v2key == _v2html else red).append(f"디자인 v2 원고 {'켬' if _v2key else '없음'} · 발행본 {'입힘' if _v2html else '안 입힘'}")

# 폰 390
CHIP_JS = """(()=>{
function find(t){ var C=document.querySelector('.container')||document.body, all=C.getElementsByTagName('*');
  for(var i=0;i<all.length;i++){ var e=all[i];
    if(e.closest('script,style,.ws-think,.lm-layer,.lm-sheet,.gl-layer,.lm-legend')) continue;
    if((e.textContent||'').indexOf(t)<0) continue;
    var deeper=false; for(var k=0;k<e.children.length;k++){ if((e.children[k].textContent||'').indexOf(t)>=0){ deeper=true; break; } }
    if(!deeper) return e; }
  return null; }
var cs=document.querySelectorAll('button.wt-chip[data-go]'), bad=[];
cs.forEach(function(c){ var el=find(c.dataset.go); if(!el){ bad.push('못 찾음:'+c.dataset.go); return; }
  var t=el.closest('figure,.pk-card,.ws-pick,.ws-read,li,p,blockquote')||el, r=t.getBoundingClientRect();
  if(t.offsetParent===null || r.width*r.height===0 || t.closest('[hidden]')) bad.push('숨은 곳:'+c.dataset.go); });
return [cs.length, bad]; })()"""
try:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={"width": 390, "height": 800})
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:80]))
        pg.goto("file://" + path); pg.wait_for_timeout(300)
        sw = pg.evaluate("document.documentElement.scrollWidth")
        # 디자인 v2(10/28 기본) — v2.js가 h2마다 section으로 다시 묶는다. 입력칸이 묶음 밖에 남으면 «오늘의 길» 채운 칸이 틀린다.
        v2out = pg.evaluate("document.getElementById('ws-design-v2-js') ? [...document.querySelectorAll('.container [data-id]')].filter(e=>!e.closest('.v2-sec')).length : -1")
        # :::더 생각 근거 칩(11/10 사회) — 칩은 그 글이 문서에서 처음 나온 자리로 간다(worksheet-gen _THINK_JS find()와 같은 규칙).
        #   채점 전 잠긴 표지 카드·넘김 숨은 장에 같은 글이 먼저 있으면 숨은 곳으로 가서 눌러도 아무것도 안 보인다(8-5~6·8-7~8·9-4 실측).
        chips = pg.evaluate(CHIP_JS) if 'class="ws-think' in s else None
        b.close()
    (red if sw > 392 else ok).append(f"폰 390 문서폭 {sw}px")
    (red if errs else ok).append(f"JS 오류 {len(errs)}건" + (f" {errs[:1]}" if errs else ""))
    if v2out >= 0:
        (red if v2out else ok).append(f"디자인 v2 단계 묶음 밖 입력칸 {v2out}개")
    if chips:
        n_chip, bad_chip = chips
        (red if bad_chip else ok).append(f"더 생각 근거 칩 {n_chip}개 · 숨은 곳·못 찾음 {len(bad_chip)}" + (f" {bad_chip[:2]} — «=> 찾을 글»을 보이는 자리에만 있는 글로" if bad_chip else ""))
except Exception as e:
    warn.append(f"폰 폭 측정 못 함({str(e)[:40]})")

# 오늘의 고급 단어 — 형식(코어 룰 15·§15-a2) (10/4 천대현 «낱말 카드 제대로 들어갔는지» — 역사 Ⅴ~Ⅶ가 정적 표로 나가는 것을 검사가 못 잡았다)
#   카드(:::낱말카드)가 기본이다(9/16 «한자의 뜻»으로 그림을 고르면 추상어도 거의 다 된다). 표(:::낱말)는 ⚠️, 정적 표·블록 없음은 🔴.
vb = re.sub(r"<style.*?</style>|<script.*?</script>", "", body, flags=re.S)
mv = re.search(r"<h2>[^<]*오늘의 고급 단어</h2>(.*?)(?=<h[12]>)", vb, re.S)
if mv:
    sec = mv.group(1)
    vcards = re.findall(r'<button type="button" class="ws-vcard".*?</button>', sec, re.S)
    if vcards:
        noimg = sum("vcd-noimg" in c for c in vcards)
        (red if noimg else ok).append(f"고급 단어 낱말카드 {len(vcards)}장" + (f" · 그림 없는 카드 {noimg}" if noimg else ""))
    elif 'class="ws-voc"' in sec:
        warn.append("고급 단어가 표(:::낱말) — 낱말카드로 올릴 수 있는지(§15-a2)")
    else:
        red.append("고급 단어가 정적 표·블록 없음 — :::낱말카드(또는 최소 :::낱말)로")
else:
    warn.append("「오늘의 고급 단어」 절 없음")

# 카드 블록 머리말 숫자 ↔ 실제 카드 수 (10/4 사회 요청 — 하루에 세 번 어긋남: 9-1 «여섯 장면»인데 다섯 장)
if md and os.path.exists(md):
    NUM = {"한": 1, "하나": 1, "두": 2, "둘": 2, "세": 3, "셋": 3, "네": 4, "넷": 4, "다섯": 5, "여섯": 6,
           "일곱": 7, "여덟": 8, "아홉": 9, "열": 10}
    lines = open(md, encoding="utf-8").read().split("\n")
    mism, nblk = [], 0
    for i, l in enumerate(lines):
        mm = re.match(r"^:::(인물선택카드|카드선택|인물선택)\b(.*)$", l.strip())
        if not mm:
            continue
        nblk += 1
        head = mm.group(2)
        rows = 0
        for l2 in lines[i + 1:]:
            if l2.strip() == ":::":
                break
            if l2.count("|") >= 4:
                rows += 1
        # 앞이 한글이면 숫자 아님(«맞이한 곳» 오탐·10/4 사회) · 뒤에 «당»이 붙으면 단위(«한 사람당»·«1,000명당» 오탐·10/7 사회)
        # 머리말에 숫자가 여럿이면(«노선 3개 … 다섯 사람» 8-4) 하나라도 카드 수와 맞으면 통과
        hms = list(re.finditer(r"(?<![가-힣0-9,])(\d+|한|하나|두|둘|세|셋|네|넷|다섯|여섯|일곱|여덟|아홉|열)\s*(장면|사람|명|카드|장|가지|곳|개)(?!당)", head))
        if hms and all((int(h.group(1)) if h.group(1).isdigit() else NUM[h.group(1)]) != rows for h in hms):
            mism.append(f"{i+1}행 «{'·'.join(h.group(0) for h in hms)}» ↔ 카드 {rows}장")
    if nblk:
        (red if mism else ok).append(f"카드 블록 {nblk}개 · 머리말 숫자 어긋남 {len(mism)}" + (f" {mism}" if mism else ""))

# 슬롯 답 ↔ 그 뒤 학생 글 (10/4 사회 제안 — «슬롯 답을 바로 아래 입담이 말한다»가 체크리스트에 올린 뒤에도 여섯 번 나왔다)
# 교과서 슬롯의 정답편 «답»에 든 낱말이, 같은 단계의 슬롯 뒤 학생 글(입담·카드)과 OX에 그대로 있으면 나란히 보여 준다. 판정은 사람.
pairs = []
ak_md = md.replace(" 개념편.md", " 개념편 정답.md") if md else None
if ak_md and os.path.exists(ak_md):
    JOSA = ("으로써", "으로서", "에서는", "이라는", "에게", "에서", "으로", "이다", "하는", "하고", "라는", "이며", "까지",
            "부터", "보다", "처럼", "은", "는", "이", "가", "을", "를", "의", "에", "도", "와", "과", "로", "만", "고", "다")
    STOP = {"교사용", "예시", "답안", "교과서", "사회", "톡톡톡", "생각", "열기", "까닭", "퀴즈", "비율", "열도", "제도", "지역", "함께", "돈을", "이상", "회의", "위해서", "위해", "때문", "있다", "한다", "된다", "모두", "여러", "나라", "우리나라", "우리", "실제", "경제", "어려움"}
    def words(t):
        out = set()
        for w in re.findall(r"[가-힣]{2,}", t):
            for j in JOSA:
                if w.endswith(j) and len(w) - len(j) >= 2 and not (j == "의" and w.endswith("주의")):  # 사회주의·민족주의의 «의»는 조사가 아니다
                    w = w[:-len(j)]; break
            # 동사·형용사 활용형(않는·많은·좋아·받지…)은 답의 핵심이 아니라 빼고, 이름·개념어만 남긴다
            if w not in STOP and not re.search(r"(는|은|고|지|게|라|아|어|해|었|았|었|기|할|된|하|되|져|올|낸다|없다)$", w):
                out.add(w)
        return out
    akl = open(ak_md, encoding="utf-8").read().split("\n")
    stu = open(md, encoding="utf-8").read()
    ox = stu.split("## ❓", 1)[1].split("\n## ", 1)[0] if "## ❓" in stu else ""
    for i, l in enumerate(akl):
        mm = re.match(r"^:::교과서\s*(.*)$", l.strip())
        if not mm:
            continue
        ans = next((x for x in akl[i + 1:i + 15] if x.startswith("> **답")), None)
        if not ans:
            continue
        ans = re.sub(r"—\s*(교사용|교과서).*$", "", ans)
        sl = stu.find(l.strip())
        if sl < 0:
            continue
        rest = stu[sl + len(l.strip()):]
        rest = rest[rest.find("\n:::\n") + 5 if "\n:::\n" in rest else 0:]
        step = rest.split("\n## ", 1)[0] + "\n" + ox
        before = stu[:sl]  # 슬롯 앞에서 이미 나온 낱말은 주제어라 빼고, 슬롯 뒤에 처음 나오는 답 낱말만 본다
        hit = sorted(w for w in words(ans) if re.search(r"(?<![가-힣])" + re.escape(w), step) and w not in before)  # 낱말 머리에서만 — «오르드루프» 속 «루프» 오탐(역사 6-2-1)
        if hit:
            pairs.append(f"«{mm.group(1)[:30]}» 답 낱말이 뒤에 보임: {', '.join(hit[:8])}")
    if pairs:
        warn.append(f"슬롯 답 ↔ 뒤 학생 글 겹침 {len(pairs)}곳 (사람이 판정)")

# 단정어 든 덧붙인 문장 — 판정이 아니라 독립 검수자가 먼저 볼 목록 (2026-11-14 역사 제안 «교재 오류는 어디서 생기나»:
#   하루 오류 30여 건 중 «교과서 밖 보충의 과한 단정» 11건이 가장 많았고, 이 낱말로 고르면 7건이 걸렸다).
#   빈칸 든 교과서 문장·쓰기 칸·정답편 «교과서 원문» 인용과 열두 글자 넘게 겹치는 문장은 뺀다 — 교과서 문장은 사실 기준표가 맡는다.
absol = []
if md and os.path.exists(md):
    # 뒤 묶음은 사회 순위·수치 단정(11/14 사회 «역대 최다·사상 처음» — 7-6 «역대 최다»는 다음 해 값이 더 컸다). 사회 68편 평균 +0.9줄·약 N% +0.2줄
    ABS = re.compile(r"(처음부터|처음으로|사상 처음|사상 최[대고저]|처음|원래|이미|대부분|모든|끝내|하나뿐|단 하나|오직|최초|유일|항상|결코|전혀"
                     r"|세계 최[대고초]|세계 1위|역대 최[다고대저]|가장 (?:많|큰|높|낮|적)|\d+(?:\.\d+)?배|약 ?\d+(?:\.\d+)? ?%)")
    src = open(ak_md, encoding="utf-8").read() if ak_md and os.path.exists(ak_md) else ""
    quotes = re.sub(r"\s+", "", " ".join(re.findall(r"교과서 원문[^\"“]*[\"“](.*?)[\"”]", src)))
    body_md = re.sub(r"^---\n.*?\n---\n", "", open(md, encoding="utf-8").read(), flags=re.S)
    for n, line in enumerate(body_md.split("\n"), 1):
        if re.search(r"[①-⑳㉑-㉟]\(\s*\*\*|\(　+|\[학생작성", line) or line.lstrip().startswith("#"):
            continue
        for sent in re.split(r"(?<=[.?!다요])\s+", line):
            if len(sent) < 9 or not ABS.search(sent) or re.search(r"원래 (두 차시 )?학습지", sent):   # «원래 학습지에 그대로 있다»는 단정이 아니다
                continue
            flat = re.sub(r"\s+", "", sent)
            if any(flat[j:j + 12] in quotes for j in range(0, max(1, len(flat) - 11), 4)):
                continue
            absol.append(f"원고 {n}행 «{ABS.search(sent).group(1)}» {sent.strip()[:90]}")
    if absol:
        ok.append(f"단정어 든 덧붙인 문장 {len(absol)}개 — 판정 아님, 독립 검수자가 먼저 볼 목록(ℹ️)")

print(f"■ {os.path.basename(path)}")
for x in red: print("  🔴", x)
for x in warn: print("  ⚠️", x)
for x in ok: print("  ✓", x)
for l in leaks[:8]: print("     ·", l)
for l in (gl_red + gl_warn)[:8]: print("     ·", l)
for l in side[:8]: print("     ·", l)
for l in side_after[:8]: print("     ℹ️", l)
for l in pairs: print("     ·", l)
for l in absol[:12]: print("     ℹ️", l)
if md:
    print("■ lesson_lint (대조표)")
    r = subprocess.run([sys.executable, os.path.expanduser("~/scripts/curriculum-designer/lesson_lint.py"), md], capture_output=True, text=True)
    print("  " + (r.stdout or r.stderr).strip().replace("\n", "\n  ")[:1500])
sys.exit(1 if red else 0)
