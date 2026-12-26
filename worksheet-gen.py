#!/usr/bin/env python3
"""마크다운 개념편 → 인터랙티브 HTML 학습지 자동 생성기 v2
정답 파일에서 답을 순서대로 추출하고, 개념편의 빈칸에 순서대로 매칭한다."""

import re
PICK_TIGHT_CSS = """/* 2026-10-26 사회 7-5 «좁게» — 그림 없는 짧은 카드. 데스크톱은 한 줄에 다 놓고, 폰은 «이름·값 | 버튼» 한 줄씩 */ .pk-grid.pk-tight { grid-template-columns: repeat(auto-fit, minmax(118px, 1fr)); gap: 8px; } .pk-tight .pk-card { padding: 8px 6px; } .pk-tight .pk-sit { min-height: 0; margin: 2px 0 7px; } .pk-tight .pk-b { padding: 5px 1px; word-break: keep-all; line-height: 1.25; font-size: .74em; } .pk-tight .pk-btns { gap: 3px; } @media (max-width: 640px) {   .pk-grid.pk-tight { grid-template-columns: 1fr; gap: 6px; }   .pk-tight .pk-card { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.25fr); column-gap: 10px; align-items: center; text-align: left; padding: 7px 10px; }   .pk-tight .pk-name, .pk-tight .pk-sit { grid-column: 1; margin: 0; }   .pk-tight .pk-btns { grid-column: 2; grid-row: 1 / span 2; }   .pk-tight .pk-why { grid-column: 1 / -1; } } /* 2026-10-27 사회 7-5 «센 수/견준 값»: 금테 카드도 «좁게» — 칸마다 깔던 크림 판 대신 카드 하나를 크림 판+금테(배경 두 겹)로. 폰 두 칸 배치에서 판이 조각나던 것 */ .pk-gold.pk-tight .pk-card, .pk-gold.pk-tight .pk-card.pk-noimg { padding: 9px 8px; border: 5px solid transparent; border-radius: 13px; background: linear-gradient(#fdf7e6, #fdf7e6) padding-box, linear-gradient(150deg, #fbe9a8 0%, #e7c257 34%, #c9992e 62%, #f3dc98 100%) border-box; } .pk-gold.pk-tight .pk-name, .pk-gold.pk-tight .pk-sit, .pk-gold.pk-tight .pk-btns, .pk-gold.pk-tight .pk-why, .pk-gold.pk-tight .pk-card.pk-noimg .pk-name { background: none; padding: 0; border-radius: 0; } .pk-gold.pk-tight .pk-name { font-size: .95em; line-height: 1.35; word-break: keep-all; } .pk-gold.pk-tight .pk-sit { word-break: keep-all; } .pk-gold.pk-tight .pk-sit { font-size: .8em; line-height: 1.4; margin: 3px 0 7px; } .pk-gold.pk-tight .pk-why { margin-top: 6px; } .pk-gold.pk-tight:has(> .pk-card:nth-child(6)), .pk-gold.pk-tight:has(.pk-b:nth-child(3)) { grid-template-columns: repeat(3, minmax(0, 1fr)); } @media (max-width: 640px) { .pk-grid.pk-gold.pk-tight, .pk-gold.pk-tight:has(> .pk-card:nth-child(6)), .pk-gold.pk-tight:has(.pk-b:nth-child(3)) { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 7px; } .pk-gold.pk-tight .pk-card, .pk-gold.pk-tight .pk-card.pk-noimg { display: flex; flex-direction: column; text-align: left; padding: 8px 10px; } .pk-gold.pk-tight .pk-sit { margin: 2px 0 6px; } .pk-gold.pk-tight .pk-card.pk-noimg .pk-btns:has(> .pk-b:nth-child(3)) { grid-auto-flow: row; grid-template-columns: 1fr; } .pk-gold.pk-tight .pk-card.pk-noimg .pk-btns:has(> .pk-b:nth-child(4)) { grid-template-columns: 1fr 1fr; } .pk-gold.pk-tight .pk-card.pk-noimg .pk-btns:not(.pk-btns-col) { align-content: center; } }"""
import math
import sys
import os
import json


def _fold_table(rows, inline):
    """접기 블록 안에서 모은 '|…|' 줄들을 <table>로 만든다.
       첫 줄을 헤더로 보되, 구분선(|---|)이 있으면 그 앞까지를 헤더로 친다."""
    cells = []
    for r in rows:
        if set(r.replace('|', '').replace(' ', '')) <= set('-:'):
            continue                      # 구분선은 버린다
        cells.append([c.strip() for c in r.strip().strip('|').split('|')])
    if not cells:
        return ''
    head, body = cells[0], cells[1:]
    th = ''.join(f'<th>{inline(c)}</th>' for c in head)
    tr = ''.join('<tr>' + ''.join(f'<td>{inline(c)}</td>' for c in row) + '</tr>' for row in body)
    return f'<table class="ws-fold-table"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table>'


_anim_cache = {}
def _is_animated(src, out_path):
    """발행될 HTML 기준 상대경로로 실제 파일을 열어 애니메이션인지 확인한다.
       ⚠️ 확장자만으로는 정지 WebP와 구분되지 않는다."""
    if not src.lower().endswith(('.webp', '.gif')):
        return False
    key = (src, out_path)
    if key in _anim_cache:
        return _anim_cache[key]
    ok = False
    try:
        from PIL import Image as _Im
        p = os.path.join(os.path.dirname(os.path.abspath(out_path)), src)
        if os.path.exists(p):
            with _Im.open(p) as im:
                ok = getattr(im, 'n_frames', 1) > 1
    except Exception:
        ok = False
    _anim_cache[key] = ok
    return ok


def strip_obsidian_artifacts(text, teacher=False):
    # 2026-08-24: 키워드 카드 섹션은 hero에서만 렌더 → 본문에서는 항상 제거
    text = re.sub(r'^##\s*🔖\s*키워드 카드\s*$.*?(?=^##\s|\Z)', '', text, flags=re.S | re.M)
    """옵시디언 전용 wiki-embed·obsidian:// link 제거.
    teacher=False (학생/복습용) — 교사 전용 섹션도 제거 (defense-in-depth·학생 노출 방지).
    teacher=True  (정답편)      — 교사 전용 섹션을 *유지* (정답편=교사용이므로 해설·모범답안·교사 메타 전부 노출)."""
    text = re.sub(r'!\[\[[^\]]+\]\]', '', text)  # ![[image.png|450]] wiki-embed
    text = re.sub(r'\[[^\]]+\]\(obsidian://[^)]+\)[^\n]*', '', text)  # [확대 보기](obsidian://...)
    text = re.sub(r'📎\s*\n', '', text)  # 외로운 📎 줄
    if not teacher:
        # 교사 전용 섹션 제거 — 학생 개념편에 교사 메타·정답이 남아도 학생 HTML엔 안 나가도록 (defense-in-depth)
        # ⭐ 2026-05-29 일반화: '✅ 교사 기준' 정확 문구만 잡던 것 → 교사·채점·정답 매핑·학생 비공개·배부 금지
        #    마커를 *제목에 포함한 H2 섹션 전부* 제거. + 명시 마커 <!-- teacher-only --> 블록 지원.
        #    (2-2-3 v4 사고: 학생 개념편에 정답 14 박힌 '## ✅ 교사 기준 대조 (학생 비공개)' 섹션 → 통째 렌더 위험)
        text = re.sub(r'<!--\s*teacher-only\s*-->.*?<!--\s*/teacher-only\s*-->', '', text, flags=re.S | re.I)
        # ⭐ 2026-09-30: R3 «교과서 원문» 인용은 학생 화면에 두지 않는다(코어 룰 11·8/31) — 정답편(teacher=True)에만 남는다.
        #    공개 Pages 학생 페이지 28개에 120건이 남아 있었다: 빈칸 답이 바로 아래 인용에 보이고(8/31 실측 56%),
        #    저작권법 제25조⑫(공중송신 접근제한) 밖이다. 개념편 md의 R3 줄은 전부 한 줄짜리(9/30 실측 105/105).
        #    🔴 빈칸이 든 줄은 남긴다 — 지우면 입력칸이 사라지고 data-id가 밀린다(2-2-2 ⑤ 한 줄·9/30 실측 137줄 중 1줄).
        text = re.sub(r'^[ \t]*>[ \t]*\(교과서 원문[^\n]*\n?',
                      lambda m: m.group(0) if re.search(r'\(\s*[　\s]+\)', m.group(0)) else '',
                      text, flags=re.M)
        # ⭐ 2026-05-30 확장: '## ✅ 교재 기준 대조용 보강 (삭제 금지 포인트)'(2-2-2 누출·설계자 의도/핵심 대비축)도 포획.
        #    5/29 regex가 '교사'만 잡아 '교재'를 놓침 → 학생 발행본에 교사 메타 노출(실측 5건). '교재 기준·대조용·설계자 의도·삭제 금지' 추가.
        text = re.sub(
            r'^##\s+[^\n]*(?:교사|교재\s*기준|대조용|설계자\s*의도|채점\s*가이드|정답\s*매핑|빈칸\s*정답|학생\s*비공개|학생\s*배부\s*금지|삭제\s*금지)[^\n]*\n.*?(?=^##\s|\Z)',
            '', text, flags=re.S | re.M,
        )
    # 학생 자유 작성 칸 마커 → no-score input (정답 매칭 X·수합만)
    # ⭐ 5/27 fix: 활동 input마다 unique data-id (act-1, act-2, ...)
    # 이전엔 모두 data-id="0"이라 collectAnswers()에서 한 키로 덮어씌워져 *마지막 1개만 살아남는* 데이터 손실 버그
    act_counter = [0]
    def _activity_sub(m):
        act_counter[0] += 1
        # [학생작성] = 기본 240px / [학생작성:N] = 폭 N px (짧은 단답 칸용·6/18 추가·하위호환)
        w = m.group(1) if m.group(1) else '240'
        # 2026-06-24: 같은 줄 문맥을 data-label로 — 수합 시 답(JSON) __labels로 동승 → 정리시트가 act-N 대신 문항 텍스트 표시 (doPost 변경/재배포 불요)
        s = m.string
        ls = s.rfind('\n', 0, m.start()) + 1
        le = s.find('\n', m.start()); le = len(s) if le == -1 else le
        lbl = re.sub(r'\[학생작성(?::\d+)?\]', '', s[ls:le])
        lbl = re.sub(r'[*_`|>#]', '', lbl)
        lbl = re.sub(r'\(\s*[　\s]*\)', '', lbl)
        lbl = re.sub(r'\s+', ' ', lbl).strip(' -–—·:|"\'').strip()[:40]
        if not lbl:
            # 표 셀 등 같은 줄이 비면 가장 가까운 앞 heading을 라벨로
            for prev in reversed(s[:ls].split('\n')):
                hm = re.match(r'^\s{0,3}#{2,4}\s+(.*)', prev)
                if hm:
                    lbl = re.sub(r'[*_`#]', '', hm.group(1)).strip()[:40]
                    break
            if not lbl:
                lbl = f'활동{act_counter[0]}'
        lbl = lbl.replace('"', '“')
        return (f'<input type="text" class="blank-input activity-input no-score" '
                f'data-id="act-{act_counter[0]}" data-label="{lbl}" style="width:{w}px" placeholder="">')
    text = re.sub(r'\[학생작성(?::(\d+))?\]', _activity_sub, text)
    return text


def extract_answers(answer_file):
    """정답 파일에서 ( **답** ) 패턴의 답을 순서대로 추출"""
    with open(answer_file, 'r', encoding='utf-8') as f:
        text = f.read()

    answer_pattern = re.compile(r'\(\s*\*\*(.+?)\*\*\s*\)')
    answers = [m.group(1).strip() for m in answer_pattern.finditer(text)]
    return answers


def extract_ox_answers(answer_file):
    """정답 파일에서 OX 문항 정답 추출"""
    with open(answer_file, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    ox_answers = []
    for line in lines:
        # | 번호 | 문항 | **O** | 또는 | **X** (해설) |
        match = re.match(r'^\|\s*(\d+)\s*\|.*\|\s*\*\*([OX])\*\*', line)
        if match:
            ox_answers.append({'num': match.group(1), 'answer': match.group(2)})
    return ox_answers


def extract_table_answers(answer_file):
    """정답 파일에서 테이블 셀 안 **답** 패턴을 행/열 단위로 추출"""
    with open(answer_file, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    tables = []  # list of list of rows, each row is list of cells
    current_table = []
    # 2026-10-12 사회 7-2: 개념편 파서는 아래 블록 안의 '|' 줄을 표로 세지 않는다(블록 처리기가 먹는다).
    #   정답편 쪽만 세면 표 번호가 밀려 보기 버튼 표가 빈 칸이 된다 — 같은 블록 안은 여기서도 건너뛴다.
    ROWBLOCKS = (':::낱말', ':::좌석표', ':::카드선택', ':::비교', ':::인물선택', ':::연표시소', ':::지도막대',
                 ':::그래프', ':::모자이크', ':::gallery', ':::플립', ':::항로지도', ':::개념 잇기', ':::더 생각',
                 ':::흐름', ':::벤', ':::인물띠', ':::영향줄')
    in_rb = False
    for line in lines:
        stripped = line.strip()
        if not in_rb and stripped.startswith(ROWBLOCKS):
            in_rb = True; continue
        if in_rb:
            if stripped == ':::': in_rb = False
            continue
        if stripped.startswith('|'):
            if re.match(r'^\|[\s\-:|]+\|$', stripped):
                continue  # separator
            cells = [c.strip() for c in stripped.split('|')[1:-1]]
            current_table.append(cells)
        else:
            if current_table:
                tables.append(current_table)
                current_table = []
    if current_table:
        tables.append(current_table)
    return tables


# 2026-11-10 천대현(사회② Ⅷ «샘플판에 적용했던 사항들을 8단원 묶음판 전체에 적용하자») — opt-in.
#   원고 md 아무 곳에 둔 `:::개념 잇기` 블록을 읽어, 수업용·복습용에 개념 관계 선(ws_design/linkmap.*)과
#   보충 말풍선(ws_design/gloss.*)을 덧붙인다. 정답편에는 붙이지 않는다. 블록이 없는 차시는 출력이 이전과 같다.
#   화면 글자를 찾아 단추로 감쌀 뿐 입력칸·data-id·정답은 건드리지 않는다. 줄(| 로 나눔):
#     낱말 | id | 이름 | 단계 | 찾을 글(앞뒤 문맥, 비우면 첫 자리) | 감쌀 글     ← 같은 id를 여러 줄 쓰면 앞 줄부터 찾아본다
#     상자 | id | 이름 | 단계 | 찾을 글 | 감쌀 글                               ← 교과서 칸(.ws-tb) 안에서만
#     입담 | id | 이름 | 찾을 글 | 감쌀 글                                       ← 제목 바로 아래 첫 입담
#     카드 | id | 이름 | 단계 | 카드 이름                                         ← 고르기 카드 — 닿는 선은 다 고른 뒤에만 열림
#     접기 | id | 이름 | 단계 | 접기 제목 일부 | 감쌀 글
#     그림 | id | 이름 | 단계 | 캡션 일부 [| 첫 그림]                             ← 첫 그림 = 그 단계 첫 그림일 때만
#     칩   | id | 이름 | 칩 글                                                   ← 이 학습지 밖(다른 차시) 상자
#     선   | 한 갈래·예·견줘 보기·다른 차시 | a id | b id | 연결어                  ← a → b (예: 사례 → 개념)
#     보충 | 빈칸 | 빈칸 번호 | 머리 낱말 | 글                                   ← 채점해서 맞힌 칸 뒤에만 + 단추
#     보충 | 빈칸 언제나 | 빈칸 번호 | 머리 낱말 | 글                            ← 빈칸 옆 + 단추가 처음부터 보인다(누르면 열림·마우스를 올리면 미리 보기)
#       2026-11-13 천대현 «교사용 교과서의 보충 내용을 툴팁 스타일로 — 읽고 넘어가는 곳으로 넣으니 분량만 늘고 가독성은 떨어져»
#       교사용 교과서 주석·날개 풀이는 이 꼴로 둔다. 글에 그 빈칸의 답 낱말과 그 뿌리(예: 입헌 군주제의 «군주»)를 쓰지 않는다.
#     보충 | 낱말 | 감쌀 글 | 찾을 글 | 글     ·   보충 | 접기 | 접기 제목 일부 | 감쌀 글 | 글
#     이어 보기 | (보충과 같은 꼴)                                               ← 초록 «🔗 이어 보기» 말풍선
#   ⚠️ 연결어·보충 글에 그 차시 뒤쪽 빈칸·카드의 답 낱말을 넣지 않는다(선은 누를 때만 보이지만 학생이 먼저 누를 수 있다).
LINKMAP_BLOCK = re.compile(r'^:::개념 잇기[^\n]*\n.*?^:::[ \t]*$\n?', re.M | re.S)
# 2026-11-17 :::그림 해설 images/….webp … ::: — 확대 창 그림 위 번호 해설(ws_design/pins.*, 천대현 5-1 «큐레이터처럼»).
#   줄 = `번호 | x% | y% | 이름 | 설명` (x·y는 그림 왼쪽 위에서 잰 %). 블록 자리엔 아무것도 그리지 않고, 같은 그림 경로의 본문 그림에 붙는다.
#   ⚠️ 설명에 그 차시 뒤쪽 빈칸 답 낱말을 넣지 않는다(확대 창은 언제나 열 수 있다).
#   2026-11-18 사회 9-3~4(천대현 «확대했을 때 왜 파나마에 등록됐는지 파나마 지도와 함께»): 줄 끝에 `| 그림 | images/….webp`를 붙이면
#   설명 칸에 그 그림이 함께 뜬다(opt-in — 그림 줄이 없는 해설은 출력 그대로).
PIN_BLOCK = re.compile(r'^:::그림 해설[^\n]*\n.*?^:::[ \t]*$\n?', re.M | re.S)


def parse_pins(raw):
    """:::그림 해설 블록들 → ({그림 경로: [{n,x,y,t,d}…]} | None, 경고 list)."""
    out, warn = {}, []
    for m in PIN_BLOCK.finditer(raw):
        lines = m.group(0).splitlines()
        src = lines[0][len(':::그림 해설'):].strip()
        if not src:
            warn.append('그림 경로가 없는 블록'); continue
        for ln in lines[1:-1]:
            ln = ln.strip()
            if not ln or ln.startswith('%%'):
                continue
            r = [x.strip() for x in ln.strip('|').split('|')]
            try:
                pin = {'n': int(r[0]), 'x': float(r[1].rstrip('%')), 'y': float(r[2].rstrip('%')), 't': r[3]}
                if len(r) >= 7 and r[5] == '그림':
                    pin['d'] = r[4]; pin['img'] = r[6]
                else:
                    pin['d'] = '|'.join(r[4:]).strip()
                out.setdefault(src, []).append(pin)
            except (IndexError, ValueError):
                warn.append(f'{src}: 읽을 수 없는 줄 «{ln[:40]}»')
    return (out or None), warn


_LM_KIND = {'한 갈래': 'sub', '예': 'ex', '견줘 보기': 'cmp', '다른 차시': 'xref'}


def parse_linkmap(raw):
    """:::개념 잇기 블록 → (선 자료 dict | None, 말풍선 list | None, 경고 list)."""
    nodes, lines, gloss, warn = {}, [], [], []
    for m in LINKMAP_BLOCK.finditer(raw):
        for ln in m.group(0).splitlines()[1:-1]:
            ln = ln.strip()
            if not ln or ln.startswith('%%'):
                continue
            r = [x.strip() for x in ln.strip('|').split('|')]
            k = r[0]
            try:
                if k in ('낱말', '상자'):
                    _id, name, sec, near, word = r[1], r[2], r[3], r[4], r[5]
                    alt = {'near': near, 'word': word}
                    if k == '상자':
                        alt['sel'] = '.ws-tb'
                    if _id in nodes:   # 같은 id 둘째 줄부터 = 다른 자리 후보. 첫 줄도 후보 목록 맨 앞으로 옮긴다
                        d0 = nodes[_id]
                        if 'alts' not in d0:
                            a0 = {'word': d0.pop('word')}
                            if 'near' in d0: a0['near'] = d0.pop('near')
                            d0['alts'] = [a0]
                        d0['alts'].append(alt)
                    else:
                        d = {'name': name}
                        if sec: d['sec'] = sec
                        if k == '상자': d['alts'] = [alt]
                        else:
                            d['word'] = word
                            if near: d['near'] = near
                        nodes[_id] = d
                elif k == '입담':
                    nodes[r[1]] = {'name': r[2], 'intro': 1, 'near': r[3], 'word': r[4]}
                elif k == '카드':
                    nodes[r[1]] = {'name': r[2], 'sec': r[3], 'pick': r[4]}
                elif k == '접기':
                    nodes[r[1]] = {'name': r[2], 'sec': r[3], 'fold': r[4], 'word': r[5]}
                elif k == '그림':
                    d = {'name': r[2], 'sec': r[3], 'fig': r[4]}
                    if len(r) > 5 and r[5] == '첫 그림': d['first'] = 1
                    nodes[r[1]] = d
                elif k == '칩':
                    nodes[r[1]] = {'name': r[2], 'chip': r[3]}
                elif k == '선':
                    t = _LM_KIND.get(r[1])
                    if not t:
                        warn.append(f'선 종류 «{r[1]}» 모름 — 한 갈래·예·견줘 보기·다른 차시'); continue
                    lines.append({'t': t, 'a': r[2], 'b': r[3], 'w': '|'.join(r[4:]).strip()})
                elif k in ('보충', '이어 보기'):
                    g = {'id': f'gl-{len(gloss) + 1}', 'kind': 'blank' if r[1] in ('빈칸', '빈칸 언제나') else 'word'}
                    if r[1] in ('빈칸', '빈칸 언제나'):
                        g.update(blank=r[2], word=r[3], text='|'.join(r[4:]).strip())
                        if r[1] == '빈칸 언제나':
                            g['always'] = 1
                    elif r[1] == '접기':
                        g.update(fold=r[2], word=r[3], text='|'.join(r[4:]).strip())
                    else:
                        g.update(word=r[2], text='|'.join(r[4:]).strip())
                        if r[3]: g['near'] = r[3]
                    if k == '이어 보기':
                        g['label'] = '🔗 이어 보기'
                    # 2026-11-16 «… | 소리 | images/….mp3 | 설명» — 말풍선 안에 소리(opt-in, 천대현 5-1 «라 마르세예즈를 말풍선으로 들을 수 있게»)
                    _am = re.search(r'\|소리\|([^|]+\.(?:mp3|m4a|ogg|oga))(?:\|([^|]*))?$', g['text'])
                    if _am:
                        g['audio'] = _am.group(1).strip()
                        if (_am.group(2) or '').strip():
                            g['audio_cap'] = _am.group(2).strip()
                        g['text'] = g['text'][:_am.start()].strip()
                    # 2026-11-17 «… | 그림 | images/….webp | 캡션» — 말풍선 안에 사진(opt-in, 천대현 9-1~2 «대표적인 곡물 메이저 회사 사진과 관련 내용을 말풍선으로»)
                    # 2026-11-18 역사 5-1 «7월 혁명»: 경로 끝 «@15»면 가로 틀에서 위에서 15% 자리를 보여 준다(사회 학생 눈 — 삼색기·여신 머리가 잘림). 없으면 그대로 가운데
                    _gm = re.search(r'\|그림\|([^|]+\.(?:webp|jpg|jpeg|png|gif))(?:\s*@(\d{1,3}))?(?:\|([^|]*))?$', g['text'])
                    if _gm:
                        g['img'] = _gm.group(1).strip()
                        if _gm.group(2):
                            g['img_y'] = int(_gm.group(2))
                        if (_gm.group(3) or '').strip():
                            g['img_cap'] = _gm.group(3).strip()
                        g['text'] = g['text'][:_gm.start()].strip()
                    gloss.append(g)
                else:
                    warn.append(f'모르는 줄 «{k}»: {ln[:40]}')
            except IndexError:
                warn.append(f'칸이 모자란 줄: {ln[:60]}')
    for L in lines:
        for e in (L['a'], L['b']):
            if e not in nodes:
                warn.append(f'선 {L["a"]}→{L["b"]}: «{e}» 노드가 없음')
        _lk = [e for e in (L['a'], L['b']) if e in nodes and 'pick' in nodes[e]]   # 고르기 카드에 닿는 선은 그 카드(들)를 다 고른 뒤에만
        if _lk:
            L['lock'] = _lk[0] if len(_lk) == 1 else _lk
    lm = {'nodes': nodes, 'lines': lines} if lines else None
    return lm, (gloss or None), warn


def build_html_from_blank(blank_file, answers, ox_answers, answer_file, teacher=False, out_path='worksheet.html'):
    """개념편 파일을 읽고, 빈칸을 input으로 교체하여 HTML 생성.
    teacher=True — blank_file로 *정답.md*를 넘긴다. 빈칸이 ( **답** )로 차 있어 input이 안 생기고
    교사 섹션도 보존되어 *완전한 교사 정답본* 본문이 된다 (정답.md 해설·모범답안 그대로 노출)."""
    with open(blank_file, 'r', encoding='utf-8') as f:
        raw = f.read()
    raw = strip_obsidian_artifacts(raw, teacher=teacher)  # 학생용은 교사섹션 strip·정답편은 유지
    raw = LINKMAP_BLOCK.sub('', raw)   # 2026-11-10 :::개념 잇기 — 제자리엔 아무것도 그리지 않는다(parse_linkmap 참고)
    raw = PIN_BLOCK.sub('', raw)       # 2026-11-17 :::그림 해설 — 확대 창에서만 쓴다(parse_pins 참고)
    if teacher:
        # 정답본: ①( **답** ) → 채워진 빈칸(초록 박스) 스팬 — 이전 정답본 reveal 느낌 그대로.
        # 학생 제출용과 같은 레이아웃에 답만 기입된 모습. 모범답안·OX해설·사료이미지는 정답.md 본문에서 그대로 노출.
        raw = re.sub(r'\(\s*\*\*([^*]+?)\*\*\s*\)', r'<span class="blank-filled">\1</span>', raw)
    lines = raw.splitlines(keepends=True)

    # 정답 파일의 테이블들도 읽기
    answer_tables = extract_table_answers(answer_file)

    blank_pattern = re.compile(r'\(\s*[　\s]+\)')
    answer_idx = 0
    ox_idx = 0
    total_blanks = 0
    total_ox = 0
    html_parts = []

    in_frontmatter = False
    fm_count = 0
    in_code = False
    in_table = False
    in_voc = False; voc_rows = []; voc_key = ''   # 2026-09-04: :::낱말 아코디언
    in_vcd = False; vcd_rows = []; vcd_head = ''  # 2026-09-07: :::낱말카드 (한자 카드·가로)
    in_fold = False   # 2026-08-31: 접힌 콜아웃 '> [!타입]- 제목' → <details>
    _f2c = False      # 2026-11-24: «| 2단» 접힘 안 «> ---» 줄 나눔용
    in_ox_table = False
    title = "학습지"
    table_idx = -1  # 현재 처리 중인 테이블 인덱스
    table_row_idx = 0  # 현재 테이블 내 행 인덱스
    blank_table_count = 0  # 빈칸 테이블 수
    in_step0 = False  # STEP 0 구간 (채점 제외)
    in_figrow = False  # 가로 비교 figure 행 (:::figrow ... :::)
    fold_tbl = []             # 접기 블록 안에 누적되는 표 줄 (2026-09-02)
    in_gallery = False        # 2026-08-31: 한 장씩 넘겨 보는 큐레이션 (:::gallery ... :::)
    gallery_items = []
    gallery_title = ''
    in_mos = False            # 2026-09-15: 모자이크 (:::모자이크 ... :::)
    mos_items = []
    mos_head = ''
    in_pick = False; pick_q = ''; pick_rows = []; pick_open = False   # 2026-09-03: 인물 선택 활동
    in_read = False           # 2026-09-03: 표·도식을 '읽는' 자리 (:::해설 ... :::)
    in_ipd = False   # 2026-10-02: 삽화 + 본문 2단 (:::입담 ... :::)
    in_sw = False; sw_id = ''; sw_titles = []; sw_news = False   # 2026-10-12: 옆으로 넘기는 장 (:::넘김 … :::넘김장 제목 … :::넘김끝)
    in_2c = False    # 2026-10-02: 자료 + 발문 2단 (:::2단 … :::다음칸 … :::)
    read_lines = []           #   빈칸 본문(쓰는 곳)과 같은 모양이라 학생이 구분을 못 했다.
    in_cmp = False            # 2026-09-03: 좌우 비교 넘기기 (:::비교 A | B ... :::)
    in_seat = False           # 2026-09-07: 좌석 구성 눌러 보기 (:::좌석표 ... :::)
    in_tl = False; tl_head = ''; tl_rows = []; tl_spr = ('', '')   # 2026-09-09: 연표 시소 (:::연표시소 ... :::)
    in_gr = False; gr_head = ''; gr_rows = []   # 2026-09-28: 움직이는 선그래프 (:::그래프 ... :::)
    in_think = False; think_head = ''; think_rows = []; think_n = 0   # 2026-11-10: 💭 더 생각해 보기 구조판 (:::더 생각 ... :::)
    in_mb = False; mb_head = ''; mb_rows = []   # 2026-10-06: 지도 + 연도 막대 (:::지도막대 ... :::)
    in_rt = False; rt_head = ''; rt_rows = []   # 2026-10-26: 나라·인물별 항로 지도 (:::항로지도 ... :::)
    in_flow = False; flow_head = ''; flow_rows = []; flow_css = False   # 2026-11-14: 흐름도 (:::흐름 ... :::)
    in_venn = False; venn_head = ''; venn_rows = []; venn_css = False; venn_n = 0   # 2026-11-14: 벤 다이어그램 (:::벤 ... :::)
    in_cast = False; cast_head = ''; cast_rows = []; cast_css = False; cast_n = 0   # 2026-11-14: 등장인물 띠 (:::인물띠 ... :::)
    in_ln = False; ln_head = ''; ln_rows = []; ln_css = False; ln_n = 0   # 2026-11-16: 나라 줄 × 시기 영향도 (:::영향줄 ... :::)
    in_pk = False             # 2026-09-07: 카드 골라 쓰기 (:::카드선택 ... :::)
    pk_title, pk_rows, pk_ask, pk_cred = '', [], '', ''
    seat_title, seat_rows, seat_note = '', [], ''
    seat_bg, seat_cap = '', ''
    cmp_left = cmp_right = ''
    cmp_slides = []           # [(제목, [(캡션,경로), (캡션,경로)]), ...]
    in_flip = False           # 2026-09-03: 뒤집는 카드 (:::플립 ... :::)
    flip_items = []
    in_rad = False            # 2026-09-14: 방사형 펼침 (:::펼침 ... :::)
    rad_rows = []
    rad_center, rad_note = '', ''
    in_2c_tb = False
    in_follow = False
    in_tb = False             # 2026-09-02: 교과서를 펴는 자리 (:::교과서 <라벨> ... :::)
    tb_label = ''             #   학습지 안(파랑)과 교과서 밖(황토)을 색으로 갈라 놓는다.
    tb_lines = []
    tsr_css = False           # 2026-11-16: :::교과서 안 📜 사료 조항 카드 CSS를 한 번만
    in_sum = False            # 2026-11-16: :::정리표 [제목] … 표 … ::: (5-1 세 혁명 표)
    sum_css = False           #   정리표 CSS(ws_design/sumtable.css)를 한 번만
    figrow_items = []
    essay_count = 0  # 서술형 textarea 수 (제출 수합·세특용 data-id essay-N)
    last_heading = ''  # 가장 최근 heading (essay data-label용·2026-06-24)
    def _hlabel(t):
        return t.replace('*', '').replace('`', '').replace('#', '').replace('"', '').replace('_', '').strip()[:40]

    sr_buf = None   # 📜 여러 줄 사료(> 사료: 제목 / > 조항… / > — 출처) 모으는 중
    def _sr_flush(buf):
        _title, _rows = buf[0], buf[1:]
        _cite = ''
        if _rows and _rows[-1].lstrip().startswith('— '):
            _cite = _rows.pop()[2:].strip() if _rows[-1].startswith('— ') else _rows.pop().lstrip()[2:].strip()
        return ('<figure class="ws-saryo"><div class="sr-tag">📜 사료'
                + (f' · {inline(_title)}' if _title else '') + '</div>'
                + '<blockquote class="sr-q">' + ''.join(f'<p>{inline(r)}</p>' for r in _rows) + '</blockquote>'
                + (f'<figcaption class="sr-c">— {inline(_cite)}</figcaption>' if _cite else '')
                + '</figure>')
    for line in lines:
        stripped = line.strip()
        if sr_buf is not None:
            if stripped.startswith('> ') and not stripped.startswith('> [!'):
                sr_buf.append(stripped[2:].strip()); continue
            html_parts.append(_sr_flush(sr_buf)); sr_buf = None

        # 🛰️ 홀로그램 도시 (:::홀로그램 <ws3d/data 자료 파일>) — 그 자리에 3D 모식도. 3D 파일은 _apply_3d가 붙인다
        if stripped.startswith(':::홀로그램 '):
            html_parts.append(render_holo(stripped[len(':::홀로그램 '):].strip(), out_path)); continue
        # 🌐 도시 둘러보기 (:::둘러보기 <자료 파일>) — 카드·그림 옆 단추라 이 자리에는 아무것도 그리지 않는다(_apply_3d)
        if stripped.startswith(':::둘러보기 '):
            continue
        # 💭 더 생각해 보기 구조판 (:::더 생각 | 역할 | 할 일 ... :::) — render_think 주석 참고
        if stripped.startswith(':::더 생각'):
            in_think = True; think_head = stripped[len(':::더 생각'):].strip(); think_rows = []
            continue
        if in_think:
            if stripped == ':::':
                html_parts.append(render_think(think_head, think_rows, first=(think_n == 0)))
                think_n += 1; in_think = False
            elif stripped:
                think_rows.append([x.strip() for x in stripped.strip('|').split('|')])
            continue

        # STEP 0 구간 감지 (채점 제외 영역)
        if re.match(r'^##\s+STEP\s*0', stripped):
            in_step0 = True
        elif in_step0 and re.match(r'^##\s+\d', stripped):
            in_step0 = False  # 다음 ## 섹션이 시작되면 STEP 0 종료

        # 프론트매터
        if stripped == '---':
            fm_count += 1
            if fm_count <= 2:
                in_frontmatter = not in_frontmatter
                continue
        if in_frontmatter:
            continue

        # 타이틀 추출
        if stripped.startswith('# ') and title == "학습지":
            title = stripped[2:]

        # 코드 블록
        if stripped.startswith('```'):
            in_code = not in_code
            if in_code:
                html_parts.append('<pre class="code-block">')
            else:
                html_parts.append('</pre>')
            continue
        if in_code:
            # 코드블록 안 빈칸도 학생이 입력할 수 있도록 input 생성 (한나라 학습지 패턴)
            blanks_in_code = list(blank_pattern.finditer(line))
            if blanks_in_code:
                new_line = line
                offset = 0
                for b in blanks_in_code:
                    if answer_idx < len(answers):
                        answer = answers[answer_idx]
                        width = max(60, len(answer) * 14)
                        answer_text = (
                            f'<input type="text" class="blank-input code-blank" '
                            f'data-answer="{answer}" data-id="{answer_idx+1}" '
                            f'style="width:{width}px" placeholder="">'
                        )
                        answer_idx += 1
                    else:
                        # 정답 없는 코드블록 빈칸도 입력만 가능 (채점 제외)
                        answer_text = (
                            f'<input type="text" class="blank-input code-blank no-score" '
                            f'data-id="0" style="width:80px" placeholder="">'
                        )
                    start = b.start() + offset
                    end = b.end() + offset
                    new_line = new_line[:start] + answer_text + new_line[end:]
                    offset += len(answer_text) - (b.end() - b.start())
                html_parts.append(new_line.rstrip() + '\n')
            else:
                html_parts.append(line.rstrip() + '\n')
            continue

        # 가로 비교 figure 행 (:::figrow ... :::) — 이미지 N장을 나란히 비교 (1단계 그리스→간다라→한국 등)
        # 2026-08-31: ':::gallery' — 한 장씩 넘겨 보는 큐레이션 블록.
        #   교과서 p.94 「세계사×미술」처럼 *여러 장을 차례로 비교*하는 자료용.
        #   figrow(나란히)와 달리 한 번에 한 장만 보여 준다 — 12달을 늘어놓으면 아무도 안 본다.
        # 📕 교과서를 펴는 자리 (:::교과서 <쪽·자료명> ... :::)  — 2026-09-02 천대현
        #   학습지 안에서 답이 나오는 파란 계열(빈칸·설명 blockquote)과 *색부터* 갈라 놓는다.
        #   학생이 화면을 훑을 때 "여기는 책을 펴야 하는 자리"가 한눈에 잡혀야 하기 때문이다.
        #   본문 규약 — '?' 로 시작하는 줄 = 쓰는 질문 / 나머지 = 무엇을 보는지 안내(쓰지 않는다).
        #   ⚠️ 안내 줄에 [학생작성]을 넣지 말 것. "굳이 적지 않아도 될 것은 묻지 않는다"가 이 블록의 규칙이다.
        # 🃏 카드 골라 쓰기 (:::카드선택 <안내> ... :::) — 2026-09-07 천대현
        #   "1단계를 관련 이미지를 넣어 카드 형식으로. 세 개 카드 중 하나를 골라
        #    그 이미지가 보여 주는 장면이 무엇인지 쓰도록. 포켓몬 카드 스타일로."
        #   교과서 삽화를 글로 지시하던 자리를 실제 그림 카드로 바꾼다.
        #   행 규약: | 타입 | 카드 이름 | 이미지파일 | 한 줄 설명 |
        #   '? …[학생작성:N]' = 답 쓰는 줄 · '= …' = 출처 표기(선택)
        if stripped.startswith(':::카드선택'):
            in_pk = True
            pk_title = stripped[len(':::카드선택'):].strip()
            pk_rows, pk_ask, pk_cred = [], '', ''
            continue
        if in_pk:
            if stripped == ':::':
                if pk_rows:
                    kid = 'pk3%d' % len(html_parts)
                    cards = []
                    for i, (ty, nm, img, fl) in enumerate(pk_rows):
                        cards.append(
                            '<button type="button" class="pk3-card pk3-t%d" data-i="%d" aria-pressed="false">'
                            '<span class="pk3-in">'
                            '<span class="pk3-top"><span class="pk3-name">%s</span>'
                            '<span class="pk3-badge">%s</span></span>'
                            '<span class="pk3-win"><img src="images/%s" alt="%s" loading="lazy">'
                            '<span class="pk3-holo"></span></span>'
                            '<span class="pk3-cap">%s</span>'
                            '<span class="pk3-flavor">%s</span>'
                            '<span class="pk3-foot">이 카드로 고르기</span>'
                            '</span></button>'
                            % (i % 3, i, inline(ty), inline(ty),
                               img, re.sub(r'<[^>]+>', '', inline(nm)), inline(nm), inline(fl)))
                    ask = ('<div class="pk3-ask"><div class="pk3-pick">아직 고르지 않았다</div>%s</div>'
                           % inline(pk_ask)) if pk_ask else ''
                    cred = ('<div class="pk3-cred">%s</div>' % inline(pk_cred)) if pk_cred else ''
                    names = json.dumps([r[0] for r in pk_rows], ensure_ascii=False)
                    html_parts.append(
                        '<div class="ws-pk3" id="%s">'
                        '<div class="pk3-head">%s</div>'
                        '<div class="pk3-deck">%s</div>%s%s</div>'
                        '<script>(function(){var w=document.getElementById("%s");'
                        'var NM=%s,cs=w.querySelectorAll(".pk3-card"),'
                        'pk=w.querySelector(".pk3-pick"),'
                        'inp=w.querySelector(".pk3-ask input,.pk3-ask textarea");'
                        'function tag(v,t){v=String(v||"").replace(/^\[[^\]]*\]\s*/,"");'
                        'return t?("["+t+"] "+v):v;}'
                        'cs.forEach(function(c){c.addEventListener("click",function(){'
                        'var off=c.classList.contains("on");'
                        'cs.forEach(function(x){x.classList.remove("on","dim");'
                        'x.setAttribute("aria-pressed","false");});'
                        'if(off){if(pk)pk.textContent="아직 고르지 않았다";'
                        'if(inp){inp.value=tag(inp.value,null);'
                        'inp.dispatchEvent(new Event("input",{bubbles:true}));}return;}'
                        'c.classList.add("on");c.setAttribute("aria-pressed","true");'
                        'cs.forEach(function(x){if(x!==c)x.classList.add("dim");});'
                        'var t=NM[+c.dataset.i];'
                        'if(pk)pk.textContent="고른 카드 — "+t;'
                        'if(inp){inp.value=tag(inp.value,t);'
                        'inp.dispatchEvent(new Event("input",{bubbles:true}));inp.focus();}'
                        '});});})();</script>'
                        % (kid, inline(pk_title), ''.join(cards), ask, cred, kid, names))
                in_pk = False
                pk_rows, pk_ask, pk_cred = [], '', ''
                continue
            if stripped.startswith('?'):
                pk_ask = stripped[1:].strip()
                continue
            if stripped.startswith('= '):
                pk_cred = stripped[2:].strip()
                continue
            if stripped.startswith('|'):
                c = [x.strip() for x in stripped.strip('|').split('|')]
                if len(c) >= 4:
                    pk_rows.append((c[0], c[1], c[2], c[3]))
                continue
            continue

        # 🪑 좌석 구성 눌러 보기 (:::좌석표 <제목> ... :::) — 2026-09-07 천대현
        #   "카드식으로 넘겨 보게. 5개 10개 클릭할 때 효과 좀 넣자."
        #   한 장의 큰 그림에 설명을 다 얹으면 호흡이 길어 학생이 안 읽는다.
        #   → 자리 그림만 먼저 보여 주고, 그룹을 누를 때 그 자리들만 살아나며 설명 카드가 뜬다.
        #   행 규약: | 그룹명 | 자리수 | red|blue | 항목(쉼표) | 한 줄 성격 |
        #   '+ ' 줄 = 두 그룹을 다 본 뒤 드러나는 결론.
        if stripped.startswith(':::좌석표'):
            in_seat = True
            seat_title = stripped[len(':::좌석표'):].strip()
            seat_rows, seat_note = [], ''
            seat_bg, seat_cap = '', ''
            continue
        if in_seat:
            if stripped == ':::':
                if seat_rows:
                    sid = 'seat%d' % len(html_parts)
                    tot = sum(r[1] for r in seat_rows)
                    CX, CY, R = 260, 208, 132
                    seats, gi, idx = [], 0, 0
                    for gi, (nm, cnt, col, items, desc) in enumerate(seat_rows):
                        for _ in range(cnt):
                            a = math.radians(-90 + idx * (360.0 / tot))
                            seats.append(
                                '<circle class="st-seat" data-g="%d" r="15" cx="%.1f" cy="%.1f"/>'
                                % (gi, CX + R * math.cos(a), CY + R * math.sin(a)))
                            idx += 1
                    btns = ''.join(
                        '<button type="button" class="st-btn st-%s" data-g="%d">%s <b>%d</b></button>'
                        % (r[2], i, inline(r[0]), r[1]) for i, r in enumerate(seat_rows))
                    cards = ''.join(
                        '<div class="st-card st-%s" data-g="%d" hidden>'
                        '<div class="st-card-h">%s <span>%d자리</span></div>'
                        '<div class="st-card-i">%s</div><div class="st-card-d">%s</div></div>'
                        % (r[2], i, inline(r[0]), r[1], inline(r[3]), inline(r[4]))
                        for i, r in enumerate(seat_rows))
                    note = ('<div class="st-note" hidden>%s</div>' % inline(seat_note)) if seat_note else ''
                    html_parts.append(
                        '<div class="ws-seat" id="%s" data-n="%d">'
                        '<div class="st-title">%s</div>'
                        '<div class="st-hint">아래 단추를 눌러 보자. 누른 쪽 자리만 살아난다.</div>'
                        '<div class="st-btns">%s</div>'
                        '<div class="st-stage%s"%s>%s'
                        '<svg class="st-svg" viewBox="0 0 520 366" role="img" aria-label="%s">'
                        '<circle class="st-hub" cx="%d" cy="%d" r="62"/>'
                        '<text class="st-hub-n" x="%d" y="%d" text-anchor="middle">%d</text>'
                        '<text class="st-hub-t" x="%d" y="%d" text-anchor="middle">자리</text>'
                        '%s</svg></div>%s'
                        '<div class="st-cards">%s</div>%s</div>'
                        '<script>(function(){var w=document.getElementById("%s");'
                        'var seen={},n=%d;'
                        'w.querySelectorAll(".st-btn").forEach(function(b){b.addEventListener("click",function(){'
                        'var g=b.dataset.g,off=b.classList.contains("on");'
                        'w.querySelectorAll(".st-btn").forEach(function(x){x.classList.remove("on")});'
                        'w.querySelectorAll(".st-card").forEach(function(x){x.hidden=true});'
                        'w.querySelectorAll(".st-seat").forEach(function(s){s.classList.remove("on","dim")});'
                        'if(off){return;}'
                        'b.classList.add("on");seen[g]=1;'
                        'w.querySelector(\'.st-card[data-g="\'+g+\'"]\').hidden=false;'
                        'w.querySelectorAll(".st-seat").forEach(function(s){'
                        's.classList.add(s.dataset.g===g?"on":"dim");});'
                        'var nt=w.querySelector(".st-note");'
                        'if(nt&&Object.keys(seen).length>=n){nt.hidden=false;}'
                        '});});})();</script>'
                        % (sid, len(seat_rows), inline(seat_title), btns,
                           ' has-bg' if seat_bg else '',
                           (' style="background-image:url(images/%s)"' % seat_bg) if seat_bg else '',
                           '<span class="st-veil"></span>' if seat_bg else '',
                           re.sub(r'<[^>]+>', '', inline(seat_title)),
                           CX, CY, CX, CY + 2, tot, CX, CY + 30, ''.join(seats),
                           ('<div class="st-cap">%s</div>' % inline(seat_cap)) if seat_cap else '',
                           cards, note, sid, len(seat_rows)))
                in_seat = False
                seat_rows, seat_note = [], ''
                continue
            if stripped.startswith('@ '):
                _b = [x.strip() for x in stripped[2:].split('|')]
                seat_bg = _b[0]
                seat_cap = _b[1] if len(_b) > 1 else ''
                continue
            if stripped.startswith('+ '):
                seat_note = stripped[2:].strip()
                continue
            if stripped.startswith('|'):
                c = [x.strip() for x in stripped.strip('|').split('|')]
                if len(c) >= 5 and c[1].isdigit():
                    seat_rows.append((c[0], int(c[1]),
                                      'red' if c[2] not in ('red', 'blue') else c[2], c[3], c[4]))
                continue
            continue

        # ⚖️ 좌우 비교 넘기기 (:::비교 왼쪽이름 | 오른쪽이름 ... :::) — 2026-09-03 천대현
        #   "양쪽에 카드 형식으로 해서 넘기도록" — figrow(나란히)를 여러 벌 쌓으면 세로로 길어져
        #   스크롤 없이 못 본다. 좌우 라벨은 **고정**하고 비교 항목만 넘긴다.
        #   본문 규약: '### 슬라이드 제목' 뒤에 이미지 2장(왼쪽·오른쪽 순).
        if stripped.startswith(':::비교'):
            in_cmp = True
            _hdr = stripped[len(':::비교'):].strip()
            _lr = [x.strip() for x in _hdr.split('|')]
            cmp_left  = _lr[0] if _lr else ''
            cmp_right = _lr[1] if len(_lr) > 1 else ''
            cmp_slides = []
            continue
        if in_cmp:
            if stripped == ':::':
                if cmp_slides:
                    cid = 'cmp%d' % len(html_parts)
                    _sl = []
                    for _i, (_ttl, _pair) in enumerate(cmp_slides):
                        _figs = ''.join(
                            '<figure><img src="%s" alt="%s"><figcaption>%s</figcaption></figure>'
                            % (_src, re.sub(r'<[^>]+>', '', inline(_cap)), inline(_cap))
                            for _cap, _src in _pair)
                        _sl.append('<div class="ws-cmp-slide" data-i="%d"%s>%s</div>'
                                   % (_i, '' if _i == 0 else ' hidden', _figs))
                    _tabs = ''.join(
                        '<button type="button" class="ws-cmp-tab%s" onclick="cmpGo(\'%s\',%d)">%s</button>'
                        % (' on' if _i == 0 else '', cid, _i, inline(_t))
                        for _i, (_t, _) in enumerate(cmp_slides))
                    html_parts.append(
                        '<div class="ws-cmp" id="%s" data-n="%d" data-cur="0">'
                        '<div class="ws-cmp-head"><span>%s</span><span>%s</span></div>'
                        '<div class="ws-cmp-tabs">%s</div>'
                        '<div class="ws-cmp-stage">%s</div>'
                        '<div class="ws-cmp-nav"><button type="button" onclick="cmpStep(\'%s\',-1)">‹ 이전</button>'
                        '<span class="ws-cmp-count"><b>1</b> / %d</span>'
                        '<button type="button" onclick="cmpStep(\'%s\',1)">다음 ›</button></div></div>'
                        % (cid, len(cmp_slides), inline(cmp_left), inline(cmp_right),
                           _tabs, ''.join(_sl), cid, len(cmp_slides), cid))
                in_cmp = False
                cmp_slides = []
                continue
            m_h = re.match(r'#{2,4}\s+(.*)', stripped)
            if m_h:
                cmp_slides.append((m_h.group(1).strip(), []))
                continue
            m_ci = re.match(r'!\[(.*?)\]\(([^)]+)\)\s*$', stripped)
            if m_ci and cmp_slides:
                cmp_slides[-1][1].append((m_ci.group(1), m_ci.group(2)))
            continue

        # 🃏 뒤집는 카드 (:::플립 ... :::) — 2026-09-03 천대현
        #   "각 요소를 클릭하면 카드처럼 뒤집히면서 관련 인물이나 사진을 넣으면"
        #   앞면 = 개념(글) · 뒷면 = 그 개념의 **얼굴**(실제 인물·사료).
        #   도식이 구조를 말하고 카드가 얼굴을 붙인다 — 도식을 대체하지 않고 그 아래에 둔다.
        #   ⚠️ 뒷면은 **새 정보**여야 한다. 앞면을 반복하면 뒤집을 이유가 없다.
        #   본문 규약: ![앞면 제목|앞면 부제|뒷면 설명](이미지)
        # 🎯 방사형 펼침 (:::펼침 ... :::) — 2026-09-14 천대현
        #   "분쟁을 클릭하면 MX Master 마우스 도구처럼 동그랗게 사례들이 표시되고
        #    하나씩 클릭할 수 있고, 클릭하면 해당 자료로 연결"
        #   중심 = 한 개념 · 둘레 = 그 개념이 갈라지는 영역 · 칩 클릭 = 설명 + 차시 안 이동.
        #   🔴 판정 활동이 뒤에 있는 영역은 «사례»를 적지 말 것 — 답을 미리 준다.
        #      그 영역은 안내만 둔다(«활동에서 직접 판정»).
        #   규약: <영역> | <한 줄 설명> | <어디서 만나나> | [CSS 선택자(생략 가능)]
        if stripped.startswith(':::펼침'):
            in_rad = True
            _rh = stripped[len(':::펼침'):].strip()
            rad_center, rad_note = '분쟁', ''
            rad_fig, rad_hot = '', ''
            if _rh.startswith('[') and ']' in _rh:
                rad_center = _rh[1:_rh.index(']')].strip()
                _rh = _rh[_rh.index(']') + 1:].strip()
            # 2026-09-14 도식 통합 모드 — 천대현 "3단계 도식 안에서 펼쳐지도록 통합 안 되니?"
            #   @ <이미지> | <left,top,width,height 퍼센트> | <안내>
            #   도식 위 그 칸에 투명 핫스팟을 얹는다. 누르면 도식이 흐려지고 그 자리에서 펼쳐진다
            #   (세로가 늘지 않는다). 좌표는 도식 생성 스크립트의 box() 값에서 곧바로 나온다.
            if _rh.startswith('@'):
                _seg = [x.strip() for x in _rh[1:].split('|')]
                rad_fig = _seg[0] if _seg else ''
                rad_hot = _seg[1] if len(_seg) > 1 else ''
                rad_note = _seg[2] if len(_seg) > 2 else ''
            else:
                rad_note = _rh
            rad_rows = []
            continue
        if in_rad:
            if stripped == ':::':
                if rad_rows:
                    rid = 'rd%d' % len(html_parts)
                    n = len(rad_rows)
                    chips, panels = [], []
                    for k, (nm, desc, where, sel) in enumerate(rad_rows):
                        ang = -90 + (360.0 / n) * k
                        chips.append(
                            '<button type="button" class="rd-chip" style="--a:%.2fdeg" '
                            'data-i="%d" aria-label="%s 보기">%s</button>'
                            % (ang, k, re.sub(r'<[^>]+>', '', inline(nm)), inline(nm)))
                        _go = ('<span class="rd-go" data-sel="%s">눌러서 그 자리로</span>' % sel) if sel else ''
                        panels.append(
                            '<div class="rd-panel" data-i="%d" hidden><b>%s</b><p>%s</p><i>%s</i>%s</div>'
                            % (k, inline(nm), inline(desc), inline(where), _go))
                    _note = ('<div class="rd-note">%s</div>' % inline(rad_note)) if rad_note else ''
                    if rad_fig and rad_hot:
                        _h4 = [x.strip() for x in rad_hot.split(',')]
                        while len(_h4) < 4: _h4.append('0')
                        _src = rad_fig if '/' in rad_fig else ('images/' + rad_fig)
                        html_parts.append(
                            '<div class="ws-rad rad-onfig" id="%s" style="--n:%d">%s'
                            '<div class="rd-fig"><img src="%s" alt="%s">'
                            '<button type="button" class="rd-hot" '
                            'style="left:%s%%;top:%s%%;width:%s%%;height:%s%%" '
                            'aria-label="%s 눌러 영역 펼치기"><span>%s</span></button>'
                            '%s</div><div class="rd-panels">%s</div></div>'
                            % (rid, n, _note, _src,
                               re.sub(r'<[^>]+>', '', inline(rad_center)) + ' 단계가 든 도식',
                               _h4[0], _h4[1], _h4[2], _h4[3],
                               re.sub(r'<[^>]+>', '', inline(rad_center)),
                               inline(rad_center), ''.join(chips), ''.join(panels)))
                    else:
                        html_parts.append(
                            '<div class="ws-rad" id="%s" style="--n:%d">%s'
                            '<div class="rd-stage"><button type="button" class="rd-core">%s<u>누르기</u></button>'
                            '%s</div><div class="rd-panels">%s</div></div>'
                            % (rid, n, _note, inline(rad_center), ''.join(chips), ''.join(panels)))
                in_rad = False
                rad_rows = []
                continue
            if '|' in stripped:
                _c = [x.strip() for x in stripped.strip('|').split('|')]
                while len(_c) < 4: _c.append('')
                if _c[0]: rad_rows.append((_c[0], _c[1], _c[2], _c[3]))
            continue

        if stripped.startswith(':::플립'):
            in_flip = True
            _fh = stripped[len(':::플립'):].strip()
            # 2026-09-14 와이드 변종 — 천대현 "3단계 도식을 뒤집으면 사진이 나오도록".
            #   기본 플립은 카드가 260x232 이고 뒷면 이미지를 136px 로 **잘라** 넣는다(object-fit:cover).
            #   도식↔실물 사진 쌍은 그 크기에 안 들어가므로 한 장짜리 와이드로 받는다.
            #   규약: 첫 이미지 = 앞면(도식) · 둘째 = 뒷면(실물). 캡션이 곧 뒷면 설명.
            flip_wide = _fh.startswith('와이드')
            # 2026-10-15 사회 7-3(천대현 «관련 사진을 넣고 카드를 뒤집으면 보충 내용으로 이동의 배경·원인») —
            #   «사진» 변종: 앞면 = 사진 + 제목 + 부제 · 뒷면 = 제목 + 설명 글(사진 없음). 기본 플립의 앞뒤를 바꾼 꼴.
            flip_photo = _fh.startswith('사진')
            flip_items = []
            continue
        if in_flip:
            if stripped == ':::':
                if flip_items and flip_wide and len(flip_items) >= 2:
                    _f_src = flip_items[0][3]
                    _b_t, _b_sub, _b_back, _b_src = flip_items[1]
                    _alt = re.sub(r'<[^>]+>', '', inline(flip_items[0][0]))
                    _bal = re.sub(r'<[^>]+>', '', inline(_b_back or _b_t))
                    html_parts.append(
                        '<div class="ws-flip-row fw-row">'
                        '<button class="ws-flip flip-wide" type="button" aria-label="도식 뒤집어 실물 사진 보기" '
                        'onclick="this.classList.toggle(\'on\')">'
                        '<span class="ws-flip-in">'
                        '<span class="ws-flip-f"><img src="%s" alt="%s"><u>눌러서 «실제 모습» 보기</u></span>'
                        '<span class="ws-flip-b"><img src="%s" alt="%s"><i>%s</i></span>'
                        '</span></button></div>'
                        % (_f_src, _alt, _b_src, _bal, inline(_b_back or _b_t)))
                    in_flip = False
                    flip_items = []
                    continue
                if flip_items and flip_photo:
                    _c = []
                    for _t, _sub, _back, _src in flip_items:
                        _c.append(
                            '<button class="ws-flip flip-photo" type="button" aria-label="%s 카드 뒤집기" '
                            'onclick="this.classList.toggle(\'on\')">'
                            '<span class="ws-flip-in">'
                            '<span class="ws-flip-f"><img src="%s" alt="%s"><b>%s</b><i>%s</i><u>눌러서 뒤집기</u></span>'
                            '<span class="ws-flip-b"><b>%s</b><i>%s</i></span>'
                            '</span></button>'
                            % (re.sub(r'<[^>]+>', '', inline(_t)), _src, re.sub(r'<[^>]+>', '', inline(_sub or _t)),
                               inline(_t), inline(_sub), inline(_t), inline(_back)))
                    html_parts.append('<div class="ws-flip-row fp-row">%s</div>' % ''.join(_c))
                    in_flip = False
                    flip_items = []
                    continue
                if flip_items:
                    _c = []
                    for _t, _sub, _back, _src in flip_items:
                        _c.append(
                            '<button class="ws-flip" type="button" aria-label="%s 카드 뒤집기" '
                            'onclick="this.classList.toggle(\'on\')">'
                            '<span class="ws-flip-in">'
                            '<span class="ws-flip-f"><b>%s</b><i>%s</i><u>눌러서 뒤집기</u></span>'
                            '<span class="ws-flip-b"><img src="%s" alt="%s"><i>%s</i></span>'
                            '</span></button>'
                            # 🔴 loading="lazy" 금지 — 뒷면은 초기에 rotateY(180deg)로 화면 뒤에 있어
                            #    브라우저가 "안 보인다"고 판단해 로드를 미룬다(뒤집어도 빈 칸).
                            #    alt는 태그를 뺀 순수 텍스트로(inline()은 마크다운을 HTML로 바꾼다).
                            % (inline(_t), inline(_t), inline(_sub), _src,
                               re.sub(r'<[^>]+>', '', inline(_back)), inline(_back)))
                    html_parts.append('<div class="ws-flip-row">%s</div>' % ''.join(_c))
                in_flip = False
                flip_items = []
                continue
            m_fl = re.match(r'!\[(.*?)\]\(([^)]+)\)\s*$', stripped)
            if m_fl:
                _cap, _src = m_fl.group(1), m_fl.group(2)
                _p = [x.strip() for x in _cap.split('|')]
                while len(_p) < 3: _p.append('')
                flip_items.append((_p[0], _p[1], _p[2], _src))
            continue

        if stripped.startswith(':::교과서'):
            in_tb = True
            tb_label = stripped[len(':::교과서'):].strip()
            # 2026-10-12 사회 7-4(천대현 «생각 열기에 영화 단면 이미지와 묶어서 2단») — 꼬리 «| 2단» = 상자 안 그림 왼쪽 · 글·질문 오른쪽
            tb_2c = bool(re.search(r'\|\s*2단\s*$', tb_label))
            if tb_2c:
                tb_label = re.sub(r'\s*\|\s*2단\s*$', '', tb_label)
            tb_lines = []
            continue
        if in_tb:
            if stripped == ':::':
                # 🔴 data-label 규약 — 제출 시트·판별식이 "이 칸이 교과서 슬롯인가"를 라벨로 가른다.
                #   질문 줄을 '?'로 시작하게 바꾸면서 라벨이 '? …'로 시작해 규약을 깰 뻔했다
                #   (5-1-1 에서 라벨 규약 미준수로 판별식이 0칸을 통과시킨 전례가 있다).
                #   → 블록 태그를 라벨 앞에 되박아 '교과서 N쪽 — 질문' 형태를 보장한다.
                #   판별식(teaching-textbook-workflow §교과서 슬롯 라벨 규약):
                #     ^\s*(교과서\s*\d+\s*쪽에서\s*찾기\s*—|원문에서\s*확인\s*—)
                #   → 태그에서 첫 쪽수를 뽑아 그 접두어를 **그대로** 만든다.
                #     '94~95쪽'처럼 범위면 앞 숫자만 쓴다(정규식이 `\d+쪽`만 받는다).
                _pg = re.search(r'(\d+)\s*[~-]?\s*\d*\s*쪽', tb_label)
                _pre = f'교과서 {_pg.group(1)}쪽에서 찾기 — ' if _pg else '원문에서 확인 — '
                def _relabel(h):
                    def s(m):
                        cur = re.sub(r'^\?\s*', '', m.group(1)).strip()
                        return 'data-label="%s"' % (_pre + cur)[:70]
                    return re.sub(r'data-label="([^"]*)"', s, h)
                body = []
                _rows = []
                # 2026-11-16 역사 5-1(천대현 «그림과 합쳐서 교과서 스타일로 권리 장전 내용도 넣고, 제6조에 밑줄을 넣어 교과서를 보고 입력하게»)
                #   '📜 제목' 줄 다음 '머리 | 글' 줄들 = 교과서 사료 상자의 조항(머리는 내어 쓴다), '— 출처' 줄이 카드를 닫는다.
                #   글 자리에 [학생작성]을 두면 그 조항이 밑줄 입력칸이 된다(라벨은 '교과서 N쪽에서 찾기 — 머리').
                #   카드는 <div>라 «| 2단»에서도 글 쪽 칸에 남는다. 이 줄이 없는 상자는 출력이 그대로다.
                _sr = None
                # 2026-11-16 사회 학생 눈 🟡 «폰에서 한 줄 칸은 20자 안팎만 보여 30자 넘는 조항은 앞이 밀려 다시 못 읽는다»
                #   → 조항 칸은 두 줄 밑줄 textarea. 클래스·data-id·data-label은 그대로라 채점·저장·복원·제출 코드(.blank-input·.value)가 같게 다룬다.
                def _sr_line(t):
                    return re.sub(r'<input type="text" (class="[^"]*activity-input[^"]*"[^>]*?) style="width:\d+px"([^>]*)>',
                                  r'<textarea \1\2 rows="2"></textarea>', t)
                def _sr_html(sr):
                    _rr = ''.join(
                        f'<div class="tsr-r{" tsr-in" if "<input" in t else ""}"><b class="tsr-k">{inline(k)}</b>'
                        f'<span class="tsr-t">{_sr_line(_relabel(inline(t)))}</span></div>' for k, t in sr['rows'])
                    return (f'<div class="ws-tb-sr"><div class="tsr-h">📜 {inline(sr["title"])}</div>{_rr}'
                            + (f'<div class="tsr-c">— {inline(sr["cite"])}</div>' if sr['cite'] else '') + '</div>')
                for ln in tb_lines + ['']:
                    if _sr is not None:
                        _mr = re.match(r'^([^|<]{1,12}?)\s*\|\s*(.+)$', ln)
                        if _mr and not ln.startswith(('|', '?', '![', '— ')):
                            _sr['rows'].append((_mr.group(1).strip(), _mr.group(2).strip())); continue
                        if ln.startswith('— '):
                            _sr['cite'] = ln[2:].strip(); body.append(_sr_html(_sr)); _sr = None; continue
                        body.append(_sr_html(_sr)); _sr = None
                    if ln.startswith('📜'):
                        _sr = {'title': ln[1:].strip(), 'rows': [], 'cite': ''}; continue
                    # 2026-10-15 사회 7-3(천대현 «D 빈칸 표와 공통점 칸이 교과서엔 한 표에 있다 — 합치자») — 상자 안 '|…|' 줄은 표로
                    if ln.startswith('|'):
                        _rows.append(ln); continue
                    if _rows:
                        body.append('<div class="ws-tb-tbl">' + _fold_table(_rows, inline) + '</div>'); _rows = []
                    if not ln:
                        continue
                    # 2026-10-12 사회 7-3(천대현 «사진이랑 생각 열기 질문을 같은 디자인으로 묶자») — 그림 줄은 상자 안 그림으로
                    _mi = re.match(r'!\[(.*?)\]\(([^)]+)\)\s*$', ln)
                    if _mi:
                        body.append(f'<figure class="ws-tb-fig"><img src="{_mi.group(2)}" alt="{re.sub(r"<[^>]+>", "", inline(_mi.group(1)))}" loading="lazy">'
                                    f'<figcaption>{inline(_mi.group(1))}</figcaption></figure>')
                        continue
                    if ln.startswith('?'):
                        body.append(f'<div class="ws-tb-ask">{_relabel(inline(ln[1:].strip()))}</div>')
                    else:
                        body.append(f'<div class="ws-tb-see">{inline(ln)}</div>')
                if tb_2c:
                    _fg = [b for b in body if b.startswith('<figure')]; _tx = [b for b in body if not b.startswith('<figure')]
                    _inner = ('<div class="ws-2c c2-mid ws-tb-2cin" style="grid-template-columns:minmax(0,1fr) minmax(0,1.05fr)">'
                              f'<div class="c2-a">{"".join(_fg)}</div><div class="c2-b">{"".join(_tx)}</div></div>')
                else:
                    _inner = "".join(body)
                if '<div class="ws-tb-sr">' in _inner and not tsr_css:
                    tsr_css = True
                    html_parts.append(
                        '<style>'
                        '.ws-tb-sr{background:#fff;border:1px solid #dcc78f;border-radius:10px;padding:10px 14px 12px;margin:2px 0 10px;box-shadow:0 1px 0 #efe3c2}'
                        '.ws-tb-sr .tsr-h{font-weight:800;color:#6b4a12;font-size:.95em;padding:0 0 6px;margin:0 0 6px;border-bottom:2px solid #e8d9b4}'
                        '.ws-tb-sr .tsr-r{display:grid;grid-template-columns:auto minmax(0,1fr);column-gap:10px;align-items:baseline;'
                        'line-height:1.65;padding:3px 0;font-size:.95em;color:#3d3116;word-break:keep-all}'
                        '.ws-tb-sr .tsr-k{color:#8a5f12;white-space:nowrap;min-width:3.2em}'
                        # 2026-11-16 천대현 판정 «아래 밑줄 하나» — 공책처럼 줄마다 밑줄(반복 그라디언트)은 줄 높이 반올림으로
                        #   글자와 밑줄이 몇 px씩 어긋났다(폰 390 실측). 칸 맨 아래 밑줄 하나 + 글 길이만큼 칸이 늘어난다(두 줄 이상).
                        '.ws-tb-sr .tsr-in{align-items:start}.ws-tb-sr .tsr-in .tsr-k{padding-top:4px;line-height:1.7}'
                        '.ws-tb-sr .tsr-in textarea.activity-input{display:block;width:100%;max-width:none;box-sizing:border-box;'
                        'margin:0;padding:4px 4px 3px;border:0;border-bottom:2px solid #886320;border-radius:0;resize:none;overflow-y:hidden;'
                        'font:inherit;line-height:1.7;text-align:left;color:#3d3116;background:#fffdf5}'
                        '.ws-tb-sr .tsr-in textarea.activity-input:focus{outline:none;border-bottom-color:#8a5f12;background:#fff8e4}'
                        '.ws-tb-sr .tsr-c{margin-top:6px;text-align:right;font-size:.8em;color:#7a6742}'
                        '@media print{.ws-tb-sr{box-shadow:none}}'
                        '</style>'
                        # 칸 높이 = 글 높이(rows=2보다 작아지지 않음). 입력·창 크기·반 번호 고른 뒤 복원(change) 때 다시 맞춘다.
                        '<script>(function(){function fit(t){t.style.height="auto";t.style.height=(t.scrollHeight+2)+"px";}'
                        'function all(){document.querySelectorAll(".ws-tb-sr textarea").forEach(fit);}'
                        'document.addEventListener("input",function(e){if(e.target.closest&&e.target.closest(".ws-tb-sr"))fit(e.target);},true);'
                        'document.addEventListener("change",function(){setTimeout(all,80);},true);'
                        'window.addEventListener("resize",all);window.addEventListener("load",all);'
                        'if(document.readyState!=="loading")setTimeout(all,0);else document.addEventListener("DOMContentLoaded",all);})();</script>')
                html_parts.append(
                    f'<div class="ws-tb"><div class="ws-tb-tag">📕 교과서 {inline(tb_label)}</div>'
                    f'{_inner}</div>')
                in_tb = False
                tb_lines = []
                continue
            if stripped:
                tb_lines.append(stripped)
            continue

        # 📖 고급 단어 아코디언 (:::낱말 [핵심낱말] / 행 | 뜯기 | 문장  +  '+ 뜻 | 가족낱말')
        #   2026-09-04 천대현: "표 스타일에서 낱말을 클릭하면 그 칸 바로 밑으로 뜻이랑
        #   가족 낱말이 열리고, 다시 클릭하면 닫히게."
        #   🔴 왜 전용 블록인가 — 마크다운 접기(> [!타입]-)를 표 셀에 넣으면 평문으로 샌다.
        #      그러나 그것이 '표를 버리라'는 뜻은 아니다. 이 블록은 <table>과 토글 JS를
        #      직접 생성하므로 마크다운 파서를 거치지 않는다(:::인물선택·:::시소와 같은 경로).
        #      2026-09-04에 마크다운 접기로만 재보고 "표는 불가"라고 결론 낸 것은 허수아비 비교였다.
        #   🔴 입력칸 0 — act 인덱스가 안 밀리므로 기수업 차시에도 넣을 수 있다.
        #   ♿ 여는 것은 <button> + aria-expanded — <td> onclick만 달면 키보드로 못 연다.
        # 🀄 고급 단어 한자 카드 (:::낱말카드 [머리말] / 낱말|뜯어보기|문장|이미지  + 뜻|가족낱말)
        #   2026-09-07 천대현: "한자 카드 스타일로 정보는 그대로 담으면서 이미지까지.
        #   클릭하면 뒤집히는 스타일로. 단어가 많으면 아래로 내리지 말고 옆으로 넘기는 방식."
        #   앞면 = 이미지 + 한자 + 한글(무엇인지 추측) / 뒷면 = 뜯어보기·뜻·문장·가족 낱말.
        #   :::낱말(표 아코디언)과 정보량은 같다 — 형태만 다르다. 표가 나은 차시는 표를 쓴다.
        #   🔴 이 검사는 반드시 ':::낱말'보다 **앞**에 온다 — startswith(':::낱말')이
        #      ':::낱말카드'도 삼켜서, 뒤에 두면 카드가 조용히 표로 렌더된다.
        #   🔴 lazy 금지 — 앞면이라 지금은 보이지만, 캐러셀에서 화면 밖 카드는
        #      브라우저가 "안 보인다"고 판단해 넘겨도 빈 칸이 뜬다(:::플립 뒷면과 같은 함정).
        #   🔴 입력칸 0 — act 인덱스 불변이라 기수업 차시에도 넣을 수 있다.
        #   ♿ 카드는 <button>(키보드 Enter/Space로 뒤집힘) · 넘기기는 스크롤 + ◀▶ 버튼 둘 다.
        if stripped.startswith(':::낱말카드'):
            in_vcd = True; vcd_rows = []
            _h = stripped[len(':::낱말카드'):].strip()
            vcd_head = _h[1:_h.index(']')].strip() if _h.startswith('[') and ']' in _h else ''
            continue
        if in_vcd:
            if stripped == ':::':
                cid = f'vd{len(html_parts)}'
                cards = []; subs_html = []
                def _vcard(name, extra, cls='ws-vcard', tag=''):
                    cells = [x.strip() for x in name.strip('|').split('|')]
                    while len(cells) < 4: cells.append('')
                    raw = cells[0].replace('**', '').strip()
                    # 🔴 괄호는 이름 '끝'에만 오지 않는다 — `주종(主從) 관계`처럼 뒤에 말이 붙는다.
                    #   끝에서만 찾던 정규식이 이 경우를 놓쳐 한자가 안 커졌다(2026-09-07 실측).
                    #   → 한자 괄호를 위치 무관하게 찾고, 남은 글자를 한글 이름으로 쓴다.
                    #   한자가 없는 낱말(성직 매매)은 매치가 안 되므로 종전대로 한글만 크게 선다.
                    mh = re.search(r'\(\s*([一-鿿]+)\s*\)', raw)
                    hanja = mh.group(1) if mh else ''
                    ko = (raw[:mh.start()] + raw[mh.end():] if mh else raw).strip()
                    ko = re.sub(r'\s{2,}', ' ', ko)
                    img = cells[3].strip()
                    face = (f'<span class="vcd-hanja">{hanja}</span>' if hanja else '')
                    # 한자가 없는 낱말(예: 성직 매매)은 한글을 크게 세워 카드가 비지 않게 한다.
                    face += f'<span class="vcd-ko{"" if hanja else " vcd-ko-solo"}">{ko}</span>'
                    back = f'<span class="vcd-split">{inline(cells[1])}</span>' if cells[1] else ''
                    if extra:
                        back += f'<span class="vcd-mean">{inline(extra[0])}</span>'
                    if cells[2]:
                        back += f'<span class="vcd-sent">{inline(cells[2])}</span>'
                    if len(extra) > 1:
                        back += f'<span class="vcd-fam">{inline(extra[1])}</span>'
                    return (
                        f'<button type="button" class="{cls}" aria-label="{ko} 카드 뒤집기" '
                        'onclick="this.classList.toggle(\'on\')">'
                        '<span class="vcd-in">'
                        '<span class="vcd-f">'
                        + (f'<img src="images/{img}" alt="">' if img else
                           '<span class="vcd-noimg">🀄</span>')
                        + tag + face + '<span class="vcd-turn">눌러서 뒤집기</span></span>'
                        f'<span class="vcd-b"><span class="vcd-bko">{ko}</span>{back}</span>'
                        '</span></button>'), ko
                # 2026-10-08 천대현 «산업화 메인 카드에 하위 카드(1·2·3차 산업)» — `↳ [머리말]`·`↳ | 낱말 | … ` 줄이
                #   바로 위 메인 카드의 하위 카드가 된다(+ 줄은 바로 위 카드에 붙는다). 하위 카드는 캐러셀 밖,
                #   덱 아래 접힘(<details>) 안에 한 줄로 펼친다 — 셋을 나란히 놓고 «무엇으로 가르나»를 견주게.
                #   클래스가 «ws-vcard ws-vsubcard»라 캐러셀 넘기기·lesson_verify 카드 수(class="ws-vcard" 정확 일치)에 안 섞인다.
                for row in vcd_rows:
                    name, extra = row[0], row[1]; subs = row[2] if len(row) > 2 else []
                    tag = (f'<span class="vcd-subtag">＋ 하위 카드 {len(subs)}장 · 아래</span>' if subs else '')
                    html_c, ko_main = _vcard(name, extra, tag=tag)
                    cards.append(html_c)
                    if subs:
                        sh = row[3] if len(row) > 3 else ''
                        sc = ''.join(_vcard(n2, e2, cls='ws-vcard ws-vsubcard')[0] for n2, e2 in subs)
                        subs_html.append(
                            f'<details class="ws-vsub"><summary>🗂 <b>{ko_main}</b> 더 파고들기 — 하위 카드 {len(subs)}장</summary>'
                            + (f'<div class="ws-vsub-head">{inline(sh)}</div>' if sh else '')
                            + f'<div class="ws-vsub-grid">{sc}</div></details>')
                html_parts.append(
                    f'<div class="ws-vcd" id="{cid}">'
                    + (f'<div class="ws-vcd-head">{inline(vcd_head)}</div>' if vcd_head else '')
                    + f'<div class="ws-vcd-track">{"".join(cards)}</div>'
                    '<div class="ws-vcd-nav">'
                    f'<button type="button" class="vcd-prev" aria-label="이전 낱말">◀</button>'
                    f'<span class="vcd-count"><b>1</b> / {len(cards)}</span>'
                    f'<button type="button" class="vcd-next" aria-label="다음 낱말">▶</button>'
                    '</div>' + ''.join(subs_html) + '</div>'
                    f'<script>(function(){{var r=document.getElementById("{cid}");'
                    'var t=r.querySelector(".ws-vcd-track"),c=r.querySelector(".vcd-count b");'
                    'var cs=[].slice.call(t.querySelectorAll(".ws-vcard"));'
                    # step = 카드 폭 + gap. 카드가 1장뿐이면 0으로 나누게 되므로 방어한다.
                    'function step(){return cs.length>1?cs[1].offsetLeft-cs[0].offsetLeft:1;}'
                    'function idx(){return Math.max(0,Math.min(cs.length-1,'
                    'Math.round(t.scrollLeft/step())));}'
                    # 🔴 끝에 닿으면 마지막 번호를 보이고 버튼을 잠근다 — 안 그러면
                    #    "▶를 눌렀는데 아무 일도 안 난다"(마지막 카드가 이미 보이는 상태)로 읽힌다.
                    'var P=r.querySelector(".vcd-prev"),N=r.querySelector(".vcd-next");'
                    'function sync(){var m=t.scrollWidth-t.clientWidth,e=t.scrollLeft>=m-2;'
                    'c.textContent=e?cs.length:idx()+1;'
                    'P.disabled=t.scrollLeft<=2;N.disabled=e;}'
                    'function go(d){t.scrollTo({left:(idx()+d)*step(),behavior:"smooth"});}'
                    'P.addEventListener("click",function(){go(-1);});'
                    'N.addEventListener("click",function(){go(1);});'
                    't.addEventListener("scroll",function(){clearTimeout(t._z);'
                    't._z=setTimeout(sync,90);});'
                    # 🔴 낱말이 적어 한 줄에 다 들어오면 ◀▶는 눌러도 안 움직인다 —
                    #    작동하지 않는 버튼을 보여 주느니 감춘다. 폰에서 좁아지면 다시 나온다.
                    'function navfit(){var s=t.scrollWidth-t.clientWidth;'
                    'r.querySelector(".ws-vcd-nav").style.display=s>step()/2?"":"none";}'
                    'navfit();sync();addEventListener("resize",function(){navfit();sync();});'
                    '})();</script>')
                in_vcd = False; vcd_rows = []
                continue
            if stripped.startswith('↳'):
                _r = stripped[1:].strip()
                if vcd_rows:
                    _m = vcd_rows[-1]
                    while len(_m) < 4: _m.append([] if len(_m) == 2 else '')
                    if _r.startswith('[') and _r.endswith(']'):
                        _m[3] = _r[1:-1].strip()
                    elif _r.startswith('|'):
                        _m[2].append([_r, []]); vcd_last = _m[2][-1]
                continue
            if stripped.startswith('+'):
                if vcd_rows:   # + 줄은 바로 위 카드(메인이든 하위든)에 붙는다
                    vcd_last[1].extend([x.strip() for x in stripped[1:].split('|') if x.strip()])
                continue
            if stripped.startswith('|') and not set(stripped.replace('|','').replace(' ','')) <= set('-:'):
                vcd_rows.append([stripped, []]); vcd_last = vcd_rows[-1]
            continue

        if stripped.startswith(':::낱말'):
            in_voc = True; voc_rows = []
            _h = stripped[len(':::낱말'):].strip()
            voc_key = _h[1:_h.index(']')].strip() if _h.startswith('[') and ']' in _h else ''
            continue
        if in_voc:
            if stripped == ':::':
                vid = f'vc{len(html_parts)}'
                trs = ''
                for i, (head, body) in enumerate(voc_rows):
                    cells = [x.strip() for x in head.strip('|').split('|')]
                    name = cells[0] if cells else ''
                    rest = ''.join(f'<td>{inline(c)}</td>' for c in cells[1:])
                    opened = bool(voc_key) and voc_key in name
                    trs += (
                      f'<tr class="vc-head">'
                      f'<td><button type="button" class="vc-btn" aria-expanded="{"true" if opened else "false"}" '
                      f'aria-controls="{vid}-{i}">{inline(name)}</button></td>{rest}</tr>'
                      f'<tr class="vc-body" id="{vid}-{i}"{"" if opened else " hidden"}>'
                      f'<td colspan="{max(1,len(cells))}">'
                      + ''.join(f'<p>{inline(x)}</p>' for x in body) + '</td></tr>')
                html_parts.append(
                  f'<table class="ws-voc" id="{vid}">'
                  f'<thead><tr><th>낱말</th><th>한자 뜯어보기</th><th>문장 속에서</th></tr></thead>'
                  f'<tbody>{trs}</tbody></table>'
                  f'<script>(function(){{var t=document.getElementById("{vid}");'
                  't.querySelectorAll(".vc-btn").forEach(function(b){'
                  'b.addEventListener("click",function(){'
                  'var r=document.getElementById(b.getAttribute("aria-controls"));'
                  'var open=b.getAttribute("aria-expanded")==="true";'
                  'b.setAttribute("aria-expanded",open?"false":"true");r.hidden=open;});});})();</script>')
                in_voc = False; voc_rows = []
                continue
            if stripped.startswith('+'):
                if voc_rows: voc_rows[-1][1].extend(
                    [x.strip() for x in stripped[1:].split('|') if x.strip()])
                continue
            if stripped.startswith('|') and not set(stripped.replace('|','').replace(' ','')) <= set('-:'):
                voc_rows.append([stripped, []])
            continue

        # 🎮 인물 선택 활동 (:::인물선택 <발문> / 이름 | 상황 | 웃음|울음 | 이유 ... :::)
        #   2026-09-03 천대현: "표로 바로 제시하지 말고 캐릭터 선택 화면처럼 고르게 하고,
        #   다 고르면 구분된 표가 나타나게." 교과서 107쪽도 같은 내용을 역할놀이로 낸다 —
        #   우리가 활동을 표로 눌러놨던 것이다.
        #   🔴 입력칸 0 — act 인덱스 불변. (처음엔 «평가가 아니라 판단을 흔드는 자리»라 점수에서도 뺐으나
        #      2026-11-11 천대현 «카운트되도록» → ws_design/pickscore.js가 다 고른 묶음만 «고르기 N/M»으로 따로 세고 저장에 잇는다. 총점엔 안 더한다.)
        #   정답은 **다 고른 뒤에만** 공개한다(하나씩 즉시 채점하면 찍기로 넘어간다).
        #   ⭐ 2026-09-04 일반화 — 옵션을 대괄호로 주면 N지선다가 된다.
        #      `:::인물선택 발문`                    → 웃음/울음 2지선다(종전과 동일·5-5 무영향)
        #      `:::인물선택 [자국 이익|힘의 논리|협력] 발문` → 3갈래 분류, 기분 표정 없음
        #      이미지명을 비우면 <img>를 넣지 않는다 — 실재 사건은 생성 이미지를 쓰지 않으므로.
        if stripped.startswith(':::인물선택'):
            in_pick = True
            _h = stripped[len(':::인물선택'):].strip()
            # 2026-09-07: ':::인물선택카드' = 포켓몬 카드 결(금테·창·풋터).
            #   별도 이름으로 둔 이유 — .pk-card 자체에 금테를 주면 5-5 등
            #   기존 인물선택 차시가 재발행 순간 같이 바뀐다. 옛 차시는 그대로 둔다.
            pick_gold = _h.startswith('카드')
            if pick_gold:
                _h = _h[2:].strip()
            pick_opts, pick_mood = ['웃음', '울음'], True
            if _h.startswith('[') and ']' in _h:
                _o, _h = _h[1:_h.index(']')], _h[_h.index(']') + 1:].strip()
                pick_opts = [x.strip() for x in _o.split('|') if x.strip()]
                pick_mood = (pick_opts == ['웃음', '울음'])
            # 2026-10-06 메인·역사: «까닭펼침» — 다 고른 뒤 맞힌 카드까지 까닭을 모두 펼친다(«같은 시대» 카드처럼 까닭이 활동의 핵심일 때)
            pick_open = pick_swipe = pick_tight = pick_opinion = False
            # 2026-10-12 사회 7-3: «넘김» — 카드를 옆으로 넘긴다(천대현 «다섯 가지도 옆으로 넘기게»). 순서 무관.
            # 2026-10-26 사회 7-5: «좁게» — 그림 없는 짧은 카드를 데스크톱 한 줄·폰은 한 나라 한 줄로(천대현 «학습지 내 비율을 너무 차지»).
            #   opt-in이라 «좁게»를 안 쓴 차시 출력은 글자 하나까지 같다.
            while True:
                if _h.startswith('좁게'):
                    pick_tight = True; _h = _h[len('좁게'):].strip(); continue
                if _h.startswith('까닭펼침'):
                    pick_open = True; _h = _h[len('까닭펼침'):].strip(); continue
                if _h.startswith('넘김'):
                    pick_swipe = True; _h = _h[len('넘김'):].strip(); continue
                # 2026-11-18 사회 9-1~2 «의견» — 정답 없는 공감/비공감 카드(천대현 검토판 «앞에는 누구인지, 뒤집으면 사례, 앞 표지에서 공감/비공감, 고르면 교사용 교과서 보충»).
                #   줄 = 이름 | 앞면(누구) | 뒷면(그 사람의 말) | 첫째 단추 쪽 예시 | 둘째 단추 쪽 예시 | 그림(«캡션 > 파일»이면 사진 위 한 줄)
                if _h.startswith('의견'):
                    pick_opinion = True; _h = _h[len('의견'):].strip(); continue
                break
            pick_q = _h
            pick_rows = []
            continue
        if in_pick:
            if stripped == ':::' and pick_opinion:
                # 의견 카드는 .ws-pick이 아니라 .ws-opin — 고르기 점수(pickscore.js)·정답 공개 코드와 따로 간다. 입력칸 0(data-id 불변).
                #   CSS·JS는 ws_design/opinion.*를 _apply_look이 이 블록을 쓴 판에만 붙인다(안 쓴 차시 출력 그대로).
                assert len(pick_opts) == 2, f'❌ 의견 카드는 단추 둘 — {pick_opts}'
                oid = f'op{len(html_parts)}'
                _lab = {'공감': '👍 공감', '비공감': '👎 비공감'}
                cards = ''
                for i, (nm, who, said, ex0, ex1, img) in enumerate(pick_rows):
                    assert said and ex0 and ex1, f'❌ 의견 카드 줄 = 이름 | 누구 | 그 사람의 말 | 예시 | 예시 | 그림 — {nm}'
                    _alt = re.sub(r'<[^>]+>', '', inline(nm))
                    # 뒷면 말 속 빈칸 답 가리기 — «{⑧:농약}»이면 그 낱말 대신 «⑧»을 두고, ⑧을 맞게 채우면 opinion.js가 드러낸다
                    #   (2026-11-18 메인 검증 🟡: 카드가 ⑧ 바로 아래라 먼저 뒤집으면 답이 보인다). 낱말은 HTML에 싣지 않는다 — 입력칸 data-answer에서 읽는다.
                    _said = re.sub(r'\{([①-⑳])\s*:\s*[^}]+\}',
                                   lambda m: f'<span class="op-mask" data-b="{ord(m.group(1)) - 0x245F}" title="{m.group(1)}을 맞게 채우면 보여">{m.group(1)}</span>',
                                   inline(said))
                    _cap, _, _f = img.rpartition('>') if '>' in img else ('', '', img)
                    _cap, _f = _cap.strip(), _f.strip()
                    # 🔴 넘김 줄 안 그림은 lazy 금지 — 화면 밖 카드는 넘겨도 빈 칸이 뜬다
                    win = (f'<span class="op-win"><img src="images/{_f}" alt="{_alt}">'
                           + (f'<span class="op-cap">{inline(_cap)}</span>' if _cap else '')
                           + '<span class="op-stamp" hidden></span></span>') if _f else '<span class="op-stamp" hidden></span>'
                    btns = ''.join(f'<button type="button" class="op-b" data-v="{o}" aria-pressed="false" disabled>{_lab.get(o, o)}</button>' for o in pick_opts)
                    exs = ''.join(f'<p data-v="{o}"><b>{_lab.get(o, o)}</b> {inline(t)}</p>' for o, t in zip(pick_opts, (ex0, ex1)))
                    cards += (
                      f'<div class="op-card{"" if _f else " op-noimg"}" data-i="{i}">'
                      f'<div class="op-flip" role="button" tabindex="0" aria-label="{_alt} 카드 — 눌러서 뒤집기">'
                      f'<div class="op-inner"><div class="op-face op-front">{win}'
                      f'<div class="op-name">{inline(nm)}</div><div class="op-who">{inline(who)}</div>'
                      f'<div class="op-hint">↻ 눌러서 뒤집기</div></div>'
                      f'<div class="op-face op-back"><div class="op-said">{_said}</div>'
                      f'<div class="op-by">— {inline(nm)} ({inline(who)})</div><div class="op-hint">↻ 눌러서 앞면</div></div></div></div>'
                      f'<div class="op-btns">{btns}</div><div class="op-note">먼저 카드를 눌러 이 사람의 말을 읽자</div>'
                      f'<div class="op-more" hidden><div class="op-more-h">📘 선생님용 교과서의 예시 댓글</div>{exs}</div></div>')
                html_parts.append(
                  f'<div class="ws-opin" id="{oid}"><div class="op-head"><span>{inline(pick_q)}</span>'
                  f'<b class="op-count">0 / {len(pick_rows)}</b></div>'
                  f'<div class="op-grid op-swipe">{cards}</div>'
                  '<div class="op-nav"><button type="button" class="op-prev" aria-label="이전 카드">◀</button>'
                  f'<span class="op-pos">1 / {len(pick_rows)}</span>'
                  '<button type="button" class="op-next" aria-label="다음 카드">▶</button></div>'
                  '<div class="op-result" hidden></div></div>')
                in_pick = False
                pick_rows = []
                continue
            if stripped == ':::':
                pid = f'pk{len(html_parts)}'
                cards = ''
                _face = {'웃음': '😀 웃는다', '울음': '😢 운다'}
                for i, (nm, sit, ans, why, img, photo) in enumerate(pick_rows):
                    assert ans in pick_opts, f'❌ 정답 "{ans}"가 옵션 {pick_opts}에 없다 — {nm}'
                    btns = ''.join(
                        f'<button type="button" class="pk-b" data-v="{o}">'
                        f'{_face.get(o, o) if pick_mood else o}</button>' for o in pick_opts)
                    # 확장자가 붙어 있으면 images/ 바로 아래, 아니면 옛 people 규약 유지
                    _src = f'images/{img}' if '.' in img else f'images/people/{img}.png'
                    # 🔴 래퍼는 카드형일 때만 — 옛 인물선택 차시(5-5 등)의 출력이
                    #    글자 하나까지 같아야 "재발행해도 안전"이 성립한다.
                    if not img:
                        im = ''
                    elif pick_gold:
                        _alt = re.sub(r'<[^>]+>', '', inline(nm))
                        # 🔴 넘김 카드는 lazy 금지 — 화면 밖 카드는 넘겨도 빈 칸이 뜬다(:::낱말카드와 같은 함정)
                        _ld = '' if pick_swipe else ' loading="lazy"'
                        if photo:
                            # 2026-10-12 사회 7-3(천대현 «뒤집으면 관련 사진이 뜨도록») — 다 고르면 지도가 뒤집혀 사진이 된다.
                            #   고르기 전에는 지도만(어디서 어디로 — 판단의 단서), 사진은 답 확인 뒤의 보상. 창을 누르면 지도↔사진.
                            _pcap, _, _pf = photo.rpartition('>') if '>' in photo else ('', '', photo)
                            _pcap = _pcap.strip(); _pf = _pf.strip()
                            im = (f'<span class="pk-win pk-has-photo"><img class="pk-map" src="{_src}" alt="{_alt} 지도"{_ld}>'
                                  f'<img class="pk-photo" src="images/{_pf}" alt="{re.sub(r"<[^>]+>", "", inline(_pcap)) or _alt}" hidden{_ld}>'
                                  f'<span class="pk-wtag" hidden>📷 {inline(_pcap) or "사진"}<i>누르면 지도</i></span></span>')
                        else:
                            im = f'<span class="pk-win"><img src="{_src}" alt="{_alt}"{_ld}></span>'
                    else:
                        im = f'<img src="{_src}" alt="" loading="lazy">' 
                    cards += (
                      f'<div class="pk-card{"" if img else " pk-noimg"}" data-i="{i}" data-ans="{ans}">'
                      f'{im}<div class="pk-name">{inline(nm)}</div>'
                      f'<div class="pk-sit">{inline(sit)}</div>'
                      f'<div class="pk-btns{"" if len(pick_opts) < 3 or pick_tight else " pk-btns-col"}">{btns}</div>'
                      f'<div class="pk-why" hidden>{inline(why)}</div></div>')
                _swjs = (
                  'var g=w.querySelector(".pk-swipe");if(g){var pos=w.querySelector(".pk-pos");'
                  'function at(){var k=0,d=1e9;cs.forEach(function(c,i){var v=Math.abs(c.offsetLeft-g.offsetLeft-g.scrollLeft);if(v<d){d=v;k=i}});return k}'
                  'function go(k){k=Math.max(0,Math.min(N-1,k));g.scrollTo({left:cs[k].offsetLeft-g.offsetLeft,behavior:"smooth"})}'
                  'g.addEventListener("scroll",function(){pos.textContent=(at()+1)+" / "+N},{passive:true});'
                  'w.querySelector(".pk-prev").onclick=function(){go(at()-1)};w.querySelector(".pk-next").onclick=function(){go(at()+1)};}'
                )
                _has_photo = any(r[5] for r in pick_rows)
                _flipjs = (
                  'cs.forEach(function(c){var p=c.querySelector(".pk-photo");if(!p)return;var m=c.querySelector(".pk-map"),t=c.querySelector(".pk-wtag"),x=c.querySelector(".pk-win");'
                  'x.classList.add("pk-flipping");setTimeout(function(){m.hidden=true;p.hidden=false;t.hidden=false;},230);setTimeout(function(){x.classList.remove("pk-flipping")},480);'
                  'x.addEventListener("click",function(e){e.stopPropagation();x.classList.add("pk-flipping");setTimeout(function(){var ph=!p.hidden;p.hidden=ph;m.hidden=!ph;t.querySelector("i").textContent=ph?"누르면 사진":"누르면 지도";},230);setTimeout(function(){x.classList.remove("pk-flipping")},480);});});'
                )
                if pick_tight:   # «좁게» CSS는 이 블록을 쓴 차시에만 싣는다 — 다른 차시 출력은 글자 하나까지 그대로
                    html_parts.append('<style>' + PICK_TIGHT_CSS + '</style>')
                html_parts.append(
                  f'<div class="ws-pick" id="{pid}">'
                  f'<div class="pk-head"><span>{inline(pick_q)}</span>'
                  f'<b class="pk-count">0 / {len(pick_rows)}</b></div>'
                  f'<div class="pk-grid{" pk-gold" if pick_gold else ""}{" pk-swipe" if pick_swipe else ""}{" pk-tight" if pick_tight else ""}">{cards}</div>'
                  + ('<div class="pk-nav"><button type="button" class="pk-prev" aria-label="이전 카드">◀</button>'
                     f'<span class="pk-pos">1 / {len(pick_rows)}</span>'
                     '<button type="button" class="pk-next" aria-label="다음 카드">▶</button></div>' if pick_swipe else '')
                  + 
                  f'<div class="pk-result" hidden></div></div>'
                  f'<script>(function(){{var w=document.getElementById("{pid}");'
                  f'var cs=[].slice.call(w.querySelectorAll(".pk-card")),N=cs.length;'
                  f'var OPTS={json.dumps(pick_opts, ensure_ascii=False)},MOOD={"true" if pick_mood else "false"},OPEN={"true" if pick_open else "false"};'
                  'function done(){return cs.filter(function(c){return c.dataset.pick}).length}'
                  'function reveal(){var ok=0;cs.forEach(function(c){'
                  'var right=c.dataset.pick===c.dataset.ans;if(right)ok++;'
                  'c.classList.add(right?"pk-ok":"pk-no");'
                  # 틀렸으면 실제 정답의 기분으로 뒤집는다 — 표정이 바뀌는 것이 곧 피드백이다
                  'if(!right&&MOOD){c.classList.remove("pk-happy","pk-sad");'
                  'c.classList.add(c.dataset.ans==="웃음"?"pk-happy":"pk-sad");}'
                  'if(!right||OPEN)c.querySelector(".pk-why").hidden=false;'
                  # 2026-10-06 메인 판단(사회 7-1 서부 유럽): 맞힌 카드는 까닭을 볼 길이 없었다 — 다 고른 뒤 카드를 누르면 열린다(기본은 닫힘)
                  'if(right&&!OPEN&&!c.dataset.tap){c.dataset.tap=1;c.classList.add("pk-tap");c.addEventListener("click",function(e){'
                  'if(e.target.closest&&e.target.closest(".pk-b"))return;var y=c.querySelector(".pk-why");y.hidden=!y.hidden;});}});'
                  + (_flipjs if _has_photo else '') +
                  'var r=w.querySelector(".pk-result");r.hidden=false;'
                  'r.innerHTML="<b>"+ok+" / "+N+"</b> 맞혔어. "+(OPEN?"모든 카드의 이유가 펼쳐졌어 — 틀린 카드부터 보자.":"틀린 카드는 이유가 먼저 펼쳐졌어 — 거기부터 보자. 맞힌 카드도 누르면 이유가 열려.")+"'
                  '<div class=\'pk-sum\'>"+OPTS.map(function(o,oi){'
                  'var head=MOOD?(o==="웃음"?"웃는 사람":"우는 사람"):o;'
                  'var cls=MOOD?(o==="웃음"?"pk-up":"pk-down"):("pk-c"+oi);'
                  'return "<div class=\'pk-col "+cls+"\'><b>"+head+"</b>"'
                  '+cs.filter(function(c){return c.dataset.ans===o}).map(function(c){'
                  'return "<span>"+c.querySelector(".pk-name").textContent+"</span>"}).join("")'
                  '+"</div>"}).join("")'
                  '+"</div>";r.scrollIntoView({block:"nearest",behavior:"smooth"});}'
                  'cs.forEach(function(c){c.querySelectorAll(".pk-b").forEach(function(b){'
                  'b.addEventListener("click",function(){if(w.classList.contains("pk-done"))return;'
                  'c.dataset.pick=b.dataset.v;c.classList.add("pk-set");'
                  # 🙂 기분 상태 — 고른 순간 카드가 웃거나 운다 (2026-09-03 천대현)
                  'if(MOOD){c.classList.remove("pk-happy","pk-sad");'
                  'c.classList.add(b.dataset.v==="웃음"?"pk-happy":"pk-sad");}'
                  'c.querySelectorAll(".pk-b").forEach(function(x){x.classList.toggle("on",x===b)});'
                  'w.querySelector(".pk-count").textContent=done()+" / "+N;'
                  'if(done()===N){w.classList.add("pk-done");reveal();}'
                  + ('else{var nx=cs.filter(function(c){return !c.dataset.pick})[0];var g=w.querySelector(".pk-swipe");if(g&&nx)setTimeout(function(){g.scrollTo({left:nx.offsetLeft-g.offsetLeft,behavior:"smooth"})},350);}' if pick_swipe else '')
                  + '});});});'
                  + (_swjs if pick_swipe else '') +
                  '})();</script>')
                in_pick = False
                pick_rows = []
            elif stripped and '|' in stripped:
                parts = [x.strip() for x in stripped.split('|')]
                while len(parts) < 6: parts.append('')
                pick_rows.append(tuple(parts[:6]))
            continue

        # ⚖️ 움직이는 시소 (:::시소) — 2026-09-03 천대현 "표의 시소를 움직이게 할 수 있나?"
        #   정지 도식은 '환율↑이면 원화 가치↓'를 *보여만* 준다. 학생이 직접 밀어 보면
        #   둘이 같이 올라가는 일이 없다는 것을 손으로 확인한다.
        #   🔴 원화 가치를 '%'로 쓰지 않는다(2026-09-03 천대현 지적) — 기준(1,100원=100%)이
        #   화면에 없어 무엇 대비인지 알 수 없고, 기준을 달러 쪽으로 바꾸면 값이 달라진다
        #   (달러 9.1% 하락 vs 원화 10% 상승). 교과서도 %로 재지 않는다.
        #   대신 '1,000원으로 살 수 있는 달러'로 쓴다 — 그게 돈의 가치의 정의이고 기준이 문구에 있다.
        #   2026-12-24 ':::시소 결론숨김' (opt-in) — 움직이기 전에 «환율이 오를수록 줄어든다»가 답을 말하지 않게 그 문장을 뺀다. 안 쓰면 출력 그대로.
        if stripped in (':::시소', ':::시소 결론숨김'):
            sid = f'ss{len(html_parts)}'
            _ss_end = '' if stripped.endswith('결론숨김') else ' 환율이 오를수록 줄어든다.'
            html_parts.append(f'''<div class="ws-seesaw" id="{sid}">
  <div class="ws-seesaw-head">환율을 직접 움직여 보자 — 둘이 같이 올라가는 일이 있는지</div>
  <input class="ws-seesaw-range" type="range" min="1000" max="1500" step="10" value="1100"
         aria-label="환율 조절">
  <div class="ws-seesaw-stage">
    <div class="ws-seesaw-beam"></div>
    <div class="ws-seesaw-pivot"></div>
    <div class="ws-seesaw-chip ws-l"><b>환율</b><span class="v">1,100원</span></div>
    <div class="ws-seesaw-chip ws-r"><b>1,000원으로</b><span class="v">$0.91</span></div>
  </div>
  <div class="ws-seesaw-note">원화 가치 = <b>1,000원으로 살 수 있는 달러</b>.{_ss_end}</div>
  <div class="ws-seesaw-out">100달러짜리 굿즈 = <b>110,000원</b></div>
</div>
<script>(function(){{
  var w=document.getElementById('{sid}');
  var r=w.querySelector('.ws-seesaw-range'), beam=w.querySelector('.ws-seesaw-beam');
  var L=w.querySelector('.ws-l'), R=w.querySelector('.ws-r'), out=w.querySelector('.ws-seesaw-out');
  function draw(){{
    var fx=+r.value;
    // 🔴 회전 중심은 슬라이더 한가운데(1,250)가 아니라 **기준 환율 1,100원**이다 (2026-09-03 천대현).
    //   전엔 1,250을 수평으로 잡아 기본값에서부터 -5.4°로 기울어 있었다. 기준은 교과서 값이어야 한다.
    var deg=Math.max(-9,Math.min(9,(fx-1100)/400*9));
    var half=beam.offsetWidth/2;                   // 폰 분기(300px)에서도 끝점이 맞도록 실측
    var dy=-Math.sin(deg*Math.PI/180)*half;        // 왼쪽(환율) 끝의 세로 변위
    beam.style.transform='rotate('+deg+'deg)';
    // 칩 아래끝을 빔 끝에 얹는다 — 높이에 안 기대도록 calc(-100%)로 잡는다
    L.style.transform='translateY(calc(-100% - 8px + '+dy+'px))';
    R.style.transform='translateY(calc(-100% - 8px + '+(-dy)+'px))';
    L.querySelector('.v').textContent=fx.toLocaleString()+'원';
    R.querySelector('.v').textContent='$'+(1000/fx).toFixed(2);   // 원화 가치 = 1,000원으로 살 수 있는 달러
    L.classList.toggle('up',deg>0.5); R.classList.toggle('up',deg<-0.5);
    out.innerHTML='100달러짜리 굿즈 = <b>'+(fx*100).toLocaleString()+'원</b>';
  }}
  r.addEventListener('input',draw); draw();
}})();</script>''')
            continue

        # 🕰 연표 시소 (:::연표시소 <머리말>  /  <라벨> | <기울기> | <왼쪽> | <오른쪽> | <설명>)
        #   2026-09-09. 정지 도식(3-3-2_232년역전.webp)을 대체한다. 그 그림은
        #   (a) 폰 배율 0.266에서 연도 글자가 4.8px라 안 읽히고(-0.83 Images of Text)
        #   (b) 좌우 칩이 '교황권/왕권' 한 낱말이라 그 차시의 줄거리인 **상대의 교체**를 지웠으며
        #   (c) 교과서 밖 단정 두 개("왕의 힘은 땅·군대·돈에서" / "한때 셋")가 글자로 구워져 있었다.
        #   ⚠️ :::시소(환율)와 클래스를 공유하지 않는다 — 그쪽은 좌=빨강/우=파랑과 초록 결과 상자가
        #      하드코딩이라 재사용하면 환율 색이 딸려 온다. 기하(half/dy) 식만 같다.
        #   ⚠️ 이산 사건이라 슬라이더가 아니라 버튼이다. 슬라이더는 '사이 값'을 약속하는데
        #      1200년쯤의 중간 기울기는 교과서에 없는 사실이다.
        #   ⚠️ 입력칸을 만들지 않는다 → act 인덱스 불변(-0.81).
        #   ⚠️ 형제 파서의 선행 파이프 함정: .strip('|') 로 첫 필드 밀림을 막는다.
        if stripped.startswith(':::연표시소'):
            in_tl = True
            tl_head = stripped[len(':::연표시소'):].strip()
            tl_spr = ('', '')
            # [왼쪽 스프라이트 | 오른쪽 스프라이트] 접두 옵션 — :::낱말카드 와 같은 규약
            if tl_head.startswith('[') and ']' in tl_head:
                _in = tl_head[1:tl_head.index(']')]
                _pp = [x.strip() for x in _in.split('|')]
                tl_spr = (_pp[0] if _pp else '', _pp[1] if len(_pp) > 1 else '')
                tl_head = tl_head[tl_head.index(']') + 1:].strip()
            tl_rows = []
            continue
        if in_tl:
            if stripped != ':::':
                if stripped:
                    tl_rows.append(stripped)
                continue
            rows = []
            for _r in tl_rows:
                _p = [x.strip() for x in _r.strip().strip('|').split('|')]
                while len(_p) < 5:
                    _p.append('')
                _lab, _deg, _ln, _rn, _say = _p[:5]
                _l0, _, _l1 = _ln.partition('/')
                _r0, _, _r1 = _rn.partition('/')
                try:
                    _d = float(_deg)
                except ValueError:
                    _d = 0.0
                rows.append({'lab': _lab, 'deg': _d,
                             'l0': _l0.strip(), 'l1': _l1.strip(),
                             'r0': _r0.strip(), 'r1': _r1.strip(), 'say': _say})
            if rows:
                tid = f'tl{len(html_parts)}'
                btns = ''.join(
                    f'<button type="button" role="tab" class="tl-tab" data-i="{i}" '
                    f'aria-selected="{"true" if i == 0 else "false"}">{inline(r["lab"])}</button>'
                    for i, r in enumerate(rows))
                # 인쇄용 표 셋째 칸 = 바뀌는 쪽. 2026-11-14 사회 지적: 머리글이 «교황의 상대»(3-3-2)로 박혀 있었다.
                #   왼쪽이 늘 같으면 «<왼쪽>의 상대»에 오른쪽(3-3-2 출력 그대로) · 오른쪽이 늘 같으면 «<오른쪽>의 상대»에 왼쪽 · 둘 다 바뀌면 «맞선 두 쪽».
                _l0s = {r['l0'] for r in rows}; _r0s = {r['r0'] for r in rows}
                if len(_l0s) == 1:
                    _tl_h3 = '%s의 상대' % next(iter(_l0s)); _tl_c3 = lambda r: r['r0'] + (' · ' + r['r1'] if r['r1'] else '')
                elif len(_r0s) == 1:
                    _tl_h3 = '%s의 상대' % next(iter(_r0s)); _tl_c3 = lambda r: r['l0'] + (' · ' + r['l1'] if r['l1'] else '')
                else:
                    _tl_h3 = '맞선 두 쪽'; _tl_c3 = lambda r: r['l0'] + ' ↔ ' + r['r0']
                prow = ''.join(
                    '<tr><td>{}</td><td>{}</td><td>{}</td><td>{}</td></tr>'.format(
                        inline(r['lab']),
                        inline(r['l0'] if r['deg'] < 0 else (r['r0'] if r['deg'] > 0 else '―')),
                        inline(_tl_c3(r)),
                        inline(r['say'])) for r in rows)
                _sl = f'<img class="tl-spr" src="{tl_spr[0]}" alt="">' if tl_spr[0] else ''
                _sr = f'<img class="tl-spr" src="{tl_spr[1]}" alt="">' if tl_spr[1] else ''
                html_parts.append(
                    f'<div class="ws-tl" id="{tid}">'
                    f'<div class="ws-tl-head">{inline(tl_head)}</div>'
                    f'<div class="ws-tl-stage"><div class="ws-tl-beam"></div>'
                    f'<div class="ws-tl-pivot"></div><div class="ws-tl-base"></div>'
                    f'<div class="ws-tl-chip tl-l"><span class="rope"></span>'
                    f'<span class="box">{_sl}<b></b><span class="s"></span></span>'
                    f'<span class="win">▲ 우세</span></div>'
                    f'<div class="ws-tl-chip tl-r"><span class="rope"></span>'
                    f'<span class="box">{_sr}<b></b><span class="s"></span></span>'
                    f'<span class="win">▲ 우세</span></div></div>'
                    f'<div class="ws-tl-say"></div>'
                    f'<div class="ws-tl-tabs" role="tablist">{btns}</div>'
                    f'<table class="tl-print"><tr><td>시점</td><td>내려간 쪽</td>'
                    f'<td>{inline(_tl_h3)}</td><td>무슨 일이 있었나</td></tr>{prow}</table></div>'
                    f'<script>(function(){{'
                    f'var D={json.dumps(rows, ensure_ascii=False)};'
                    f'var w=document.getElementById("{tid}");'
                    'var beam=w.querySelector(".ws-tl-beam"),L=w.querySelector(".tl-l"),'
                    'R=w.querySelector(".tl-r"),'
                    'say=w.querySelector(".ws-tl-say");'
                    'var tabs=[].slice.call(w.querySelectorAll(".tl-tab"));'
                    'function draw(i){var d=D[i],deg=d.deg,half=beam.offsetWidth/2;'
                    'var dy=-Math.sin(deg*Math.PI/180)*half;'
                    'beam.style.transform="rotate("+deg+"deg)";'
                    'L.style.transform="translateY("+dy+"px)";'
                    'R.style.transform="translateY("+(-dy)+"px)";'
                    'L.querySelector("b").textContent=d.l0;L.querySelector(".s").textContent=d.l1;'
                    'R.querySelector("b").textContent=d.r0;R.querySelector(".s").textContent=d.r1;'
                    'L.classList.toggle("dn",deg<0);L.classList.toggle("up",deg>0);'
                    'R.classList.toggle("dn",deg>0);R.classList.toggle("up",deg<0);'
                    'L.querySelector(".win").style.visibility=(deg<-0.2?"visible":"hidden");'
                    'R.querySelector(".win").style.visibility=(deg>0.2?"visible":"hidden");'
                    'say.textContent=d.say;'
                    'tabs.forEach(function(b,j){b.setAttribute("aria-selected",j===i?"true":"false");});}'
                    'tabs.forEach(function(b,j){b.addEventListener("click",function(){draw(j);});});'
                    'w.addEventListener("keydown",function(e){var i=0;'
                    'tabs.forEach(function(b,j){if(b.getAttribute("aria-selected")==="true")i=j;});'
                    'if(e.key==="ArrowRight"&&i<tabs.length-1){draw(i+1);tabs[i+1].focus();}'
                    'if(e.key==="ArrowLeft"&&i>0){draw(i-1);tabs[i-1].focus();}});'
                    'draw(0);})();</script>')
            in_tl = False
            tl_rows = []
            continue

        # 📈 움직이는 선그래프 (:::그래프 제목 ... :::) — 2026-09-28 천대현
        #   "교사용 교과서 그래프를 동적으로 변환해서 학습지에" — 3-3-4 「우리 해 보자」 자료 1.
        #   교과서 그래프를 스캔해 싣지 않고(-0.84 저작권·공개 URL) 값을 읽어 다시 그린다.
        #   슬라이더를 움직이면 두 선이 그 연대까지 그려지고, 그때의 값이 글자로 읽힌다.
        #   문법:  x | 1250 | 1260 | …
        #          선 | 이름 | 단위 | 최소~최대 | 색 | 값 | 값 | …      (2개까지 · 첫째=왼쪽 축 · 둘째=오른쪽 축)
        #          띠 | 이름 | 시작 x | 끝 x                             (선택 · 음영 구간)
        #          출처 | 글                                             (선택)
        #          기준 | 값 | 이름                                      (선택 · 가로 점선 · 첫째 선의 축 기준)
        #   선이 셋 이상이어도 된다 — 모든 선의 단위·범위가 같으면 눈금을 왼쪽에 한 번만 그린다(2026-11-09 사회 8-5~6 나라 넷 도시화율).
        #   ⚠️ 입력칸을 만들지 않는다 — range 는 .blank-input 이 아니라 수합·저장에 안 잡힌다(act 불변).
        #   ⚠️ 자동 재생하지 않는다(WCAG 2.2.2) · 인쇄 직전 전체를 그린다(beforeprint).
        if stripped.startswith(':::그래프'):
            in_gr = True
            gr_head = stripped[len(':::그래프'):].strip()
            gr_rows = []
            continue
        if in_gr:
            if stripped != ':::':
                if stripped:
                    gr_rows.append([x.strip() for x in stripped.strip().strip('|').split('|')])
                continue
            _xs = []; _ser = []; _band = None; _src = ''; _dec = None; _yr = False; _prop = False; _refs = []; _pts = []; _snds = []
            for _r in gr_rows:
                if _r[0] == 'x':
                    _xs = _r[1:]
                elif _r[0] == '선' and len(_r) >= 6:
                    _lo, _, _hi = _r[3].partition('~')
                    try:
                        _vals = [v for v in _r[5:] if v != '']
                        _ser.append({'name': _r[1], 'unit': _r[2], 'lo': float(_lo), 'hi': float(_hi),
                                     'col': _r[4], 'v': [float(v) for v in _vals],
                                     'd': 1 if any('.' in v for v in _vals) else 0})
                    except ValueError:
                        pass
                elif _r[0] == '띠' and len(_r) >= 4:
                    _band = {'name': _r[1], 'a': _r[2], 'b': _r[3]}
                elif _r[0] == '출처' and len(_r) >= 2:
                    _src = '|'.join(_r[1:])
                elif _r[0] == '기준' and len(_r) >= 2:
                    try:
                        _refs.append({'v': float(_r[1]), 'name': '|'.join(_r[2:]).strip()})   # 2026-11-09 사회 8-5~6: 종착 단계 약 80% 가로선
                    except ValueError:
                        pass
                elif _r[0] == '간격' and len(_r) >= 2 and _r[1] == '실제':
                    _prop = True   # 2026-10-28 역사 4-3-2: 조사 연도가 고르지 않은 인구 추정(1518·1532·1548…) — 칸을 같은 간격으로 두면 감소 속도가 틀려 보인다. 이 줄이 있으면 x를 연도 비례로 놓는다
                elif _r[0] == '조사 연도':
                    _yr = True   # 2026-10-15 사회 7-3: 10년마다 한 조사(총조사)를 «1990년대»로 읽던 것 — 이 줄이 있으면 늘 «1990년»
                elif _r[0] == '소수' and len(_r) >= 2 and _r[1].strip().isdigit():
                    _dec = int(_r[1])   # 2026-10-04 사회 7-7: 0.72명이 0.7로 보이던 것 — 표시 소수 자릿수를 정한다(없으면 종전대로 0 또는 1)
                elif _r[0] == '점' and len(_r) >= 4:
                    # 2026-11-12 사회 8-5~6(천대현 «교과서 스스로 탐구의 2014년 75%를 그래프에 점으로»):
                    #   점 | 선 이름 | x | 값 | 범례 이름 | 막대 글   — 그 선의 축에 속 빈 동그라미. 선이 그 해를 지나야 보이고,
                    #   막대가 그 해 다음 칸(x ≥ 점 x인 첫 칸)에 오면 막대 글이 아래 읽기 칸에 붙는다. 줄이 없으면 출력 불변.
                    try:
                        _pts.append({'n': _r[1], 'x': float(_r[2]), 'v': float(_r[3]),
                                     'leg': _r[4] if len(_r) > 4 else '', 'r': inline('|'.join(_r[5:]).strip())})
                    except ValueError:
                        pass
                elif _r[0] == '소리' and len(_r) >= 5:
                    # 2026-11-17 사회 9-1~2(천대현 검토판 댓글 «바나나가 2024년 고점을 찍었을 때 위치에서 바나나 영어 음성을 재생»):
                    #   소리 | 선 이름 | x | 값 | images/….mp3 | 이름표   — 그 점 위에 «🔊 이름표» 단추. 선이 그 해를 지나야 보이고,
                    #   누르면(또는 Enter) 소리를 처음부터 한 번 낸다. 스스로 재생하지 않는다. 인쇄에는 안 나온다. 줄이 없으면 출력 불변.
                    try:
                        _snds.append({'n': _r[1], 'x': float(_r[2]), 'v': float(_r[3]), 'src': _r[4],
                                      'lab': '|'.join(_r[5:]).strip() or '듣기'})
                    except ValueError:
                        pass
            if _dec is not None:
                for _sr in _ser: _sr['d'] = _dec
            _names = [x['name'] for x in _ser]
            _pts = [dict(p, s=_names.index(p['n'])) for p in _pts if p['n'] in _names]
            _snds = [dict(p, s=_names.index(p['n'])) for p in _snds if p['n'] in _names]
            if _xs and _ser:
                gid = f'gr{len(html_parts)}'
                _leg = ''.join(f'<span class="gr-key"><i style="background:{x["col"]}"></i>{inline(x["name"])}</span>'
                               for x in _ser)
                if _band:
                    _leg += f'<span class="gr-key"><i class="gr-band-key"></i>{inline(_band["name"])}</span>'
                for _lg in dict.fromkeys(p['leg'] for p in _pts if p['leg']):
                    _leg += (f'<span class="gr-key"><i style="background:#fff;border:2.5px solid #6b7280;border-radius:50%;'
                             f'width:11px;height:11px;box-sizing:border-box"></i>{inline(_lg)}</span>')
                _alt = ' · '.join(f'{x["name"]}({x["unit"]})' for x in _ser)
                _one = len(_ser) > 1 and all((x['lo'], x['hi'], x['unit']) == (_ser[0]['lo'], _ser[0]['hi'], _ser[0]['unit']) for x in _ser)
                _D = {'x': _xs, 's': _ser, 'band': _band, 'yr': _yr, 'prop': _prop, 'one': _one, 'ref': _refs}
                if _pts:
                    _D['pt'] = [{'s': p['s'], 'x': p['x'], 'v': p['v'], 'r': p['r']} for p in _pts]
                # 점 줄이 있을 때만 끼우는 조각 — 없으면 아래 스크립트 글자가 종전과 같다(발행본 재생성 diff 0)
                _PT_DEF = ('function XV(x){if(D.prop)return L+(R-L)*(x-+D.x[0])/(+D.x[n-1]-+D.x[0]);'
                           'for(var j=0;j<n-1;j++){var a=+D.x[j],b=+D.x[j+1];if(x>=a&&x<=b)return X(j)+(X(j+1)-X(j))*(x-a)/(b-a);}return x<+D.x[0]?L:R;}'
                           # 거의 같은 자리(12 이내)의 점은 뒤 점을 크게 해 겹동그라미로 — 큰 것부터 그려 작은 것이 위에 온다(8-5~6 독일 74.3·말레이시아 75)
                           'var pp=D.pt.map(function(p){return {x:XV(p.x),y:Y(D.s[p.s],p.v)};});'
                           'var prd=pp.map(function(a,k){var c=0;for(var j=0;j<k;j++){if(Math.abs(a.x-pp[j].x)<12&&Math.abs(a.y-pp[j].y)<12)c++;}return 7+5*c;});'
                           'var pe=[];D.pt.map(function(p,k){return k;}).sort(function(a,b){return prd[b]-prd[a];}).forEach(function(k){var s=D.s[D.pt[k].s];'
                           'pe[k]=el("circle",{cx:pp[k].x,cy:pp[k].y,r:prd[k],fill:"#fff","fill-opacity":0.9,stroke:s.col,"stroke-width":3,"class":"gr-pt"});});') if _pts else ''
                _PT_DRAW = ('var xi=+D.x[i];D.pt.forEach(function(p,k){pe[k].style.display=xi>=p.x?"":"none";});'
                            'var nx=D.pt.filter(function(p){for(var j=0;j<n;j++){if(+D.x[j]>=p.x)return j===i;}return false;});'
                            'if(nx.length)rd.innerHTML+="<br>"+nx.map(function(p){return p.r;}).join(" · ");') if _pts else ''
                # 소리 줄이 있을 때만 끼우는 조각(2026-11-17) — 없으면 스크립트·CSS 글자가 종전과 같다
                if _snds:
                    _D['snd'] = [{'s': p['s'], 'x': p['x'], 'v': p['v'], 'src': p['src'], 'lab': p['lab']} for p in _snds]
                _SND_DEF = ('function XS(x){if(D.prop)return L+(R-L)*(x-+D.x[0])/(+D.x[n-1]-+D.x[0]);'
                            'for(var j=0;j<n-1;j++){var a=+D.x[j],b=+D.x[j+1];if(x>=a&&x<=b)return X(j)+(X(j+1)-X(j))*(x-a)/(b-a);}return x<+D.x[0]?L:R;}'
                            'var se=D.snd.map(function(p){var s=D.s[p.s],cx=XS(p.x),cy=Y(s,p.v),au=null;'
                            'var g=document.createElementNS(NS,"g");svg.appendChild(g);'
                            'g.setAttribute("class","gr-snd");g.setAttribute("tabindex","0");g.setAttribute("role","button");g.setAttribute("aria-label",p.lab+" 소리 듣기");'
                            'function ge(t,a,txt){var e=el(t,a,txt);g.appendChild(e);return e;}'
                            'var ln=ge("line",{x1:cx,x2:cx,y2:cy-9,stroke:s.col,"stroke-width":2,"stroke-dasharray":"3 3"}),'
                            'bx0=ge("rect",{rx:14,fill:"#fff",stroke:s.col,"class":"gr-snd-b"}),tx=ge("text",{"text-anchor":"middle","class":"gr-snd-t"},"🔊 "+p.lab);'
                            # 단추를 화면 픽셀로 같은 크기(글자 13px·높이 28px)로 — SVG가 폰 0.6배·노트북 1.6배로 줄고 늘어 9px·63px가 되던 것
                            'g.lay=function(){var sw=svg.getBoundingClientRect().width;if(!sw)return;var k=480/sw,h=28*k,fs=13*k,'
                            'bw=(26+p.lab.length*8.5)*k,bx=Math.min(Math.max(cx-bw/2,L),478-bw),by=Math.max(cy-h-14*k,2);'
                            'ln.setAttribute("y1",by+h);bx0.setAttribute("x",bx);bx0.setAttribute("y",by);bx0.setAttribute("width",bw);bx0.setAttribute("height",h);'
                            'bx0.setAttribute("rx",h/2);bx0.setAttribute("stroke-width",2*k);tx.setAttribute("x",bx+bw/2);tx.setAttribute("y",by+h*0.69);tx.style.fontSize=fs+"px";};'
                            'window.addEventListener("resize",g.lay);'
                            'function play(){if(!au)au=new Audio(p.src);try{au.currentTime=0;}catch(e){}var q=au.play();if(q&&q.catch)q.catch(function(){});}'
                            'g.addEventListener("click",play);'
                            'g.addEventListener("keydown",function(e){if(e.key==="Enter"||e.key===" "){e.preventDefault();play();}});'
                            'g.style.display="none";return g;});') if _snds else ''
                _SND_DRAW = ('var xs=+D.x[i];D.snd.forEach(function(p,k){var on=xs>=p.x;se[k].style.display=on?"":"none";if(on)se[k].lay();});') if _snds else ''
                _SND_CSS = ('<style>.ws-gr .gr-snd{cursor:pointer}.ws-gr .gr-snd-t{font-weight:700;fill:#1f2937}'
                            '.ws-gr .gr-snd:hover .gr-snd-b,.ws-gr .gr-snd:focus .gr-snd-b{fill:#fff7e0}'
                            '.ws-gr .gr-snd:focus{outline:none}@media print{.ws-gr .gr-snd{display:none!important}}</style>') if _snds else ''
                html_parts.append(_SND_CSS +
                    f'<div class="ws-gr" id="{gid}">'
                    f'<div class="ws-gr-head">{inline(gr_head)}</div>'
                    f'<svg class="ws-gr-svg" viewBox="0 0 480 300" role="img" aria-label="{gr_head} — {_alt}"></svg>'
                    f'<div class="ws-gr-legend">{_leg}</div>'
                    f'<div class="ws-gr-ctl"><button type="button" class="ws-gr-play" aria-label="처음부터 그려 보기">▶</button>'
                    f'<input type="range" class="ws-gr-range" min="0" max="{len(_xs)-1}" value="0" step="1" aria-label="연대 고르기">'
                    f'</div>'
                    f'<div class="ws-gr-read" aria-live="polite"></div>'
                    + (f'<div class="ws-gr-src">{inline(_src)}</div>' if _src else '') +
                    f'</div>'
                    f'<script>(function(){{'
                    f'var D={json.dumps(_D, ensure_ascii=False)};'
                    f'var w=document.getElementById("{gid}"),svg=w.querySelector("svg"),'
                    'rg=w.querySelector(".ws-gr-range"),rd=w.querySelector(".ws-gr-read"),pl=w.querySelector(".ws-gr-play");'
                    'var NS="http://www.w3.org/2000/svg",L=52,R=428,T=40,B=256,n=D.x.length;'
                    'function el(t,a,txt){var e=document.createElementNS(NS,t);for(var k in a)e.setAttribute(k,a[k]);if(txt!=null)e.textContent=txt;svg.appendChild(e);return e;}'
                    'function X(i){if(D.prop)return L+(R-L)*(+D.x[i]-+D.x[0])/(+D.x[n-1]-+D.x[0]);return L+(R-L)*i/(n-1);}'
                    'function Y(s,v){return B-(B-T)*(v-s.lo)/(s.hi-s.lo);}'
                    'function fmt(v,d){if(d==null)return (Math.round(v*10)/10).toString();var m=Math.pow(10,d);return (Math.round(v*m+1e-9)/m).toFixed(d);}'
                    'if(D.band){var a=D.x.indexOf(D.band.a),b=D.x.indexOf(D.band.b);'
                    'if(a>=0&&b>=0)el("rect",{x:X(a),y:T,width:X(b)-X(a),height:B-T,"class":"gr-band"});}'
                    'for(var g=0;g<=5;g++){var yy=B-(B-T)*g/5;el("line",{x1:L,x2:R,y1:yy,y2:yy,"class":"gr-grid"});'
                    'D.s.forEach(function(s,k){if(D.one&&k>0)return;var v=s.lo+(s.hi-s.lo)*g/5;'
                    'if(g===0&&k===0&&s.lo>0)return;'
                    'el("text",{x:k===0?L-8:R+8,y:yy+5,"text-anchor":k===0?"end":"start","class":"gr-tick",fill:D.one?"#4b5563":s.col},fmt(v));});}'
                    'D.s.forEach(function(s,k){if(D.one&&k>0)return;if(s.unit)el("text",{x:k===0?L-8:R+8,y:T-18,"text-anchor":k===0?"end":"start","class":"gr-unit",fill:D.one?"#4b5563":s.col},"("+s.unit+")");});'
                    '(D.ref||[]).forEach(function(r){var y=Y(D.s[0],r.v);el("line",{x1:L,x2:R,y1:y,y2:y,"class":"gr-ref"});'
                    'if(r.name)el("text",{x:L+6,y:y-8,"text-anchor":"start","class":"gr-ref-t"},r.name);});'
                    'var step=Math.max(1,Math.round((n-1)/4));'
                    'for(var i=0;i<n;i+=step){el("text",{x:X(i),y:B+26,"text-anchor":"middle","class":"gr-tick"},D.x[i]);}'
                    'el("line",{x1:L,x2:R,y1:B,y2:B,"class":"gr-axis"});'
                    'var cur=el("line",{x1:L,x2:L,y1:T,y2:B,"class":"gr-cur"});'
                    'var lines=D.s.map(function(s){return el("polyline",{fill:"none",stroke:s.col,"stroke-width":4,"stroke-linejoin":"round","stroke-linecap":"round",points:""});});'
                    'var dots=D.s.map(function(s){return el("circle",{r:6,fill:s.col,stroke:"#fff","stroke-width":2});});'
                    + _PT_DEF + _SND_DEF +
                    'function draw(i){i=+i;D.s.forEach(function(s,k){var p=[];for(var j=0;j<=i;j++)p.push(X(j)+","+Y(s,s.v[j]));'
                    'lines[k].setAttribute("points",p.join(" "));dots[k].setAttribute("cx",X(i));dots[k].setAttribute("cy",Y(s,s.v[i]));});'
                    'cur.setAttribute("x1",X(i));cur.setAttribute("x2",X(i));'
                    # 2026-10-06 «년대»는 10년 간격·끝자리 0일 때만 — 종전 «간격 ≤10»이라 5년·1년 간격에 «2024년대»·«1929년대»가 찍혔다(사회 7-6에서 발견) · x가 «YYYY.M»(연·월)이면 «YYYY년 M월»(역사 6-1-3 선거 그래프 제안)
                    'rd.innerHTML="<b>"+(/^[0-9]{4}[.][0-9]{1,2}$/.test(D.x[i])?String(D.x[i]).replace(/^([0-9]{4})[.]([0-9]{1,2})$/,"$1년 $2월"):D.x[i]+(!D.yr&&(+D.x[1]-+D.x[0])==10&&D.x.every(function(v){return +v%10==0;})?"년대":"년"))+"</b> — "+D.s.map(function(s){return s.name+" <b style=\\"color:"+s.col+"\\">"+fmt(s.v[i],s.d)+"</b> "+s.unit;}).join(" · ");'
                    + _PT_DRAW + _SND_DRAW +
                    'rg.value=i;}'
                    'rg.addEventListener("input",function(){draw(rg.value);});'
                    'var tm=null;pl.addEventListener("click",function(){if(tm){clearInterval(tm);tm=null;pl.textContent="▶";return;}'
                    'if(window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)").matches){draw(n-1);return;}'
                    'var i=0;draw(0);pl.textContent="■";tm=setInterval(function(){i++;draw(i);if(i>=n-1){clearInterval(tm);tm=null;pl.textContent="▶";}},260);});'
                    'window.addEventListener("beforeprint",function(){draw(n-1);});'
                    'draw(0);})();</script>')
            in_gr = False
            gr_rows = []
            continue

        # ➡️ 흐름도 (:::흐름 [가로] 머리말 ... :::) — 2026-11-14 천대현(역사 Ⅴ 묶음판 «핵심 흐름을 시각적으로»)
        #   교과서 문단에 눌린 원인 → 결과 사슬을 상자와 화살표로 편다. 글자는 HTML이라 폰에서도 줄지 않는다(-0.83).
        #   문법:  칸 | 제목 | 설명            ← 같은 줄에 칸을 여럿 두면 나란히(여러 까닭이 한 결과로 «모이는» 꼴)
        #          칸* | 제목 | 설명           ← 별표 = 강조 칸(결과·핵심)
        #          칸? | ② | 설명            ← 점선 칸 = 학생이 채울 빈칸 자리(번호로 가리킨다)
        #          함께 | 글                   ← 지금 줄의 머리표(«넷이 함께»). 칸이 둘 이상인 줄은 테두리로 한데 묶인다
        #          → | 화살표 글               ← 줄을 바꾼다. 화살표 글은 비워도 된다. 위아래 칸 수로 모임·갈라짐이 정해진다
        #          ↺ | 글                      ← 끝에 «되돌아온다» 한 줄(악순환)
        #          출처 | 글
        #   «가로»: 줄마다 칸이 하나일 때 넓은 화면에서 왼쪽 → 오른쪽으로 놓는다(폰은 위 → 아래). 폰에서 칸 넷 줄은 2×2, 셋 줄은 세 칸 그대로.
        #   ⚠️ 입력칸 0(act 불변) · 칸 글에 그 빈칸 답을 쓰지 않는다 — 번호(②)로 가리킨다 · CSS는 첫 블록에만 한 번(블록 없는 원고 출력 불변).
        if stripped.startswith(':::흐름'):
            in_flow = True; flow_rows = [[]]
            _fh = stripped[len(':::흐름'):].strip()
            flow_wide = _fh.startswith('가로')
            flow_head = _fh[2:].strip() if flow_wide else _fh
            flow_arrows = []; flow_src = ''; flow_lab = {}; flow_loop = ''
            continue
        if in_flow:
            if stripped == ':::':
                _rows = [r for r in flow_rows]
                assert _rows and all(_rows), '🔴 :::흐름 — 빈 줄(칸 없는 줄)이 있다: 화살표 뒤에 칸을 둘 것'
                if flow_wide:
                    assert all(len(r) == 1 for r in _rows), '🔴 :::흐름 가로 — 줄마다 칸이 하나여야 한다'
                def _box(t, d, star):
                    return ('<div class="wf-box%s">' % {True: ' wf-key', False: '', '?': ' wf-slot'}[star]
                            + '<b>%s</b>' % inline(t) + ('<span>%s</span>' % inline(d) if d else '') + '</div>')
                parts = []
                for i, r in enumerate(_rows):
                    if i:
                        _al = flow_arrows[i - 1]
                        parts.append('<div class="wf-arrow"><i aria-hidden="true"></i>'
                                     + ('<span>%s</span>' % inline(_al) if _al else '') + '</div>')
                    _lb = flow_lab.get(i, '')
                    parts.append('<div class="wf-row wf-n%d%s">%s%s</div>' % (
                        len(r), ' wf-grp' if (len(r) > 1 or _lb) else '',
                        ('<div class="wf-lab">%s</div>' % inline(_lb)) if _lb else '', ''.join(_box(*b) for b in r)))
                css = ''
                if not flow_css:
                    flow_css = True
                    css = ('<style>'
                           '.ws-flow{margin:18px 0 22px;padding:16px 16px 14px;border:1px solid #d9dfe7;border-radius:14px;background:#f7f9fc}'
                           '.ws-flow .wf-head{font-weight:700;font-size:.98em;margin:0 0 12px;color:#1f3550}'
                           '.ws-flow .wf-row{display:grid;gap:10px}'
                           '.ws-flow .wf-n2{grid-template-columns:1fr 1fr}.ws-flow .wf-n3{grid-template-columns:repeat(3,1fr)}'
                           '.ws-flow .wf-n4{grid-template-columns:repeat(4,1fr)}'
                           '.ws-flow .wf-box{background:#fff;border:1.5px solid #9fb3cc;border-radius:10px;padding:10px 12px;line-height:1.45;word-break:keep-all}'
                           '.ws-flow .wf-box b{display:block;font-size:.97em;color:#1f3550}'
                           '.ws-flow .wf-box span{display:block;margin-top:3px;font-size:.88em;color:#4a5566}'
                           '.ws-flow .wf-key{background:#1f3550;border-color:#1f3550}'
                           '.ws-flow .wf-key b{color:#fff}.ws-flow .wf-key span{color:#d6e1ef}'
                           '.ws-flow .wf-arrow{display:flex;align-items:center;justify-content:center;gap:8px;min-height:30px;margin:4px 0}'
                           '.ws-flow .wf-arrow i{width:0;height:0;border-left:9px solid transparent;border-right:9px solid transparent;border-top:12px solid #6f86a3}'
                           '.ws-flow .wf-arrow span{font-size:.86em;color:#3c5677;font-weight:600;word-break:keep-all}'
                           '.ws-flow .wf-src{margin-top:10px;font-size:.78em;color:#6b7480}'
                           '.ws-flow .wf-grp{border:1.5px dashed #b6c4d6;border-radius:12px;padding:8px;background:#eef3f9}'
                           '.ws-flow .wf-lab{grid-column:1/-1;font-size:.8em;font-weight:700;color:#3c5677;margin:-2px 0 0}'
                           '.ws-flow .wf-slot{border-style:dashed;border-color:#d08a2c;background:#fffaf0}'
                           '.ws-flow .wf-loop{margin-top:8px;font-size:.86em;font-weight:600;color:#8a4b1f;text-align:center}'
                           '@media (min-width:641px){'
                           '.ws-flow.wf-wide .wf-track{display:flex;align-items:stretch}'
                           '.ws-flow.wf-wide .wf-row{flex:1 1 0}'
                           '.ws-flow.wf-wide .wf-arrow{flex:0 0 auto;min-width:26px;max-width:92px;flex-direction:column;margin:0 4px;text-align:center}'
                           '.ws-flow.wf-wide .wf-arrow i{border-top:9px solid transparent;border-bottom:9px solid transparent;border-left:12px solid #6f86a3;border-right:0}}'
                           '@media (max-width:640px){.ws-flow{padding:10px 8px}.ws-flow .wf-n4{grid-template-columns:1fr 1fr}.ws-flow .wf-n3{gap:6px}'
                           '.ws-flow .wf-n3 .wf-box{padding:6px 5px}.ws-flow .wf-n3 .wf-box b{font-size:.9em}'
                           '.ws-flow .wf-box{padding:6px 8px}.ws-flow .wf-box span{font-size:.84em}.ws-flow .wf-arrow{min-height:20px;margin:2px 0}'
                           '.ws-flow .wf-arrow i{border-left-width:7px;border-right-width:7px;border-top-width:9px}.ws-flow .wf-arrow span{font-size:.8em}}'
                           '@media print{.ws-flow{break-inside:avoid}}'
                           '</style>')
                html_parts.append(css + '<div class="ws-flow%s">' % (' wf-wide' if flow_wide else '')
                                  + ('<div class="wf-head">%s</div>' % inline(flow_head) if flow_head else '')
                                  + '<div class="wf-track">' + ''.join(parts) + '</div>'
                                  + ('<div class="wf-loop">↺ %s</div>' % inline(flow_loop) if flow_loop else '')
                                  + ('<div class="wf-src">%s</div>' % inline(flow_src) if flow_src else '') + '</div>')
                in_flow = False; flow_rows = []
                continue
            _p = [x.strip() for x in stripped.strip('|').split('|')]
            if _p and _p[0] in ('칸', '칸*', '칸?'):
                while len(_p) < 3: _p.append('')
                flow_rows[-1].append((_p[1], _p[2], {'칸': False, '칸*': True, '칸?': '?'}[_p[0]]))
            elif _p and _p[0] == '함께':
                flow_lab[len(flow_rows) - 1] = '|'.join(_p[1:]).strip()
            elif _p and _p[0] == '↺':
                flow_loop = '|'.join(_p[1:]).strip()
            elif _p and _p[0] in ('→', '->'):
                flow_arrows.append(_p[1] if len(_p) > 1 else '')
                flow_rows.append([])
            elif _p and _p[0] == '출처':
                flow_src = '|'.join(_p[1:]).strip()
            continue

        # ⭕ 벤 다이어그램 (:::벤 머리말 ... :::) — 2026-11-14 천대현(역사 Ⅴ 묶음판 «표나 벤다이어그램으로»)
        #   두 원이 겹친 그림 위에 세 칸(왼쪽만 · 겹침 · 오른쪽만)을 HTML 글자로 얹는다. 폰에서도 세 칸이 나란하다.
        #   문법:  왼쪽 | 이름 | 한 줄 뜻(선택)      오른쪽 | 이름 | 한 줄 뜻(선택)
        #          왼쪽만 | 항목 [=> 누르면 열리는 설명]    겹침 | 항목 [=> 설명]    오른쪽만 | 항목 [=> 설명]
        #          겹침이름 | 둘 다(기본)              출처 | 글
        #   ⚠️ 겹친 칸에는 «정말 둘 다»인 것만 — 근거 없이 가운데에 몰지 않는다 · 입력칸 0 · CSS는 첫 블록에만 한 번.
        if stripped.startswith(':::벤'):
            in_venn = True; venn_head = stripped[len(':::벤'):].strip(); venn_rows = []
            continue
        if in_venn:
            if stripped == ':::':
                _V = {'왼쪽': ('', ''), '오른쪽': ('', ''), '겹침이름': '둘 다', '출처': ''}
                _Z = {'왼쪽만': [], '겹침': [], '오른쪽만': []}
                for _r in venn_rows:
                    if _r[0] in ('왼쪽', '오른쪽'):
                        _V[_r[0]] = (_r[1] if len(_r) > 1 else '', _r[2] if len(_r) > 2 else '')
                    elif _r[0] in _Z:
                        _it = '|'.join(_r[1:]).strip()
                        _a, _, _b = _it.partition('=>')
                        assert len(re.sub(r'[*_]', '', _a.strip())) <= 14, f'🔴 :::벤 — 항목 «{_a.strip()}»이 14자를 넘는다(폰 390에서 칸당 약 105px). 줄이고 설명은 => 뒤로'
                        _Z[_r[0]].append((_a.strip(), _b.strip()))
                    elif _r[0] in ('겹침이름', '출처'):
                        _V[_r[0]] = '|'.join(_r[1:]).strip()
                assert _V['왼쪽'][0] and _V['오른쪽'][0], '🔴 :::벤 — 왼쪽·오른쪽 이름 줄이 필요하다'
                venn_n += 1
                def _chips(items, z):
                    out = []
                    for k, (a, b) in enumerate(items):
                        if b:
                            nid = 'wv%d-%s%d' % (venn_n, z, k)
                            out.append('<li><button type="button" class="wv-chip" aria-expanded="false" aria-controls="%s" '
                                       'onclick="var o=this.getAttribute(\'aria-expanded\')===\'true\';this.setAttribute(\'aria-expanded\',!o);'
                                       'document.getElementById(\'%s\').hidden=o">%s</button>'
                                       '<span class="wv-note" id="%s" hidden>%s</span></li>' % (nid, nid, inline(a), nid, inline(b)))
                        else:
                            out.append('<li><span class="wv-chip wv-plain">%s</span></li>' % inline(a))
                    return '<ul>%s</ul>' % ''.join(out)
                def _col(cls, title, sub, items, z):
                    return ('<div class="wv-col %s"><div class="wv-t">%s</div>%s%s</div>'
                            % (cls, inline(title), ('<div class="wv-s">%s</div>' % inline(sub)) if sub else '', _chips(items, z)))
                css = ''
                if not venn_css:
                    venn_css = True
                    css = ('<style>'
                           '.ws-venn{margin:18px 0 22px}'
                           '.ws-venn .wv-head{font-weight:700;font-size:.98em;margin:0 0 8px;color:#2b2b2b}'
                           '.ws-venn .wv-stage{position:relative;padding:14px 3% 26px;min-height:220px}'
                           '.ws-venn svg{position:absolute;inset:0;width:100%;height:100%;z-index:0}'
                           '.ws-venn .wv-grid{position:relative;z-index:1;display:grid;grid-template-columns:1fr 1.3fr 1fr;gap:4px;align-items:start}'
                           '.ws-venn .wv-col{text-align:center;padding:4px 2px}'
                           '.ws-venn .wv-l{padding-left:7%}.ws-venn .wv-r{padding-right:7%}'
                           '.ws-venn .wv-t{font-weight:800;font-size:1em;word-break:keep-all;margin-bottom:2px}'
                           '.ws-venn .wv-l .wv-t{color:#a8402f}.ws-venn .wv-r .wv-t{color:#23508c}.ws-venn .wv-m .wv-t{color:#5b3f7a;font-size:.9em}'
                           '.ws-venn .wv-s{font-size:.78em;color:#555;word-break:keep-all;margin-bottom:6px;line-height:1.35}'
                           '.ws-venn ul{list-style:none;margin:6px 0 0;padding:0;display:flex;flex-direction:column;gap:6px;align-items:center}'
                           '.ws-venn li{margin:0;max-width:100%}'
                           '.ws-venn .wv-chip{display:inline-block;font:inherit;font-size:.86em;line-height:1.35;padding:5px 9px;border-radius:9px;'
                           'background:rgba(255,255,255,.92);border:1.5px solid #c9c2b4;color:#222;word-break:keep-all;cursor:pointer}'
                           '.ws-venn .wv-plain{cursor:default}'
                           '.ws-venn button.wv-chip::after{content:" +";color:#8a6d2b;font-weight:700}'
                           '.ws-venn button.wv-chip[aria-expanded="true"]{background:#fff6dc;border-color:#d4a73c}'
                           '.ws-venn button.wv-chip[aria-expanded="true"]::after{content:" −"}'
                           '.ws-venn .wv-note{display:block;margin-top:4px;font-size:.8em;line-height:1.45;color:#333;background:#fffdf5;'
                           'border:1px solid #e6d9b3;border-radius:8px;padding:6px 8px;text-align:left;word-break:keep-all}'
                           '.ws-venn .wv-note[hidden]{display:none}'
                           '.ws-venn .wv-src{font-size:.78em;color:#6b7480;margin-top:4px}'
                           '@media (max-width:640px){.ws-venn .wv-stage{padding:12px 1% 22px}.ws-venn .wv-grid{grid-template-columns:1fr 1.15fr 1fr;gap:2px}'
                           '.ws-venn .wv-chip{font-size:.8em;padding:4px 6px}.ws-venn .wv-t{font-size:.92em}}'
                           '@media print{.ws-venn{break-inside:avoid}.ws-venn .wv-note[hidden]{display:block}}'
                           '</style>')
                svg = ('<svg viewBox="0 0 1000 400" preserveAspectRatio="none" aria-hidden="true">'
                       '<ellipse cx="370" cy="200" rx="350" ry="194" fill="rgba(214,95,72,.13)" stroke="#c4644f" stroke-width="2.5" vector-effect="non-scaling-stroke"/>'
                       '<ellipse cx="630" cy="200" rx="350" ry="194" fill="rgba(52,105,180,.13)" stroke="#3f6fb0" stroke-width="2.5" vector-effect="non-scaling-stroke"/>'
                       '</svg>')
                html_parts.append(css + '<div class="ws-venn" role="group" aria-label="%s">' % (venn_head or '벤 다이어그램').replace('"', '')
                                  + ('<div class="wv-head">%s</div>' % inline(venn_head) if venn_head else '')
                                  + '<div class="wv-stage">' + svg + '<div class="wv-grid">'
                                  + _col('wv-l', _V['왼쪽'][0], _V['왼쪽'][1], _Z['왼쪽만'], 'l')
                                  + _col('wv-m', _V['겹침이름'], '', _Z['겹침'], 'm')
                                  + _col('wv-r', _V['오른쪽'][0], _V['오른쪽'][1], _Z['오른쪽만'], 'r')
                                  + '</div></div>'
                                  + ('<div class="wv-src">%s</div>' % inline(_V['출처']) if _V['출처'] else '') + '</div>')
                in_venn = False; venn_rows = []
                continue
            if '|' in stripped:
                venn_rows.append([x.strip() for x in stripped.strip('|').split('|')])
            continue

        # 🧑 등장인물 띠 (:::인물띠 머리말 ... :::) — 2026-11-14 천대현(역사 Ⅴ 묶음판 «핵심 인물을 삽화로»)
        #   단계 머리에 그 단계 사람들의 얼굴·이름·한 줄을 한 줄로 늘어놓는다(드라마 «등장인물» 결 · Mayer 사전 훈련).
        #   얼굴을 누르면 아래에 두세 줄 설명이 열린다(한 번에 하나). 카드 묶음보다 낮다 — 폰은 사람 수만큼 한 줄(넷까지, 그 위는 줄바꿈).
        #   문법:  이름 | 그림 파일(images/ 안 이름만) | 이름 아래 한 줄(10자 안팎) | 누르면 열리는 설명
        #          출처 | 글
        #   ⚠️ 단계 머리(빈칸 앞)에 두므로 한 줄·설명에 그 단계 빈칸 답과 뿌리를 쓰지 않는다 · 입력칸 0 · CSS는 첫 블록에만 한 번.
        if stripped.startswith(':::인물띠'):
            in_cast = True; cast_head = stripped[len(':::인물띠'):].strip(); cast_rows = []
            continue
        if in_cast:
            if stripped == ':::':
                cast_n += 1
                _src = ''
                _ppl = []
                for _r in cast_rows:
                    if _r[0] == '출처':
                        _src = '|'.join(_r[1:]).strip(); continue
                    while len(_r) < 4: _r.append('')
                    _ppl.append(_r)
                assert _ppl, '🔴 :::인물띠 — 사람 줄이 없다'
                btns, notes = [], []
                for k, (nm, img, one, note) in enumerate(_ppl[:12]):
                    nid = 'cast%d-%d' % (cast_n, k)
                    btns.append('<button type="button" class="cast-p" aria-expanded="false" aria-controls="%s" '
                                'onclick="var w=this.closest(\'.ws-cast\'),o=this.getAttribute(\'aria-expanded\')===\'true\';'
                                'w.querySelectorAll(\'.cast-p\').forEach(function(b){b.setAttribute(\'aria-expanded\',\'false\')});'
                                'w.querySelectorAll(\'.cast-note p\').forEach(function(p){p.hidden=true});'
                                'if(!o){this.setAttribute(\'aria-expanded\',\'true\');document.getElementById(\'%s\').hidden=false}">'
                                '<img src="images/%s" alt="%s 초상" loading="lazy"><b>%s</b>%s</button>'
                                % (nid, nid, img, nm.replace('"', ''), inline(nm), ('<span>%s</span>' % inline(one)) if one else ''))
                    notes.append('<p id="%s" hidden><b>%s</b> — %s</p>' % (nid, inline(nm), inline(note)))
                css = ''
                if not cast_css:
                    cast_css = True
                    css = ('<style>'
                           '.ws-cast{margin:12px 0 18px;padding:10px 12px 8px;border-radius:14px;background:#f6f3ec;border:1px solid #e3dccb}'
                           '.ws-cast .cast-head{font-size:.84em;font-weight:700;color:#6b5a36;margin:0 0 8px;letter-spacing:.02em}'
                           '.ws-cast .cast-row{display:grid;grid-template-columns:repeat(auto-fill,minmax(92px,1fr));gap:6px 4px}'
                           '.ws-cast .cast-p{display:flex;flex-direction:column;align-items:center;gap:2px;background:none;border:0;padding:4px 2px 6px;'
                           'font:inherit;color:inherit;cursor:pointer;border-radius:10px;text-align:center;word-break:keep-all}'
                           '.ws-cast .cast-p img{width:64px;height:64px;border-radius:50%;object-fit:cover;object-position:50% 30%;'
                           'border:2px solid #fff;box-shadow:0 0 0 1.5px #c9b98f;margin-bottom:2px}'
                           '.ws-cast .cast-p b{font-size:.84em;line-height:1.25}'
                           '.ws-cast .cast-p span{font-size:.74em;color:#6a6253;line-height:1.25}'
                           '.ws-cast .cast-p[aria-expanded="true"]{background:#fff}'
                           '.ws-cast .cast-p[aria-expanded="true"] img{box-shadow:0 0 0 3px #886320}'
                           '.ws-cast .cast-note p{margin:6px 2px 2px;font-size:.88em;line-height:1.55;background:#fff;border-radius:10px;padding:8px 10px;border:1px solid #e3dccb}'
                           '.ws-cast .cast-note p[hidden]{display:none}'
                           '.ws-cast .cast-src{font-size:.72em;color:#857c69;margin-top:4px}'
                           '@media (max-width:640px){.ws-cast .cast-row{grid-template-columns:repeat(var(--n,4),1fr)}.ws-cast .cast-p img{width:56px;height:56px}}'
                           '@media print{.ws-cast .cast-note p[hidden]{display:block}}'
                           '</style>')
                html_parts.append(css + '<div class="ws-cast" role="group" aria-label="%s">' % (cast_head or '등장인물').replace('"', '')
                                  + ('<div class="cast-head">%s</div>' % inline(cast_head) if cast_head else '')
                                  + '<div class="cast-row" style="--n:%d">' % min(len(btns), 4) + ''.join(btns) + '</div>'
                                  + '<div class="cast-note">' + ''.join(notes) + '</div>'
                                  + ('<div class="cast-src">%s</div>' % inline(_src) if _src else '') + '</div>')
                in_cast = False; cast_rows = []
                continue
            if '|' in stripped:
                cast_rows.append([x.strip() for x in stripped.strip('|').split('|')])
            continue

        # 🧭 나라·인물별 항로 지도 (:::항로지도 머리말 ... :::) — 2026-10-26 천대현(역사 4-3-2 아티팩트 댓글)
        #   «교과서 지도는 경로가 여러 개라 어느 나라 누가 어느 항로를 열었는지 보기 힘들다 — 국가·인물별로 확인하게».
        #   바탕은 글자 적은 지도 그림(map-render/hq), 항로는 SVG 선, 들른 곳 이름표·카드는 HTML(폰에서 글자가 줄지 않는다).
        #   문법:  지도 | 파일 | 가로px | 세로px | 대체텍스트
        #          나라 | 이름 | 한 줄 설명 | #색
        #          항로 | 인물 | 나라 | 연도 | x,y x,y … [/ 다음 토막 …] | 카드 한 줄   (좌표 = 그림 픽셀 · « / »는 지도 끝에서 끊긴 곳)
        #          들른 곳 | 인물 | 이름 | x% | y% | 왼/오/위/아래
        #          출처 | 글
        #   누르면 그 나라(두 항로)나 그 인물 항로만 진하게·이름표가 뜨고 나머지는 흐려진다. 다시 누르면 전체.
        #   ⚠️ 입력칸 0(act 불변) · 인물 이름이 빈칸 답이면 «③»처럼 번호로 쓴다 · CSS는 이 블록 안 <style>로만(전역 CSS 불변).
        if stripped.startswith(':::항로지도'):
            in_rt = True; rt_head = stripped[len(':::항로지도'):].strip(); rt_rows = []
            continue
        if in_rt:
            if stripped != ':::':
                if stripped:
                    rt_rows.append([x.strip() for x in stripped.strip().strip('|').split('|')])
                continue
            _img = ''; _w = 0; _h = 0; _alt = ''; _nat = []; _rts = []; _stp = []; _src = ''
            for _r in rt_rows:
                if _r[0] == '지도' and len(_r) >= 4:
                    _img, _w, _h = _r[1], int(_r[2]), int(_r[3]); _alt = _r[4] if len(_r) > 4 else ''
                elif _r[0] == '나라' and len(_r) >= 4:
                    _nat.append({'n': _r[1], 't': _r[2], 'c': _r[3]})
                elif _r[0] == '항로' and len(_r) >= 6:
                    _rts.append({'n': _r[1], 'k': _r[2], 'y': _r[3], 'p': [sg.strip() for sg in _r[4].split('/') if sg.strip()], 't': '|'.join(_r[5:])})
                elif _r[0] == '들른 곳' and len(_r) >= 6:
                    _stp.append({'r': _r[1], 'n': _r[2], 'x': float(_r[3].rstrip('%')), 'y': float(_r[4].rstrip('%')),
                                 's': {'왼': 'l', '위': 'u', '아래': 'd'}.get(_r[5][:2] if _r[5].startswith('아래') else _r[5][:1], 'r')})
                elif _r[0] == '출처' and len(_r) >= 2:
                    _src = '|'.join(_r[1:])
            _nn = [n['n'] for n in _nat]; _rn = [r['n'] for r in _rts]
            assert _img and _w and _h and _rts, '🔴 :::항로지도 — 지도(가로·세로)와 항로 줄이 필요하다'
            for r in _rts:
                assert r['k'] in _nn, f'🔴 :::항로지도 — 항로 «{r["n"]}»의 나라 «{r["k"]}»가 나라 줄에 없다'
            for p in _stp:
                assert p['r'] in _rn, f'🔴 :::항로지도 — 들른 곳 «{p["n"]}»의 항로 «{p["r"]}»가 없다'
            rid = f'rt{len(html_parts)}'
            _col = {n['n']: n['c'] for n in _nat}
            # 같은 나라 두 번째 항로는 점선 — 색만으로 가르지 않는다(색각 이상·흑백 인쇄)
            _dash = {}; _cnt = {}
            for r in _rts:
                _cnt[r['k']] = _cnt.get(r['k'], 0) + 1; _dash[r['n']] = _cnt[r['k']] % 2 == 0
            _svg = ''
            for k, r in enumerate(_rts):
                c = _col[r['k']]
                for j, sg in enumerate(r['p']):
                    last = j == len(r['p']) - 1
                    _svg += (f'<polyline data-r="{k}" points="{sg}" fill="none" stroke="{c}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"'
                             + (' stroke-dasharray="10 7"' if _dash[r['n']] else '') + (f' marker-end="url(#{rid}a{k})"' if last else '') + '/>')
            _mk = ''.join(f'<marker id="{rid}a{k}" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="4" markerHeight="4" orient="auto-start-reverse">'
                          f'<path d="M0,0 L10,5 L0,10 z" fill="{_col[r["k"]]}"/></marker>' for k, r in enumerate(_rts))
            _labs = ''.join(f'<span class="rt-lab rt-{p["s"]}" data-r="{_rn.index(p["r"])}" style="left:{p["x"]}%;top:{p["y"]}%" hidden><i></i>'
                            f'<b>{inline(p["n"])}</b></span>' for p in _stp)
            _btn_n = ''.join(f'<button type="button" class="rt-b rt-nat" data-n="{i}" style="--c:{n["c"]}" aria-pressed="false">'
                             f'{inline(n["n"])}<small>{inline(n["t"])}</small></button>' for i, n in enumerate(_nat))
            _btn_r = ''.join(f'<button type="button" class="rt-b rt-who" data-k="{k}" style="--c:{_col[r["k"]]}" aria-pressed="false">'
                             f'<i class="{"rt-dash" if _dash[r["n"]] else ""}"></i>{inline(r["n"])} <em>{inline(r["y"])}</em></button>' for k, r in enumerate(_rts))
            _D = {'r': [{'n': inline(r['n']), 'k': _nn.index(r['k']), 'y': r['y'], 't': inline(r['t'])} for r in _rts],
                  'n': [{'n': inline(n['n']), 't': inline(n['t'])} for n in _nat]}
            html_parts.append(
                '<style>.ws-route{margin:18px 0;padding:14px;border:1px solid #e3dccd;border-radius:14px;background:#fffdf8}'
                '.ws-route .rt-head{font-weight:700;margin-bottom:10px;line-height:1.5}'
                '.ws-route .rt-scroll{border-radius:10px;overflow:hidden}'
                '.ws-route .rt-map{position:relative;line-height:0}'
                '.ws-route .rt-map img{width:100%;height:auto;display:block}'
                '.ws-route .rt-map svg{position:absolute;inset:0;width:100%;height:100%;pointer-events:none}'
                '.ws-route .rt-map polyline{transition:opacity .25s,stroke-width .25s}'
                '.ws-route.rt-on polyline{opacity:.13}.ws-route.rt-on polyline.rt-hi{opacity:1;stroke-width:6}'
                '.ws-route .rt-lab{position:absolute;line-height:1.25;font-size:13px;white-space:nowrap;pointer-events:none}'
                '.ws-route .rt-lab i{position:absolute;left:-5px;top:-5px;width:10px;height:10px;border-radius:50%;background:#262018;border:2px solid #fff}'
                '.ws-route .rt-lab b{position:absolute;background:rgba(255,255,255,.92);padding:1px 6px;border-radius:6px;color:#262018;box-shadow:0 1px 3px rgba(0,0,0,.2)}'
                '.ws-route .rt-r b{left:9px;top:-10px}.ws-route .rt-l b{right:9px;top:-10px}.ws-route .rt-u b{left:-30px;bottom:9px}.ws-route .rt-d b{left:-30px;top:9px}'
                '.ws-route .rt-ctl{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}'
                '.ws-route .rt-b{font:inherit;font-size:15px;border:2px solid var(--c);background:#fff;color:#262018;border-radius:999px;padding:6px 14px;cursor:pointer;line-height:1.35}'
                '.ws-route .rt-b small{display:block;font-size:12px;color:#6d5d48}.ws-route .rt-nat{border-radius:12px;text-align:left}'
                '.ws-route .rt-b em{font-style:normal;color:#6d5d48;font-size:13px}'
                '.ws-route .rt-b i{display:inline-block;width:22px;height:0;border-top:4px solid var(--c);vertical-align:middle;margin-right:6px}'
                '.ws-route .rt-b i.rt-dash{border-top-style:dashed}'
                '.ws-route .rt-b[aria-pressed="true"]{background:var(--c);color:#fff}.ws-route .rt-b[aria-pressed="true"] small,.ws-route .rt-b[aria-pressed="true"] em{color:#f3ece0}'
                '.ws-route .rt-b[aria-pressed="true"] i{border-top-color:#fff}'
                '.ws-route .rt-b:focus-visible{outline:3px solid #23508c;outline-offset:2px}'
                '.ws-route .rt-read{margin-top:10px;padding:10px 12px;background:#f6f1e6;border-radius:10px;line-height:1.65;min-height:3.2em}'
                '.ws-route .rt-src{margin-top:8px;font-size:12px;color:#8a7d6b}'
                '@media (max-width:520px){.ws-route{padding:10px}.ws-route .rt-scroll{overflow-x:auto;-webkit-overflow-scrolling:touch}.ws-route .rt-map{width:620px}'
                '.ws-route .rt-lab{font-size:12px}.ws-route .rt-b{font-size:14px;padding:5px 11px}.ws-route .rt-swipe{display:block}}'
                '.ws-route .rt-swipe{display:none;font-size:12px;color:#8a7d6b;margin-top:4px}'
                '@media print{.ws-route .rt-ctl{display:none}}'
                '</style>'
                f'<div class="ws-route" id="{rid}">'
                f'<div class="rt-head">{inline(rt_head)}</div>'
                f'<div class="rt-scroll"><div class="rt-map"><img src="images/{_img}" alt="{_alt.replace(chr(34), "&quot;")}" loading="lazy">'
                f'<svg viewBox="0 0 {_w} {_h}" preserveAspectRatio="none" aria-hidden="true"><defs>{_mk}</defs>{_svg}</svg>{_labs}</div></div>'
                '<div class="rt-swipe">← 지도를 옆으로 밀어 볼 수 있다 →</div>'
                f'<div class="rt-ctl" role="group" aria-label="나라로 보기">{_btn_n}</div>'
                f'<div class="rt-ctl" role="group" aria-label="인물로 보기">{_btn_r}</div>'
                f'<div class="rt-read" aria-live="polite"></div>'
                + (f'<div class="rt-src">{inline(_src)}</div>' if _src else '') +
                '</div>'
                f'<script>(function(){{var D={json.dumps(_D, ensure_ascii=False)};'
                f'var w=document.getElementById("{rid}"),rd=w.querySelector(".rt-read"),ln=w.querySelectorAll("polyline"),'
                'lb=w.querySelectorAll(".rt-lab"),bn=w.querySelectorAll(".rt-nat"),bw=w.querySelectorAll(".rt-who"),cur=null;'
                'function show(ks,txt){w.classList.toggle("rt-on",!!ks);'
                'ln.forEach(function(l){l.classList.toggle("rt-hi",!!ks&&ks.indexOf(+l.dataset.r)>=0);});'
                'lb.forEach(function(l){l.hidden=!ks||ks.indexOf(+l.dataset.r)<0;});rd.innerHTML=txt;'
                # 폰에서 지도가 옆으로 밀리면 고른 항로의 이름표 가운데로 옮긴다(사회 검토 · 폰 지도 308px는 작다)
                'var sc=w.querySelector(".rt-scroll");if(sc.scrollWidth>sc.clientWidth+4){var xs=[];lb.forEach(function(l){if(!l.hidden)xs.push(parseFloat(l.style.left));});'
                'var m=xs.length?(Math.min.apply(null,xs)+Math.max.apply(null,xs))/2:50;sc.scrollTo({left:m/100*sc.scrollWidth-sc.clientWidth/2,behavior:"smooth"});}}'
                'function all(){show(null,"<b>전체</b> — 포르투갈은 "+D.r.filter(function(r){return D.n[r.k].n==="포르투갈";}).length+"번, 에스파냐는 "+D.r.filter(function(r){return D.n[r.k].n==="에스파냐";}).length+"번 그려져 있다. 위의 나라나 아래의 인물을 눌러 하나씩 떼어 보자.");}'
                'function press(b){bn.forEach(function(x){x.setAttribute("aria-pressed",x===b?"true":"false");});bw.forEach(function(x){x.setAttribute("aria-pressed",x===b?"true":"false");});}'
                'bn.forEach(function(b){b.addEventListener("click",function(){var i=+b.dataset.n;if(cur==="n"+i){cur=null;press(null);all();return;}cur="n"+i;press(b);'
                'var ks=[],h="<b>"+D.n[i].n+"</b> — "+D.n[i].t;D.r.forEach(function(r,k){if(r.k===i){ks.push(k);h+="<br>· "+r.n+" ("+r.y+")";}});show(ks,h);});});'
                'bw.forEach(function(b){b.addEventListener("click",function(){var k=+b.dataset.k;if(cur==="r"+k){cur=null;press(null);all();return;}cur="r"+k;press(b);'
                'var r=D.r[k];show([k],"<b>"+r.n+" · "+D.n[r.k].n+" · "+r.y+"</b><br>"+r.t);});});'
                'window.addEventListener("beforeprint",function(){cur=null;press(null);all();});all();})();</script>')
            in_rt = False; rt_rows = []
            continue
        # 🧭 나라 줄 × 시기 영향도 (:::영향줄 머리말 ... :::) — 2026-11-16 천대현(역사 Ⅴ «한 장으로 다시 보기»)
        #   «굵직한 사건(나라→사건)을 먼저, 나라 안 전개는 부수적으로 · 영향을 주고받은 사건이 더 분명하게».
        #   줄(나라) × 칸(시기) 위에 큰 사건 칸을 놓고, 교과서가 «영향»이라 적은 것만 화살표로 잇는다. 사건을 누르면
        #   그 나라 안 전개(번호 목록)와 받은 영향·준 영향(누르면 그 사건으로 건너감)이 아래 카드에 열린다.
        #   문법:  줄 | 나라 이름 | 색(#rrggbb)
        #          칸 | 시기 이름 | 해(선택)
        #          사건 | 이름 | 줄 이름 | 칸 시작 | 칸 끝 | 해          (칸은 1부터 · 이름은 블록 안에서 하나뿐)
        #          전개 | 사건 이름 | 해(비워도 됨) | 글                 (적은 차례대로 번호가 붙는다)
        #          영향 | 출발 사건 | 도착 사건 | 생각/전쟁/도움/경제 | 건너간 것(필수) | 쪽(선택) | 글 위치 dx,dy(선택)
        #          장면 | 사건 이름 | 주소                                (선택 · 카드 끝 «지도로 보기» 링크)
        #          출처 | 글
        #   그리기는 ws_design/lanes.js·lanes.css(Ⅴ단원 흐름 지도 «한눈에»와 같은 코드). 폰은 그림만 옆으로 밀고 카드는 그대로.
        #   ⚠️ 입력칸 0(act 불변) · 화살표는 교과서 본문이 «영향»이라 적은 것만(나머지는 «같은 때»일 뿐) · CSS·JS는 첫 블록에만 한 번(블록 없는 원고 출력 불변).
        if stripped.startswith(':::영향줄'):
            in_ln = True; ln_head = stripped[len(':::영향줄'):].strip(); ln_rows = []
            continue
        if in_ln:
            if stripped != ':::':
                if stripped:
                    ln_rows.append([x.strip() for x in stripped.strip().strip('|').split('|')])
                continue
            _lanes = []; _cols = []; _ev = []; _inf = []; _src = ''; _go = {}
            for _r in ln_rows:
                if _r[0] == '줄' and len(_r) >= 3:
                    _lanes.append({'n': _r[1], 'c': _r[2]})
                elif _r[0] == '칸' and len(_r) >= 2:
                    _cols.append({'n': _r[1], 'y': _r[2] if len(_r) > 2 else ''})
            _ln_nm = [l['n'] for l in _lanes]
            for _r in ln_rows:
                if _r[0] == '사건':
                    assert len(_r) >= 6, f'🔴 :::영향줄 사건 줄 칸 수 — {_r}'
                    assert _r[2] in _ln_nm, f'🔴 :::영향줄 — 없는 줄 이름: {_r[2]}'
                    _c0, _c1 = int(_r[3]) - 1, int(_r[4]) - 1
                    assert 0 <= _c0 <= _c1 < len(_cols), f'🔴 :::영향줄 — 칸 번호가 벗어남: {_r[1]}'
                    _ev.append({'n': _r[1], 'l': _ln_nm.index(_r[2]), 'c0': _c0, 'c1': _c1, 'y': _r[5], 'st': []})
            _ev_nm = [e['n'] for e in _ev]
            assert len(set(_ev_nm)) == len(_ev_nm), '🔴 :::영향줄 — 사건 이름이 겹친다'
            for _r in ln_rows:
                if _r[0] == '전개' and len(_r) >= 4:
                    assert _r[1] in _ev_nm, f'🔴 :::영향줄 전개 — 없는 사건: {_r[1]}'
                    _ev[_ev_nm.index(_r[1])]['st'].append([_r[2], inline('|'.join(_r[3:]))])
                elif _r[0] == '영향' and len(_r) >= 5:
                    assert _r[1] in _ev_nm and _r[2] in _ev_nm, f'🔴 :::영향줄 영향 — 없는 사건: {_r[1]} / {_r[2]}'
                    assert _r[3] in ('생각', '전쟁', '도움', '경제'), f'🔴 :::영향줄 영향 종류 — 생각/전쟁/도움/경제 중 하나: {_r[3]}'
                    assert _r[4], f'🔴 :::영향줄 — «{_r[1]}→{_r[2]}»에 건너간 것이 없다'
                    _f = {'a': _ev_nm.index(_r[1]), 'b': _ev_nm.index(_r[2]), 'k': _r[3], 'w': inline(_r[4]), 'p': _r[5] if len(_r) > 5 else ''}
                    if len(_r) > 6 and ',' in _r[6]:
                        _dx, _dy = _r[6].split(',')[:2]
                        _f['lx'], _f['ly'] = float(_dx), float(_dy)
                    _inf.append(_f)
                elif _r[0] == '장면' and len(_r) >= 3:
                    assert _r[1] in _ev_nm, f'🔴 :::영향줄 장면 — 없는 사건: {_r[1]}'
                    _ev[_ev_nm.index(_r[1])]['go'] = '|'.join(_r[2:])
                elif _r[0] == '출처' and len(_r) >= 2:
                    _src = '|'.join(_r[1:])
            assert _lanes and _cols and _ev, '🔴 :::영향줄 — 줄·칸·사건이 하나씩은 있어야 한다'
            ln_n += 1
            lid = f'wsln{ln_n}'
            _D = {'lanes': _lanes, 'cols': _cols, 'ev': [dict(e, n=inline(e['n'])) for e in _ev], 'inf': _inf}
            _head = ''
            if not ln_css:
                ln_css = True
                _dd = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ws_design')
                _head = ('<style>' + open(os.path.join(_dd, 'lanes.css'), encoding='utf-8').read() + '</style>'
                         '<script>' + open(os.path.join(_dd, 'lanes.js'), encoding='utf-8').read() + '</script>')
            html_parts.append(
                _head +
                f'<div class="ws-lanes" id="{lid}">'
                f'<div class="ln-head">{inline(ln_head)}</div><div class="ln-legend"></div>'
                '<div class="ln-scroll"><div class="ln-svgbox"></div></div>'
                '<p class="ln-swipe">← 그림을 옆으로 밀어 보자 →</p>'
                '<div class="ln-card" aria-live="polite"></div>'
                + (f'<div class="ln-src">{inline(_src)}</div>' if _src else '') +
                '</div>'
                f'<script>(function(){{var D={json.dumps(_D, ensure_ascii=False)};'
                f'WSLanes(document.getElementById("{lid}"),D,{{label:{json.dumps(ln_head, ensure_ascii=False)},goLabel:"지도로 보기 →",goTarget:"_blank"}});}})();</script>')
            in_ln = False
            continue

        # 🗺 지도 + 연도 막대 (:::지도막대 머리말 ... :::) — 2026-10-06 메인 결정(천대현 «같은 시대, 다른 공간» 시안 숙의)
        #   지리는 «같은 문제, 다른 지역» — 같은 지표가 나라마다 언제 바뀌었나를 지도 핀으로 나란히 본다.
        #   바탕 지도는 글자 없는 그림(map-render/hq), 핀 이름·값은 HTML(-0.83 · 폰에서도 글자가 줄지 않는다).
        #   문법:  지도 | 파일 | 대체텍스트
        #          연도 | 1970 | 1980 | …
        #          단위 | 명            소수 | 2            (선택)
        #          기준 | 2.1 | 설명     (선택 · 핀 색이 기준 위/아래로 갈린다)
        #          핀 | 이름 | x% | y% | 왼/오/위/아래 | 값 | 값 | …   (x·y는 그림 왼쪽 위 기준 백분율 · 이름표 방향 — 폰에서 가장자리 핀은 위/아래)
        #          출처 | 글
        #   ⚠️ 입력칸을 만들지 않는다(range 는 수합·저장에 안 잡힌다 — act 불변) · 자동 재생 없음(WCAG 2.2.2) · 인쇄 직전 마지막 해.
        #   ⚠️ 핀 이름이 빈칸 답이면 빈칸 뒤에 둔다(-0.97).
        if stripped.startswith(':::지도막대'):
            in_mb = True
            mb_head = stripped[len(':::지도막대'):].strip()
            mb_rows = []
            continue
        if in_mb:
            if stripped != ':::':
                if stripped:
                    mb_rows.append([x.strip() for x in stripped.strip().strip('|').split('|')])
                continue
            _img = ''; _alt = ''; _yrs = []; _unit = ''; _dec = 1; _base = None; _pins = []; _src = ''
            for _r in mb_rows:
                if _r[0] == '지도' and len(_r) >= 2:
                    _img = _r[1]; _alt = _r[2] if len(_r) > 2 else ''
                elif _r[0] == '연도':
                    _yrs = _r[1:]
                elif _r[0] == '단위' and len(_r) >= 2:
                    _unit = _r[1]
                elif _r[0] == '소수' and len(_r) >= 2 and _r[1].isdigit():
                    _dec = int(_r[1])
                elif _r[0] == '기준' and len(_r) >= 2:
                    try: _base = {'v': float(_r[1]), 't': _r[2] if len(_r) > 2 else ''}
                    except ValueError: pass
                elif _r[0] == '핀' and len(_r) >= 6:
                    try:
                        _pins.append({'n': _r[1], 'x': float(_r[2].rstrip('%')), 'y': float(_r[3].rstrip('%')),
                                      's': {'왼': 'l', '위': 'u', '아래': 'd'}.get(_r[4][:2] if _r[4].startswith('아래') else _r[4][:1], 'r'), 'v': [float(v) for v in _r[5:] if v != '']})
                    except ValueError:
                        pass
                elif _r[0] == '출처' and len(_r) >= 2:
                    _src = '|'.join(_r[1:])
            # 🕰 «사건» 모드 — 2026-10-06 메인 결정(천대현 «역사판도 만들자») · 역사 구현 · 사회가 블록 주인으로 검토.
            #   `사건` 줄이 하나라도 있으면 이 경로만 탄다 — 값 모드(사회 7-7)는 코드·CSS 모두 그대로(출력 바이트 불변).
            #   문법:  지도 | 파일 | 대체텍스트      연도 | 1750 | 1760 | …   (막대 눈금)
            #          사건 | 이름 | x% | y% | 왼/오/위/아래 | 연도 | 카드 한 줄
            #          연결 | 실선 | 출발 사건 | 도착 사건 | 건너간 것(필수)      연결 | 점선 | 사건 | 사건
            #          출처 | 글
            #   막대를 그해로 옮기면 그해까지 일어난 사건 핀이 나타나고, 두 끝이 다 보이는 연결선이 그려진다. 핀을 누르면 카드 한 줄.
            #   ⚠️ 입력칸 0 · 자동 재생 없음(▶만) · 인쇄 직전 마지막 해 · CSS는 이 블록 안 <style>로만(전역 CSS 불변).
            #   🎨 «칠하기» (opt-in) — 2026-11-16 천대현(역사 5-1 검토판 «p.156 교과서의 지도를 좀 더 인터렉티브하게»).
            #   `칠하기` 줄이 있으면 바탕을 그림 대신 SVG(나라마다 <path data-k="키">, map-render/hq/hq_515_latam_fill.py)로 넣고,
            #   막대의 해가 그 나라 연도에 닿으면 옅은 색 → 진한 색으로 칠한다(색 = 그 땅을 다스리던 나라).
            #          지도 | 파일.svg | 대체텍스트      색 | 이름 | #hex      칠하기 | 키 | 색 이름 | 연도(없으면 -)
            #          처음 | 아직 칠한 곳이 없을 때 읽을 글      읽기 | 그해 사건 앞말      칠 뜻 | 범례 글      길 | 연결선 범례 글   (넷 다 선택)
            #   핀(사건)은 칠하기와 따로 간다 — 칠한 해와 핀 해가 달라도 된다(파나마: 1821 에스파냐에서 벗어나 콜롬비아로 / 1903 따로 독립).
            #   ⚠️ 칠하기 줄이 없으면 출력은 그대로(바이트 같음) · 폰(640px 아래)은 그해 핀과 고른 핀 이름표만 보인다.
            _evs = []; _lks = []; _fcol = {}; _fills = []; _f0 = ''; _frd = ''; _fmean = ''; _froute = ''
            for _r in mb_rows:
                if _r[0] == '색' and len(_r) >= 3:
                    _fcol[_r[1]] = _r[2]
                elif _r[0] == '칠하기' and len(_r) >= 4:
                    _fills.append({'k': _r[1], 'c': _r[2], 'y': int(_r[3]) if _r[3].isdigit() else 0})
                elif _r[0] == '처음' and len(_r) >= 2:
                    _f0 = '|'.join(_r[1:])
                elif _r[0] == '읽기' and len(_r) >= 2:
                    _frd = _r[1]
                elif _r[0] == '칠 뜻' and len(_r) >= 2:
                    _fmean = '|'.join(_r[1:])
                elif _r[0] == '길' and len(_r) >= 2:
                    _froute = '|'.join(_r[1:])
                elif _r[0] == '사건' and len(_r) >= 7:
                    _evs.append({'n': _r[1], 'x': float(_r[2].rstrip('%')), 'y': float(_r[3].rstrip('%')),
                                 's': {'왼': 'l', '위': 'u', '아래': 'd'}.get(_r[4][:2] if _r[4].startswith('아래') else _r[4][:1], 'r'),
                                 'yr': int(_r[5]), 't': '|'.join(_r[6:])})
                elif _r[0] == '연결' and len(_r) >= 4:
                    _solid = _r[1].startswith('실')
                    _what = _r[4].strip() if len(_r) > 4 else ''
                    assert (not _solid) or _what, f'🔴 :::지도막대 사건 모드 — 실선 연결 «{_r[2]}→{_r[3]}»에 «건너간 것»이 없다'
                    _lks.append({'a': _r[2], 'b': _r[3], 's': 1 if _solid else 0, 'w': _what})
            if _evs:
                assert _img and _yrs, '🔴 :::지도막대 사건 모드 — 지도·연도 줄이 필요하다'
                _nm = [e['n'] for e in _evs]
                for _l in _lks:
                    assert _l['a'] in _nm and _l['b'] in _nm, f'🔴 :::지도막대 연결 — 없는 사건 이름: {_l["a"]} / {_l["b"]}'
                mid = f'mb{len(html_parts)}'
                _pinh = ''.join(
                    f'<button type="button" class="mb-pin mb-ev mb-{e["s"]}" style="left:{e["x"]}%;top:{e["y"]}%" data-k="{k}" hidden><i></i>'
                    f'<b class="mb-lab">{inline(e["n"])} <em>{e["yr"]}</em></b></button>' for k, e in enumerate(_evs))
                _ln = ''.join(
                    f'<line data-l="{k}" x1="{_evs[_nm.index(l["a"])]["x"]}" y1="{_evs[_nm.index(l["a"])]["y"]}" '
                    f'x2="{_evs[_nm.index(l["b"])]["x"]}" y2="{_evs[_nm.index(l["b"])]["y"]}" class="{"mb-sol" if l["s"] else "mb-dot"}" style="display:none"/>'
                    for k, l in enumerate(_lks))
                _D = {'y': [int(y) for y in _yrs], 'e': [{'n': inline(e['n']), 'y': e['yr'], 't': inline(e['t'])} for e in _evs],
                      'l': [{'a': _nm.index(l['a']), 'b': _nm.index(l['b']), 's': l['s'], 'w': inline(l['w'])} for l in _lks]}
                # 칠하기가 없으면 아래 여섯 조각이 예전 출력 글자 그대로다.
                _x_css = ''; _x_cls = ''; _x_v = ''; _x_d = ''; _x_box = ''; _x_ev = ''
                _x_map = f'<img src="images/{_img}" alt="{_alt.replace(chr(34), "&quot;")}" loading="lazy">'
                _x_leg = ('<div class="ws-mb-legend"><span><i class="mb-ls"></i>영향을 주고받음 — 무엇인가 건너갔다</span>'
                          '<span><i class="mb-ld"></i>그냥 같은 때 — 건너간 것이 없다</span></div>')
                _x_rd = ('if(sel>=0&&D.e[sel].y<=Y){rd.innerHTML=card(sel);}else{sel=-1;var o=D.e.filter(function(e){return e.y<=Y;});'
                         'rd.innerHTML="<b>"+Y+"년까지</b> — "+(o.length?o.map(function(e){return e.n+" ("+e.y+")";}).join(" · "):"아직 일어난 사건이 없다")+" · 핀을 누르면 카드가 열린다";}')
                if _fills:
                    assert _img.endswith('.svg'), '🔴 :::지도막대 칠하기 — 지도는 나라마다 path data-k 가 있는 .svg 여야 한다'
                    _svp = os.path.join(os.path.dirname(os.path.abspath(out_path)), 'images', _img)
                    if not os.path.exists(_svp):   # 다른 폴더로 뽑을 때(대조·시험)는 생성기 옆 worksheets/images 에서 — 메인 v31 ℹ️
                        _svp = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'worksheets', 'images', _img)
                    _sv = open(_svp, encoding='utf-8').read().strip()
                    _sv = re.sub(r'^<\?xml[^>]*>\s*', '', _sv)
                    _have = set(re.findall(r'<path data-k="([^"]+)"', _sv))
                    for _f in _fills:
                        assert _f['k'] in _have, f'🔴 :::지도막대 칠하기 — 그림에 없는 나라 키: {_f["k"]}'
                        assert _f['c'] in _fcol, f'🔴 :::지도막대 칠하기 — «색» 줄에 없는 색 이름: {_f["c"]}'
                        _sv = _sv.replace(f'<path data-k="{_f["k"]}"',
                                          f'<path data-k="{_f["k"]}" class="mb-c" data-y="{_f["y"] or ""}" style="--c:{_fcol[_f["c"]]}"', 1)
                    _sv = re.sub(r'aria-label="[^"]*"', 'aria-label="' + _alt.replace(chr(34), '&quot;') + '"', _sv, count=1)
                    _x_map = _sv
                    _x_cls = ' mb-fill'
                    _used = [c for c in _fcol if any(_f['c'] == c for _f in _fills)]
                    _x_leg = ('<div class="ws-mb-legend">'
                              + ''.join(f'<span><i class="mb-sw" style="background:{_fcol[c]}"></i>{inline(c)}</span>' for c in _used)
                              + f'<span class="mb-bt">{inline(_fmean or "옅은 색 — 그 나라가 다스림 · 진한 색 — 벗어남")}</span>'
                              + (f'<span><i class="mb-ls"></i>{inline(_froute or "영향을 주고받음 — 무엇인가 건너갔다")}</span>' if any(l['s'] for l in _lks) else '')
                              + ('<span><i class="mb-ld"></i>그냥 같은 때 — 건너간 것이 없다</span>' if any(not l['s'] for l in _lks) else '')
                              + '</div>')
                    _x_css = ('.ws-mapbar.mb-fill .ws-mb-map{background:#e6eff4}'
                              '.ws-mapbar.mb-fill svg.mb-geo{display:block;width:100%;height:auto}'
                              '.ws-mapbar.mb-fill .mb-geo path{fill:#e3ded3;stroke:#fff;stroke-width:1;stroke-linejoin:round;vector-effect:non-scaling-stroke}'
                              '.ws-mapbar.mb-fill .mb-geo path.mb-c{fill:var(--c);fill-opacity:.28;transition:fill-opacity .6s ease}'
                              '.ws-mapbar.mb-fill .mb-geo path.mb-c.mb-on{fill-opacity:1}'
                              '.ws-mapbar.mb-fill .mb-geo path.mb-fnow{stroke:#6b2a16;stroke-width:1.8}'
                              '.ws-mapbar.mb-fill .mb-geo text{font-size:24px;font-weight:700;fill:#9a9384;text-anchor:middle}'
                              '.ws-mapbar.mb-fill .mb-geo text.mb-geo-sea{fill:#86a8bb;font-style:italic;letter-spacing:.25em}'
                              '.ws-mapbar.mb-fill .ws-mb-legend i.mb-sw{width:13px;height:11px;border-radius:3px}'
                              '.ws-mapbar.mb-fill .ws-mb-chips{display:flex;flex-wrap:wrap;gap:5px 6px;margin-top:4px}'
                              '.ws-mapbar.mb-fill .mb-chip{font:inherit;font-size:.84em;line-height:1.3;padding:3px 9px;border:1px solid #d5ccb8;border-radius:999px;background:#fff;color:#3a3226;cursor:pointer}'
                              '.ws-mapbar.mb-fill .mb-chip em{font-style:normal;color:#7a2e1a;font-variant-numeric:tabular-nums}'
                              '.ws-mapbar.mb-fill .mb-chip.mb-on{background:#2f4a6d;border-color:#2f4a6d;color:#fff}.ws-mapbar.mb-fill .mb-chip.mb-on em{color:#ffd9a8}'
                              '.ws-mapbar.mb-fill .mb-chip:focus-visible{outline:3px solid #23508c;outline-offset:2px}'
                              '@media print{.ws-mapbar.mb-fill .ws-mb-chips{display:none}}'
                              '@media (max-width:640px){.ws-mapbar.mb-fill .mb-ev:not(.mb-now):not(.mb-sel) .mb-lab{display:none}}'
                              '@media (prefers-reduced-motion:reduce){.ws-mapbar.mb-fill .mb-geo path.mb-c{transition:none}}')
                    _D['f0'] = inline(_f0 or '아직 일어난 사건이 없다'); _D['r'] = inline(_frd or '이해의 사건')
                    _x_v = 'fs=w.querySelectorAll("path.mb-c"),gt=w.querySelector("svg.mb-geo text"),cb=w.querySelector(".ws-mb-chips"),'
                    _x_box = '<div class="ws-mb-chips" aria-label="지금까지 나온 핀 — 누르면 카드가 열린다"></div>'
                    _x_ev = ('cb.addEventListener("click",function(v){var b=v.target.closest(".mb-chip");if(!b)return;'
                             'var k=+b.getAttribute("data-k");sel=(sel===k?-1:k);draw(rg.value);});')
                    _x_d = ('var P=i>0?D.y[i-1]:-1e9;fs.forEach(function(p){var y=+p.getAttribute("data-y"),nw=y>0&&y>P&&y<=Y;'
                            'p.classList.toggle("mb-on",y>0&&y<=Y);p.classList.toggle("mb-fnow",nw);if(nw)p.parentNode.insertBefore(p,gt);});')
                    _x_rd = ('if(sel>=0&&D.e[sel].y<=Y){rd.innerHTML=card(sel);}else{sel=-1;var P0=i>0?D.y[i-1]:-1e9,o=D.e.filter(function(e){return e.y>P0&&e.y<=Y;});'
                             'rd.innerHTML="<b>"+Y+"년</b> — "+(o.length?D.r+": "+o.map(function(e){return e.n;}).join(" · ")+" · 핀이나 아래 이름을 누르면 카드가 열린다":D.f0);}'
                             'var ch="";D.e.forEach(function(e,k){if(e.y<=Y)ch+="<button type=\'button\' class=\'mb-chip"+(k===sel?" mb-on":"")+"\' data-k=\'"+k+"\'>"+e.n+" <em>"+e.y+"</em></button>";});cb.innerHTML=ch;')
                html_parts.append(
                    '<style>.ws-mapbar.mb-evmode .mb-ev{background:none;border:0;padding:0;cursor:pointer;font:inherit;color:inherit}'
                    '.ws-mapbar.mb-evmode .mb-ev i{width:16px;height:16px;margin:-8px 0 0 -8px;background:#b23b2e;opacity:.9}'
                    '.ws-mapbar.mb-evmode .mb-ev.mb-now i{background:#e0a32a;box-shadow:0 0 0 4px rgba(224,163,42,.35)}'
                    '.ws-mapbar.mb-evmode .mb-ev.mb-sel i{box-shadow:0 0 0 4px rgba(35,80,140,.45)}'
                    '.ws-mapbar.mb-evmode .mb-ev:focus{outline:none}.ws-mapbar.mb-evmode .mb-ev:focus-visible i{outline:3px solid #23508c;outline-offset:3px}'
                    '.ws-mapbar.mb-evmode .ws-mb-links{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;overflow:visible}'
                    '.ws-mapbar.mb-evmode .ws-mb-links line{stroke:#23508c;vector-effect:non-scaling-stroke;stroke-width:3}'
                    '.ws-mapbar.mb-evmode .ws-mb-links line.mb-dot{stroke:#6b6b6b;stroke-dasharray:6 6}'
                    '.ws-mapbar.mb-evmode .ws-mb-legend i.mb-ls{display:inline-block;width:26px;height:0;border-top:3px solid #23508c;vertical-align:middle;margin-right:6px;border-radius:0}'
                    '.ws-mapbar.mb-evmode .ws-mb-legend i.mb-ld{display:inline-block;width:26px;height:0;border-top:3px dashed #6b6b6b;vertical-align:middle;margin-right:6px;border-radius:0}'
                    + _x_css +
                    '</style>'
                    f'<div class="ws-mapbar mb-evmode{_x_cls}" id="{mid}">'
                    f'<div class="ws-mb-head">{inline(mb_head)}</div>'
                    f'<div class="ws-mb-map">{_x_map}'
                    f'<svg class="ws-mb-links" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">{_ln}</svg>{_pinh}</div>'
                    + _x_leg +
                    f'<div class="ws-mb-ctl"><button type="button" class="ws-mb-play" aria-label="처음부터 넘겨 보기">▶</button>'
                    f'<input type="range" class="ws-mb-range" min="0" max="{len(_yrs)-1}" value="0" step="1" aria-label="연도 고르기">'
                    f'<span class="ws-mb-yr"></span></div>'
                    f'<div class="ws-mb-read" aria-live="polite"></div>'
                    + _x_box + (f'<div class="ws-mb-src">{inline(_src)}</div>' if _src else '') +
                    f'</div>'
                    f'<script>(function(){{'
                    f'var D={json.dumps(_D, ensure_ascii=False)};'
                    f'var w=document.getElementById("{mid}"),rg=w.querySelector(".ws-mb-range"),yr=w.querySelector(".ws-mb-yr"),'
                    'rd=w.querySelector(".ws-mb-read"),pl=w.querySelector(".ws-mb-play"),ps=w.querySelectorAll(".mb-ev"),ls=w.querySelectorAll(".ws-mb-links line"),'
                    + _x_v +
                    'n=D.y.length,sel=-1;'
                    'function card(k){var e=D.e[k],h="<b>"+e.n+" · "+e.y+"년</b> — "+e.t;'
                    'D.l.forEach(function(l){if(l.a!==k&&l.b!==k)return;var o=D.e[l.a===k?l.b:l.a];'
                    'h+="<br>"+(l.s?"━ ":"┅ ")+o.n+" ("+o.y+") — "+(l.s?"건너간 것: "+l.w:"그냥 같은 때");});return h;}'
                    'function draw(i){i=+i;var Y=D.y[i];'
                    'D.e.forEach(function(e,k){var p=ps[k];p.hidden=e.y>Y;p.classList.toggle("mb-now",e.y>Y-(i>0?D.y[i]-D.y[i-1]:1)&&e.y<=Y);p.classList.toggle("mb-sel",k===sel);});'
                    'D.l.forEach(function(l,k){ls[k].style.display=(D.e[l.a].y>Y||D.e[l.b].y>Y)?"none":"";});'
                    + _x_d +
                    'yr.textContent=Y+"년";'
                    + _x_rd +
                    'rg.value=i;}'
                    'ps.forEach(function(p,k){p.addEventListener("click",function(){sel=(sel===k?-1:k);draw(rg.value);});});'
                    + _x_ev +
                    'rg.addEventListener("input",function(){draw(rg.value);});'
                    'var tm=null;pl.addEventListener("click",function(){if(tm){clearInterval(tm);tm=null;pl.textContent="▶";return;}'
                    'if(window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)").matches){draw(n-1);return;}'
                    'var i=0;sel=-1;draw(0);pl.textContent="■";tm=setInterval(function(){i++;draw(i);if(i>=n-1){clearInterval(tm);tm=null;pl.textContent="▶";}},1100);});'
                    'window.addEventListener("beforeprint",function(){draw(n-1);});'
                    'draw(0);})();</script>')
                in_mb = False
                mb_rows = []
                continue
            if _img and _yrs and _pins:
                mid = f'mb{len(html_parts)}'
                _pinh = ''.join(
                    f'<span class="mb-pin mb-{p["s"]}" style="left:{p["x"]}%;top:{p["y"]}%"><i></i>'
                    f'<b class="mb-lab">{inline(p["n"])} <em></em></b></span>' for p in _pins)
                _leg = ''
                if _base:
                    _leg = (f'<div class="ws-mb-legend"><span><i class="mb-hi"></i>{_base["v"]}{inline(_unit)}보다 높다</span>'
                            f'<span><i class="mb-lo"></i>{_base["v"]}{inline(_unit)}보다 낮다</span>'
                            + (f'<span class="mb-bt">{inline(_base["t"])}</span>' if _base["t"] else '') + '</div>')
                _D = {'y': _yrs, 'p': [{'n': p['n'], 'v': p['v']} for p in _pins], 'u': _unit, 'd': _dec,
                      'b': _base['v'] if _base else None}
                html_parts.append(
                    f'<div class="ws-mapbar" id="{mid}">'
                    f'<div class="ws-mb-head">{inline(mb_head)}</div>'
                    f'<div class="ws-mb-map"><img src="images/{_img}" alt="{_alt.replace(chr(34), "&quot;")}" loading="lazy">{_pinh}</div>'
                    + _leg +
                    f'<div class="ws-mb-ctl"><button type="button" class="ws-mb-play" aria-label="처음부터 넘겨 보기">▶</button>'
                    f'<input type="range" class="ws-mb-range" min="0" max="{len(_yrs)-1}" value="0" step="1" aria-label="연도 고르기">'
                    f'<span class="ws-mb-yr"></span></div>'
                    f'<div class="ws-mb-read" aria-live="polite"></div>'
                    + (f'<div class="ws-mb-src">{inline(_src)}</div>' if _src else '') +
                    f'</div>'
                    f'<script>(function(){{'
                    f'var D={json.dumps(_D, ensure_ascii=False)};'
                    f'var w=document.getElementById("{mid}"),rg=w.querySelector(".ws-mb-range"),yr=w.querySelector(".ws-mb-yr"),'
                    'rd=w.querySelector(".ws-mb-read"),pl=w.querySelector(".ws-mb-play"),ps=w.querySelectorAll(".mb-pin"),mp=w.querySelector(".ws-mb-map"),n=D.y.length;'
                    'var mx=0;D.p.forEach(function(p){p.v.forEach(function(v){if(v>mx)mx=v;});});'
                    'function fmt(v){var m=Math.pow(10,D.d);return (Math.round(v*m+1e-9)/m).toFixed(D.d);}'
                    'function draw(i){i=+i;D.p.forEach(function(p,k){var v=p.v[i],e=ps[k],r=Math.round((8+22*Math.sqrt(v/mx))*Math.max(.55,Math.min(1,mp.clientWidth/700)));'
                    'var dot=e.querySelector("i");dot.style.width=dot.style.height=r+"px";dot.style.marginLeft=dot.style.marginTop=(-r/2)+"px";'
                    'e.classList.toggle("mb-up",D.b!=null&&v>=D.b);e.classList.toggle("mb-dn",D.b!=null&&v<D.b);'
                    'e.querySelector("em").textContent=fmt(v);});'
                    'yr.textContent=D.y[i]+"년";'
                    'var o=D.p.map(function(p){return p;}).sort(function(a,b){return b.v[i]-a.v[i];});'
                    'rd.innerHTML="<b>"+D.y[i]+"년</b> — "+o.map(function(p){return p.n+" <b>"+fmt(p.v[i])+"</b>";}).join(" · ")+(D.u?" ("+D.u+")":"");'
                    'rg.value=i;}'
                    'rg.addEventListener("input",function(){draw(rg.value);});'
                    'var tm=null;pl.addEventListener("click",function(){if(tm){clearInterval(tm);tm=null;pl.textContent="▶";return;}'
                    'if(window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)").matches){draw(n-1);return;}'
                    'var i=0;draw(0);pl.textContent="■";tm=setInterval(function(){i++;draw(i);if(i>=n-1){clearInterval(tm);tm=null;pl.textContent="▶";}},900);});'
                    'addEventListener("resize",function(){draw(rg.value);});'
                    'window.addEventListener("beforeprint",function(){draw(n-1);});'
                    'draw(0);})();</script>')
            in_mb = False
            mb_rows = []
            continue

        # 📑 옆으로 넘기는 장 (:::넘김  :::넘김장 제목  …본문…  :::넘김장 제목  …본문…  :::넘김끝) — 2026-10-12 천대현
        #   "백년 전쟁이랑 장미 전쟁을 위아래로가 아니라 옆으로 넘길 수 있게" — 3-3-4 5단계가 교과서보다 세로로 길었다.
        #   :::비교(그림 두 장만)와 같은 탭·‹이전 다음› 모양에, 안쪽은 평소 처리(빈칸·입담·교과서 상자·그림 그대로, data-id 순서 불변).
        #   닫는 말이 ':::'가 아니라 ':::넘김끝'인 까닭 — 안쪽 블록들이 자기 ':::'를 쓴다. 폰은 옆으로 쓸어 넘겨도 된다.
        #   숨긴 장의 입력칸도 DOM에 그대로 있어 채점·제출에 빠지지 않는다. 인쇄는 전부 펼친다. 스크립트는 블록 안에 둔다(옛 발행본 국소 주입용).
        if stripped == ':::넘김' or stripped.startswith(':::넘김 '):
            in_sw = True; sw_id = 'sw%d' % len(html_parts); sw_titles = []
            # 2026-10-12 사회 7-4(천대현 «다 채운 뒤에 읽는 내용도 카드 뉴스 형식으로») — ':::넘김 카드뉴스 | 머리말'
            #   장마다 제목을 크게 보이고 그림을 위에 꽉 채운다. 탭은 번호 점으로.
            _opt, _, _hd = stripped[len(':::넘김'):].partition('|')
            _news = '카드뉴스' in _opt
            sw_news = _news
            html_parts.append(f'<div class="ws-sw{" sw-news" if _news else ""}" id="{sw_id}" data-cur="0">'
                              + (f'<div class="ws-sw-head">{inline(_hd.strip())}</div>' if _news and _hd.strip() else '')
                              + '<div class="ws-sw-tabs" role="tablist"><!--sw-tabs--></div><div class="ws-sw-stage">')
            continue
        if in_sw and stripped.startswith(':::넘김장'):
            _t = stripped[len(':::넘김장'):].strip()
            _i = len(sw_titles); sw_titles.append(_t)
            html_parts.append(('</section>' if _i else '') +
                              f'<section class="ws-sw-pane" data-i="{_i}"{"" if _i == 0 else " hidden"}><h3 class="ws-sw-h">{inline(_t)}</h3>')
            continue
        if in_sw and stripped == ':::넘김끝':
            _n = len(sw_titles)
            _tabs = ''.join(f'<button type="button" role="tab" class="ws-sw-tab{" on" if k == 0 else ""}" onclick="swGo(\'{sw_id}\',{k})"{(" aria-label=" + chr(34) + re.sub(r"<[^>]+>", "", inline(t)) + chr(34)) if sw_news else ""}>{(str(k + 1) if sw_news else inline(t))}</button>'
                            for k, t in enumerate(sw_titles))
            for _k in range(len(html_parts) - 1, -1, -1):
                if '<!--sw-tabs-->' in html_parts[_k]:
                    html_parts[_k] = html_parts[_k].replace('<!--sw-tabs-->', _tabs); break
            html_parts.append(
                ('</section>' if _n else '') + '</div>'
                f'<div class="ws-sw-nav"><button type="button" onclick="swStep(\'{sw_id}\',-1)">‹ 이전</button>'
                f'<span class="ws-sw-count"><b>1</b> / {_n}</span>'
                f'<button type="button" onclick="swStep(\'{sw_id}\',1)">다음 ›</button></div></div>'
                '<script>(function(){if(!window.swGo){'
                'window.swGo=function(id,i){var g=document.getElementById(id);if(!g)return;var ps=g.querySelectorAll(".ws-sw-pane"),n=ps.length;i=((i%n)+n)%n;'
                'ps.forEach(function(e){e.hidden=(+e.dataset.i!==i);});g.querySelectorAll(".ws-sw-tab").forEach(function(e,k){e.classList.toggle("on",k===i);e.setAttribute("aria-selected",k===i);});'
                'var c=g.querySelector(".ws-sw-count b");if(c)c.textContent=i+1;g.dataset.cur=i;};'
                'window.swStep=function(id,d){var g=document.getElementById(id);if(g)swGo(id,(+(g.dataset.cur||0))+d);};}'
                f'var g=document.getElementById("{sw_id}"),x0=null,y0=null;if(!g)return;'
                'g.querySelector(".ws-sw-stage").addEventListener("touchstart",function(e){x0=e.touches[0].clientX;y0=e.touches[0].clientY;},{passive:true});'
                'g.querySelector(".ws-sw-stage").addEventListener("touchend",function(e){if(x0===null)return;var dx=e.changedTouches[0].clientX-x0,dy=e.changedTouches[0].clientY-y0;x0=null;'
                'if(Math.abs(dx)>60&&Math.abs(dx)>1.5*Math.abs(dy)){var t=e.target;if(t.closest&&t.closest("input,textarea,.ws-vcd-track,.ws-mb,.ws-gal,.pk-swipe"))return;'
                f'swStep("{sw_id}",dx<0?1:-1);g.scrollIntoView({{block:"start",behavior:"smooth"}});}}}},{{passive:true}});}})();</script>')
            in_sw = False
            continue

        # 🎙️ 삽화 + 본문 2단 (:::입담 <그림> | <대체텍스트> | <캡션>  …본문(빈칸 포함)…  :::) — 2026-10-02 천대현
        #   "입담 삽화와 글을 2단으로" → 정정: 옆 단은 입담 글이 아니라 **그 단계의 본문(빈칸 문단)**이다.
        #   그래서 안쪽 줄은 모으지 않고 평소 처리(빈칸→입력칸, data-id 순서 그대로)에 흘려보낸다.
        #   여는 줄에서 그림 단을 열고, 닫는 ':::'에서 두 단을 닫는다. 폰(≤640px)은 위아래.
        if stripped.startswith(':::입담'):
            _ip = [x.strip() for x in stripped[len(':::입담'):].strip().split('|')]
            while len(_ip) < 3: _ip.append('')
            _img, _alt, _cap = _ip[:3]
            html_parts.append(
                '<div class="ws-ipdam"><figure class="ipd-fig">'
                f'<img src="images/{_img}" alt="{_alt.replace(chr(34), "&quot;")}" loading="lazy">'
                # 2026-10-12 천대현 «제출용 학습지엔 그림 아래 출처 빼자» — «AI 생성 삽화 · 자체 제작» 꼬리를 뗐다(출처는 images/CREDITS.md «입담 삽화»).
                + (f'<figcaption>{inline(_cap)}</figcaption>' if _cap else '') + '</figure>'
                '<div class="ipd-t">')
            in_ipd = True
            continue
        if in_ipd and stripped == ':::':
            html_parts.append('</div></div>')
            in_ipd = False
            continue

        # ↔️ 자료 + 발문 2단 (:::2단 [비율]  …왼쪽…  :::다음칸  …오른쪽…  :::) — 2026-10-02 천대현
        #   "활동하기 내용들을 비율을 좀 조정하면 학습지 길이를 줄일 수 있지 않을까?"
        #   그래프(660px)·플립 카드 아래에 💬 질문과 답 칸이 따로 쌓여 활동 2가 1,638px였다.
        #   자료 왼쪽 · 질문과 답 칸 오른쪽. 안쪽은 평소 처리(그래프·플립·입력칸 그대로, data-id 순서 불변).
        #   ⚠️ 안쪽 블록(그래프·플립 등)은 이 처리기보다 앞에서 자기 닫는 ':::'를 먼저 가져간다 — 순서를 바꾸지 말 것.
        # ↪️ :::이어서 [| 태그] … ::: — 2026-10-07 사회 7-2(천대현 «10년 동안 무엇이 달라졌을까?는 위 지도와 함께 한 눈에»)
        #   바로 앞 교과서 상자(:::교과서 또는 :::2단 … 교과서)를 닫지 않고 그 안에 이어 넣는다. 안쪽은 평소대로 처리.
        if stripped.startswith(':::이어서') and not in_2c:
            _lab = stripped.partition('|')[2].strip()
            _k = len(html_parts) - 1
            while _k >= 0 and html_parts[_k].strip() in ('', '<br>'):
                _k -= 1
            if _k >= 0 and html_parts[_k] == '<!--tb-end--></div>':
                del html_parts[_k:]
            elif _k >= 0 and html_parts[_k].startswith('<div class="ws-tb">') and html_parts[_k].endswith('</div>'):
                html_parts[_k] = html_parts[_k][:-len('</div>')]; del html_parts[_k + 1:]
            else:
                html_parts.append('<div class="ws-tb">')
            html_parts.append('<div class="ws-tb-join">' + (f'<div class="ws-tb-tag ws-tb-tag2">{inline(_lab)}</div>' if _lab else ''))
            in_follow = True
            continue
        if in_follow and stripped == ':::':
            if in_table:   # 표는 «표 아닌 다음 줄»에서 닫히므로 여기서 먼저 닫는다
                html_parts.append('</table>'); in_table = False; table_row_idx = 0
            html_parts.append('</div>')
            html_parts.append('<!--tb-end--></div>')
            in_follow = False
            continue
        # 🗂 정리표 (:::정리표 [제목] … 마크다운 표 … :::) — 2026-11-16 천대현 5-1 «세 혁명 표를 공적인 용어로, 정리표 형식과 양식에 맞게»
        #   안의 표를 남색 머리줄·옅은 남색 구분 칸으로 꾸민다. 표 처리는 평소대로(빈칸 칸·표 번호 그대로).
        #   CSS는 이 블록을 쓴 차시에만 싣는다 — 다른 차시 출력은 글자 하나까지 그대로.
        if stripped.startswith(':::정리표') and not in_2c:
            if in_table:
                html_parts.append('</table>'); in_table = False; table_row_idx = 0
            _st = stripped[len(':::정리표'):].strip()
            _head = ''
            if not sum_css:
                sum_css = True
                _dd = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ws_design')
                _head = '<style>' + open(os.path.join(_dd, 'sumtable.css'), encoding='utf-8').read() + '</style>'
            html_parts.append(_head + '<div class="ws-sum">' + (f'<div class="ws-sum-t">{inline(_st)}</div>' if _st else ''))
            in_sum = True
            continue
        if in_sum and stripped == ':::':
            if in_table:
                html_parts.append('</table>'); in_table = False; table_row_idx = 0
            html_parts.append('</div>')
            in_sum = False
            continue
        if stripped.startswith(':::2단'):
            # 2026-10-07 사회 7-2 천대현 «생각 열기 아래 지도·표가 따로 논다» — `교과서 | 태그 글`을 붙이면
            #   2단 전체를 :::교과서 상자와 같은 황토 테두리·태그로 감싸 바로 위 교과서 상자에 이어 붙인다.
            _head, _, _tblab = stripped.partition('|')
            _opts = _head[len(':::2단'):].split()
            _tb2 = '교과서' in _opts
            _r = next((o for o in _opts if ':' in o), '1.2:1')
            _mid = '가운데' in _opts          # 2026-10-02: 사진 + 짧은 설명 — 글을 세로 가운데에(천대현 «예쁘게»)
            _card = '카드' in _opts           # 오른쪽 단을 설명 카드로
            _keep = '폰도2단' in _opts       # 2026-10-06 사회 7-1: 위치·영역 지도 두 장 — 폰에서도 나란히(쌓으면 단계가 173px 길어졌다)
            try:
                _a, _b = [float(x) for x in _r.split(':')]
            except Exception:
                _a, _b = 1.2, 1.0
            _cls = 'ws-2c' + (' c2-mid' if _mid else '') + (' c2-card' if _card else '') + (' c2-keep' if _keep else '')
            if _tb2:
                # 바로 앞이 :::교과서 상자면 그 상자를 닫지 않고 안에 이어 넣는다(두 상자가 떨어져 보이지 않게).
                _k = len(html_parts) - 1
                while _k >= 0 and html_parts[_k].strip() in ('', '<br>'):   # 빈 줄이 <br>로 들어온다
                    _k -= 1
                if _k >= 0 and html_parts[_k].startswith('<div class="ws-tb">') and html_parts[_k].endswith('</div>'):
                    html_parts[_k] = html_parts[_k][:-len('</div>')]
                    del html_parts[_k + 1:]
                    html_parts.append(f'<div class="ws-tb-join"><div class="ws-tb-tag ws-tb-tag2">{inline(_tblab.strip() or "📕 교과서")}</div>')
                    _tb2 = 'join'
                else:
                    html_parts.append(f'<div class="ws-tb ws-tb-2c"><div class="ws-tb-tag">{inline(_tblab.strip() or "📕 교과서")}</div>')
            html_parts.append(f'<div class="{_cls}" style="grid-template-columns:minmax(0,{_a}fr) minmax(0,{_b}fr)"><div class="c2-a">')
            in_2c = True
            in_2c_tb = _tb2
            continue
        if in_2c and stripped == ':::다음칸':
            html_parts.append('</div><div class="c2-b">')
            continue
        # 2026-10-12 사회 7-3: 2단 안의 :::해설·:::gallery 는 이 처리기보다 뒤에 있다 — 그 닫힘(':::')을 여기서 먹지 않는다
        if in_2c and stripped == ':::' and not in_read and not in_gallery:
            html_parts.append('</div></div>' + ('</div>' if in_2c_tb == 'join' else ''))   # join = 이음 칸
            if in_2c_tb:
                html_parts.append('<!--tb-end--></div>')   # 교과서 상자 닫힘 — :::이어서 가 다시 열 수 있게 표식
            in_2c = False; in_2c_tb = False
            continue

        # 📖 표·도식을 읽는 자리 (:::해설 ... :::) — 2026-09-03 천대현
        #   계열이 셋이 된다: 파랑=쓰는 곳(빈칸) · 황토=교과서를 펴는 곳 · 회색=읽는 곳.
        #   표 아래 해설이 본문 문단과 같은 모양이라 "여기도 빈칸이 있나" 하고 보게 됐다.
        #   입력칸을 만들지 않는다 — 이 블록은 읽기 전용이다.
        if stripped.startswith(':::해설'):
            in_read = True
            read_lines = []
            continue
        if in_read:
            if stripped == ':::':
                # 2026-10-06 사회 7-1: 해설 안 표 — 종전엔 줄마다 <p>라 파이프가 그대로 나갔다(-0.77 같은 병).
                body = ''; _tb = []
                for x in read_lines + ['']:
                    if x.startswith('|'):
                        _tb.append(x); continue
                    if _tb:
                        body += _fold_table(_tb, inline); _tb = []
                    if x:
                        body += f'<p>{inline(x)}</p>'
                html_parts.append(
                    '<div class="ws-read"><div class="ws-read-tag">읽고 넘어가는 곳</div>'
                    + body + '</div>')
                in_read = False
                read_lines = []
            elif stripped:
                read_lines.append(stripped)
            continue

        # ▶️ 영상 자리 (:::영상 <유튜브ID> | <포스터> | <제목> | <메타> | <대체텍스트>) — 2026-09-17 천대현
        #   "사진이 들어가는 자리에 관련 영상을 바로 재생할 수 있도록."
        #   🔑 설계의 핵심 = **기존 사진을 그대로 포스터로 쓴다.** 사진이 사라지고 영상이
        #      오는 것이 아니라, 그 사진을 누르면 그 자리에서 영상이 된다.
        #   🔴 클릭 전에는 유튜브에 요청이 가지 않는다(lite embed) — 이유 셋:
        #      ① 한 페이지에 iframe 넷이면 폰에서 무겁다 ② 학교 네트워크가 유튜브를
        #      막아도 페이지는 멀쩡하다 ③ 열지 않은 영상까지 추적당하지 않는다.
        #   ⚠️ figcaption에 **원본 링크**를 함께 둔다 — 임베드가 막히는 망에서 유일한 탈출구다.
        #   ⚠️ 한 줄 블록이다(닫는 ::: 없음). 설명은 주변 blockquote가 맡는다.
        if stripped.startswith(':::영상'):
            _vp = [x.strip() for x in stripped[len(':::영상'):].strip().split('|')]
            while len(_vp) < 5: _vp.append('')
            _vid, _pos, _ttl, _meta, _alt = _vp[:5]
            # 2026-11-12 사회 8-7~8 — «ID@179»면 179초에서 멈춘다(그 뒤에 카드 답 낱말이 나오는 영상). opt-in·«@» 없으면 출력 그대로.
            #   ytPlay(JS)는 그대로 두고 data-yt에 쿼리를 붙인다 — 뒤에 붙는 «?rel=0…»는 x= 값으로 흘려 보낸다.
            _yt = _vid
            if '@' in _vid:
                _vid, _end = _vid.split('@', 1)
                _yt = f'{_vid}?end={_end.strip()}&rel=0&x='
            if _vid:
                _lnk = f'https://www.youtube.com/watch?v={_vid}'
                html_parts.append(
                    '<figure class="ws-vid">'
                    f'<button type="button" class="vid-poster" data-yt="{_yt}" '
                    f'aria-label="영상 재생 — {_ttl}" '
                    'onclick="ytPlay(this)">'
                    + (f'<img src="images/{_pos}" alt="{_alt}" loading="lazy">' if _pos else '')
                    + '<span class="vid-scrim"></span><span class="vid-play"></span>'
                    + (f'<span class="vid-badge">▶ 영상 · {inline(_meta.split("·")[-1].strip())}</span>'
                       if _meta else '<span class="vid-badge">▶ 영상</span>')
                    + '</button>'
                    f'<figcaption><b>{inline(_ttl)}</b>'
                    f'<span class="vid-meta">{inline(_meta)} · '
                    f'<a href="{_lnk}" target="_blank" rel="noopener">유튜브에서 열기</a></span>'
                    '</figcaption></figure>')
            continue

        # 🧩 모자이크 (:::모자이크 [머리말] ... :::) — 2026-09-15 천대현
        #   "갈등·분쟁에서 갑자기 협력으로 넘어가는 2단계→3단계 연결이 매끄럽지 않다.
        #    세계 대전 사례와 최근 AI 속도 조절을 이미지로 «연결 기반»으로 넣자.
        #    여러 가지를 모자이크 형태로."
        #   🔴 왜 :::gallery 가 아닌가 — 여기서 학생이 얻어야 하는 것은 «이 많은 것이
        #      다 혼자서는 못 푸는 일»이라는 **한눈에 오는 느낌**이다. 한 장씩 넘기면
        #      그 «겹쳐 보임»이 사라지고, 넘기는 수고만 남는다.
        #   행 규약:  <라벨> | <이미지파일> | <대체텍스트> | <누르면 열리는 설명>
        #   ⚠️ 2열 고정이다(폰도 2열). 한 줄로 늘어놓으면 그냥 figrow 이고 모자이크가 아니다.
        #   ⚠️ 타일은 object-fit:cover 로 4:3에 맞춰 자른다 — 글자가 들어 있는 사진은
        #      위아래 11%가 깎이는 것을 감안해 고를 것(현수막 문구가 잘리면 뜻이 반쯤 죽는다).
        if stripped.startswith(':::모자이크'):
            in_mos = True; mos_items = []
            _mh = stripped[len(':::모자이크'):].strip()
            mos_head = _mh[1:_mh.index(']')].strip() if _mh.startswith('[') and ']' in _mh else ''
            continue
        if in_mos:
            if stripped == ':::':
                if mos_items:
                    cells = ''.join(
                        '<figure class="ws-mos-cell" tabindex="0" role="button" '
                        f'aria-label="{lab} — 눌러서 설명 보기" '
                        'onclick="this.classList.toggle(\'on\')" '
                        'onkeydown="if(event.key===\'Enter\'||event.key===\' \')'
                        '{event.preventDefault();this.classList.toggle(\'on\');}">'
                        f'<span class="mos-shot"><img src="images/{src}" alt="{alt}" loading="lazy">'
                        f'<span class="mos-badge">{inline(lab)}</span></span>'
                        f'<figcaption class="mos-note">{inline(note)}</figcaption></figure>'
                        for lab, src, alt, note in mos_items)
                    html_parts.append(
                        '<div class="ws-mos">'
                        + (f'<div class="ws-mos-head">{inline(mos_head)}</div>' if mos_head else '')
                        + f'<div class="ws-mos-grid">{cells}</div></div>')
                in_mos = False; mos_items = []
                continue
            if '|' in stripped:
                _p = [x.strip() for x in stripped.strip('|').split('|')]
                while len(_p) < 4: _p.append('')
                mos_items.append((_p[0], _p[1], _p[2], _p[3]))
            continue

        if stripped.startswith(':::gallery'):
            in_gallery = True
            gallery_items = []
            gallery_title = stripped[len(':::gallery'):].strip()
            continue
        if in_gallery:
            if stripped == ':::':
                if gallery_items:
                    gid = f'gal{len(html_parts)}'
                    slides = ''.join(
                        f'<figure class="ws-gal-slide" data-i="{i}"{"" if i==0 else " hidden"}>'
                        f'<img src="{src}" alt="{cap}" loading="lazy">'
                        f'<figcaption><b>{inline(tag)}</b> {inline(cap)}</figcaption></figure>'
                        for i,(tag,cap,src) in enumerate(gallery_items))
                    dots = ''.join(
                        f'<button class="ws-gal-dot{" on" if i==0 else ""}" '
                        f'onclick="galGo(\'{gid}\',{i})">{inline(t)}</button>'
                        for i,(t,_,_) in enumerate(gallery_items))
                    html_parts.append(
                        f'<div class="ws-gal" id="{gid}" data-n="{len(gallery_items)}">'
                        f'<div class="ws-gal-head">{inline(gallery_title)}</div>'
                        f'<div class="ws-gal-tabs">{dots}</div>'
                        f'<div class="ws-gal-stage">{slides}</div>'
                        f'<div class="ws-gal-nav">'
                        f'<button onclick="galStep(\'{gid}\',-1)">‹ 이전</button>'
                        f'<span class="ws-gal-count"><b>1</b> / {len(gallery_items)}</span>'
                        f'<button onclick="galStep(\'{gid}\',1)">다음 ›</button></div></div>')
                in_gallery = False
                gallery_items = []
                continue
            m_g = re.match(r'!\[(.*?)\]\(([^)]+)\)\s*$', stripped)
            if m_g:
                cap, src = m_g.group(1), m_g.group(2)
                tag, _, rest = cap.partition('|')      # "1월 · 귀족|새해 잔치…" 형식
                gallery_items.append((tag.strip(), rest.strip() or tag.strip(), src))
            continue

        if stripped == ':::figrow':
            in_figrow = True
            figrow_items = []
            continue
        if in_figrow:
            if stripped == ':::':
                if figrow_items:
                    html_parts.append(f'<div class="ws-figrow">{"".join(figrow_items)}</div>')
                in_figrow = False
                figrow_items = []
                continue
            m_ri = re.match(r'!\[(.*?)\]\(([^)]+)\)\s*$', stripped)
            if m_ri:
                cap, src = m_ri.group(1), m_ri.group(2)
                fc = f'<figcaption>{inline(cap)}</figcaption>' if cap else ''
                figrow_items.append(
                    f'<figure class="ws-figrow-item"><img src="{src}" alt="{cap}" loading="lazy">{fc}</figure>'
                )
            continue

        # 빈 div (서술형 답안 칸) → 서술형 textarea로 변환 (제출 수합·세특용 data-id essay-N)
        if '<div style="height:' in stripped:
            essay_count += 1
            elbl = last_heading or f'서술{essay_count}'
            html_parts.append(f'<textarea class="essay-input" data-id="essay-{essay_count}" data-label="{elbl}" placeholder="자기 생각을 자유롭게 써 보세요"></textarea>')
            continue

        # 반/번/이름 줄은 학생 정보라 빈칸 매칭 스킵
        if re.search(r'\*\*반:\*\*.*\*\*번:\*\*.*\*\*이름:\*\*', line):
            # 이미 상단에 student-info 입력란이 있으므로 이 줄 자체를 스킵
            continue

        # 빈칸을 input으로 교체
        blanks = list(blank_pattern.finditer(line))
        if blanks:
            new_line = line
            offset = 0
            for b in blanks:
                if answer_idx < len(answers):
                    answer = answers[answer_idx]
                    input_width = max(len(answer) * 16 + 20, 60)
                    extra_class = ' no-score' if in_step0 else ''
                    input_html = (
                        f'<input type="text" class="blank-input{extra_class}" '
                        f'data-answer="{answer}" '
                        f'data-id="{answer_idx + 1}" '
                        f'style="width:{input_width}px" '
                        f'placeholder="">'
                    )
                    start = b.start() + offset
                    end = b.end() + offset
                    new_line = new_line[:start] + input_html + new_line[end:]
                    offset += len(input_html) - (b.end() - b.start())
                    answer_idx += 1
                    if not in_step0:
                        total_blanks += 1
            line = new_line

        # 마크다운 → HTML
        stripped = line.strip()

        # 2026-08-31: 접힌 블록은 '>' 줄이 이어지는 동안만 유효. 헤딩·표·이미지·빈 줄이
        #   오면 여기서 한 번에 닫는다(닫기를 여러 분기에 흩뿌리면 반드시 하나를 빠뜨린다).
        if in_fold and not stripped.startswith('>'):
            if fold_tbl:
                html_parts.append(_fold_table(fold_tbl, inline)); fold_tbl = []
            html_parts.append('</div></details>')
            in_fold = False

        # 이미지/영상 ![캡션](src) → figure (2026-05-30: 본문 사료/figure 렌더. wiki-embed ![[..]]는 위에서 이미 제거됨)
        # 2026-06-15: src가 .mp4/.webm 이면 <video> 렌더 (대운하 설명 영상 등 학습지 임베드)
        m_img = re.match(r'!\[(.*?)\]\(([^)]+)\)\s*$', stripped)
        if m_img:
            cap, src = m_img.group(1), m_img.group(2)
            fc = f'<figcaption>{inline(cap)}</figcaption>' if cap else ''
            if re.search(r'\.(mp4|webm|mov)(\?|$)', src, re.I):
                vtype = 'video/webm' if re.search(r'\.webm', src, re.I) else 'video/mp4'
                html_parts.append(
                    f'<figure class="ws-fig"><video class="ws-fig-video" controls preload="metadata" '
                    f'playsinline><source src="{src}" type="{vtype}">동영상을 재생할 수 없습니다.</video>{fc}</figure>')
            else:
                # 2026-09-02: 애니메이션 이미지에는 '다시 보기' 버튼을 단다.
                #   WCAG 2.2.2를 지키려 loop=1로 구웠더니(룰 -0.82) 한 번 지나가면 다시 못 본다.
                #   재생 버튼은 사용자에게 제어를 주므로 접근성과 재시청을 동시에 만족한다.
                if _is_animated(src, out_path):
                    aid = f'anim{len(html_parts)}'
                    html_parts.append(
                        f'<figure class="ws-fig ws-anim"><img id="{aid}" src="{src}" alt="{cap}" '
                        f'data-src="{src}" loading="lazy">'
                        f'<div class="ws-anim-ctl"><button type="button" onclick="replayAnim(\'{aid}\')">'
                        f'▶ 다시 보기</button><span>한 번 재생됩니다</span></div>{fc}</figure>')
                else:
                    # 2026-10-23 사회 검토(4-3-2 후추의 길 지도) — 폰 폭에서 1200px 지도 글자가 6px 안팎이라 못 읽는다.
                    #   그림을 원본 링크로 감싸 누르면 새 탭에서 크게 열린다(새 탭이라 입력한 답은 그대로).
                    html_parts.append(f'<figure class="ws-fig"><a class="ws-fig-zoom" href="{src}" target="_blank" rel="noopener" title="눌러서 크게 보기">'
                                      f'<img src="{src}" alt="{cap}" loading="lazy"></a>{fc}</figure>')
            continue

        # 헤딩
        if stripped.startswith('#### '):
            last_heading = _hlabel(stripped[5:])
            html_parts.append(f'<h4>{inline(stripped[5:])}</h4>')
        elif stripped.startswith('### '):
            last_heading = _hlabel(stripped[4:])
            html_parts.append(f'<h3>{inline(stripped[4:])}</h3>')
        elif stripped.startswith('## '):
            last_heading = _hlabel(stripped[3:])
            html_parts.append(f'<h2>{inline(stripped[3:])}</h2>')
        elif stripped.startswith('# '):
            html_parts.append(f'<h1>{inline(stripped[2:])}</h1>')
        # 테이블
        elif stripped.startswith('|'):
            if not in_table:
                html_parts.append('<table>')
                in_table = True
                table_idx += 1
                table_row_idx = 0
            if re.match(r'^\|[\s\-:|]+\|$', stripped):
                continue
            cells = [c.strip() for c in stripped.split('|')[1:-1]]

            # 셀 내 전각 공백만 있는 칸 감지 (\u3000 = 전각 공백)
            # strip 전 원본으로 빈칸 감지 (strip()이 전각 공백을 제거하므로)
            cells_raw = stripped.split('|')[1:-1]

            def is_blank_cell_raw(c):
                """전각 공백이나 일반 공백만으로 구성된 셀 (원본 기준)"""
                return bool(re.match(r'^[\u3000\s]+$', c)) and len(c.strip('\u3000').strip()) == 0 and len(c) > 1

            has_blank_cells = any(is_blank_cell_raw(c) for c in cells_raw[1:])  # 첫 셀 제외
            # OX 판별: 마지막 셀만 비어있고, 다른 셀에 문장이 있으면 OX
            is_ox = (len(cells_raw) >= 3
                     and is_blank_cell_raw(cells_raw[-1])
                     and not is_blank_cell_raw(cells_raw[1])
                     and len(cells[1]) > 10)

            if is_ox:
                # OX 테이블 (먼저 체크)
                if is_blank_cell_raw(cells_raw[-1]):
                    ox_answer = ''
                    if ox_idx < len(ox_answers):
                        ox_answer = ox_answers[ox_idx]['answer']
                        ox_idx += 1
                        total_ox += 1
                    # 2026-10-20 문항 문장을 data-label로 — 정리 시트에 group_N 대신 문장이 뜬다(7-3 피드백 시험 판정 지적)
                    ox_lbl = re.sub(r'<[^>]+>|[*_`]', '', cells[1])
                    ox_lbl = re.sub(r'\s+', ' ', ox_lbl).strip()[:60].replace('"', '&quot;')
                    cells[-1] = (
                        f'<div class="ox-group" data-answer="{ox_answer}" data-label="{ox_lbl}">'
                        f'<button class="ox-btn" onclick="selectOX(this,\'O\')">O</button>'
                        f'<button class="ox-btn" onclick="selectOX(this,\'X\')">X</button>'
                        f'</div>'
                    )

            elif has_blank_cells:
                # 보기 버튼 테이블: 정답 파일에서 같은 테이블/행의 정답 가져오기
                answer_row = None
                if table_idx < len(answer_tables) and table_row_idx < len(answer_tables[table_idx]):
                    answer_row = answer_tables[table_idx][table_row_idx]

                for ci in range(len(cells)):
                    cell = cells[ci]
                    if ci > 0 and ci < len(cells_raw) and is_blank_cell_raw(cells_raw[ci]):
                        # 이 셀은 빈칸 → 보기 버튼으로 변환
                        correct_answer = ''
                        if answer_row and ci < len(answer_row):
                            # 정답에서 **답** 추출
                            m = re.search(r'\*\*(.+?)\*\*', answer_row[ci])
                            if m:
                                correct_answer = m.group(1)

                        if correct_answer:
                            # 같은 열의 모든 정답을 보기 옵션으로 수집
                            options = set()
                            for row in answer_tables[table_idx][1:]:  # 헤더 제외
                                if ci < len(row):
                                    m2 = re.search(r'\*\*(.+?)\*\*', row[ci])
                                    if m2:
                                        options.add(m2.group(1))
                            options = list(options)
                            import random
                            random.shuffle(options)

                            blank_table_count += 1
                            btns = ''.join(
                                # 2026-10-12 보기 문장 속 작은따옴표가 onclick JS를 깨뜨리던 것(역사 2-2-2 «'모든 시민의 평등'» 12개 버튼) — \' 로 이스케이프
                                f'<button class="choice-btn" onclick="selectChoice(this,\'{opt.replace(chr(92), chr(92)*2).replace(chr(39), chr(92)+chr(39)).replace(chr(34), "&quot;")}\')" '
                                f'data-answer="{correct_answer.replace(chr(34), "&quot;")}">{opt}</button>'
                                for opt in options
                            )
                            cells[ci] = f'<div class="choice-group" data-id="tbl-{blank_table_count}">{btns}</div>'
                            total_blanks += 1

            table_row_idx += 1
            html_parts.append('<tr>' + ''.join(f'<td>{inline(c)}</td>' for c in cells) + '</tr>')
        else:
            if in_table:
                html_parts.append('</table>')
                in_table = False
                table_row_idx = 0
            # 콜아웃
            # 2026-08-31: '> [!타입]- 제목' (뒤에 하이픈) = 접힌 블록 → <details>.
            #   빈칸 답이 바로 아래 R3 인용에 그대로 보여 학생이 교과서를 안 펴던 문제(실측 56%,
            #   최근 차시는 100%)를 풀기 위해 도입. 원문을 '채운 뒤 펼쳐 확인'하는 자리로 옮긴다.
            #   Obsidian 표준 접기 문법과 같아 볼트에서도 접힌 상태로 보인다.
            # 🔴 2026-09-04: '+' 도 받는다(옵시디언 표준과 동일 — '+' = 처음부터 펼침).
            #   §15 카드 목록에서 '핵심 낱말 하나만 펼쳐 둔다'를 쓰려면 필요하다.
            #   ⚠️ 같이 고친 것: 접기가 연달아 올 때 이전 블록의 '</div>'를 안 닫아
            #   div가 어긋나던 버그. 카드를 줄줄이 놓는 순간 바로 드러난다.
            m_fold = re.match(r'> \[!([^\]]+)\]([-+])\s*(.*)', stripped)
            if m_fold:
                if in_fold:
                    html_parts.append('</div></details>')
                ftype, fmark, ftitle = m_fold.group(1), m_fold.group(2), m_fold.group(3)
                # 2026-10-27 역사 4-3-2(천대현 «관련 자료와 함께 2단으로») — 제목 끝 «| 2단» = 접힘 안 그림 왼쪽 · 글 오른쪽(폰은 위아래)
                _f2c = bool(re.search(r'\|\s*2단\s*$', ftitle))
                if _f2c:
                    ftitle = re.sub(r'\s*\|\s*2단\s*$', '', ftitle)
                html_parts.append(
                    f'<details class="ws-fold ws-fold-{ftype}{" ws-fold-2c" if _f2c else ""}"{" open" if fmark == "+" else ""}>'
                    f'<summary>{inline(ftitle) or "펼쳐 보기"}</summary>'
                    f'<div class="ws-fold-body">')
                in_fold = True
            elif in_fold and stripped.startswith('>'):
                body = stripped[2:] if stripped.startswith('> ') else stripped[1:]
                # 2026-11-24 역사 5-2(천대현 «자료와 글 배치가 언발란스») — «| 2단» 접힘 안 «> ---» = 새 줄(그림 | 글)을 연다.
                #   그림 하나 옆에 글이 세 배로 늘어지던 것을 «그림+그 글» 두 쌍으로 나눈다. 다른 접힘에선 그대로 문단.
                if _f2c and body.strip() == '---':
                    if fold_tbl:
                        html_parts.append(_fold_table(fold_tbl, inline)); fold_tbl = []
                    html_parts.append('</div><div class="ws-fold-body ws-fold-row2" style="border-top: 1px dashed #d8cfbd;">')  # 스타일은 줄 안에 — 이 줄을 안 쓴 판은 바이트 그대로
                    continue
                # 2026-11-24 역사 5-2 철도 접힘 — «> ===» = 2단을 풀고 한 단으로 넓게(가로로 긴 세계 지도). 이 뒤는 그림도 글도 전체 폭.
                if _f2c and body.strip() == '===':
                    if fold_tbl:
                        html_parts.append(_fold_table(fold_tbl, inline)); fold_tbl = []
                    html_parts.append('</div><div class="ws-fold-body ws-fold-wide" style="display: block; border-top: 1px dashed #d8cfbd;">')
                    continue
                # 🔴 2026-09-02: 접기 블록 안의 표도 렌더한다.
                #   룰 -0.77(blockquote 안 표는 파이프가 그대로 노출)이 접기에도 그대로 적용됐다.
                #   '|'로 시작하는 줄을 모아 <table>로 낸다. 구분선(|---|)은 헤더 경계로만 쓴다.
                if body.startswith('|'):
                    fold_tbl.append(body)
                    continue
                if fold_tbl:
                    html_parts.append(_fold_table(fold_tbl, inline)); fold_tbl = []
                # 🔴 2026-09-04: 접기 블록 안의 이미지도 렌더한다 — 룰 -0.77의 네 번째 재현.
                #   8/28 blockquote 이미지 → 8/31 blockquote 표 → 9/2 접기 안 표까지 고쳤는데
                #   '접기 안 이미지'만 남아 있었다. 그래서 3-3-1 장원 평면도가 접기 밖에 놓여
                #   "눌러서 펼치기"인데 이미 보이는 상태였다(천대현 발견).
                _mi = re.match(r'!\[(.*?)\]\((.+?)\)\s*$', body.strip())
                if _mi:
                    _cap, _src = _mi.group(1), _mi.group(2)
                    html_parts.append(
                        f'<figure class="ws-fig"><a class="ws-fig-zoom" href="{_src}" target="_blank" rel="noopener" title="눌러서 크게 보기">'
                        f'<img src="{_src}" alt="{_cap}" loading="lazy"></a>'
                        + (f'<figcaption>{inline(_cap)}</figcaption>' if _cap else '')
                        + '</figure>')
                    continue
                if body.strip():
                    html_parts.append(f'<p>{inline(body)}</p>')
            elif stripped.startswith('> [!'):
                if in_fold:
                    html_parts.append('</div></details>'); in_fold = False
                match = re.match(r'> \[!(\w+)\]\s*(.*)', stripped)
                if match:
                    ctype = match.group(1)
                    ctitle = match.group(2)
                    html_parts.append(f'<div class="callout callout-{ctype}"><strong>{inline(ctitle)}</strong></div>')
            elif stripped.startswith('> '):
                if in_fold:
                    html_parts.append('</div></details>'); in_fold = False
                # 📜 사료 두루마리 — 2026-10-02 천대현 «사료는 두루마리 종이 배경에. 입담과 같은 상자라 구분이 안 된다»
                #   '> (사료: "…" — 출처)' 줄만 골라 양피지 상자로. 출처는 마지막 « — » 뒤.
                _sm = re.match(r'>\s*\(?사료[:：]\s*(.*?)\)?\s*$', stripped)
                if _sm and not re.match(r'>\s*\(사료', stripped) and '"' not in _sm.group(1):
                    sr_buf = [_sm.group(1).strip()]   # 여러 줄 사료 — 다음 > 줄들을 모은다
                    continue
                if _sm:
                    _body = _sm.group(1)
                    _q, _c = (_body.rsplit(' — ', 1) + [''])[:2] if ' — ' in _body else (_body, '')
                    html_parts.append(
                        '<figure class="ws-saryo"><div class="sr-tag">📜 사료</div>'
                        f'<blockquote class="sr-q">{inline(_q)}</blockquote>'
                        + (f'<figcaption class="sr-c">— {inline(_c)}</figcaption>' if _c else '')
                        + '</figure>')
                    continue
                html_parts.append(f'<blockquote>{inline(stripped[2:])}</blockquote>')
            elif stripped == '':
                html_parts.append('<br>')
            elif stripped == '---':
                if in_fold:
                    html_parts.append('</div></details>'); in_fold = False
                html_parts.append('<hr>')
            else:
                if in_fold:
                    html_parts.append('</div></details>'); in_fold = False
                html_parts.append(f'<p>{inline(stripped)}</p>')

    if in_table:
        html_parts.append('</table>')

    content = '\n'.join(html_parts)
    # ✍️ 2026-10-06 천대현 «활동하기 쪽은 개념 정리하는 쪽이랑 다른 디자인» — 9/3 «활동·OX·핵심 3줄·더 생각 가독성» 요청을
    #    그때는 모든 h2·표를 같이 다듬는 것으로 처리해 활동 쪽이 개념 쪽과 똑같은 파란 띠였다.
    #    «해 보는 곳»(✏️ 활동 · ❓ OX · 🧠 핵심 3줄 · 💭 더 생각) 절을 통째로 초록 상자로 감싼다.
    #    h2 태그는 그대로 둔다 — 검증 도구들이 '<h2>' 패턴을 쓴다. data-id·입력칸 불변(감싸기만).
    _DO = ('✏️', '❓', '🧠', '💭')
    _segs = re.split(r'(?=<h2>)', content)
    content = ''.join(
        (f'<section class="ws-do"><div class="ws-do-tag">직접 해 보는 곳</div>{seg}</section>'
         if seg.startswith('<h2>') and (seg[4:].lstrip().startswith(_DO) or seg[4:].lstrip().startswith('✅ OX')) else seg)   # 역사 OX 절은 «✅ OX 퀴즈»(교사용 «✅ … 대조» 절은 감싸지 않는다)
        for seg in _segs)
    # ⭐ 6/18: 활동 입력칸(activity-input)이 든 표는 폭 100% 강제 대신 내용 폭(auto)으로.
    #    짧은 단답 칸(120px)이 넓은 셀에 떠 보이는 비율 깨짐 방지 (21-22 학습지 사고).
    def _mark_act_table(m):
        block = m.group(0)
        if 'activity-input' in block:
            return block.replace('<table>', '<table class="act-table">', 1)
        return block
    content = re.sub(r'<table>.*?</table>', _mark_act_table, content, flags=re.S)

    return title, content, total_blanks, total_ox


# 2026-11-10 천대현(사회② 8-3~4 «도시 내부 경관을 3D나 홀로그램 같은 스타일로 띄워서 경관·지가 변화·경관 변화를 사진이나
#   그래프로 그 안에서 확인», 8-1~2 «로드뷰나 3D뷰로 간접 체험») → 검토판 B3oQu3oY·FyfZNDqR 시험판을 opt-in 블록으로.
#     :::홀로그램 holo_8-3~4.json   ← 그 자리에 3D 도시 모식도(경관·지가·경관 변화, 핀 → 사진·그래프 창)
#     :::둘러보기 tour_8-1~2.json   ← 고르기 카드·그림 옆 «🌐 둘러보기»(360° 사진은 images/pano/, 거리뷰는 새 창 바로가기)
#   자료는 worksheets/ws3d/data/, 실행 파일은 worksheets/ws3d/(three.js r160 MIT, three/LICENSE). 3D는 누를 때만 불러온다.
#   입력칸·data-id·정답은 건드리지 않는다. 블록이 없는 차시는 출력이 이전과 같다.
def _ws3d_dir(out_path):
    return os.path.join(os.path.dirname(os.path.abspath(out_path)), 'ws3d')


# 2026-11-26 천대현(사회② 8-3~4 «중심부와 주변부가 붙어 있어 거리감이 없다 — 학생들이 도심·주거 공업 지역·개발 제한 구역이
#   다 붙어 있냐고 물었다») → 자료 파일에 "dist"가 있으면 홀로그램 아래에 실제 거리 막대(정적 HTML, 3D를 켜지 않아도 보임).
def _holo_dist(d):
    if not d: return ''
    esc = lambda x: str(x).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    mx = float(d.get('max', 12)); rows = ''
    for r in d['rows']:
        w = max(4, min(100, r['km'] / mx * 100))
        rows += (f'<div class="hgd-row" style="--c:{r["color"]}"><span class="hgd-name"><b>{esc(r["zone"])}</b>{esc(r["place"])}</span>'
                 f'<span class="hgd-bar"><i style="width:{w:.1f}%"></i><em>{esc(r["label"])}</em></span></div>')
    b = d.get('beyond')
    if b: rows += (f'<div class="hgd-row hgd-beyond" style="--c:{b["color"]}"><span class="hgd-name"><b>{esc(b["zone"])}</b>{esc(b["text"])}</span>'
                   '<span class="hgd-bar"><i style="width:100%"></i><em>더 바깥 →</em></span></div>')
    return ('<div class="hg-dist"><p class="hgd-title">📏 ' + esc(d['title']) + '<small>' + esc(d['from']) + '</small></p>'
            '<div class="hgd-axis"><span>도심 0km</span><span>' + f'{mx:g}km' + '</span></div>' + rows +
            '<p class="hgd-note">' + esc(d['note']) + '</p><p class="hgd-src">' + esc(d['src']) + '</p></div>')


def render_holo(fname, out_path):
    with open(os.path.join(_ws3d_dir(out_path), 'data', fname), encoding='utf-8') as f:
        data = json.load(f)
    _j = json.dumps(data, ensure_ascii=False).replace('</', '<\\/')
    poster = os.path.join(os.path.dirname(os.path.abspath(out_path)), 'images', 'holo_poster.webp')
    _ps = ' style="background-image:url(images/holo_poster.webp)"' if os.path.exists(poster) else ''
    legend = ''.join(f'<span style="--c:{c}"><i></i>{n}</span>' for c, n in (
        ('#6fe7ff', '도심'), ('#b5a3ff', '부도심'), ('#ffd27a', '주거'), ('#ff9b54', '공업'), ('#6fe39c', '개발 제한 구역'), ('#ffe27a', '지하철')))
    return ('<div class="ws-holo"><p class="hg-lead"><b>🛰️ 홀로그램 도시로 한눈에 보기</b> — 교과서 150~153쪽 그림 속 도시를 3D로 띄웠다. '
            '돌려 보고, 핀을 눌러 진짜 사진과 그래프를 열어 보자. 위 단추로 보기를 바꾸면 땅값이 솟아오르고, 지하철이 놓이면 도시가 바뀌는 모습도 볼 수 있다.</p>'
            '<div class="hg" data-mode="scape">'
            '<div class="hg-top"><div class="hg-title">홀로그램 도시<small>교과서 그림을 옮긴 모식도 · 실제 도시가 아니다 · 거리는 크게 줄였다</small></div>'
            '<div class="hg-modes" role="group" aria-label="보기 바꾸기"><button type="button" data-mode="scape" aria-pressed="true">🏙 경관</button>'
            '<button type="button" data-mode="price" aria-pressed="false">💰 지가</button><button type="button" data-mode="change" aria-pressed="false">⏳ 경관 변화</button></div></div>'
            f'<div class="hg-stage"><div class="hg-legend" aria-hidden="true">{legend}</div>'
            '<div class="hg-scale" aria-hidden="true">지가(땅값)<b></b><em><span>낮다</span><span>높다</span></em></div>'
            '<div class="hg-pins"></div>'
            '<div class="hg-zoom"><button type="button" class="hg-zin" aria-label="가까이">＋</button><button type="button" class="hg-zout" aria-label="멀리">－</button></div>'
            f'<div class="hg-poster"{_ps}><button type="button" class="hg-start">홀로그램 켜기<small>끌어서 돌려 보기 · 핀을 눌러 자료 열기</small></button></div></div>'
            '<div class="hg-ctl"><span>⏳</span><label for="hg-t" style="white-space:nowrap">지하철 놓기</label><input id="hg-t" type="range" min="0" max="100" value="0">'
            '<output for="hg-t">지하철이 놓이기 전</output></div>'
            f'{_holo_dist(data.get("dist"))}'
            '<aside class="hg-panel" aria-live="polite"></aside>'
            '<p class="hg-note">모식도의 높이와 땅값은 교과서 설명을 옮긴 것이다. 실제 수치는 정보 창의 그래프와 사진에서 확인한다.</p>'
            f'<script type="application/json" class="hg-data">{_j}</script></div></div>')


def _apply_3d(h, raw_md, out_path):
    """:::홀로그램이 그린 자리(.hg)·:::둘러보기 자료가 있으면 3D 파일(ws3d/)을 붙인다. 없으면 h 그대로."""
    tour = re.search(r'^:::둘러보기 (\S+)[ \t]*$', raw_md, re.M)
    holo = 'class="hg"' in h
    if not (tour or holo):
        return h
    head = '<script type="importmap">{"imports":{"three":"./ws3d/three/three.module.min.js"}}</script>\n'
    body = ''
    if holo:
        head += '<link rel="stylesheet" href="ws3d/holo.css">\n<style id="ws-holo-css">.ws-holo{margin:14px 0 18px}.ws-holo .hg-lead{margin:0 0 10px;line-height:1.75}</style>\n'
        body += '<script type="module" src="ws3d/holo-ui.js"></script>\n'
    if tour:
        with open(os.path.join(_ws3d_dir(out_path), 'data', tour.group(1)), encoding='utf-8') as f:
            _tj = json.dumps(json.load(f), ensure_ascii=False).replace('</', '<\\/')
        head += '<link rel="stylesheet" href="ws3d/tour.css">\n'
        body += f'<script type="application/json" id="tv-data">{_tj}</script>\n<script type="module" src="ws3d/tour.js"></script>\n'
    h = h.replace('</head>', head + '</head>', 1)
    i = h.rfind('</body>')
    return h[:i] + body + h[i:]


# 2026-11-10 천대현 «용량 줄이기 진행»(학습지 사이트 배포가 10분 넘게 걸려 서버가 버림 → 그림 PNG를 WebP로) —
#   원고 md는 .png 이름 그대로 두고, 같은 이름 .webp가 images/에 있으면 발행본 주소만 .webp로 쓴다.
def _webp(h, out_path):
    _img = os.path.join(os.path.dirname(os.path.abspath(out_path)), 'images')
    def _sub(m):
        p = m.group(1)
        return f'images/{p}.webp' if os.path.exists(os.path.join(_img, p + '.webp')) else m.group(0)
    return re.sub(r'images/([^"\'()<>\s]+?)\.png', _sub, h)


# 2026-11-10 천대현(사회② 8-1~2 검토판 댓글) «더 생각해보기 내용이 텍스트만 덕지덕지 붙어 있는 느낌 — 하나의 학습지처럼
#   통일성 있게 구조화» → 7-6 견본 틀(🎙️ 자리 주기 → 문 A·B → 네 덩어리 시작 말 → 📎 근거 꾸러미)을 세 걸음 카드로 그린다.
#   opt-in 블록이라 이 블록을 쓴 원고만 바뀐다. 입력칸은 만들지 않는다 — 쓰기 칸은 블록 뒤 <div style="height:…">가 그대로 만든다.
#     :::더 생각 | 역할 한 줄 | 할 일 한두 문장                      ← 머리(역할 카드)
#     문 | A | 문 이름 | 설명 | 사진 파일 > 캡션(둘 다 비워도 됨) | 근거1 => 찾을 글 ; 근거2 ; … | 다른 곳 예 칩(선택)
#        ← «=> 찾을 글»이 있으면 누르면 학습지의 그 자리로. 여섯째 칸은 과제 대상(예: 광주) 근거, 일곱째 칸은 «같은 종류, 다른 곳의 예»
#          (11/10 역사 학생 눈: 순천 사례가 «광주» 근거처럼 섞여 있었다)
#     쓰기 | 낱말 | 묻는 말 | 시작 말                                 ← 덩어리(셋~다섯, 제목의 «세/네/다섯 덩어리»는 줄 수대로)
#     끝 | 마지막 안내 한 줄                                          ← (선택) ③ 머리 글, 없으면 기본 문구
_THINK_CSS = """.ws-think{margin:4px 0 6px}
.wt-role{display:flex;gap:12px;align-items:flex-start;background:#fff;border:1px solid #cfe5d5;border-radius:14px;padding:14px 16px}
.wt-role-badge{flex:none;background:#277847;color:#fff;font-weight:800;border-radius:999px;padding:3px 12px;font-size:.8em;line-height:1.6;white-space:nowrap}
.wt-role-t{font-weight:800;font-size:1.04em;line-height:1.5}
.wt-role-d{margin:3px 0 0;line-height:1.7;color:#374151}
.wt-step{display:flex;flex-wrap:wrap;align-items:center;gap:4px 8px;margin:20px 0 9px;font-weight:800;color:#1f5f3a}
.wt-step .n{flex:none;display:inline-grid;place-items:center;width:26px;height:26px;border-radius:50%;background:#277847;color:#fff;font-size:.88em}
.wt-step small{font-weight:500;color:#4b6455;font-size:.86em}
.wt-doors{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}
.wt-door{background:#fff;border:1.5px solid #cfe5d5;border-radius:14px;overflow:hidden;display:flex;flex-direction:column;transition:border-color .15s,box-shadow .15s}
.wt-door img{width:100%;aspect-ratio:16/9;object-fit:cover;display:block;background:#e9efe9}
.wt-cap{display:block;font-size:.76em;line-height:1.45;color:#64748b;padding:5px 14px 0}
.wt-door-b{padding:12px 14px 14px;display:flex;flex-direction:column;gap:6px;flex:1}
.wt-door-h{display:flex;align-items:center;justify-content:space-between;gap:8px}
.wt-door-tag{font-size:.78em;font-weight:800;color:#277847;letter-spacing:.04em}
.wt-pick{font:inherit;font-size:.8em;font-weight:700;border:1.5px solid #277847;color:#277847;background:#fff;border-radius:999px;padding:3px 11px;cursor:pointer;white-space:nowrap}
.wt-door.on{border-color:#277847;box-shadow:0 0 0 3px rgba(47,143,85,.18)}
.wt-door.on .wt-pick{background:#277847;color:#fff}
.wt-door-t{margin:0;font-size:1.04em;font-weight:800;line-height:1.45}
.wt-door-d{margin:0;font-size:.93em;line-height:1.65;color:#374151}
.wt-ev{margin-top:auto;padding-top:8px;border-top:1px dashed #d6e6da}
.wt-ev-h{font-size:.76em;font-weight:700;color:#64748b;margin:0 0 6px}
.wt-chips{display:flex;flex-wrap:wrap;gap:6px}
.wt-ex-h{margin-top:9px}
.wt-ex .wt-chip{background:#fff;border-style:dashed}
.wt-chip{font:inherit;font-size:.82em;line-height:1.45;background:#f1f5f9;border:1px solid #d5dde6;border-radius:999px;padding:3px 10px;color:#334155;text-align:left}
button.wt-chip{cursor:pointer}
button.wt-chip::after{content:' ↗';color:#277847;font-weight:700}
button.wt-chip:hover{background:#e7f2ea;border-color:#9fcdb0}
.wt-write{display:grid;grid-template-columns:repeat(var(--wt-n,4),minmax(0,1fr));gap:10px}
.wt-w{background:#fff;border:1px solid #cfe5d5;border-radius:12px;padding:10px 12px 12px;display:flex;flex-direction:column;gap:4px}
.wt-w .k{display:inline-grid;place-items:center;width:22px;height:22px;border-radius:50%;background:#e3f1e7;color:#277847;font-weight:800;font-size:.8em}
.wt-w b{font-size:1em}
.wt-w .q{font-size:.86em;line-height:1.55;color:#4b5563}
.wt-w .s{margin-top:auto;font-size:.86em;line-height:1.55;font-style:italic;background:#f6faf7;border-radius:8px;padding:6px 8px;color:#1f3d2b}
.wt-pick:focus-visible,.wt-chip:focus-visible{outline:2px solid #277847;outline-offset:2px}
.wt-flash{animation:wtf 2s ease-out}
@keyframes wtf{0%,55%{box-shadow:0 0 0 5px rgba(245,158,11,.6)}100%{box-shadow:0 0 0 0 rgba(245,158,11,0)}}
@media (max-width:860px){.wt-write{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:640px){.wt-doors{grid-template-columns:1fr}.wt-step small{flex-basis:100%;padding-left:34px}}
@media (max-width:430px){.wt-write{grid-template-columns:1fr}.wt-role{flex-direction:column;gap:6px}}
@media (prefers-reduced-motion:reduce){.wt-flash{animation:none;outline:3px solid #f59e0b}.wt-door{transition:none}}
@media print{.wt-door,.wt-w{break-inside:avoid}.wt-pick,button.wt-chip::after{display:none}}"""
_THINK_JS = """(function(){
var RM=window.matchMedia('(prefers-reduced-motion:reduce)');
/* 글을 품은 가장 안쪽 요소 — 글자 조각으로 찾으면 다른 장치(개념 선 단추 등)가 글을 쪼갠 자리를 못 찾는다 */
function find(t){ var C=document.querySelector('.container')||document.body, all=C.getElementsByTagName('*');
  for(var i=0;i<all.length;i++){ var e=all[i];
    if(e.closest('script,style,.ws-think,.lm-layer,.lm-sheet,.gl-layer,.lm-legend')) continue;
    if((e.textContent||'').indexOf(t)<0) continue;
    var deeper=false; for(var k=0;k<e.children.length;k++){ if((e.children[k].textContent||'').indexOf(t)>=0){ deeper=true; break; } }
    if(!deeper) return e; }
  return null; }
[].forEach.call(document.querySelectorAll('.ws-think'),function(box){
  var doors=[].slice.call(box.querySelectorAll('.wt-door'));
  doors.forEach(function(d){ var b=d.querySelector('.wt-pick'); if(!b) return;
    b.addEventListener('click',function(){ var on=!d.classList.contains('on');
      doors.forEach(function(x){ x.classList.remove('on'); var y=x.querySelector('.wt-pick'); if(y){ y.setAttribute('aria-pressed','false'); y.textContent='이 문으로'; } });
      if(on){ d.classList.add('on'); b.setAttribute('aria-pressed','true'); b.textContent='이 문 ✓'; } }); });
  [].forEach.call(box.querySelectorAll('button.wt-chip[data-go]'),function(c){
    c.addEventListener('click',function(){ var el=find(c.dataset.go); if(!el) return;
      var t=el.closest('figure,.pk-card,.ws-pick,.ws-read,li,p,blockquote')||el;
      t.scrollIntoView({block:'center',inline:'nearest',behavior:RM.matches?'auto':'smooth'});
      t.classList.remove('wt-flash'); void t.offsetWidth; t.classList.add('wt-flash');
      setTimeout(function(){ t.classList.remove('wt-flash'); },2100); }); });
});
})();"""


def render_think(head, rows, first=True):
    """:::더 생각 블록 → 세 걸음 카드(역할 · ① 문 고르기 · ② 네 덩어리 · ③ 쓰기 안내). first=True면 CSS·JS를 한 번 싣는다."""
    from html import escape as _e
    role, _, task = head.lstrip('|').partition('|')
    doors = [r for r in rows if r and r[0] == '문']
    writes = [r for r in rows if r and r[0] == '쓰기']
    end = next((r[1] for r in rows if r and r[0] == '끝' and len(r) > 1), '')
    o = []
    if first:
        o.append('<style id="ws-think-css">' + _THINK_CSS + '</style>')
    o.append('<div class="ws-think">')
    # 2026-11-12 천대현 8-5~6 댓글 «'오늘 너는' 말투가 어색» — 역할 글이 명사구라 «오늘 너는 …시민»이 서술어 없이 끊겼다 → «오늘의 역할»
    o.append(f'<div class="wt-role"><span class="wt-role-badge">🎙️ 오늘의 역할</span><div><div class="wt-role-t">{inline(role.strip())}</div>'
             + (f'<div class="wt-role-d">{inline(task.strip())}</div>' if task.strip() else '') + '</div></div>')
    if doors:
        o.append('<div class="wt-step"><span class="n">1</span>문을 하나 고르자 <small>정답은 없다 · 근거를 누르면 학습지의 그 자리로 간다</small></div><div class="wt-doors">')
        for r in doors:
            r = r + [''] * (7 - len(r))
            _, key, name, desc, img, ev, ex = r[:7]
            img, _, cap = img.partition('>')
            img = img.strip(); cap = cap.strip()
            src = img if ('/' in img or not img) else 'images/' + img
            def _chips(cell):
                out = []
                for c in [x.strip() for x in cell.split(';') if x.strip()]:
                    lab, _, go = c.partition('=>')
                    if go.strip():
                        out.append(f'<button type="button" class="wt-chip" data-go="{_e(go.strip())}">{inline(lab.strip())}</button>')
                    else:
                        out.append(f'<span class="wt-chip">{inline(lab.strip())}</span>')
                return ''.join(out)
            chips = _chips(ev); exs = _chips(ex)
            o.append('<div class="wt-door">' + (f'<img src="{_e(src)}" alt="{_e(cap or name)}" loading="lazy">' if img else '')
                     + (f'<span class="wt-cap">{inline(cap)}</span>' if img and cap else '')
                     + f'<div class="wt-door-b"><div class="wt-door-h"><span class="wt-door-tag">🚪 문 {_e(key)}</span>'
                     f'<button type="button" class="wt-pick" aria-pressed="false">이 문으로</button></div>'
                     f'<div class="wt-door-t">{inline(name)}</div><div class="wt-door-d">{inline(desc)}</div>'
                     + ((f'<div class="wt-ev">' + (f'<div class="wt-ev-h">📎 끌어올 수 있는 근거</div><div class="wt-chips">{chips}</div>' if chips else '')
                         + (f'<div class="wt-ev-h wt-ex-h">🔎 같은 종류, 다른 곳의 예</div><div class="wt-chips wt-ex">{exs}</div>' if exs else '') + '</div>') if (chips or exs) else '')
                     + '</div></div>')
        o.append('</div>')
    # 덩어리 수는 쓰기 줄 수대로(2026-11-10 9-1·9-2는 세 덩어리 — «네 덩어리» 고정이라 ③ 안내와 어긋났다)
    _kn = {2: '두', 3: '세', 4: '네', 5: '다섯', 6: '여섯'}.get(len(writes), str(len(writes)))
    if writes:
        o.append(f'<div class="wt-step"><span class="n">{2 if doors else 1}</span>{_kn} 덩어리로 쓰자 <small>시작 말은 그대로 써도, 바꿔 써도, 안 써도 된다</small></div>')
        o.append(f'<div class="wt-write" style="--wt-n:{min(len(writes), 4)}">')
        for i, r in enumerate(writes, 1):
            r = r + [''] * (4 - len(r))
            o.append(f'<div class="wt-w"><span class="k">{i}</span><b>{inline(r[1])}</b><span class="q">{inline(r[2])}</span>'
                     + (f'<span class="s">{inline(r[3])}</span>' if r[3] else '') + '</div>')
        o.append('</div>')
    n3 = (2 if doors else 1) + (1 if writes else 0)
    o.append(f'<div class="wt-step"><span class="n">{n3}</span>{inline(end) if end else f"아래 칸에 {_kn} 덩어리를 이어서 쓰자"}</div>')
    o.append('</div>')
    if first:
        o.append('<script id="ws-think-js">' + _THINK_JS + '</script>')
    return ''.join(o)


def inline(text):
    """인라인 마크다운 → HTML

    🔴 2026-09-14 — 종전에는 input 태그를 기준으로 문자열을 **쪼개** 조각마다
       강조를 처리했다. 그래서 강조가 빈칸을 걸치면(`**서로 다른 ⑥(　)**`)
       `**` 의 짝이 서로 다른 조각에 나뉘어 **어느 쪽도 매칭되지 않고 별표가
       학생 화면에 글자로 나갔다.** 실측: 발행본 18개(사회·역사 공통).
       → 태그를 자리표로 치환해 **한 문자열로** 처리한 뒤 되돌린다.
       자리표에는 `*`·백틱·대괄호가 없으므로 강조·코드·링크 어느 것도 태그를
       건드리지 못한다(종전 «보호»의 목적은 그대로 지킨다).
    """
    holds = []

    def _stash(m):
        holds.append(m.group(0))
        return '\x00%d\x00' % (len(holds) - 1)

    text = re.sub(r'<textarea[^>]*>.*?</textarea>|<input[^>]*>', _stash, text, flags=re.S)
    # [제목](http…) 링크 — 볼드·이탤릭보다 먼저 처리해 URL이 훼손되지 않게.
    text = re.sub(r'\[([^\]]+)\]\((https?://[^)\s]+)\)',
                  r'<a href="\2" target="_blank" rel="noopener">\1</a>', text)
    # `인라인 코드` — 볼드·이탤릭보다 먼저(코드 안 별표가 강조로 먹히지 않게).
    text = re.sub(r'`([^`\n]+?)`', lambda m: '<code>' + m.group(1)
                  .replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;') + '</code>', text)
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'\*([^*\n]+?)\*', r'<em>\1</em>', text)
    return re.sub(r'\x00(\d+)\x00', lambda m: holds[int(m.group(1))], text)


def md_to_html(md):
    """키워드 카드 전용 미니 변환기 (표·이미지·불릿·문단만). 2026-08-24.
    기존 본문 파이프라인과 분리 — 카드가 없으면 호출되지 않으므로 회귀 0."""
    out, rows, buf = [], [], []
    def flush_p():
        if buf:
            out.append('<p>' + inline(' '.join(buf)) + '</p>'); buf.clear()
    def flush_tbl():
        if not rows: return
        body = [r for r in rows if not re.match(r'^[\s|:-]+$', r)]
        cells = [[c.strip() for c in r.strip().strip('|').split('|')] for r in body]
        if cells:
            h = ''.join(f'<th>{inline(c)}</th>' for c in cells[0])
            b = ''.join('<tr>' + ''.join(f'<td>{inline(c)}</td>' for c in r) + '</tr>' for r in cells[1:])
            out.append(f'<table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>')
        rows.clear()
    for line in md.split('\n'):
        t = line.strip()
        if t.startswith('|'):
            flush_p(); rows.append(t); continue
        flush_tbl()
        if not t:
            flush_p(); continue
        im = re.match(r'^!\[([^\]]*)\]\(([^)]+)\)$', t)
        if im:
            flush_p(); out.append(f'<img src="{im.group(2)}" alt="{im.group(1)}">'); continue
        if t.startswith('>'):
            # 2026-08-24: 카드 안 blockquote 지원. 없으면 '>'가 글자로 노출됐다(역사 세션 지적).
            flush_p(); out.append('<div class="card-quote">' + inline(t.lstrip('> ').strip()) + '</div>'); continue
        if t.startswith('- '):
            flush_p(); out.append('<p>• ' + inline(t[2:]) + '</p>'); continue
        buf.append(t)
    flush_p(); flush_tbl()
    return ''.join(out)


def extract_hero_meta(blank_file):
    """개념편 frontmatter에서 hero 메타 추출 (editorial-noir 톤 master of slide 스타일)"""
    hero = {'image': None, 'keywords': [], 'subtitle': None, 'eyebrow': None, 'hook': None, 'cards': {}}
    try:
        with open(blank_file, 'r', encoding='utf-8') as f:
            text = PIN_BLOCK.sub('', LINKMAP_BLOCK.sub('', f.read()))   # 2026-11-10: 원고 끝 :::개념 잇기가 키워드 카드 넷째 장에 섞여 들어갔다
    except Exception:
        return hero
    m = re.match(r'^---\n(.*?)\n---', text, re.S)
    if not m:
        return hero
    fm = m.group(1)
    def get(key):
        # 전체 라인 값을 잡고 바깥쪽 따옴표만 벗긴다 (값 안의 작은따옴표 보존 — hero_hook 등)
        mm = re.search(r'^' + key + r':[ \t]*(.+?)[ \t]*$', fm, re.M)
        if not mm:
            return None
        v = mm.group(1).strip()
        if len(v) >= 2 and v[0] in '"\'' and v[-1] == v[0]:
            quote = v[0]
            v = v[1:-1].strip()
            # ⚠️ 2026-08-28: 큰따옴표로 감싼 YAML 값 안의 \" 를 안 풀어
            #    학생 화면에 백슬래시가 그대로 노출됐다(3-3-1 부제·훅).
            #    바깥 따옴표만 벗기고 끝내면 안 된다.
            if quote == '"':
                v = v.replace('\\"', '"').replace('\\\\', '\\')
        return v or None
    hero['image'] = get('hero_image')
    hero['subtitle'] = get('hero_subtitle') or get('교과서')
    hero['eyebrow'] = get('hero_eyebrow') or get('subject')
    hero['hook'] = get('hero_hook')
    # 2026-10-23 천대현 «넥스트 비전 석학 카드처럼 표지를 입체적으로» — opt-in.
    #   hero_plate_title 이 있으면 표지 그림(글자 없는 배경)을 기울어지는 판에 올리고
    #   배지·제목·부제를 HTML 층으로 그 위에 띄운다. 키가 없는 차시는 출력이 이전과 같다.
    hero['plate'] = {k: get('hero_plate_' + k) for k in ('badge', 'title', 'sub')}
    # 2026-11-12 천대현(사회 8-7~8 «before 사진을 비포/애프터 비교할 수 있으면 — 클릭이나 막대로») — opt-in.
    #   hero_before 가 있으면 표지 그림 자리에 개발 전/후 비교(경계 막대·전/후 단추·그림 끌기, ws_design/hero_ba.*)를 둔다.
    #   hero_before_label·hero_after_label = 그림 위 이름표, hero_before_note = 그림 아래 한 줄. 키가 없는 차시는 출력이 이전과 같다.
    hero['before'] = {'img': get('hero_before'), 'label': get('hero_before_label') or '전',
                      'after': get('hero_after_label') or '후', 'note': get('hero_before_note'),
                      # 2026-11-13 천대현(사회 8-5~6 «표지 부분에 넣을 순 없니?») — 같은 곳의 전/후가 아니라 다른 두 곳을
                      #   견줄 때는 hero_ba_compare: true. 단추에서 «전·후» 낱말을 빼고 이름표만 쓴다(키가 없으면 출력 그대로).
                      'compare': (get('hero_ba_compare') or '').lower() in ('true', 'yes', '1', '예')}
    mm = re.search(r'^hero_keywords:\s*\[([^\]]+)\]', fm, re.M)
    if mm:
        hero['keywords'] = [k.strip().strip('"\'') for k in mm.group(1).split(',')]
    else:
        mm = re.search(r'^hero_keywords:\s*\n((?:\s+-\s+.+\n)+)', fm, re.M)
        if mm:
            hero['keywords'] = [l.strip().lstrip('- ').strip().strip('"\'') for l in mm.group(1).strip().split('\n')][:5]
    # 2026-08-24: 본문 '## 🔖 키워드 카드' 섹션 → 칩별 개념 카드(아코디언).
    # 형식: '### 1' ~ '### 6' (hero_keywords 순번과 1:1). 없으면 조용히 skip.
    cm = re.search(r'^##\s*🔖\s*키워드 카드\s*$(.*?)(?=^##\s|\Z)', text, re.S | re.M)
    if cm:
        for bm in re.finditer(r'^###\s*(\d)\s*$\n(.*?)(?=^###\s*\d\s*$|\Z)', cm.group(1), re.S | re.M):
            md = bm.group(2).strip()
            if md:
                hero['cards'][bm.group(1)] = md_to_html(md)

    return hero


HERO_PLATE_CSS_JS = """<style>
/* 표지 입체판 (2026-10-23) — 넥스트 비전 석학 카드의 사진판을 옮김: 판이 포인터를 따라 기울고, 배지·제목·부제가 서로 다른 깊이에 떠서 시차가 생긴다 */
.hero-plate{position:relative;perspective:1000px;margin:24px auto 0}
.hero-plate .hp-in{position:relative;transform-style:preserve-3d;transform:rotateX(var(--rx,0deg)) rotateY(var(--ry,0deg));transition:transform .55s cubic-bezier(.2,.7,.2,1);border-radius:14px}
.hero-plate.live .hp-in{transition:transform .08s linear}
.hero-plate .hero-image{display:block;width:100%;height:auto;max-height:none;margin:0;border-radius:14px;
  box-shadow:0 2px 4px rgb(20 12 4/.18),0 14px 28px rgb(20 12 4/.22),0 40px 70px -20px rgb(20 12 4/.45)}
.hero-plate .hp-scrim{position:absolute;inset:0;border-radius:14px;pointer-events:none;background:linear-gradient(180deg,rgb(8 5 2/.72) 0%,rgb(8 5 2/.5) 40%,transparent 75%)}
.hero-plate .hp-text{position:absolute;left:6%;right:6%;top:8%;display:flex;flex-direction:column;align-items:center;text-align:center;gap:.5em;pointer-events:none;transform-style:preserve-3d}
.hero-plate .hp-badge{transform:translateZ(70px);font-size:clamp(10px,1.7vw,15px);font-weight:700;color:#2a1c05;background:linear-gradient(180deg,#f3d27a,#d4af37);padding:.25em .9em;border-radius:999px;box-shadow:0 6px 14px rgb(0 0 0/.4)}
.hero-plate .hp-title{transform:translateZ(50px);font-size:clamp(21px,4.4vw,42px);font-weight:300;letter-spacing:-.02em;line-height:1.2;color:#fbf7ee;text-shadow:0 2px 3px rgb(0 0 0/.55),0 10px 28px rgb(0 0 0/.55)}
.hero-plate .hp-sub{transform:translateZ(34px);font-size:clamp(13.5px,2.3vw,19px);font-weight:600;color:#f0c75e;text-shadow:0 1px 2px rgb(0 0 0/.7),0 6px 18px rgb(0 0 0/.6)}
.hero-plate .hp-rim{position:absolute;inset:10px;border:1.5px solid rgb(255 214 140/.45);border-radius:9px;transform:translateZ(22px);pointer-events:none}
.hero-plate .hp-sheen{position:absolute;inset:0;border-radius:14px;pointer-events:none;transform:translateZ(1px);background:radial-gradient(circle at var(--mx,30%) var(--my,20%),rgb(255 236 200/.32),transparent 55%);opacity:var(--so,0);transition:opacity .3s}
@media (hover:none){.hero-plate:not(.live) .hp-in{animation:hpSway 9s ease-in-out infinite}}
@keyframes hpSway{0%,100%{transform:rotateX(2deg) rotateY(-4deg)}50%{transform:rotateX(-1.5deg) rotateY(4deg)}}
@media (prefers-reduced-motion:reduce){.hero-plate .hp-in{transition:none;animation:none!important;transform:none!important}.hero-plate .hp-sheen{display:none}}
</style><script>
(function(){
  var plate=document.currentScript&&document.currentScript.previousElementSibling&&document.currentScript.previousElementSibling.previousElementSibling;
  if(!plate||!plate.classList||!plate.classList.contains('hero-plate'))return;
  if(window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches)return;
  var M=7;
  function move(x,y){var r=plate.getBoundingClientRect(),px=Math.min(1,Math.max(0,(x-r.left)/r.width)),py=Math.min(1,Math.max(0,(y-r.top)/r.height));
    plate.style.setProperty('--ry',((px-.5)*2*M).toFixed(2)+'deg');plate.style.setProperty('--rx',((.5-py)*1.4*M).toFixed(2)+'deg');
    plate.style.setProperty('--mx',(px*100).toFixed(1)+'%');plate.style.setProperty('--my',(py*100).toFixed(1)+'%');plate.style.setProperty('--so','1');}
  function reset(){plate.classList.remove('live');plate.style.setProperty('--rx','0deg');plate.style.setProperty('--ry','0deg');plate.style.setProperty('--so','0');}
  plate.addEventListener('pointermove',function(e){plate.classList.add('live');move(e.clientX,e.clientY);});
  plate.addEventListener('pointerleave',reset);plate.addEventListener('pointercancel',reset);
  plate.addEventListener('pointerup',function(e){if(e.pointerType!=='mouse')reset();});
})();
</script>"""


def build_hero_plate(img, plate):
    """표지 그림을 입체판으로 감싼다. 글자는 aria-hidden — 같은 제목이 h1 에 이미 있다."""
    badge = f'<span class="hp-badge">{inline(plate["badge"])}</span>' if plate.get('badge') else ''
    sub = f'<span class="hp-sub">{inline(plate["sub"])}</span>' if plate.get('sub') else ''
    return (f'<div class="hero-plate"><div class="hp-in">{img}<span class="hp-scrim" aria-hidden="true"></span>'
            f'<span class="hp-text" aria-hidden="true">{badge}<span class="hp-title">{inline(plate["title"])}</span>{sub}</span>'
            f'<span class="hp-rim" aria-hidden="true"></span><span class="hp-sheen" aria-hidden="true"></span></div></div>'
            + HERO_PLATE_CSS_JS)


def build_hero_ba(after, ba):
    """표지 전/후 비교 — 왼쪽=전·오른쪽=후. 학생 입력칸이 아니다(blank-input·data-id 없음 → 저장·제출·점수와 무관).
       인쇄 땐 두 장을 나란히(ws_design/hero_ba.css). 장치 CSS·JS는 _apply_look 이 class="hero-ba" 를 보고 붙인다."""
    lb, la = inline(ba['label']), inline(ba['after'])
    _al = lambda s: re.sub(r'<[^>]+>', '', s).replace('"', '&quot;')   # aria-label 안에는 글자만
    note = f'<figcaption class="hba-cap">{inline(ba["note"])}</figcaption>' if ba.get('note') else ''
    cmp = ba.get('compare')
    return (f'<figure class="hero-ba" role="group" aria-label="{"표지 그림 두 장 견주기" if cmp else "표지 사진 전·후 비교"}">'
            f'<div class="hba-frame"><img class="hba-img hba-before" src="{ba["img"]}" alt="">'
            f'<img class="hba-img hba-after" src="{after}" alt="">'
            f'<span class="hba-line" aria-hidden="true"><span class="hba-knob"></span></span>'
            f'<span class="hba-tag hba-tag-b">{lb}</span><span class="hba-tag hba-tag-a">{la}</span></div>'
            f'<input type="range" class="hba-range" min="0" max="100" step="1" value="50" '
            f'aria-label="경계 막대 — 왼쪽은 {_al(lb)}, 오른쪽은 {_al(la)}">'
            f'<div class="hba-ctl"><button type="button" class="hba-go hba-go-b" aria-pressed="false">◀ {"" if cmp else "전 · "}{lb}</button>'
            f'<button type="button" class="hba-go hba-go-a" aria-pressed="false">{"" if cmp else "후 · "}{la} ▶</button></div>{note}</figure>')


def build_hero_html(title, hero):
    if not any([hero.get('keywords'), hero.get('image'), hero.get('hook')]):
        return ''
    # 🔴 2026-09-16 천대현 — *"표지 아래 설명에 **속마음이 다 달랐거든.** 별표 정리 좀 하자."*
    #   hero 필드는 frontmatter 에서 곧장 오므로 **inline() 을 타지 않았다.** 9/14 에 본문
    #   별표를 고치고도(발행본 18개) **표지만 그대로 남아** 있었다 — 실측 12개 파일
    #   (역사 굽타·십자군 · 사회 6-2). 같은 결함인데 «경로가 둘»이라 한쪽만 고쳐졌다.
    #   🔑 픽스는 «증상»이 아니라 «그 증상이 나올 수 있는 경로 전부»를 훑어야 한다.
    eyebrow = f'<div class="hero-eyebrow">{inline(hero["eyebrow"])}</div>' if hero.get('eyebrow') else ''
    sub = f'<p class="hero-subtitle">{inline(hero["subtitle"])}</p>' if hero.get('subtitle') else ''
    # 2026-08-24: 키워드 칩 클릭 → 개념 카드 펼침(아코디언).
    # 카드가 없으면 이전과 100% 동일한 <span>을 낸다(회귀 0).
    cards = hero.get('cards') or {}
    _kw = []
    for i, k in enumerate(list(hero.get('keywords') or [])[:6], 1):
        if str(i) in cards:
            _kw.append(f'<button type="button" class="hero-keyword has-card" data-card="{i}" aria-expanded="false">{inline(k)}<span class="kw-caret">＋</span></button>')
        else:
            _kw.append(f'<span class="hero-keyword">{inline(k)}</span>')
    kws = ''.join(_kw)
    card_html = ''.join(
        f'<div class="hero-card" id="hero-card-{i}" hidden><div class="hero-card-inner">{h}</div></div>'
        for i, h in sorted(cards.items(), key=lambda kv: int(kv[0])))
    kws_html = f'<div class="hero-keywords">{kws}</div>{card_html}' if kws else ''
    img = f'<img class="hero-image" src="{hero["image"]}" alt="">' if hero.get('image') else ''
    plate = hero.get('plate') or {}
    ba = hero.get('before') or {}
    if img and ba.get('img'):
        img = build_hero_ba(hero['image'], ba)
    elif img and plate.get('title'):
        img = build_hero_plate(img, plate)
    hook = f'<div class="hero-hook">{inline(hero["hook"])}</div>' if hero.get('hook') else ''
    return f'<section class="hero-section">{eyebrow}<h1 class="hero-title">{title}</h1>{sub}{kws_html}{img}{hook}</section>'


def generate_html(title, content, total, total_ox, submit_url='', mode='class', hero=None, exam=False,
                  n_classes=6, n_numbers=35):
    # ⭐ 2026-08-27: 반·번호를 자유 입력 → 드롭다운으로. 오기(誤記)를 원천 차단한다.
    #   근거: 6/25 채점 로그 — "온라인 0건" 15명이 실제로는 12명(3명이 남의 번호로 오기 제출),
    #         번호 오기 4건, 3-3반 1번에 두 명, 이름 칸에 "23" 입력. roster_match.py는 사후 교정이라
    #         *미제출 명단이 부풀어* 있는 상태로 대장에 한 번 올라간다.
    #   ⚠️ 이름은 자유 입력 유지 — 명렬표를 공개 HTML에 넣으면 학생 실명이 GitHub Pages에 노출된다.
    cls_opts = ''.join(f'<option value="{i}">{i}반</option>' for i in range(1, n_classes + 1))
    num_opts = ''.join(f'<option value="{i}">{i}번</option>' for i in range(1, n_numbers + 1))
    """mode: 'class' = 수업용(제출O, 정답보기X), 'review' = 복습용(제출X, 정답보기O)
    exam: 평가지 모드 — localStorage 키를 반-번호에 묶음 (공용 노트북 잔존 방지·6/12)"""
    exam_js = 'true' if exam else 'false'
    grand_total = total + total_ox
    hero_html = build_hero_html(title, hero or {})
    # ⚠️ 2026-08-28: hero(표지)가 있으면 본문 첫 <h1>이 같은 제목을 한 번 더 찍는다.
    #    표지 이미지 안에도 제목이 그려져 있어 학생 화면에서 제목이 최대 세 번 나왔다.
    #    hero가 있을 때만, 그리고 hero 제목과 내용이 같을 때만 본문 h1을 접는다(다른 제목은 보존).
    if hero_html:
        def _plain(x):
            return re.sub(r'\s+', '', re.sub(r'<[^>]+>', '', x))
        m_h1 = re.search(r'<h1>(.*?)</h1>\s*', content, re.S)
        if m_h1 and _plain(m_h1.group(1)) == _plain(title):
            content = content[:m_h1.start()] + content[m_h1.end():]
    if mode == 'teacher':
        # 정답본: 학생 제출용과 같은 레이아웃에 답이 빈칸에 기입된 모습(reveal 느낌) + 모범답안·해설·이미지 포함.
        # 수업 중 이걸 띄워놓고 학생은 제출용을 작성. '교사용 정답본' 같은 명명·경고 라벨 X (v3.2).
        top_bar = ('<div class="control-bar"><div></div>'
                   '<div><a href="https://zzobakg-boop.github.io/worksheets/" class="btn btn-secondary" style="text-decoration:none;">📋 목록</a></div></div>')
    else:
        reveal_btn = '<button class="btn btn-secondary" onclick="reveal()">정답 보기</button>' if mode == 'review' else ''
        submit_btn = '<button class="btn btn-primary" onclick="submitResult()" id="submitBtn">📤 제출</button>' if mode == 'class' else ''
        # 📋 목록(허브) 링크 — 학생 제출용(class)엔 X (이탈·딴 학습지 답 열람 방지·6/8 천대현). 복습용엔 유지.
        # 🔴 2026-09-22: 허브에는 «정답편 카드»가 함께 있다(실측 125개 중 121개).
        #    복습용을 학생에게 직접 배포할 땐 이 링크가 정답편으로 가는 문이 된다.
        #    → 환경변수 WORKSHEET_LIST_URL 로 학생용 목차를 가리키게 한다. 기본값은 종전 허브(동작 불변).
        _list_url = os.environ.get('WORKSHEET_LIST_URL', 'https://zzobakg-boop.github.io/worksheets/')
        list_btn = '' if mode == 'class' else f'<a href="{_list_url}" class="btn btn-secondary" style="text-decoration:none;">📋 목록</a>'
        # 자동 채점 대상(빈칸·OX)이 없으면(서술형 수행평가 등) 점수칸·채점 버튼 숨김 — NaN% 방지 (6/8)
        scorable = grand_total > 0
        score_block = (f'''<div class="score">
      빈칸: <span id="score">0</span>/{total} · OX: <span id="ox-score">0</span>/{total_ox}
      · 총: <span id="total-score">0</span>/{grand_total} (<span id="pct">0</span>%)
    </div>''' if scorable else '<div></div>')
        check_btn = '<button class="btn btn-primary" onclick="check()">채점하기</button>' if scorable else ''
        top_bar = f'''<div class="control-bar">
    {score_block}
    <div>
      {list_btn}
      <button class="btn btn-reset" onclick="askReset()">초기화</button>
      {check_btn}
      {reveal_btn}
      <button class="btn btn-secondary" onclick="saveProgress()">💾 저장</button>
      {submit_btn}
    </div>
  </div>
  <div class="student-info">
    <select id="si-cls"><option value="">반</option>{cls_opts}</select>
    <select id="si-num"><option value="">번호</option>{num_opts}</select>
    <input type="text" id="si-name" placeholder="이름">
  </div>'''
    # ⭐ 2026-09-30 천대현 승인: 표지 키워드 카드는 수업용에서 «채점하기» 전엔 잠근다.
    #    답 누출 검사(3-3-4 9/9)·전수 대조(카드 안에 빈칸 답 118/489). 칩(질문형)은 보이고 카드 본문만 채점 뒤에 열린다.
    #    복습용·정답편·채점 없는 페이지는 잠그지 않는다(역사·사회 합의).
    hero_lock = 'true' if (mode == 'class' and grand_total > 0) else 'false'
    return f'''<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<title>{title}{' (복습용)' if mode == 'review' else ''}</title>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{
  font-family: 'Pretendard', -apple-system, 'Noto Sans KR', sans-serif;
  background: #f5f5f7; color: #1d1d1f; line-height: 1.7; padding: 16px;
}}
.container {{
  max-width: 800px; margin: 0 auto; background: white;
  border-radius: 16px; padding: 32px;
  box-shadow: 0 2px 20px rgba(0,0,0,0.08);
}}
h1 {{ font-size: 1.5em; margin: 20px 0 12px; color: #1d1d1f; border-bottom: 2px solid #0066d6; padding-bottom: 8px; }}
h2 {{
  font-size: 1.3em; margin: 30px 0 12px; color: #1d1d1f; font-weight: 800;
  letter-spacing: -0.01em; padding: 8px 0 8px 14px; border-left: 6px solid #0066d6;
  background: linear-gradient(90deg, #f2f6ff, rgba(255,255,255,0));
  border-radius: 0 8px 8px 0;
}}
h2:first-of-type {{ margin-top: 14px; }}
h3 {{
  font-size: 1.09em; margin: 22px 0 8px; color: #2b3240; font-weight: 750;
  padding-left: 11px; border-left: 3px solid #b6c4dc;
}}
h4 {{ font-size: 1em; margin: 10px 0 6px; color: #666; }}
p {{ margin: 5px 0; font-size: 0.95em; }}
hr {{ border: none; border-top: 1px solid #eee; margin: 16px 0; }}
table {{
  width: 100%; border-collapse: collapse; margin: 10px 0; font-size: 0.9em;
}}
/* ⭐ 6/18: 활동 입력칸이 든 표는 내용 폭으로 (짧은 칸이 넓은 셀에 떠 보이는 비율 깨짐 방지·21-22 사고) */
table.act-table {{ width: auto; max-width: 100%; }}
table.act-table .activity-input {{ max-width: 100%; }}
td {{ border: 1px solid #e2e6ec; padding: 10px 12px; vertical-align: middle; line-height: 1.6; }}
tr:first-child td {{
  background: #e8eefb; font-weight: 750; color: #22314e; vertical-align: middle;
  border-color: #cfd9ec; font-size: 0.96em;
}}
tbody tr:nth-child(even):not(:first-child) td {{ background: #fcfdff; }}
table {{ border-radius: 10px; overflow: hidden; }}
.ws-fold {{
  margin: 12px 0; border: 1px solid #d8d2c4; border-left: 4px solid #7a8f6a;
  border-radius: 8px; background: #fbfaf6; overflow: hidden;
}}
.ws-fold > summary {{
  cursor: pointer; padding: 11px 14px; font-weight: 700; color: #4a5c40;
  background: #f1efe6; list-style: none; user-select: none; font-size: 0.95em;
}}
.ws-fold > summary::-webkit-details-marker {{ display: none; }}
.ws-fold > summary::before {{ content: "▸ "; color: #7a8f6a; }}
.ws-fold[open] > summary::before {{ content: "▾ "; }}
.ws-fold[open] > summary {{ border-bottom: 1px solid #e2ddd0; }}
.ws-fold-body {{ padding: 10px 16px 14px; }}
.ws-fold-body p {{ margin: 6px 0; color: #3a352c; font-size: 0.94em; line-height: 1.7; }}
.ws-fold-2c .ws-fold-body {{ display: grid; grid-template-columns: minmax(0, 1.35fr) minmax(0, 1fr); column-gap: 18px; align-items: start; }}
.ws-fold-2c .ws-fold-body > figure {{ grid-column: 1; grid-row: 1 / span 8; margin: 6px 0; }}
.ws-fold-2c .ws-fold-body > :not(figure) {{ grid-column: 2; }}
@media (max-width: 640px) {{ .ws-fold-2c .ws-fold-body {{ display: block; }} }}
blockquote {{
  border-left: 3px solid #0066d6; padding: 6px 14px; margin: 6px 0;
  background: #f8f9ff; border-radius: 0 8px 8px 0; font-size: 0.93em;
}}
/* 🎮 인물 선택 활동 — 2026-09-03. 표를 정답으로 주지 않고 학생이 고르게 한다.
   캐릭터 선택 화면의 결: 고르기 전엔 흐리고, 고르면 색이 들어온다. */
.ws-pick {{ border: 1px solid #dfe3e8; border-radius: 14px; background: #fbfcfd; padding: 16px; margin: 18px 0; }}
.pk-head {{ display: flex; justify-content: space-between; align-items: baseline; gap: 10px;
  font-size: 0.94em; font-weight: 700; color: #3d4552; margin-bottom: 12px; }}
.pk-count {{ color: #c62c3c; white-space: nowrap; }}
.pk-grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }}
@media (max-width: 640px) {{ .pk-grid {{ grid-template-columns: repeat(2, 1fr); }} }}
.ws-voc {{ width:100%; border-collapse:collapse; margin:10px 0; font-size:0.94em; }}
.ws-voc th {{ background:#f2f4f8; color:#42505f; font-weight:700; padding:9px 12px;
              border:1px solid #dfe4ea; text-align:left; font-size:0.9em; }}
.ws-voc td {{ padding:9px 12px; border:1px solid #dfe4ea; vertical-align:top; }}
.vc-btn {{ background:none; border:0; padding:0; font:inherit; font-weight:700; color:#1c2b3a;
           cursor:pointer; text-align:left; }}
.vc-btn::before {{ content:"▸ "; color:#7a8f6a; }}
.vc-btn[aria-expanded="true"]::before {{ content:"▾ "; }}
.vc-btn:hover {{ color:#0b57d0; }}
.vc-btn:focus-visible {{ outline:2px solid #0b57d0; outline-offset:2px; border-radius:3px; }}
.vc-body td {{ background:#fbfaf5; }}
.vc-body p {{ margin:4px 0; color:#3a352c; line-height:1.65; }}
.pk-card {{ border: 2px solid #e2e6ec; border-radius: 12px; background: #fff; padding: 10px 8px;
  text-align: center; transition: transform .22s ease-out, box-shadow .22s, background .22s, border-color .15s; }}
.pk-card img {{ transition: filter .22s; }}
.pk-card img {{ width: 72px; height: 72px; image-rendering: pixelated;
  filter: grayscale(1) opacity(.45); transition: .15s; }}
.pk-card.pk-set img {{ filter: none; }}
.pk-card.pk-set {{ border-color: #9aa4b2; background: #fdfdfe; }}
.pk-name {{ font-weight: 800; font-size: 0.9em; margin-top: 2px; color: #1c242f; }}
.pk-sit {{ font-size: 0.78em; color: #636b78; line-height: 1.5; margin: 3px 0 8px; min-height: 2.2em; }}
.pk-btns {{ display: flex; gap: 5px; }}
.pk-b {{ flex: 1; border: 1.5px solid #d5dae1; background: #fff; border-radius: 8px;
  padding: 6px 2px; font: inherit; font-size: 0.78em; font-weight: 700; color: #55607a; cursor: pointer; }}
.pk-b:hover {{ background: #f3f6fa; }}
.pk-b.on {{ background: #1c242f; border-color: #1c242f; color: #fff; }}
/* 🙂 기분 상태 — 고르면 캐릭터가 웃거나 운다 (2026-09-03).
   새 그림을 그리지 않는다: 카드가 뜨거나 내려앉고, 색온도와 채도가 바뀌고, 배지가 붙는다.
   정답 공개 때 틀린 카드는 '진짜 기분'으로 뒤집히므로 표정 변화 자체가 피드백이 된다. */
.pk-card {{ position: relative; }}
.pk-card.pk-happy {{
  transform: translateY(-10px) scale(1.04);
  border-color: #e0b13a;
  box-shadow: 0 12px 22px rgba(200,150,30,.28), 0 0 0 3px rgba(255,214,102,.35);
  background: linear-gradient(180deg, #fff9e2, #fff);
  animation: pkHop .5s cubic-bezier(.34,1.56,.64,1);
}}
.pk-card.pk-happy img {{ filter: brightness(1.16) saturate(1.45) contrast(1.06); transform: scale(1.1); }}
.pk-card.pk-sad {{
  transform: translateY(9px) scale(.95) rotate(1.6deg);
  border-color: #93a3bb;
  box-shadow: 0 1px 3px rgba(60,70,90,.10);
  background: linear-gradient(180deg, #eef1f6, #f8fafc);
  animation: pkSlump .45s ease-out;
}}
.pk-card.pk-sad img {{
  filter: saturate(.22) brightness(.84) contrast(.92) hue-rotate(-14deg);
  transform: scale(.9) rotate(-2deg);
}}
.pk-card.pk-sad .pk-name, .pk-card.pk-sad .pk-sit {{ opacity: .62; }}
@keyframes pkHop {{
  0%   {{ transform: translateY(0) scale(1); }}
  45%  {{ transform: translateY(-20px) scale(1.09); }}
  100% {{ transform: translateY(-10px) scale(1.04); }}
}}
@keyframes pkSlump {{
  0%   {{ transform: translateY(0) scale(1) rotate(0); }}
  60%  {{ transform: translateY(13px) scale(.93) rotate(2.4deg); }}
  100% {{ transform: translateY(9px) scale(.95) rotate(1.6deg); }}
}}
.pk-card.pk-happy::after, .pk-card.pk-sad::after {{
  position: absolute; top: -12px; right: -8px; font-size: 1.9em; line-height: 1;
  filter: drop-shadow(0 2px 3px rgba(0,0,0,.22));
}}
.pk-card.pk-happy::after {{ content: "😀"; animation: pkPop .45s cubic-bezier(.34,1.8,.64,1); }}
.pk-card.pk-sad::after {{ content: "😢"; animation: pkDrip .45s ease-out; }}
@keyframes pkPop {{ 0% {{ transform: scale(0) rotate(-30deg); }} 100% {{ transform: scale(1) rotate(0); }} }}
@keyframes pkDrip {{ 0% {{ transform: translateY(-10px) scale(.4); opacity: 0; }} 100% {{ transform: none; opacity: 1; }} }}
@media (prefers-reduced-motion: reduce) {{
  .pk-card.pk-happy, .pk-card.pk-sad {{ transform: none; animation: none; }}
  .pk-card.pk-happy::after, .pk-card.pk-sad::after {{ animation: none; }}
}}
@media print {{
  .pk-card.pk-happy, .pk-card.pk-sad {{ transform: none; box-shadow: none; animation: none; }}
  .pk-card.pk-happy img, .pk-card.pk-sad img {{ transform: none; }}
}}

.pk-card.pk-ok {{ border-color: #1a7a60; background: #f2fbf7; }}
.pk-card.pk-no {{ border-color: #c62c3c; background: #fef5f6; }}
.pk-why {{ font-size: 0.78em; color: #b3242f; margin-top: 7px; line-height: 1.55; text-align: left; }}
.pk-tap {{ cursor: pointer; }}
.pk-ok .pk-why {{ color: #1f6b3a; }}
.pk-result {{ margin-top: 14px; padding: 13px 15px; border: 1px solid #1a7a60;
  background: #e4f4ee; border-radius: 12px; font-size: 0.9em; color: #15705a; }}
.pk-sum {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(148px, 1fr)); gap: 10px; margin-top: 10px; }}
@media (max-width: 520px) {{ .pk-sum {{ grid-template-columns: 1fr; }} }}
.pk-col {{ background: #fff; border-radius: 10px; padding: 9px 11px; border: 1.5px solid; }}
.pk-col b {{ display: block; margin-bottom: 5px; font-size: 0.95em; }}
.pk-col span {{ display: block; font-size: 0.9em; color: #3d4552; padding: 1px 0; }}
.pk-up {{ border-color: #1a7a60; color: #15705a; }}
.pk-down {{ border-color: #c62c3c; color: #b3242f; }}
/* N지선다(기분 없음) 요약 열 — 옵션 순서대로 색이 갈린다 */
code {{ background: #f1f3f7; border: 1px solid #e2e6ec; border-radius: 5px;
  padding: 1px 5px; font-size: .92em; font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  color: #384a63; }}
.pk-c0 {{ border-color: #1f6feb; color: #1a5fc8; }}
.pk-c1 {{ border-color: #886320; color: #9a6f1e; }}
.pk-c2 {{ border-color: #6b4fbb; color: #5b41a4; }}
.pk-c3 {{ border-color: #1a7a60; color: #15705a; }}
/* 옵션이 3개 이상이면 버튼을 세로로 — 가로로 늘어놓으면 폰에서 글자가 잘린다 */
.pk-btns-col {{ flex-direction: column; gap: 4px; }}
.pk-btns-col .pk-b {{ width: 100%; text-align: center; }}
/* 이미지 없는 카드(실재 사건 등 — 생성 이미지를 쓰지 않는 자리) */
/* 2026-10-12 사회 7-3 — 교과서 상자 안 그림(:::교과서 안 '![]()' 줄) */
.ws-tb-fig {{ margin: 4px 0 12px; text-align: center; }}
.ws-tb-fig img {{ max-width: 100%; max-height: 380px; height: auto; border-radius: 8px; display: inline-block; }}
.ws-tb-fig figcaption {{ font-size: .84em; color: #6b5a33; margin-top: 5px; }}
/* 2026-10-12 사회 7-3 — 인물선택카드 «넘김»·다 고른 뒤 사진으로 뒤집기 */
.pk-grid.pk-swipe {{ display: flex; overflow-x: auto; scroll-snap-type: x mandatory; gap: 14px;
  padding: 4px 2px 10px; scrollbar-width: thin; -webkit-overflow-scrolling: touch; }}
.pk-grid.pk-swipe .pk-card {{ flex: 0 0 min(270px, 78%); scroll-snap-align: start; }}
.pk-nav {{ display: flex; align-items: center; justify-content: center; gap: 14px; margin-top: 4px; }}
.pk-nav button {{ border: 1px solid #cfc8b6; background: #fff; border-radius: 8px; padding: 5px 14px; cursor: pointer; font-size: .95em; }}
.pk-pos {{ font-size: .86em; color: #6f695c; font-variant-numeric: tabular-nums; }}
.pk-win.pk-has-photo {{ position: relative; }}
.pk-gold .pk-win img[hidden], .pk-wtag[hidden] {{ display: none; }}   /* 카드 결 규칙(display:block)이 hidden을 이긴다 — 지도·사진이 둘 다 보였다 */
.pk-done .pk-win.pk-has-photo {{ cursor: pointer; }}
.pk-wtag {{ position: absolute; left: 6px; bottom: 6px; right: 6px; background: rgba(20,20,20,.62); color: #fff;
  font-size: .72em; line-height: 1.35; padding: 3px 7px; border-radius: 6px; text-align: left; }}
.pk-wtag i {{ float: right; font-style: normal; opacity: .8; margin-left: 6px; }}
.pk-win.pk-flipping {{ animation: pkflip .46s ease-in-out; }}
@keyframes pkflip {{ 0% {{ transform: rotateY(0); }} 50% {{ transform: rotateY(90deg); }} 100% {{ transform: rotateY(0); }} }}
@media (prefers-reduced-motion: reduce) {{ .pk-win.pk-flipping {{ animation: none; }} }}
/* 인물선택 '카드' 결 (2026-09-07) — :::인물선택카드 일 때만. 옛 차시는 그대로 */
.pk-gold .pk-card {{ padding: 7px; border: 0; border-radius: 15px;
  background: linear-gradient(150deg, #fbe9a8 0%, #e7c257 34%, #c9992e 62%, #f3dc98 100%);
  box-shadow: 0 3px 9px rgba(0,0,0,.18); }}
.pk-gold .pk-card {{ display: flex; flex-direction: column; gap: 0; }}
/* 2026-11-17 9-1~2: 폰 두 칸에서 카드 최소 폭(사진·이름)이 칸을 밀어 화면 밖으로 넘치던 것 — 칸 폭에 맞춰 줄어들게 */
.pk-gold .pk-card {{ min-width: 0; }}
.pk-gold .pk-name, .pk-gold .pk-name .lm-n {{ white-space: normal; word-break: keep-all; overflow-wrap: anywhere; }}
.pk-gold .pk-win {{ display: block; overflow: hidden; border-radius: 5px 5px 0 0;
  border: 4px solid #d9c98e; border-bottom: 0; background: #efe7cf; margin: 0; }}
/* 도트 스프라이트용 규칙(72px·pixelated·grayscale)이 사진 카드에 걸리면
   고르기 전에는 사진이 안 보인다 — 사진에는 단서가 있어야 한다. */
.pk-gold .pk-win img {{ image-rendering: auto; filter: none; height: auto; }}
.pk-gold .pk-win img {{ display: block; width: 100%; aspect-ratio: 4/3; object-fit: cover; }}
.pk-gold .pk-name {{ background: #fdf7e6; margin: 0; padding: 10px 10px 0;
  font-size: 1.06em; font-weight: 800; color: #2c2419; }}
.pk-gold .pk-sit {{ background: #fdf7e6; margin: 0; padding: 5px 10px 8px;
  font-size: .87em; line-height: 1.5; color: #574d3c; font-style: italic; }}
.pk-gold .pk-btns {{ background: #fdf7e6; margin: 0; padding: 0 10px 10px;
  border-radius: 0 0 10px 10px; }}
.pk-gold .pk-why {{ background: #fdf7e6; margin: 0; padding: 0 10px 10px;
  border-radius: 0 0 10px 10px; }}
.pk-gold .pk-card.pk-ok {{ box-shadow: 0 0 0 4px #4a9d5f, 0 10px 22px rgba(74,157,95,.4); }}
.pk-gold .pk-card.pk-no {{ box-shadow: 0 0 0 4px #c9584f, 0 10px 22px rgba(201,88,79,.4); }}
.pk-card.pk-noimg {{ padding-top: 14px; }}
.pk-card.pk-noimg .pk-name {{ font-size: 1.02em; }}
/* 🔴 2026-09-15 — 금테 카드 묶음에 «사진 없는 카드»가 섞이면 크림 패널이 자기 높이만
   차지하고 그 아래로 금테 배경이 통째로 드러났다(6-5 활동 1에서 실측·빈 금색 판).
   그리드가 행 높이를 맞추므로 카드 «안»이 늘어나야 한다 — 버튼 블록을 늘려 크림이 끝까지
   내려오게 한다. 선택자를 .pk-gold .pk-noimg 로 좁혀 기존 발행본 회귀 0(실측: 이 조합을
   가진 발행본이 6-5 하나뿐이었다). 🔑 사진을 못 구한 카드를 «없는 채로» 둘 수 있어야
   «한 장만 좋은 묶음은 안 넣는다»의 반대편 — «셋은 있고 하나는 없다»가 성립한다. */
.pk-gold .pk-card.pk-noimg {{ padding-top: 0; }}
.pk-gold .pk-card.pk-noimg .pk-name {{ padding-top: 14px; border-radius: 5px 5px 0 0; }}
.pk-gold .pk-card.pk-noimg .pk-btns {{ flex: 1 1 auto; justify-content: flex-start; }}
/* 2026-10-07 격자로 — 한 버튼만 두 줄로 꺾여도(폰 «인문·사회») 두 버튼 높이·폭이 같게. 줄은 아래에 붙인다. */
.pk-gold .pk-card.pk-noimg .pk-btns:not(.pk-btns-col) {{ display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr); align-content: end; }}
/* 2026-10-07 — 위 «flex: 0 0 auto»는 버튼 높이를 묶으려던 것인데 버튼 줄이 가로라 폭이 글자 크기로 묶였다
   (사회 7-4 «양» 17px · «비율» 28px). 폭은 똑같이 나누고(1 1 0) 높이는 아래 정렬로 고정한다. */
.pk-gold .pk-card.pk-noimg .pk-btns:not(.pk-btns-col) .pk-b {{ flex: none; }}
.pk-gold .pk-card.pk-noimg .pk-btns-col .pk-b {{ flex: 0 0 auto; }}   /* 세로(선택지 셋 이상)는 높이 고정 그대로 */
@media print {{ .pk-b {{ display: none; }} .pk-card img {{ filter: none; }} }}

/* ⚖️ 움직이는 시소 — 2026-09-03. 정지 도식이 못 주는 것: 학생이 직접 밀어 보는 것. */
.ws-seesaw {{
  border: 1px solid #dfe3e8; border-radius: 14px; background: #fbfcfd;
  padding: 16px 18px 18px; margin: 18px 0;
}}
.ws-seesaw-head {{ font-size: 0.9em; font-weight: 700; color: #4a5361; margin-bottom: 10px; }}
.ws-seesaw-range {{ width: 100%; accent-color: #c62c3c; margin-bottom: 6px; }}
.ws-seesaw-stage {{ position: relative; height: 190px; }}
.ws-seesaw-beam {{
  position: absolute; left: 50%; top: 50%; width: 500px; height: 10px;
  margin-left: -250px; margin-top: -5px; background: #7b8494; border-radius: 5px;
  transition: transform .18s ease-out;
}}
.ws-seesaw-pivot {{
  position: absolute; left: 50%; top: 50%; margin-left: -26px;
  border-left: 26px solid transparent; border-right: 26px solid transparent;
  border-top: 52px solid #96a0ae;
}}
.ws-seesaw-chip {{
  position: absolute; top: 50%; width: 168px; padding: 9px 6px;
  text-align: center; border-radius: 12px; border: 3px solid; background: #fff;
  transition: transform .18s ease-out; font-size: 0.88em;
}}
.ws-seesaw-chip b {{ display: block; font-size: 0.95em; }}
.ws-seesaw-chip .v {{ display: block; font-size: 1.45em; font-weight: 800; margin-top: 2px; }}
.ws-seesaw-chip.ws-l {{ left: 50%; margin-left: -334px; border-color: #c62c3c; color: #c62c3c; }}
.ws-seesaw-chip.ws-r {{ left: 50%; margin-left: 166px; border-color: #1e5ca8; color: #1e5ca8; }}
.ws-seesaw-note {{
  text-align: center; font-size: 0.84em; color: #636b78; margin: 0 0 8px;
}}
.ws-seesaw-out {{
  text-align: center; font-size: 1.02em; font-weight: 700; color: #15705a;
  background: #e0f3ec; border: 1px solid #1a7a60; border-radius: 10px; padding: 9px;
}}
@media (max-width: 560px) {{
  .ws-seesaw-beam {{ width: 300px; margin-left: -150px; }}
  .ws-seesaw-chip {{ width: 108px; font-size: 0.78em; }}   /* 2026-10-04: 124px·±206은 폰 반폭(≈165)을 9px 넘었다 */
  .ws-seesaw-chip.ws-l {{ margin-left: -161px; }}
  .ws-seesaw-chip.ws-r {{ margin-left: 53px; }}
}}
@media print {{ .ws-seesaw-range {{ display: none; }} }}

/* 🕰 연표 시소 (:::연표시소) — 2026-09-09.
   🔴 기존 정지 도식(fig_232_reversal_anim.py)의 «결»을 그대로 옮긴다 —
      크림 바탕 · 교황 보라(#7a4a84) · 상대 적갈(#964e2c) · 도트 스프라이트 ·
      줄에 매단 접시 · 사다리꼴 기둥 · **저울 아래 연표 트랙**.
      새로 만든 회색·남색 UI로 갈아엎었더니 학습지 결에서 튀었다(천대현 2026-09-09). */
/* 🗺 :::지도막대 — 2026-10-06 (지도 + 연도 막대 · 핀·값은 HTML) */
.ws-mapbar {{ border: 1px solid #dcd3bf; border-radius: 14px; background: #fbf8f1; padding: 14px 14px 10px; margin: 16px 0; }}
.ws-mb-head {{ font-weight: 800; font-size: 1.02em; margin-bottom: 8px; color: #3a3226; }}
.ws-mb-map {{ position: relative; line-height: 0; border-radius: 10px; overflow: hidden; }}
.ws-mb-map img {{ display: block; width: 100%; height: auto; }}
.mb-pin {{ position: absolute; width: 0; height: 0; line-height: 1.2; }}
.mb-pin i {{ position: absolute; left: 0; top: 0; width: 14px; height: 14px; margin: -7px 0 0 -7px; border-radius: 50%;
  background: #8a7f6c; border: 2px solid #fff; box-shadow: 0 1px 4px rgba(0,0,0,.25); opacity: .9;
  transition: width .5s, height .5s, margin .5s, background .5s; }}
.mb-pin.mb-up i {{ background: #c2593a; }}
.mb-pin.mb-dn i {{ background: #3f6fa8; }}
.mb-lab {{ position: absolute; top: -9px; white-space: nowrap; font-size: 13px; font-weight: 700; color: #2b2419;
  background: rgba(255,255,255,.86); border-radius: 6px; padding: 1px 5px; }}
.mb-r .mb-lab {{ left: 12px; }}
.mb-l .mb-lab {{ right: 12px; }}
.mb-u .mb-lab, .mb-d .mb-lab {{ left: 0; transform: translateX(-50%); }}
.mb-u .mb-lab {{ top: -30px; }}
.mb-d .mb-lab {{ top: 12px; }}
.mb-lab em {{ font-style: normal; color: #7a2e1a; font-variant-numeric: tabular-nums; }}
.mb-dn .mb-lab em {{ color: #244f86; }}
.ws-mb-legend {{ display: flex; flex-wrap: wrap; gap: 4px 14px; font-size: .86em; color: #4a4234; margin: 8px 2px 4px; }}
.ws-mb-legend i {{ display: inline-block; width: 11px; height: 11px; border-radius: 50%; vertical-align: -1px; margin-right: 5px; }}
.ws-mb-legend i.mb-hi {{ background: #c2593a; }}
.ws-mb-legend i.mb-lo {{ background: #3f6fa8; }}
.ws-mb-legend .mb-bt {{ color: #6b6252; }}
.ws-mb-ctl {{ display: flex; align-items: center; gap: 10px; margin-top: 6px; }}
.ws-mb-play {{ flex: none; width: 40px; height: 40px; border-radius: 50%; border: 1px solid #cfc4ae; background: #fff; font-size: 16px; cursor: pointer; }}
.ws-mb-play:focus-visible, .ws-mb-range:focus-visible {{ outline: 3px solid #8a5f12; outline-offset: 2px; }}
.ws-mb-range {{ flex: 1; accent-color: #7a5a2a; min-width: 0; }}
.ws-mb-yr {{ flex: none; min-width: 4.2em; font-weight: 800; color: #3a3226; font-variant-numeric: tabular-nums; }}
.ws-mb-read {{ min-height: 3.2em; margin-top: 6px; font-size: .95em; line-height: 1.6; color: #2b2419; }}
.ws-mb-src {{ font-size: .8em; color: #6b6252; margin-top: 4px; }}
@media (max-width: 560px) {{ .mb-lab {{ font-size: 11px; padding: 0 3px; }} .mb-r .mb-lab {{ left: 8px; }} .mb-l .mb-lab {{ right: 8px; }} .mb-u .mb-lab {{ top: -24px; }} .mb-d .mb-lab {{ top: 9px; }} }}
@media (prefers-reduced-motion: reduce) {{ .mb-pin i {{ transition: none; }} }}
@media print {{ .ws-mb-ctl {{ display: none; }} }}
/* 📈 :::그래프 — 2026-09-28 */
.ws-gr {{ border: 1px solid #dfe4ea; border-radius: 14px; background: #fbfcfd; padding: 14px 14px 10px; margin: 16px 0; }}
.ws-gr-head {{ font-weight: 800; font-size: 1.02em; margin-bottom: 6px; color: #243040; }}
.ws-gr-svg {{ display: block; width: 100%; height: auto; }}
.ws-gr-svg .gr-grid {{ stroke: #d9dee5; stroke-dasharray: 3 4; }}
.ws-gr-svg .gr-axis {{ stroke: #8a94a3; stroke-width: 1.5; }}
.ws-gr-svg .gr-tick {{ font-size: 17px; fill: #4b5563; }}
.ws-gr-svg .gr-unit {{ font-size: 15px; }}
.ws-gr-svg .gr-band {{ fill: #f8c98a; opacity: .45; }}
.ws-gr-svg .gr-cur {{ stroke: #243040; stroke-width: 1.5; stroke-dasharray: 4 4; opacity: .5; }}
.ws-gr-svg .gr-ref {{ stroke: #b45309; stroke-width: 1.5; stroke-dasharray: 8 5; }}
.ws-gr-svg .gr-ref-t {{ font-size: 15px; font-weight: 700; fill: #b45309; paint-order: stroke; stroke: #fbfcfd; stroke-width: 4px; }}
.ws-gr-legend {{ display: flex; flex-wrap: wrap; gap: 6px 16px; font-size: .9em; color: #374151; margin: 4px 2px 8px; }}
.ws-gr-legend .gr-key i {{ display: inline-block; width: 18px; height: 5px; border-radius: 3px; vertical-align: middle; margin-right: 6px; }}
.ws-gr-legend .gr-key i.gr-band-key {{ height: 12px; background: #f8c98a; opacity: .8; }}
.ws-gr-ctl {{ display: flex; align-items: center; gap: 10px; }}
.ws-gr-play {{ flex: none; width: 40px; height: 40px; border-radius: 50%; border: 1px solid #c9d1db; background: #fff; font-size: 16px; cursor: pointer; }}
.ws-gr-play:focus-visible, .ws-gr-range:focus-visible {{ outline: 3px solid #0066d6; outline-offset: 2px; }}
.ws-gr-range {{ flex: 1; accent-color: #243040; min-width: 0; }}
.ws-gr-read {{ min-height: 3.2em; margin-top: 8px; font-size: .95em; line-height: 1.6; color: #1f2937; }}
.ws-gr-src {{ font-size: .8em; color: #6b7280; margin-top: 4px; }}
@media print {{ .ws-gr-ctl {{ display: none; }} }}
.ws-tl {{ border: 1px solid #e4dcc9; border-radius: 14px; background: #faf7f0;
  padding: 16px 18px 14px; margin: 18px 0; }}
.ws-tl-head {{ font-size: 0.9em; font-weight: 700; color: #786c5c; margin-bottom: 6px; }}
.ws-tl-stage {{ position: relative; height: 300px; }}
.ws-tl-beam {{ position: absolute; left: 50%; top: 70px; width: 460px; height: 12px;
  margin-left: -230px; background: #8c8070; border-radius: 6px;
  transition: transform .28s ease-out; }}
.ws-tl-pivot {{ position: absolute; left: 50%; top: 74px; margin-left: -14px;
  border-left: 14px solid transparent; border-right: 14px solid transparent;
  border-top: 122px solid #c6bAaa; }}
.ws-tl-base {{ position: absolute; left: 50%; top: 192px; width: 200px; margin-left: -100px;
  height: 8px; background: #b2a694; border-radius: 4px; }}
/* 🔴 칩 top = 빔top + 최대하강(sin9°×half≈36) — 그래야 접시가 «항상 빔 아래»에 있다.
   빔top에 두면 위로 기운 쪽 접시가 빔 위로 떠올라 저울로 안 보인다(2026-09-09 실측). */
.ws-tl-chip {{ position: absolute; left: 50%; top: 106px; width: 190px; text-align: center;
  transition: transform .28s ease-out; }}
.ws-tl-chip .rope {{ display: block; width: 3px; height: 40px; margin: 0 auto; background: #b9ad9b; }}
.ws-tl-chip .box {{ display: block; background: #fff; border: 3px solid #b9ad9b; border-radius: 12px;
  padding: 6px 8px 8px; }}
.ws-tl-chip .tl-spr {{ display: block; height: 52px; width: auto; margin: 0 auto 2px;
  image-rendering: pixelated; }}
.ws-tl-chip b {{ display: block; font-size: 0.95em; font-weight: 800; }}
.ws-tl-chip .s {{ display: block; font-size: 0.78em; color: #9a9284; margin-top: 1px; }}
.ws-tl-chip .win {{ display: block; margin-top: 4px; font-size: 0.8em; font-weight: 800;
  visibility: hidden; }}
.ws-tl-chip.tl-l {{ margin-left: -300px; }}
.ws-tl-chip.tl-r {{ margin-left: 110px; }}
/* 교황 = 보라 · 상대 = 적갈 (기존 도식 CH·KING 그대로) */
.ws-tl-chip.tl-l .box {{ border-color: #7a4a84; }} .ws-tl-chip.tl-l b, .ws-tl-chip.tl-l .win {{ color: #7a4a84; }}
.ws-tl-chip.tl-l .rope {{ background: #7a4a84; }}
.ws-tl-chip.tl-r .box {{ border-color: #964e2c; }} .ws-tl-chip.tl-r b, .ws-tl-chip.tl-r .win {{ color: #964e2c; }}
.ws-tl-chip.tl-r .rope {{ background: #964e2c; }}
.ws-tl-chip.up .box {{ opacity: .6; }}
.ws-tl-say {{ min-height: 2.6em; margin: 2px 0 10px; font-size: 0.94em; color: #4a4136;
  line-height: 1.7; text-align: center; font-weight: 600; }}
/* 시간축 — 기존 도식처럼 «저울 아래»에 둔다(천대현 원 요청: "밑에 표시한 연도를 클릭") */
.ws-tl-tabs {{ display: flex; align-items: flex-start; justify-content: space-between;
  gap: 4px; border-top: 3px solid #e0d6c2; padding-top: 0; margin-top: 4px; }}
.tl-tab {{ flex: 1 1 0; border: 0; background: none; cursor: pointer; font-family: inherit;
  font-size: 0.84em; color: #9a9284; padding: 0; position: relative; }}
.tl-tab::before {{ content: ""; display: block; width: 13px; height: 13px; border-radius: 50%;
  background: #d8cdb8; margin: -8px auto 5px; border: 3px solid #faf7f0; }}
.tl-tab[aria-selected="true"] {{ color: #262018; font-weight: 800; }}
.tl-tab[aria-selected="true"]::before {{ background: #b07e1a; }}
.tl-print {{ display: none; }}
@media (max-width: 560px) {{
  .ws-tl {{ padding: 14px 10px 12px; }}
  .ws-tl-stage {{ height: 250px; }}
  .ws-tl-beam {{ width: 216px; margin-left: -108px; top: 56px; height: 9px; }}
  .ws-tl-pivot {{ top: 60px; margin-left: -11px; border-left-width: 11px; border-right-width: 11px;
    border-top-width: 100px; }}
  .ws-tl-base {{ top: 156px; width: 58px; margin-left: -29px; height: 6px; }}
  .ws-tl-chip {{ width: 122px; top: 73px; }}
  .ws-tl-chip.tl-l {{ margin-left: -152px; }}
  .ws-tl-chip.tl-r {{ margin-left: 30px; }}
  .ws-tl-chip .rope {{ height: 30px; }}
  .ws-tl-chip .tl-spr {{ height: 40px; }}
  .ws-tl-chip b {{ font-size: 0.8em; }} .ws-tl-chip .s {{ font-size: 0.68em; }}
  .ws-tl-say {{ min-height: 4.8em; font-size: 0.88em; }}
  .tl-tab {{ font-size: 0.72em; }}
}}
@media print {{
  .ws-tl-tabs, .ws-tl-stage, .ws-tl-say {{ display: none; }}
  .tl-print {{ display: table; width: 100%; }}
}}

/* 📖 표·도식을 읽는 자리 — 2026-09-03.
   빈칸 본문(파랑 입력)과도, 곁말 콜아웃(왼쪽 파란 띠)과도 갈라야 하는 세 번째 계열.
   표 바로 아래 붙여 '표의 일부'로 읽히게 한다(위 모서리를 각지게·음수 마진). */
/* 🔴 2026-09-10 재설계 — 두 가지가 틀려 있었다.
   ① 이 블록의 CSS가 «죽어 있었다» — 바로 위 :::연표시소 CSS에 여분의 `}}`가 하나 있어
      파서가 .ws-read 본체 규칙을 버렸다(자식 규칙 3개는 살아남아 더 안 보였다).
      computed backgroundColor 가 rgba(0,0,0,0) 이었다. 천대현: "일반 설명과 다르게 디자인을 가져가자"
      — 디자인이 약한 게 아니라 **없었다.**
   ② «표 바로 아래 붙는다»는 원 설계(2026-09-03)가 실사용과 달랐다. 실측하니 사회② 8차시
      16개 블록의 직전 형제가 전부 h2 또는 br 이고 **표 뒤인 경우가 0**이었다.
      음수 마진과 각진 위 모서리가 근거를 잃었으므로 단독형으로 바로잡는다.
   계열: 파랑=답이 나오는 곳 · 황토=교과서 · **슬레이트=손 안 대고 읽는 곳**.
   태그는 :::교과서와 같은 알약형으로 올려 «일반 문단이 아님»이 한눈에 보이게 한다. */
.ws-saryo {{
  position: relative; margin: 26px 6px 28px; padding: 30px 34px 22px;
  background: linear-gradient(180deg, #f7eed5 0%, #f1e2bd 100%);
  border-left: 1px solid #d6c08f; border-right: 1px solid #d6c08f;
  box-shadow: inset 0 0 34px rgba(150, 110, 45, 0.22), 0 3px 10px rgba(60, 40, 10, 0.12);
  color: #4a3720;
}}
.ws-saryo::before, .ws-saryo::after {{
  content: ""; position: absolute; left: -10px; right: -10px; height: 16px; border-radius: 8px;
  background: linear-gradient(180deg, #e2c992 0%, #b8925a 55%, #8f6a37 100%);
  box-shadow: 0 2px 4px rgba(60, 40, 10, 0.25);
}}
.ws-saryo::before {{ top: -8px; }}
.ws-saryo::after {{ bottom: -8px; }}
.ws-saryo .sr-tag {{
  display: inline-block; font-size: 0.78em; font-weight: 700; letter-spacing: 0.04em;
  color: #7a5426; border: 1px solid #b8925a; border-radius: 999px; padding: 2px 11px; margin-bottom: 10px;
  background: rgba(255, 250, 235, 0.6);
}}
.ws-saryo .sr-q {{
  margin: 0; padding: 0; border: none; background: none;
  font-family: "Nanum Myeongjo", "AppleMyungjo", "Noto Serif KR", "Batang", serif;
  font-size: 1.04em; line-height: 1.85; color: #3d2c17;
}}
.ws-saryo .sr-c {{ margin-top: 10px; text-align: right; font-size: 0.82em; color: #7a6040; }}
@media print {{ .ws-saryo {{ background: #fbf6e8; box-shadow: none; border: 1px solid #b8925a; }} }}
.ws-2c {{ display: grid; gap: 22px; align-items: start; margin: 12px 0 18px; }}
.ws-2c > div {{ min-width: 0; }}
.ws-2c > div > :first-child {{ margin-top: 0; }}
.ws-2c > div > br {{ display: none; }}
@media (max-width: 640px) {{ .ws-2c:not(.c2-keep) {{ grid-template-columns: 1fr !important; }} .ws-2c.c2-keep {{ gap: 10px; }} .ws-2c.c2-keep figcaption {{ font-size: 12px; }} }}
.ws-2c.c2-mid {{ align-items: center; }}
.ws-2c.c2-card > .c2-b {{ background: #fbf6ea; border-left: 5px solid #b07e1a; border-radius: 0 12px 12px 0; padding: 16px 20px; }}
.ws-2c.c2-card > .c2-b p {{ margin: 0 0 8px; }} .ws-2c.c2-card > .c2-b p:last-child {{ margin-bottom: 0; }}
.ws-2c .ws-fig {{ margin: 0; }}
/* 📑 :::넘김 — 2026-10-12 3-3-4 5단계. :::비교와 같은 탭 모양, 안쪽은 본문 그대로. */
.ws-sw {{ border: 2px solid #cfc4ae; border-radius: 12px; margin: 18px 0; background: #fffdf8; }}
.ws-sw-tabs {{ display: flex; gap: 4px; padding: 10px 10px 0; }}
.ws-sw-tab {{ flex: 1 1 0; min-width: 0; border: 1px solid #cfc4ae; background: #fff; color: #6b5a3a; border-radius: 10px 10px 0 0;
  padding: 8px 4px; font-size: .86em; font-weight: 700; line-height: 1.3; cursor: pointer; word-break: keep-all; }}
.ws-sw-tab.on {{ background: #6b5a3a; color: #fff; border-color: #6b5a3a; }}
.ws-sw-tab:focus-visible {{ outline: 3px solid #23508c; outline-offset: 2px; }}
.ws-sw-stage {{ border-top: 3px solid #6b5a3a; padding: 6px 16px 4px; }}
.ws-sw-pane[hidden] {{ display: none; }}
.ws-sw-h {{ display: none; }}
.ws-sw-nav {{ display: flex; align-items: center; justify-content: center; gap: 14px; padding: 6px 0 12px; }}
.ws-sw-nav button {{ border: 1px solid #cfc4ae; background: #fff; color: #6b5a3a; border-radius: 8px; padding: 6px 14px; font-size: .9em; cursor: pointer; }}
.ws-sw-count {{ font-size: .8em; color: #76684f; }}
@media (max-width: 520px) {{ .ws-sw-stage {{ padding: 4px 10px 2px; }} .ws-sw-tab {{ font-size: .74em; padding: 7px 2px; }} }}
/* 2026-10-12 사회 7-4 — :::넘김 카드뉴스 */
.ws-sw.sw-news {{ border-color: #2f4a6b; background: #fff; max-width: 600px; margin: 18px auto; }}   /* 2026-10-15 천대현 «보충 카드가 가로·세로 너무 크다» — 본문 폭(736px) 다 쓰던 것을 600px로 */
.sw-news .ws-sw-head {{ padding: 12px 16px 2px; font-weight: 800; color: #2f4a6b; font-size: .95em; }}
.sw-news .ws-sw-tabs {{ justify-content: center; gap: 8px; padding: 8px 10px 6px; }}
.sw-news .ws-sw-tab {{ flex: 0 0 auto; width: 30px; height: 30px; padding: 0; border-radius: 50%; font-size: .78em; font-weight: 700; border-color: #b9c6d6; color: #2f4a6b; overflow: hidden; }}
.sw-news .ws-sw-tab.on {{ background: #2f4a6b; border-color: #2f4a6b; color: #fff; }}
.sw-news .ws-sw-stage {{ border-top: 0; padding: 4px 16px 6px; }}
.sw-news .ws-sw-h {{ display: block; font-size: 1.1em; font-weight: 800; color: #1d2b3c; margin: 10px 0 6px; line-height: 1.4; }}
.sw-news .ws-sw-pane img {{ display: block; width: auto; max-width: 100%; height: auto; max-height: 300px; object-fit: contain; border-radius: 10px; margin: 2px auto 6px; }}   /* 7-5 정정: 330px로 잘라 맞추니 그래프 축·카드 아래 글자가 잘렸다 — 그림 전체를 보인다 */
.sw-news .ws-sw-pane p {{ font-size: .97em; line-height: 1.7; margin: 6px 0; }}
.sw-news .ws-sw-nav button {{ border-color: #b9c6d6; color: #2f4a6b; }}
.ws-tb-2cin {{ margin: 2px 0 4px; }}
.ws-tb-2cin .ws-tb-fig {{ margin: 0; }}
@media print {{ .ws-sw-pane[hidden] {{ display: block !important; }} .ws-sw-tabs, .ws-sw-nav {{ display: none; }} .ws-sw-h {{ display: block; }} }}
.ws-ipdam {{
  display: grid; grid-template-columns: minmax(0, 1.3fr) minmax(0, 1fr);
  gap: 22px; align-items: start; margin: 16px 0 20px;
}}
.ws-ipdam .ipd-fig {{ margin: 0; }}
.ws-ipdam .ipd-fig img {{ width: 100%; height: auto; display: block; border-radius: 10px; }}
.ws-ipdam .ipd-fig figcaption {{ font-size: 0.78em; color: #7a7064; margin-top: 6px; line-height: 1.5; }}
.ws-ipdam .ipd-t {{ margin: 0; min-width: 0; }}
.ws-ipdam .ipd-t > :first-child {{ margin-top: 0; }}
.ws-ipdam .ipd-t > br {{ display: none; }}
@media (max-width: 640px) {{ .ws-ipdam {{ grid-template-columns: 1fr; gap: 8px; }} }}
@media print {{ .ws-ipdam {{ break-inside: avoid; }} }}
.ws-read {{
  background: #eceef2; border: 1px solid #cfd5de; border-left: 6px solid #64748b;
  border-radius: 0 10px 10px 0; padding: 12px 18px 15px; margin: 16px 0 20px;
  color: #3a4351; font-size: 0.93em; line-height: 1.78;
}}
.ws-read .ws-read-tag {{
  display: inline-block; background: #64748b; color: #fff;
  font-size: 0.76em; font-weight: 700; letter-spacing: 0.02em;
  padding: 3px 11px; border-radius: 999px; margin-bottom: 9px;
}}
.ws-read p {{ margin: 0 0 7px; font-size: 1em; }}
.ws-read .ws-fold-table {{ background: #fff; font-variant-numeric: tabular-nums; }}
.ws-read .ws-fold-table td:last-child, .ws-read .ws-fold-table th:last-child {{ text-align: right; }}
.ws-read .ws-fold-table td:last-child {{ white-space: nowrap; }}
.ws-read p:last-child {{ margin-bottom: 0; }}
@media print {{ .ws-read {{ background: #fff; border-left-color: #999; }} }}
/* ✍️ 해 보는 곳 — 2026-10-06. 계열 넷: 파랑=빈칸(본문) · 황토=교과서 · 슬레이트=읽는 곳 · 초록=직접 해 보는 곳 */
.ws-do {{ background: #f2f8f3; border: 1px solid #cfe5d5; border-radius: 16px; padding: 14px 20px 18px; margin: 30px 0; }}
.ws-do > h2 {{ margin-top: 8px; border-left-color: #277847; background: linear-gradient(90deg, #dff0e4, rgba(255,255,255,0)); }}
.ws-do-tag {{ display: inline-block; background: #277847; color: #fff; font-size: 0.76em; font-weight: 700;
  letter-spacing: 0.02em; padding: 3px 11px; border-radius: 999px; }}
.ws-do + .ws-do {{ margin-top: 18px; }}
@media (max-width: 560px) {{ .ws-do {{ padding: 10px 6px 14px; margin-left: -10px; margin-right: -10px; border-radius: 12px; }} }}
@media print {{ .ws-do {{ background: #fff; border-color: #bbb; }} }}

/* ⚖️ 좌우 비교 넘기기 — 2026-09-03. 좌우 라벨은 고정, 비교 항목만 넘긴다 */
/* 사진 위에 좌석을 얹는다 (2026-09-07) — 사진과 도식을 따로 두면 세로만 길어진다 */
.st-stage {{ position: relative; border-radius: 10px; overflow: hidden; margin: 2px 0 6px; }}
.st-stage.has-bg {{ background-size: cover; background-position: center 42%;
  box-shadow: inset 0 0 0 1px rgba(0,0,0,.25); }}
.st-veil {{ position: absolute; inset: 0; pointer-events: none;
  background: radial-gradient(ellipse at 50% 52%, rgba(12,10,8,.42) 0%,
    rgba(12,10,8,.68) 55%, rgba(12,10,8,.82) 100%); }}
.st-stage.has-bg .st-svg {{ position: relative; }}
.st-stage.has-bg .st-seat {{ fill: rgba(255,255,255,.30); stroke: rgba(255,255,255,.72);
  filter: drop-shadow(0 3px 4px rgba(0,0,0,.55)); }}
.st-stage.has-bg .st-seat.dim {{ opacity: .3; }}
.st-stage.has-bg .st-seat[data-g="0"].on {{ fill: #d64b42; stroke: #ffd9d5;
  filter: drop-shadow(0 0 9px rgba(255,90,78,.95)) drop-shadow(0 4px 6px rgba(0,0,0,.6)); }}
.st-stage.has-bg .st-seat[data-g="1"].on {{ fill: #7fb4ee; stroke: #e6f2ff;
  filter: drop-shadow(0 0 9px rgba(126,180,238,.95)) drop-shadow(0 4px 6px rgba(0,0,0,.6)); }}
.st-stage.has-bg .st-hub {{ fill: rgba(10,9,8,.55); stroke: rgba(255,255,255,.45); }}
.st-stage.has-bg .st-hub-n {{ fill: #fff; }}
.st-stage.has-bg .st-hub-t {{ fill: rgba(255,255,255,.8); }}
.st-cap {{ font-size: .76em; color: #8a857c; line-height: 1.55; margin: 0 0 10px; }}
/* 🃏 카드 골라 쓰기 (2026-09-07) — 포켓몬 카드 결: 금테 + 이름표 + 창 + 홀로 */
.ws-pk3 {{ margin: 18px 0; }}
.pk3-head {{ font-size: 1.06em; font-weight: 700; color: #22201e; margin-bottom: 10px; }}
.pk3-deck {{ display: grid; gap: 14px;
  grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); }}
.pk3-card {{ display: block; width: 100%; text-align: left; cursor: pointer;
  padding: 7px; border: 0; border-radius: 15px; font: inherit;
  background: linear-gradient(150deg, #fbe9a8 0%, #e7c257 34%, #c9992e 62%, #f3dc98 100%);
  box-shadow: 0 3px 9px rgba(0,0,0,.18);
  transition: transform .18s ease, box-shadow .18s ease, filter .25s ease; }}
.pk3-card:hover {{ transform: translateY(-6px) rotate(-.7deg);
  box-shadow: 0 12px 24px rgba(0,0,0,.24); }}
.pk3-card:focus-visible {{ outline: 3px solid #2b6cb0; outline-offset: 3px; }}
.pk3-in {{ display: block; background: #fdf7e6; border-radius: 10px; padding: 9px 9px 10px; }}
.pk3-top {{ display: flex; align-items: center; justify-content: space-between; gap: 6px;
  margin-bottom: 7px; }}
.pk3-name {{ font-size: 1.14em; font-weight: 800; color: #2c2419; letter-spacing: -.01em; }}
.pk3-badge {{ font-size: .74em; font-weight: 800; color: #fff; padding: 3px 9px;
  border-radius: 999px; white-space: nowrap; }}
.pk3-t0 .pk3-badge {{ background: #a9683c; }}
.pk3-t1 .pk3-badge {{ background: #3f7fc4; }}
.pk3-t2 .pk3-badge {{ background: #c99a12; }}
.pk3-win {{ position: relative; display: block; overflow: hidden; border-radius: 5px;
  border: 4px solid #d9c98e; background: #efe7cf; }}
.pk3-win img {{ display: block; width: 100%; aspect-ratio: 4/3; object-fit: cover; }}
.pk3-holo {{ position: absolute; inset: 0; opacity: 0; pointer-events: none;
  background: repeating-linear-gradient(115deg, rgba(255,90,140,.55) 0 12px,
    rgba(255,220,90,.55) 12px 24px, rgba(110,240,190,.55) 24px 36px,
    rgba(120,170,255,.55) 36px 48px);
  background-size: 240% 240%; mix-blend-mode: color-dodge; transition: opacity .3s; }}
.pk3-cap {{ display: block; margin-top: 8px; font-size: .96em; font-weight: 700; color: #2c2419; }}
.pk3-flavor {{ display: block; margin-top: 5px; font-size: .87em; line-height: 1.5;
  color: #574d3c; font-style: italic; border-top: 1px solid #e2d5ad; padding-top: 6px; }}
.pk3-foot {{ display: block; margin-top: 8px; text-align: center; font-size: .82em;
  font-weight: 800; color: #7a6636; background: #f2e7c4; border-radius: 6px; padding: 5px; }}
.pk3-card.on {{ transform: translateY(-6px) scale(1.03); box-shadow: 0 0 0 4px #e7b625,
  0 14px 30px rgba(201,153,46,.45); }}
.pk3-card.on .pk3-holo {{ opacity: .42; animation: pk3sheen 3.4s linear infinite; }}
.pk3-card.on .pk3-foot {{ background: #c9992e; color: #fff; }}
.pk3-card.dim {{ filter: grayscale(.8); opacity: .45; transform: none; }}
@keyframes pk3sheen {{ 0% {{ background-position: 0% 0%; }} 100% {{ background-position: 240% 0%; }} }}
@media (prefers-reduced-motion: reduce) {{
  .pk3-card, .pk3-card:hover, .pk3-card.on {{ transition: none; transform: none; }}
  .pk3-card.on .pk3-holo {{ animation: none; }} }}
.pk3-ask {{ margin-top: 14px; padding: 13px 15px; border-radius: 10px;
  background: #fbf5e4; border: 2px solid #d9c98e; }}
.pk3-pick {{ font-size: .87em; font-weight: 800; color: #8a7434; margin-bottom: 7px; }}
.pk3-cred {{ margin-top: 8px; font-size: .76em; color: #8a857c; line-height: 1.55; }}
/* 🪑 좌석 구성 눌러 보기 (2026-09-07) — 그림 먼저, 설명은 누를 때만 */
.ws-seat {{ border: 2px solid #cfc4ae; border-radius: 12px; margin: 18px 0;
  padding: 16px 14px 14px; background: #fdfbf7; }}
.st-title {{ font-size: 1.16em; font-weight: 700; color: #22201e; }}
.st-hint {{ font-size: .88em; color: #6e6862; margin: 4px 0 12px; }}
.st-btns {{ display: flex; gap: 10px; flex-wrap: wrap; margin-bottom: 6px; }}
.st-btn {{ flex: 1 1 180px; padding: 11px 14px; border-radius: 10px; cursor: pointer;
  font-size: 1em; font-weight: 700; background: #fff; transition: transform .12s, box-shadow .12s; }}
.st-btn b {{ font-size: 1.24em; margin-left: 4px; }}
.st-btn.st-red {{ border: 2px solid #b03a34; color: #b03a34; }}
.st-btn.st-blue {{ border: 2px solid #3c608a; color: #3c608a; }}
.st-btn:hover {{ transform: translateY(-2px); }}
.st-btn.st-red.on {{ background: #b03a34; color: #fff; box-shadow: 0 4px 12px rgba(176,58,52,.35); }}
.st-btn.st-blue.on {{ background: #3c608a; color: #fff; box-shadow: 0 4px 12px rgba(60,96,138,.35); }}
.st-svg {{ display: block; width: 100%; max-width: 520px; margin: 2px auto 6px; }}
.st-hub {{ fill: #f0ebe4; stroke: #cec6bc; stroke-width: 2; }}
.st-hub-n {{ font-size: 34px; font-weight: 700; fill: #22201e; }}
.st-hub-t {{ font-size: 16px; fill: #6e6862; }}
.st-seat {{ fill: #e6e1d9; stroke: #b9b1a6; stroke-width: 2.5;
  transition: fill .28s, stroke .28s, opacity .28s, r .28s; }}
.st-seat.dim {{ opacity: .22; }}
.st-seat[data-g="0"].on {{ fill: #b03a34; stroke: #8d2a25; r: 18; }}
.st-seat[data-g="1"].on {{ fill: #d8e2ee; stroke: #3c608a; r: 18; }}
.st-cards {{ min-height: 108px; }}
.st-card {{ border-radius: 10px; padding: 13px 15px; }}
.st-card.st-red {{ background: #f6eeec; border: 2px solid #b03a34; }}
.st-card.st-blue {{ background: #eaf0f7; border: 2px solid #3c608a; }}
.st-card-h {{ font-size: 1.1em; font-weight: 700; margin-bottom: 7px; }}
.st-card.st-red .st-card-h {{ color: #b03a34; }}
.st-card.st-blue .st-card-h {{ color: #3c608a; }}
.st-card-h span {{ float: right; font-weight: 700; }}
.st-card-i {{ font-size: 1em; color: #22201e; margin-bottom: 5px; }}
.st-card-d {{ font-size: .95em; color: #55504a; }}
.st-note {{ margin-top: 12px; padding: 12px 15px; border-radius: 10px;
  background: #fff4e8; border: 2px solid #c98a3c; font-weight: 700; color: #22201e; }}
@media (max-width: 640px) {{ .st-btn {{ flex: 1 1 100%; }} }}
.ws-cmp {{ border: 2px solid #cfc4ae; border-radius: 12px; margin: 18px 0;
  background: #fbf9f4; overflow: hidden; }}
.ws-cmp-head {{ display: flex; }}
.ws-cmp-head span {{ flex: 1; text-align: center; padding: 9px 6px; font-weight: 700;
  font-size: .95em; color: #fff; background: #76684f; }}
.ws-cmp-head span:first-child {{ background: #9a7b3c; }}
.ws-cmp-head span:last-child {{ background: #5b6b8a; }}
.ws-cmp-tabs {{ display: flex; gap: 6px; flex-wrap: wrap; padding: 9px 10px 4px; }}
.ws-cmp-tab {{ border: 1px solid #cfc4ae; background: #fff; color: #6b5a3a;
  border-radius: 999px; padding: 4px 12px; font-size: .82em; cursor: pointer; font-family: inherit; }}
.ws-cmp-tab.on {{ background: #6b5a3a; color: #fff; border-color: #6b5a3a; }}
.ws-cmp-stage {{ padding: 4px 10px 0; }}
.ws-cmp-slide {{ display: flex; gap: 12px; align-items: flex-start; }}
/* 🔴 CSS display가 HTML hidden 속성을 이긴다 — 이 한 줄이 없으면 모든 슬라이드가 한꺼번에 보인다.
   (gallery는 slide에 display를 안 줘서 이 문제가 없었다) */
.ws-cmp-slide[hidden] {{ display: none; }}
.ws-cmp-slide figure {{ flex: 1 1 0; min-width: 0; margin: 0; text-align: center; }}
.ws-cmp-slide img {{ width: 100%; max-height: 300px; height: auto; object-fit: contain;
  border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,.12); }}
.ws-cmp-slide figcaption {{ margin-top: 6px; font-size: .76em; color: #5b5040; line-height: 1.45; }}
.ws-cmp-nav {{ display: flex; align-items: center; justify-content: center; gap: 14px;
  padding: 8px 0 10px; }}
.ws-cmp-nav button {{ border: 1px solid #cfc4ae; background: #fff; color: #6b5a3a;
  border-radius: 8px; padding: 4px 12px; font-size: .84em; cursor: pointer; font-family: inherit; }}
.ws-cmp-count {{ font-size: .8em; color: #76684f; }}
@media (max-width: 520px) {{ .ws-cmp-slide img {{ max-height: 190px; }} }}
@media print {{ .ws-cmp-slide[hidden] {{ display: flex !important; }} }}  /* 인쇄엔 전부 편다 */

/* 🃏 뒤집는 카드 — 2026-09-03. 앞면=개념 / 뒷면=그 개념의 얼굴(실제 인물·사료) */
.ws-flip-row {{ display: flex; gap: 12px; flex-wrap: wrap; margin: 18px 0; }}
.ws-flip {{ flex: 1 1 160px; min-width: 150px; max-width: 260px; height: 232px;
  perspective: 900px; background: none; border: 0; padding: 0; cursor: pointer;
  font-family: inherit; -webkit-tap-highlight-color: transparent; }}
.ws-flip-in {{ position: relative; display: block; width: 100%; height: 100%;
  transition: transform .55s cubic-bezier(.4,.2,.2,1); transform-style: preserve-3d; }}
.ws-flip.on .ws-flip-in {{ transform: rotateY(180deg); }}
.ws-flip:focus-visible .ws-flip-in {{ outline: 3px solid #8a5f12; outline-offset: 3px; }}
.ws-flip-f, .ws-flip-b {{ position: absolute; inset: 0; display: flex; flex-direction: column;
  align-items: center; justify-content: center; gap: 6px; padding: 12px;
  border-radius: 12px; backface-visibility: hidden; -webkit-backface-visibility: hidden;
  box-sizing: border-box; overflow: hidden; }}
.ws-flip-f {{ background: #f3f0e8; border: 2px solid #cfc4ae; }}
.ws-flip-f b {{ font-size: 1.15em; color: #3d3116; }}
.ws-flip-f i {{ font-style: normal; font-size: .84em; color: #6b5a3a; text-align: center; line-height: 1.4; }}
.ws-flip-f u {{ text-decoration: none; font-size: .74em; color: #796846; margin-top: 6px; }}
.ws-flip-b {{ background: #fffdf6; border: 2px solid #886320; transform: rotateY(180deg); justify-content: flex-start; }}
.ws-flip-b img {{ width: 100%; height: 136px; object-fit: cover; border-radius: 7px; }}
.ws-flip-b i {{ font-style: normal; font-size: .76em; color: #4a3f2a; text-align: center; line-height: 1.42; margin-top: 7px; }}
@media (prefers-reduced-motion: reduce) {{ .ws-flip-in {{ transition: none; }} }}
/* 🃏 와이드 플립 — 도식(앞) ↔ 실물 사진(뒤). 2026-09-14.
   🔴 3D 플립은 앞뒤가 position:absolute 라 **부모 높이가 없으면 0**이 된다.
      그래서 height:auto 로 두지 못하고 aspect-ratio 로 높이를 만든다.
      도식 1200x640(0.533)·사진 792x420(0.53)이 거의 같아 한 비율로 맞는다. */
/* 2026-10-15 사회 7-3 — 사진 앞면 플립(:::플립 사진): 앞 = 사진+제목 · 뒤 = 배경 설명 글 */
.fp-row {{ justify-content: center; }}
.ws-flip.flip-photo {{ flex: 1 1 200px; min-width: 200px; max-width: 240px; height: 272px; }}
.flip-photo .ws-flip-f {{ justify-content: flex-start; padding: 8px 8px 10px; gap: 5px; }}
.flip-photo .ws-flip-f img {{ width: 100%; height: 150px; object-fit: cover; border-radius: 7px; }}
.flip-photo .ws-flip-f b {{ font-size: 1.02em; text-align: center; line-height: 1.35; }}
.flip-photo .ws-flip-f i {{ font-size: .78em; }}
.flip-photo .ws-flip-f u {{ margin-top: auto; }}
.flip-photo .ws-flip-b {{ justify-content: flex-start; padding: 12px 13px; gap: 7px; }}
.flip-photo .ws-flip-b b {{ font-size: .98em; color: #3d3116; text-align: center; }}
.flip-photo .ws-flip-b i {{ font-size: .84em; text-align: left; line-height: 1.55; margin-top: 0; }}
/* 교과서 상자 안 표 */
.ws-tb-tbl {{ overflow-x: auto; margin: 6px 0 10px; }}
.ws-tb-tbl table {{ width: auto; margin: 0; }}
.ws-flip-row.fw-row {{ display: block; margin: 16px 0 20px; }}
.ws-flip.flip-wide {{ display: block; width: 100%; max-width: 100%; height: auto;
  aspect-ratio: 1200 / 720; perspective: 1400px; }}
.flip-wide .ws-flip-f, .flip-wide .ws-flip-b {{ padding: 10px; gap: 8px; }}
.flip-wide .ws-flip-f img {{ width: 100%; height: auto; max-height: 84%; object-fit: contain; }}
.flip-wide .ws-flip-b img {{ width: 100%; height: auto; max-height: 74%;
  object-fit: contain; border-radius: 8px; }}
.flip-wide .ws-flip-b i {{ font-size: .82em; margin-top: 8px; padding: 0 4px; }}
.flip-wide .ws-flip-f u {{ font-size: .8em; }}
/* 🎯 방사형 펼침 — 2026-09-14. 중심 개념을 누르면 영역들이 둘레로 펼쳐진다.
   🔴 폰에서 원형은 좁다 — 560px 아래에서는 원을 풀고 그리드로 내린다(칩 글자가 겹치는 것보다 낫다). */
.ws-rad {{ margin: 18px 0 22px; }}
.rd-note {{ font-size: .88em; color: #7a6a4a; margin: 0 2px 10px; }}
.rd-stage {{ position: relative; width: 100%; max-width: 520px; margin: 0 auto;
  aspect-ratio: 1 / 1; }}
.rd-core {{ position: absolute; left: 50%; top: 50%; transform: translate(-50%,-50%);
  width: 112px; height: 112px; border-radius: 50%; cursor: pointer;
  background: #fdecec; border: 3px solid #c0392b; color: #7d241a;
  font-family: inherit; font-size: 1.18em; font-weight: 800; line-height: 1.2;
  display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 3px;
  box-shadow: 0 3px 10px rgba(192,57,43,.18); transition: transform .2s, box-shadow .2s; z-index: 3; }}
.rd-core u {{ text-decoration: none; font-size: .52em; font-weight: 600; color: #b2685f; }}
.rd-core:hover {{ transform: translate(-50%,-50%) scale(1.04); }}
.ws-rad.on .rd-core {{ box-shadow: 0 0 0 7px rgba(192,57,43,.10), 0 3px 10px rgba(192,57,43,.2); }}
.rd-chip {{ position: absolute; left: 50%; top: 50%; cursor: pointer;
  transform: translate(-50%,-50%) rotate(var(--a)) translateY(0) rotate(calc(-1 * var(--a))) scale(.4);
  opacity: 0; pointer-events: none;
  background: #fff; border: 2px solid #cfd5de; border-radius: 999px;
  padding: 7px 13px; font-family: inherit; font-size: .84em; font-weight: 700; color: #3a4351;
  white-space: nowrap; transition: transform .42s cubic-bezier(.34,1.3,.5,1), opacity .3s; }}
.ws-rad.on .rd-chip {{ opacity: 1; pointer-events: auto;
  transform: translate(-50%,-50%) rotate(var(--a)) translateY(-178px) rotate(calc(-1 * var(--a))) scale(1); }}
.rd-chip:hover {{ border-color: #64748b; background: #f6f8fb; }}
.rd-chip.sel {{ background: #64748b; border-color: #64748b; color: #fff; }}
.rd-panels {{ margin-top: 6px; }}
.rd-panel {{ background: #eceef2; border: 1px solid #cfd5de; border-left: 6px solid #64748b;
  border-radius: 0 10px 10px 0; padding: 12px 16px 14px; }}
.rd-panel b {{ display: block; font-size: 1.04em; color: #2f3846; margin-bottom: 5px; }}
.rd-panel p {{ margin: 0 0 6px; font-size: .93em; color: #3a4351; line-height: 1.7; }}
.rd-panel i {{ font-style: normal; font-size: .86em; color: #6b7480; }}
.rd-go {{ display: inline-block; margin-left: 8px; font-size: .82em; font-weight: 700;
  color: #886320; border-bottom: 1px dashed #886320; cursor: pointer; }}
.rd-flash {{ animation: rdflash 1.5s ease-out 1; }}
/* 🎯 도식 통합 모드 — 도식 칸을 눌러 그 자리에서 펼친다(세로 증가 0) */
.rad-onfig .rd-fig {{ position: relative; }}
.rad-onfig .rd-fig > img {{ width: 100%; height: auto; display: block;
  transition: opacity .32s, filter .32s; }}
.rad-onfig.on .rd-fig > img {{ opacity: .26; filter: grayscale(.35); }}
.rd-hot {{ position: absolute; background: rgba(192,57,43,.05); border: 0; cursor: pointer;
  border-radius: 14px; padding: 0; transition: background .2s, box-shadow .2s; z-index: 2; }}
.rd-hot span {{ position: absolute; left: -9999px; }}
.rd-hot:hover {{ background: rgba(192,57,43,.13); box-shadow: inset 0 0 0 3px rgba(192,57,43,.55); }}
.rd-hot:focus-visible {{ box-shadow: inset 0 0 0 3px #c0392b; outline: none; }}
.rad-onfig.on .rd-hot {{ background: rgba(192,57,43,.16); box-shadow: inset 0 0 0 3px #c0392b; }}
/* 칩은 도식 «가운데»를 기준으로 원형 — 분쟁 칸(79%)을 중심으로 두면 오른쪽으로 넘친다 */
.rad-onfig .rd-chip {{ position: absolute; left: 50%; top: 50%; z-index: 3; }}
/* 🔴 translateY 의 % 는 «컨테이너»가 아니라 «요소 자신의 높이» 기준이다 — 처음 -31% 로 썼더니
   칩 높이의 31%(≈10px)만 움직여 8개가 한 점에 겹쳤다. 반지름은 px 로 주고 폭에 따라 단계 조절한다. */
.ws-rad.rad-onfig {{ --r: 150px; }}
.ws-rad.rad-onfig.on .rd-chip {{
  transform: translate(-50%,-50%) rotate(var(--a)) translateY(calc(-1 * var(--r))) rotate(calc(-1 * var(--a))) scale(1); }}
@media (max-width: 900px) {{ .ws-rad.rad-onfig {{ --r: 118px; }} }}
@media (max-width: 700px) {{ .ws-rad.rad-onfig {{ --r: 96px; }} }}
@media (max-width: 560px) {{
  /* 🔴 폰(390)에서 도식은 330px — 원형에 칩 8개는 못 들어간다. 도식은 그대로 두고 칩만 아래 그리드로. */
  .rad-onfig .rd-chip {{ position: static; transform: none !important; }}
  .ws-rad.rad-onfig.on .rd-fig {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 7px; }}
  .ws-rad.rad-onfig.on .rd-fig > img {{ grid-column: 1 / -1; opacity: 1; filter: none; }}
  .rad-onfig.on .rd-hot {{ display: none; }}
}}
@keyframes rdflash {{ 0%,100% {{ box-shadow: none; }} 18% {{ box-shadow: 0 0 0 5px rgba(184,134,43,.45); }} }}
@media (max-width: 560px) {{
  .rd-stage {{ aspect-ratio: auto; max-width: 100%; display: grid;
    grid-template-columns: repeat(2, 1fr); gap: 7px; }}
  .rd-core {{ position: static; transform: none; width: 100%; height: 62px; border-radius: 12px;
    grid-column: 1 / -1; }}
  .rd-core:hover {{ transform: none; }}
  .rd-chip {{ position: static; transform: none !important; opacity: 1; pointer-events: auto;
    white-space: normal; padding: 9px 6px; text-align: center; }}
  .ws-rad:not(.on) .rd-chip {{ display: none; }}
}}
@media (prefers-reduced-motion: reduce) {{ .rd-chip {{ transition: none; }} .rd-flash {{ animation: none; }} }}

/* 🀄 한자 카드 — 2026-09-07. 「오늘의 고급 단어」를 표 대신 카드로.
   앞면=이미지+한자 / 뒷면=뜯어보기·뜻·문장·가족 낱말. 세로로 안 늘리고 옆으로 넘긴다. */
.ws-vcd {{ margin: 18px 0 22px; }}
.ws-vcd-head {{ font-size: .88em; color: #7a6a4a; margin: 0 2px 8px; }}
/* 🔴 카드 폭·간격은 "낱말 4개가 한 줄에 딱 들어가는" 값이다(실측 1040 폭 → 트랙 736).
   4×174 + 3×10 = 726. 이보다 키우면 4번째가 반쯤 잘린 채 ▶로는 한 칸도 못 넘어간다
   (196px일 때 넘길 여지가 94px뿐이라 카운터가 1에서 안 움직였다). */
.ws-vcd-track {{ display: flex; gap: 10px; overflow-x: auto; scroll-snap-type: x mandatory;
  /* 카드 그림자가 잘리지 않도록 위아래 여백 · 스크롤바는 얇게 */
  padding: 6px 2px 12px; scrollbar-width: thin; -webkit-overflow-scrolling: touch; }}
.ws-vcd-track::-webkit-scrollbar {{ height: 6px; }}
.ws-vcd-track::-webkit-scrollbar-thumb {{ background: #d8cfb8; border-radius: 3px; }}
.ws-vcard {{ flex: 0 0 174px; width: 174px; height: 268px; scroll-snap-align: start;
  perspective: 1000px; background: none; border: 0; padding: 0; cursor: pointer;
  font-family: inherit; -webkit-tap-highlight-color: transparent; }}
.vcd-in {{ position: relative; display: block; width: 100%; height: 100%;
  transition: transform .55s cubic-bezier(.4,.2,.2,1); transform-style: preserve-3d; }}
.ws-vcard.on .vcd-in {{ transform: rotateY(180deg); }}
.ws-vcard:focus-visible .vcd-in {{ outline: 3px solid #8a5f12; outline-offset: 3px; }}
.vcd-f, .vcd-b {{ position: absolute; inset: 0; display: flex; flex-direction: column;
  align-items: center; border-radius: 13px; backface-visibility: hidden;
  -webkit-backface-visibility: hidden; box-sizing: border-box; overflow: hidden;
  box-shadow: 0 3px 10px rgba(60,48,20,.13); }}
.vcd-f {{ background: #f6f2e7; border: 2px solid #cfc4ae; justify-content: flex-start; padding: 0 0 10px; }}
.vcd-f img {{ width: 100%; height: 132px; object-fit: cover; border-bottom: 1px solid #ddd3ba; }}
.vcd-noimg {{ width: 100%; height: 132px; display: flex; align-items: center; justify-content: center;
  font-size: 2.4em; background: #ece6d6; border-bottom: 1px solid #ddd3ba; opacity: .5; }}
/* 위아래 auto 둘이 남는 공간을 나눠 가져 글자 묶음이 이미지 아래 가운데 선다.
   (hanja에 고정 margin을 주면 글자가 위에 붙고 카드 아래가 텅 빈다) */
.vcd-hanja {{ font-size: 1.62em; letter-spacing: .06em; color: #6b4f14; margin-top: auto;
  font-weight: 700; line-height: 1.15; text-align: center; }}
.vcd-ko {{ font-size: .92em; color: #3d3116; margin-top: 4px; font-weight: 700; text-align: center; }}
.vcd-ko-solo {{ font-size: 1.22em; margin-top: auto; color: #6b4f14; }}
.vcd-turn {{ font-size: .7em; color: #796846; margin-top: auto; padding-top: 4px; }}
.vcd-b {{ background: #fffdf6; border: 2px solid #886320; transform: rotateY(180deg);
  justify-content: flex-start; padding: 13px 13px 11px; gap: 6px; text-align: center;
  /* 뒷면은 글이 많다 — 넘치면 카드 안에서만 스크롤한다(카드 키가 들쭉날쭉해지지 않게) */
  overflow-y: auto; }}
.vcd-bko {{ font-size: 1.02em; font-weight: 700; color: #6b4f14;
  border-bottom: 1px solid #ead9b4; padding-bottom: 6px; width: 100%; }}
.vcd-split {{ font-size: .8em; color: #7a6134; }}
.vcd-mean {{ font-size: .84em; color: #2f2a1e; font-weight: 600; }}
.vcd-sent {{ font-size: .78em; color: #4a3f2a; font-style: italic; line-height: 1.45; }}
.vcd-fam {{ font-size: .74em; color: #6b5a3a; line-height: 1.5; margin-top: auto;
  border-top: 1px dashed #e3d7ba; padding-top: 6px; width: 100%; }}
.ws-vcd-nav {{ display: flex; align-items: center; justify-content: center; gap: 14px; }}
.ws-vcd-nav button {{ border: 1px solid #cfc4ae; background: #fff; color: #6b5a3a;
  border-radius: 8px; padding: 3px 13px; font-size: .84em; cursor: pointer; font-family: inherit; }}
.ws-vcd-nav button:disabled {{ opacity: .32; cursor: default; }}
.vcd-count {{ font-size: .82em; color: #76684f; font-variant-numeric: tabular-nums; }}
/* 2026-10-08 하위 카드 — 메인 낱말카드 아래 접힘 안에 나란히(캐러셀 밖) */
.vcd-subtag {{ position: absolute; top: 8px; right: 8px; font-size: .68em; font-weight: 700; color: #fff;
  background: #7a6742; border-radius: 10px; padding: 2px 8px; box-shadow: 0 1px 3px rgba(0,0,0,.25); }}
.ws-vsub {{ margin: 12px 0 0; border: 1px solid #d9c48f; border-radius: 10px; background: #fffaf0; }}
.ws-vsub > summary {{ cursor: pointer; padding: 10px 14px; font-size: .9em; color: #6b4f14; list-style: none; }}
.ws-vsub > summary::-webkit-details-marker {{ display: none; }}
.ws-vsub > summary::after {{ content: " ▾"; color: #796846; }}
.ws-vsub[open] > summary::after {{ content: " ▴"; }}
.ws-vsub > summary:focus-visible {{ outline: 3px solid #8a5f12; outline-offset: 2px; border-radius: 10px; }}
.ws-vsub-head {{ font-size: .86em; color: #5a4a2a; margin: 0 14px 10px; line-height: 1.55; }}
.ws-vsub-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(132px, 1fr)); gap: 10px; padding: 0 12px 14px; max-width: 640px; }}
.ws-vsubcard {{ flex: none; width: auto; }}
.ws-vsubcard .vcd-f {{ background: #fbf7ec; border-color: #d9c48f; }}
.ws-vsubcard .vcd-b > * {{ order: 2; }}
.ws-vsubcard .vcd-b > .vcd-bko {{ order: 0; }}
.ws-vsubcard .vcd-b > .vcd-fam {{ order: 1; margin: 2px 0 4px; padding: 6px 8px; border: 0; border-radius: 6px;
  background: #fff1cc; color: #5a3f0c; font-weight: 700; font-size: .78em; line-height: 1.45; }}
@media (prefers-reduced-motion: reduce) {{
  .vcd-in {{ transition: none; }}
  .ws-vcd-track {{ scroll-behavior: auto; }}
}}
@media print {{
  /* 인쇄는 넘길 수 없다 — 카드를 펼쳐 앞뒤를 나란히 둔다 */
  .ws-vcd-track {{ display: flex; flex-wrap: wrap; overflow: visible; }}
  .ws-vcard {{ height: auto; }}
  .vcd-in {{ transform: none !important; }}
  .vcd-f, .vcd-b {{ position: static; transform: none; backface-visibility: visible; }}
  .ws-vcd-nav {{ display: none; }}
}}

@media print {{
  .ws-flip {{ height: auto; }}
  .ws-flip-in {{ transform: none !important; }}
  .ws-flip-f, .ws-flip-b {{ position: static; transform: none; backface-visibility: visible; }}
}}

/* 📕 교과서를 펴는 자리 — 2026-09-02.
   학습지 안에서 답이 나오는 것들(빈칸·설명 blockquote)은 전부 파랑(#0066d6)이라
   교과서 슬롯도 같은 파랑이면 화면상 구분이 안 됐다. 황토/크림으로 계열을 통째로 분리한다. */
.ws-tb {{
  background: #fdf8ed; border: 1px solid #e8d9b4; border-left: 6px solid #886320;
  border-radius: 0 10px 10px 0; padding: 12px 16px 14px; margin: 14px 0;
}}
.ws-tb-tag {{
  display: inline-block; background: #886320; color: #fff;
  font-size: 0.78em; font-weight: 700; letter-spacing: 0.02em;
  padding: 3px 10px; border-radius: 999px; margin-bottom: 8px;
}}
.ws-tb-see {{ font-size: 0.9em; color: #7a6742; margin: 2px 0 6px; }}
/* 2026-10-07 :::2단 … 교과서 — 교과서 상자 바로 아래에 붙여 «생각 열기의 뒷이야기»로 읽히게(위 상자와 간격 줄임) */
.ws-tb + .ws-tb-2c {{ margin-top: -6px; }}
.ws-tb-join {{ border-top: 1px dashed #d9c48f; margin-top: 12px; padding-top: 12px; }}
.ws-tb-join .ws-2c {{ margin: 4px 0 0; }} .ws-tb-join table {{ background: #fff; }} .ws-tb-join .c2-b {{ font-size: 0.95em; color: #3d3116; }}
.ws-tb-tag2 {{ background: #7a6742; }}
.ws-tb-2c .ws-2c {{ margin: 4px 0 0; }}
.ws-tb-2c table {{ background: #fff; }}
.ws-tb-2c .c2-b {{ font-size: 0.95em; color: #3d3116; }}
.ws-tb-ask {{ font-size: 0.95em; color: #3d3116; font-weight: 600; line-height: 2.1; }}
.ws-tb-ask strong {{ color: #8a5f12; }}
.ws-tb input.activity-input {{
  border-bottom: 2px solid #886320; background: #fffdf5; color: #3d3116;
  text-align: left; padding-left: 8px;
}}
.ws-tb input.activity-input:focus {{ border-bottom-color: #8a5f12; background: #fff8e4; }}
@media print {{ .ws-tb {{ background: #fff; border-left-color: #999; }} }}

.callout {{
  padding: 10px 14px; margin: 10px 0; border-radius: 8px; font-size: 0.9em;
}}
.callout-info {{ background: #e8f4fd; border-left: 4px solid #0066d6; }}
.callout-warning {{ background: #fff8e1; border-left: 4px solid #ff9500; }}
.callout-tip {{ background: #e8f8e8; border-left: 4px solid #34c759; }}
.callout-question {{ background: #f3e8fd; border-left: 4px solid #af52de; }}
.code-block {{
  background: #1e1e1e; color: #d4d4d4; padding: 14px; border-radius: 8px;
  font-family: 'SF Mono', monospace; font-size: 0.82em;
  overflow-x: auto; margin: 10px 0; white-space: pre;
}}
.blank-input {{
  border: none; border-bottom: 2px solid #0066d6; background: #f8f9ff;
  padding: 3px 6px; font-size: 0.93em; font-family: inherit;
  text-align: center; border-radius: 4px 4px 0 0; outline: none;
  transition: all 0.3s;
}}
.blank-input:focus {{ border-bottom-color: #5856d6; background: #f0f0ff; }}
.blank-input.correct {{ border-bottom-color: #34c759; background: #e8f8e8; color: #1a7a2e; }}
.blank-input.wrong {{ border-bottom-color: #ff3b30; background: #fff0f0; }}
.blank-input.no-score {{ border-bottom-color: #aaa; }}
/* 🔴 활동 입력칸은 [학생작성:400] 처럼 inline width 가 박힌다. 데스크톱 트랙(736px)에서는
   문제없지만 폰 트랙(330px)에서는 그대로 **페이지 전체를 옆으로 민다**.
   2026-09-09 실측: 3-3-1·3-3-2·3-3-3 모두 문서폭 452 / 뷰포트 390 = 62px 초과.
   ⚠️ 처음에 «낱말카드 트랙의 부작용»으로 오진했다 — 트랙은 overflow-x:auto 로 정상
      흡수하고 있었고(clientW 330 = 부모 330), 범인은 :::교과서 안의 이 칸이었다.
   max-width 는 «넘칠 때만» 작동하므로 데스크톱 회귀 0. */
.blank-input.activity-input {{ max-width: 100%; }}
/* 🔴 표가 폰에서 페이지를 민다 — 셀 padding(좌우 24px)+테두리가 열마다 고정이라
   3열이면 78px이 먼저 먹히고 남는 폭으로 최소폭을 못 맞춘다.
   2026-09-09 실측: 표를 숨기면 문서폭 417→392(뷰포트 390). 폰에서만 조인다. */
@media (max-width: 560px) {{
  table {{ font-size: 0.84em; table-layout: fixed; }}
  td, th {{ padding: 7px 6px; line-height: 1.5; word-break: break-word; }}
  tr:first-child td {{ font-size: 0.94em; }}
  /* 활동 표(act-table)는 «내용 폭»이라 inline width 가 든 입력칸이 그대로 민다.
     폰에서는 셀 폭에 맞춘다 — inline style 을 이겨야 해서 !important. */
  table.act-table {{ width: 100%; }}
  table.act-table .activity-input {{ width: 100% !important; }}
}}
.blank-input.code-blank {{ background: #2a2a2a; color: #e0e0e0; border-bottom-color: #5856d6; }}
.blank-input.no-score.correct {{ border-bottom-color: #34c759; }}
.blank-input.no-score.wrong {{ border-bottom-color: #ff9500; }}
.ox-input {{
  border: 1px solid #ddd; padding: 3px; font-size: 0.93em;
  font-family: inherit; border-radius: 4px; outline: none;
  transition: all 0.3s;
}}
.ox-group {{ display: inline-flex; gap: 6px; }}
.ox-btn {{
  width: 44px; height: 44px; border: 2px solid #0066d6; border-radius: 50%;
  background: white; color: #0066d6; font-size: 1.12em; font-weight: 800;
  cursor: pointer; transition: all 0.2s; line-height: 1;
}}
.ox-group {{ gap: 9px; }}
/* OX 표 — 문장 칸은 넓게, 버튼 칸은 좁고 가운데 (2026-09-03) */
table:has(.ox-group) td:last-child {{ width: 118px; text-align: center; }}
table:has(.ox-group) td:first-child {{ width: 46px; text-align: center; color: #636b78; }}
.ox-btn:hover {{ background: #f0f4ff; }}
.ox-btn.selected {{ background: #0066d6; color: white; }}
.ox-btn.correct {{ background: #34c759; color: white; border-color: #34c759; }}
.ox-btn.wrong {{ background: #ff3b30; color: white; border-color: #ff3b30; }}
.choice-group {{ display: flex; flex-wrap: wrap; gap: 4px; }}
.choice-btn {{
  padding: 4px 10px; border: 1px solid #0066d6; border-radius: 6px;
  background: white; color: #0066d6; font-size: 0.82em; cursor: pointer;
  transition: all 0.2s;
}}
.choice-btn:hover {{ background: #f0f4ff; }}
.choice-btn.selected {{ background: #0066d6; color: white; }}
.choice-btn.correct {{ background: #34c759; color: white; border-color: #34c759; }}
.choice-btn.wrong {{ background: #ff3b30; color: white; border-color: #ff3b30; }}
.btn-submitted {{ background: #34c759 !important; cursor: default; }}
.submit-msg {{ text-align: center; padding: 8px; color: #34c759; font-weight: 600; display: none; }}
.essay-input {{
  width: 100%; min-height: 104px; border: 1.5px solid #ccd4de; border-radius: 10px;
  padding: 12px 14px; font-family: inherit; font-size: 0.95em; line-height: 1.9;
  resize: vertical; margin: 8px 0; outline: none; background: #fcfdff;
  transition: border-color .15s, background .15s;
}}
.essay-input:focus {{ border-color: #0066d6; background: #fff; }}
.essay-input:focus {{ border-color: #0066d6; }}
.control-bar {{
  position: sticky; top: 0; background: white; padding: 10px 0;
  border-bottom: 1px solid #eee; margin: -16px 0 16px; z-index: 100;
  display: flex; justify-content: space-between; align-items: center;
  flex-wrap: wrap; gap: 8px;
}}
.score {{ font-size: 1.1em; font-weight: 600; color: #0066d6; }}
.btn {{
  padding: 7px 16px; border: none; border-radius: 8px;
  font-size: 0.88em; font-weight: 600; cursor: pointer;
}}
.btn-primary {{ background: #0066d6; color: white; }}
.btn-secondary {{ background: #f0f0f5; color: #333; }}
.btn-danger {{ background: #ff3b30; color: white; }}
.student-info {{
  display: flex; gap: 10px; margin-bottom: 12px; flex-wrap: wrap;
}}
.student-info select {{ background:#fff; cursor:pointer; }}
.student-info input, .student-info select {{
  border: 1px solid #ddd; padding: 5px 10px; border-radius: 6px; font-size: 0.9em;
}}
@media (max-width: 600px) {{
  .container {{ padding: 14px; }}
  .control-bar {{ flex-direction: column; text-align: center; }}
  table {{ font-size: 0.82em; }}
  .hero-title {{ font-size: 26px !important; }}
  .hero-section {{ padding: 36px 20px !important; }}
}}
.hero-section {{
  background: linear-gradient(135deg, #0a0a0a 0%, #1a1a1a 100%);
  color: #f5f5f0; padding: 56px 36px; margin: -32px -32px 28px;
  /* 2026-10-02 천대현 «표지풍에 맞게 글꼴» — 표지 그림은 산돌고딕 계열(가는 제목·금색 부제)인데 HTML은 명조로 떨어졌다
     (Pretendard가 설치돼 있지 않으면 Noto Serif KR → serif). 웹폰트를 실어 어느 기기에서나 같은 결로. */
  font-family: 'Pretendard Variable', 'Pretendard', -apple-system, 'Apple SD Gothic Neo', 'Noto Sans KR', 'Malgun Gothic', sans-serif;
  border-radius: 16px 16px 0 0;
  position: relative; overflow: hidden;
}}
.hero-section::before {{
  content: ''; position: absolute; top: 0; left: 0; right: 0; height: 3px;
  background: linear-gradient(90deg, #d4af37 0%, #f5f5f0 50%, #d4af37 100%);
}}
.hero-eyebrow {{ font-size: 12px; letter-spacing: 2px; color: #d4af37; text-transform: uppercase; margin-bottom: 12px; font-weight: 600; }}
.hero-title {{ font-size: 34px; font-weight: 300; margin: 0 0 14px; letter-spacing: -0.6px; line-height: 1.25; color: #f5f5f0; border: none; padding: 0; }}
.hero-subtitle {{ font-size: 16px; color: #d4af37; font-weight: 500; margin: 0 0 22px; line-height: 1.5; letter-spacing: -0.2px; }}
.hero-keywords {{ display: flex; gap: 10px; flex-wrap: wrap; margin-top: 8px; }}
.hero-keyword.has-card {{ cursor: pointer; font-family: inherit; }}
.hero-keyword.has-card:hover {{ background: rgba(255,255,255,0.14); border-color: #8a8a80; }}
.hero-keyword.has-card[aria-expanded="true"] {{ background: rgba(255,255,255,0.18); border-color: #c9c9c0; color: #fff; }}
.kw-caret {{ margin-left: 7px; font-size: 11px; opacity: 0.75; }}
.hero-card {{ margin-top: 12px; }}
.hero-lock-note {{ margin-top: 10px; padding: 8px 12px; border-radius: 8px; background: rgba(255,255,255,0.92); color: #5a3e00; font-size: 13px; }}
.hero-card-inner {{ background: rgba(255,255,255,0.96); color: #23272e; border-radius: 10px; padding: 16px 18px; font-size: 14px; line-height: 1.65; }}
.hero-card-inner table {{ width: 100%; border-collapse: collapse; margin: 8px 0; font-size: 13px; }}
.hero-card-inner th, .hero-card-inner td {{ border: 1px solid #d6dae0; padding: 7px 9px; text-align: left; }}
.hero-card-inner th {{ background: #eef1f5; font-weight: 700; }}
.hero-card-inner img {{ max-width: 100%; height: auto; border-radius: 8px; margin: 6px 0; }}
.hero-card-inner p {{ margin: 6px 0; }}
.hero-card-inner strong {{ color: #0d47a1; }}
.card-quote {{ border-left: 3px solid #6b9ac4; background: #f2f6fb; padding: 8px 12px; margin: 8px 0; border-radius: 0 6px 6px 0; }}
@media print {{ .hero-card[hidden] {{ display: none; }} .kw-caret {{ display: none; }} }}
.hero-keyword {{
  padding: 6px 14px; border: 1px solid #555; border-radius: 20px;
  font-size: 12.5px; color: #d4d4cf; background: rgba(255,255,255,0.05);
  letter-spacing: 0.3px;
}}
.hero-image {{ width: 100%; max-height: 420px; margin-top: 24px; border-radius: 10px; object-fit: contain; }}
.ws-fig {{ max-width: 100%; margin: 22px auto; text-align: center; }}
.ws-fig img {{ max-width: 100%; max-height: 440px; height: auto; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.12); }}
.ws-fig-video {{ max-width: 100%; width: 760px; height: auto; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.12); background: #000; }}
.ws-fig img[src*="comic"] {{ max-height: 820px; max-width: min(600px, 100%); }}
.ws-fig-zoom {{ cursor: zoom-in; display: inline-block; max-width: 100%; }}
.ws-fig figcaption {{ margin-top: 8px; font-size: 13px; color: #6b6b6b; line-height: 1.5; padding: 0 8px; }}
.ws-fold-table {{ width:100%; border-collapse:collapse; margin:8px 0; font-size:0.9em; }}
.ws-fold-table th, .ws-fold-table td {{ border:1px solid #ddd7c8; padding:7px 9px; text-align:left; vertical-align:top; }}
.ws-fold-table thead th {{ background:#eee9dc; font-weight:700; }}
.ws-anim-ctl {{ display:flex; align-items:center; justify-content:center; gap:10px; margin:8px 0 2px; }}
.ws-anim-ctl button {{ border:1px solid #cfc8b6; background:#fff; border-radius:8px; padding:6px 16px;
  cursor:pointer; font-family:inherit; font-size:0.9em; color:#4a5c40; font-weight:700; }}
.ws-anim-ctl button:hover {{ background:#f1efe6; }}
.ws-anim-ctl span {{ font-size:0.8em; color:#9a9284; }}
.ws-gal {{ margin: 22px auto; max-width: 100%; border: 1px solid #ddd7c8; border-radius: 12px;
  background: #fbfaf6; overflow: hidden; }}
.ws-gal-head {{ padding: 12px 16px 0; font-weight: 700; color: #3a4a34; font-size: 0.98em; }}
.ws-gal-tabs {{ display: flex; flex-wrap: wrap; gap: 6px; padding: 10px 14px; }}
.ws-gal-dot {{ border: 1px solid #cfc8b6; background: #fff; color: #5a5344; border-radius: 999px;
  padding: 5px 12px; font-size: 0.84em; cursor: pointer; font-family: inherit; }}
.ws-gal-dot.on {{ background: #4a5c40; border-color: #4a5c40; color: #fff; font-weight: 700; }}
.ws-gal-stage {{ text-align: center; padding: 4px 14px 0; }}
.ws-gal-slide img {{ max-width: 100%; max-height: 430px; height: auto; border-radius: 6px;
  box-shadow: 0 2px 10px rgba(0,0,0,.14); }}
.ws-gal-slide figcaption {{ margin: 8px auto 0; max-width: 640px; font-size: 0.86em;
  color: #5a5344; line-height: 1.55; }}
.ws-gal-nav {{ display: flex; align-items: center; justify-content: center; gap: 14px; padding: 10px 0 14px; }}
.ws-gal-nav button {{ border: 1px solid #cfc8b6; background: #fff; border-radius: 8px;
  padding: 6px 14px; cursor: pointer; font-family: inherit; font-size: 0.9em; color: #4a5c40; }}
.ws-gal-count {{ font-size: 0.86em; color: #6f695c; font-variant-numeric: tabular-nums; }}
.ws-figrow {{ display: flex; gap: 16px; justify-content: center; align-items: flex-start; flex-wrap: wrap; max-width: 100%; margin: 22px auto; }}
.ws-figrow-item {{ flex: 1 1 0; min-width: 200px; max-width: 320px; margin: 0; text-align: center; }}
.ws-figrow-item img {{ width: 100%; max-height: 340px; height: auto; object-fit: contain; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.12); }}
.ws-figrow-item figcaption {{ margin-top: 6px; font-size: 12px; color: #6b6b6b; line-height: 1.45; }}

/* ▶️ 영상 자리 (2026-09-17) — 사진이 포스터가 되고, 누르면 그 자리에서 재생된다. */
.ws-vid {{ margin: 20px auto 24px; max-width: 760px; }}
.vid-poster {{ position: relative; display: block; width: 100%; padding: 0; border: 0;
  background: #000; border-radius: 10px; overflow: hidden; cursor: pointer;
  box-shadow: 0 2px 12px rgba(0,0,0,0.18); }}
.vid-poster img {{ display: block; width: 100%; aspect-ratio: 16 / 9; object-fit: cover; }}
.vid-scrim {{ position: absolute; inset: 0; background:
  radial-gradient(ellipse at center, rgba(0,0,0,0.05) 0%, rgba(0,0,0,0.42) 100%); }}
.vid-play {{ position: absolute; left: 50%; top: 50%; width: 76px; height: 76px; margin: -38px 0 0 -38px;
  border-radius: 50%; background: rgba(216,32,32,0.92); box-shadow: 0 4px 18px rgba(0,0,0,0.45);
  transition: transform 0.18s, background 0.18s; }}
.vid-play::after {{ content: ''; position: absolute; left: 30px; top: 23px;
  border-left: 26px solid #fff; border-top: 15px solid transparent; border-bottom: 15px solid transparent; }}
.vid-poster:hover .vid-play {{ transform: scale(1.09); background: rgba(232,28,28,0.98); }}
.vid-poster:focus-visible {{ outline: 3px solid #4a5c40; outline-offset: 3px; }}
.vid-badge {{ position: absolute; right: 10px; bottom: 10px; background: rgba(12,14,18,0.86);
  color: #fff; font-size: 0.8em; font-weight: 700; padding: 4px 10px; border-radius: 6px; }}
.vid-frame {{ position: relative; width: 100%; aspect-ratio: 16 / 9; border-radius: 10px;
  overflow: hidden; background: #000; box-shadow: 0 2px 12px rgba(0,0,0,0.18); }}
.vid-frame iframe {{ position: absolute; inset: 0; width: 100%; height: 100%; border: 0; }}
.ws-vid figcaption {{ margin-top: 8px; font-size: 0.88em; line-height: 1.6; color: #4a5344; text-align: center; }}
.ws-vid figcaption b {{ display: block; color: #2f3a2a; }}
.vid-meta {{ font-size: 0.9em; color: #6f695c; }}
/* 종이에는 포스터와 제목만 남긴다 — 재생 장식은 뜻이 없다. */
@media print {{ .vid-play, .vid-scrim, .vid-badge {{ display: none; }}
  .vid-poster {{ box-shadow: none; }} }}
/* 🧩 모자이크 (2026-09-15) — 여러 장을 «겹쳐» 보여 한눈에 오게 한다. 2열 고정. */
.ws-mos {{ margin: 20px auto 24px; max-width: 100%; }}
.ws-mos-head {{ font-size: 0.93em; font-weight: 700; color: #5a5344; margin: 0 0 10px; }}
.ws-mos-grid {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; }}
.ws-mos-cell {{ margin: 0; cursor: pointer; background: #fff; border: 1px solid #d8d2c4;
  border-radius: 12px; overflow: hidden; box-shadow: 0 1px 6px rgba(0,0,0,0.07);
  transition: box-shadow 0.18s, border-color 0.18s; }}
.ws-mos-cell:hover {{ box-shadow: 0 4px 14px rgba(0,0,0,0.14); }}
.ws-mos-cell:focus-visible {{ outline: 3px solid #4a5c40; outline-offset: 2px; }}
.ws-mos-cell.on {{ border-color: #4a5c40; }}
.mos-shot {{ position: relative; display: block; }}
.mos-shot img {{ display: block; width: 100%; aspect-ratio: 4 / 3; object-fit: cover; }}
.mos-badge {{ position: absolute; left: 8px; bottom: 8px; background: rgba(28,34,26,0.84);
  color: #fff; font-size: 0.78em; font-weight: 700; padding: 4px 10px; border-radius: 999px; }}
.mos-note {{ display: none; text-align: left; padding: 10px 12px 12px; font-size: 0.86em;
  line-height: 1.72; color: #3f4a3a; background: #f7f6f0; border-top: 1px solid #e6e1d4; }}
.ws-mos-cell.on .mos-note {{ display: block; }}
.ws-mos-cell::after {{ content: '눌러서 보기'; display: block; padding: 6px 12px 8px;
  font-size: 0.74em; color: #6f695c; }}
.ws-mos-cell.on::after {{ display: none; }}
@media (max-width: 700px) {{
  .ws-mos-grid {{ gap: 8px; }}
  .mos-badge {{ font-size: 0.7em; padding: 3px 8px; left: 6px; bottom: 6px; }}
  .mos-note {{ font-size: 0.8em; padding: 8px 10px 10px; }}
  .ws-mos-cell::after {{ font-size: 0.68em; padding: 5px 10px 7px; }}
}}
/* 인쇄엔 전부 편다 — 접힌 채 나가면 종이에선 사진 넉 장만 남는다. */
@media print {{ .mos-note {{ display: block; }} .ws-mos-cell::after {{ display: none; }} }}
/* 2026-10-02 천대현 «표지 아래 배경 설명 가독성이 떨어진다» — 14px 기울임 회색이었다. 한글 기울임은 글자를 비틀어 읽기 어렵다. */
.hero-hook {{ margin-top: 24px; padding: 2px 0 2px 20px; border-left: 2px solid rgba(212,175,55,0.75); font-size: 17px; color: #ecebe4; line-height: 1.85; letter-spacing: -0.2px; font-weight: 300; font-style: normal; word-break: keep-all; }}
.blank-filled {{ display: inline-block; border-bottom: 2px solid #34c759; background: #e8f8e8; color: #1a7a2e; font-weight: 700; padding: 2px 8px; border-radius: 4px 4px 0 0; margin: 0 2px; }}
</style>
</head>
<body>
<div class="container">
  {hero_html}
  {top_bar}
  {content}
</div>
<script>
const TB={total}, TOX={total_ox}, GT={grand_total};
let usedReveal=false;
function selectOX(btn, val){{
  const grp=btn.parentElement;
  grp.querySelectorAll('.ox-btn').forEach(b=>b.classList.remove('selected'));
  btn.classList.add('selected');
  grp.dataset.selected=val;
}}
function selectChoice(btn, val){{
  const grp=btn.parentElement;
  grp.querySelectorAll('.choice-btn').forEach(b=>b.classList.remove('selected'));
  btn.classList.add('selected');
  grp.dataset.selected=val;
}}
document.addEventListener('click', function(e){{
  var b = e.target.closest ? e.target.closest('.hero-keyword.has-card') : null;
  if (!b) return;
  var card = document.getElementById('hero-card-' + b.dataset.card);
  if (!card) return;
  if (window.HERO_LOCK) {{
    var n = document.getElementById('hero-lock-note');
    if (!n) {{ n = document.createElement('div'); n.id = 'hero-lock-note'; n.className = 'hero-lock-note';
      n.textContent = '🔒 카드는 빈칸을 다 채우고 [채점하기]를 누르면 열려. 먼저 풀어 보자!';
      b.parentElement.insertAdjacentElement('afterend', n); }}
    n.hidden = false; return;
  }}
  var open = card.hasAttribute('hidden');
  if (open) {{ card.removeAttribute('hidden'); }} else {{ card.setAttribute('hidden',''); }}
  b.setAttribute('aria-expanded', open ? 'true' : 'false');
  b.querySelector('.kw-caret').textContent = open ? '\u2212' : '\uFF0B';
}});
function replayAnim(id){{
  // 애니메이션 WebP/GIF는 loop=1로 구워져 한 번만 재생된다(WCAG 2.2.2).
  // src를 캐시버스터와 함께 갈아 끼우면 처음부터 다시 돈다.
  const im=document.getElementById(id); if(!im) return;
  const base=im.dataset.src||im.src.split('?')[0];
  im.src='';
  setTimeout(()=>{{ im.src = base + '?r=' + Date.now(); }}, 30);
}}
function ytPlay(b){{
  var id = b.dataset.yt, w = document.createElement('div');
  w.className = 'vid-frame';
  var f = document.createElement('iframe');
  f.src = 'https://www.youtube-nocookie.com/embed/' + id +
          '?rel=0&modestbranding=1&playsinline=1&autoplay=1';
  f.title = '영상';
  f.setAttribute('allow', 'accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture');
  f.setAttribute('allowfullscreen', '');
  w.appendChild(f);
  b.replaceWith(w);
}}
function galGo(id,i){{
  const g=document.getElementById(id); if(!g) return;
  const n=+g.dataset.n;
  i=((i%n)+n)%n;
  g.querySelectorAll('.ws-gal-slide').forEach(e=>{{ e.hidden = (+e.dataset.i !== i); }});
  g.querySelectorAll('.ws-gal-dot').forEach((e,k)=>e.classList.toggle('on',k===i));
  const c=g.querySelector('.ws-gal-count b'); if(c) c.textContent = i+1;
  g.dataset.cur = i;
}}
function galStep(id,d){{
  const g=document.getElementById(id); if(!g) return;
  galGo(id, (+(g.dataset.cur||0)) + d);
}}
function cmpGo(id,i){{
  const g=document.getElementById(id); if(!g) return;
  const n=+g.dataset.n; i=((i%n)+n)%n;
  g.querySelectorAll('.ws-cmp-slide').forEach(e=>{{ e.hidden = (+e.dataset.i !== i); }});
  g.querySelectorAll('.ws-cmp-tab').forEach((e,k)=>e.classList.toggle('on',k===i));
  const c=g.querySelector('.ws-cmp-count b'); if(c) c.textContent = i+1;
  g.dataset.cur = i;
}}
function cmpStep(id,d){{
  const g=document.getElementById(id); if(!g) return;
  cmpGo(id, (+(g.dataset.cur||0)) + d);
}}
function norm(s){{return (s||'').replace(/\\s+/g,'').replace(/[·ㆍ・‧,.()（）\\[\\]\\-–]/g,'').toLowerCase();}}
function okAns(A,U,others){{
  // 맞음 규칙(2026-12-25): 앞말을 떼어 뜻이 달라진 답(신도시→도시)과 숫자가 다른 답(22,000→2,200)은 틀림
  const a=norm(A),u=norm(U); if(!u) return false; if(u===a) return true;
  const kn=a.replace(/^(1[0-2]|[1-9])(?=[가-힣])/,m=>['','일','이','삼','사','오','육','칠','팔','구','십','십일','십이'][+m]); if(kn!==a&&u===kn) return true;   // 3국 동맹 = 삼국 동맹
  if(others&&others.has(u)) return false;   // 같은 장 다른 빈칸의 답이면 이 칸에서는 틀림(수요량 ← 수요)
  const p=(A||'').match(/^(.+?)\\s*[(（]([^)）]+)[)）]\\s*$/);
  if(p&&(u===norm(p[1])||u===norm(p[2]))) return true;
  const d=s=>(s.match(/[0-9]+/g)||[]).join('|'), da=d(a), du=d(u);
  if(du&&du!==da) return false;
  if(u.length<a.length*0.6) return false;
  if(/^[0-9]+$/.test(a)) return false;
  if(a.startsWith(u)) return true;
  if(da&&!du) return false;
  const w=(A||'').trim().split(/\\s+/);
  for(let i=1;i<w.length;i++) if(norm(w.slice(i).join(' ')).startsWith(u)) return true;
  return false;
}}
window.HERO_LOCK = {hero_lock};
function check(){{
  window.HERO_LOCK = false; var _hn = document.getElementById('hero-lock-note'); if (_hn) _hn.hidden = true;
  let bc=0, oxc=0; const answers=new Set([...document.querySelectorAll('.blank-input:not(.no-score)')].map(e=>norm(e.dataset.answer)));
  document.querySelectorAll('.blank-input').forEach(el=>{{
    const a=norm(el.dataset.answer), u=norm(el.value);
    if(!u){{el.classList.remove('correct','wrong');return;}}
    // ⭐ 5/27 fix: no-score(활동·코드블록) input은 채점 시각 표시 제외
    if(el.classList.contains('no-score')){{el.classList.remove('correct','wrong');return;}}
    const isCorrect=okAns(el.dataset.answer,el.value,answers);
    if(isCorrect){{
      el.classList.add('correct');el.classList.remove('wrong');
      bc++;
    }}else{{el.classList.add('wrong');el.classList.remove('correct');}}
  }});
  document.querySelectorAll('.ox-group').forEach(grp=>{{
    const sel=grp.dataset.selected, ans=grp.dataset.answer;
    if(!sel) return;
    grp.querySelectorAll('.ox-btn').forEach(btn=>{{
      btn.classList.remove('correct','wrong');
      if(btn.classList.contains('selected')){{
        if(sel===ans){{btn.classList.add('correct');oxc++;}}
        else{{btn.classList.add('wrong');}}
      }}
    }});
  }});
  document.querySelectorAll('.choice-group').forEach(grp=>{{
    const sel=grp.dataset.selected;
    if(!sel) return;
    const ans=grp.querySelector('.choice-btn').dataset.answer;
    grp.querySelectorAll('.choice-btn').forEach(btn=>{{
      btn.classList.remove('correct','wrong');
      if(btn.classList.contains('selected')){{
        if(sel===ans){{btn.classList.add('correct');bc++;}}
        else{{btn.classList.add('wrong');}}
      }}
    }});
  }});
  const _sc=document.getElementById('score');
  if(_sc){{
    _sc.textContent=bc;
    document.getElementById('ox-score').textContent=oxc;
    document.getElementById('total-score').textContent=bc+oxc;
    document.getElementById('pct').textContent=GT?Math.round((bc+oxc)/GT*100):0;
  }}
}}
function reveal(){{
  usedReveal=true;
  document.querySelectorAll('.blank-input').forEach(el=>{{
    el.value=el.dataset.answer;el.classList.add('correct');el.classList.remove('wrong');
  }});
  document.querySelectorAll('.ox-group').forEach(grp=>{{
    const ans=grp.dataset.answer;
    grp.querySelectorAll('.ox-btn').forEach(btn=>{{
      btn.classList.remove('selected','wrong');
      if(btn.textContent===ans){{btn.classList.add('selected','correct');}}
    }});
    grp.dataset.selected=ans;
  }});
  document.querySelectorAll('.choice-group').forEach(grp=>{{
    const ans=grp.querySelector('.choice-btn').dataset.answer;
    grp.querySelectorAll('.choice-btn').forEach(btn=>{{
      btn.classList.remove('selected','wrong');
      if(btn.textContent===ans){{btn.classList.add('selected','correct');}}
    }});
    grp.dataset.selected=ans;
  }});
  document.getElementById('score').textContent=TB;
  document.getElementById('ox-score').textContent=TOX;
  document.getElementById('total-score').textContent=GT;
  document.getElementById('pct').textContent=100;
}}
function reset(){{
  usedReveal=false;
  document.querySelectorAll('.blank-input').forEach(el=>{{
    el.value='';el.classList.remove('correct','wrong');
  }});
  document.querySelectorAll('.ox-btn').forEach(b=>{{
    b.classList.remove('selected','correct','wrong');
  }});
  document.querySelectorAll('.ox-group').forEach(g=>{{delete g.dataset.selected;}});
  document.querySelectorAll('.choice-btn').forEach(b=>{{
    b.classList.remove('selected','correct','wrong');
  }});
  document.querySelectorAll('.choice-group').forEach(g=>{{delete g.dataset.selected;}});
  document.querySelectorAll('.essay-input').forEach(el=>{{el.value='';}});
  const _sc=document.getElementById('score');
  if(_sc){{
    _sc.textContent=0;
    document.getElementById('ox-score').textContent=0;
    document.getElementById('total-score').textContent=0;
    document.getElementById('pct').textContent=0;
  }}
}}
// 저장/복원 — 빈칸·OX·서술형(essay)·보기버튼 *전부* localStorage에 보존 (6/8 확장)
// ⭐ EXAM_MODE (6/12·공용 노트북 잔존 사고): 평가지는 저장 키에 반-번호를 묶는다.
//    신원 입력 전 = 저장/복원 없음 → 다른 학생이 같은 노트북·같은 URL을 열어도 이전 답이 안 보임.
//    본인 반·번호를 입력하면 *자기 키*만 복원 (새로고침 안전망 유지).
const EXAM_MODE={exam_js};
// 학생정보 3필드 접근 — 2026-08-27부터 반·번호는 <select>, 이름만 <input>.
// nth-child 셀렉터는 필드 순서가 바뀌면 조용히 깨지므로 id로 고정한다.
function _siEl(id){{ return document.getElementById(id); }}
function _siv(id){{ const e=_siEl(id); return e?e.value.trim():''; }}
// 🔴 2026-08-31: 저장 키에 '정답 체계 지문'을 붙인다.
//   사고 — 3-3-1의 빈칸을 21→15로 줄이자, v1 때 채워 둔 답이 v2 번호로 복원되며
//   ⑤부터 한 칸씩 밀렸다(⑤에 '봉신', ⑥에 '주종 관계'). 화면만 보면 "답이 노출되고
//   매칭이 틀린" 것처럼 보이는데, 실제로는 옛 입력이 새 번호에 얹힌 것이다.
//   빈칸 개수·정답 문자열이 바뀌면 지문이 달라져 옛 답이 붙지 않는다.
function _wsFp(){{
  let sig='';
  document.querySelectorAll('.blank-input:not(.activity-input),.ox-group').forEach(el=>{{
    sig += (el.dataset.answer||'') + '|';
  }});
  let h=5381;
  for(let i=0;i<sig.length;i++){{ h=((h*33)^sig.charCodeAt(i))>>>0; }}
  return h.toString(36);
}}
function _wsKey(){{
  const fp='::v'+_wsFp();
  if(!EXAM_MODE) return 'ws_'+document.title+fp;
  const c=_siv('si-cls'), n=_siv('si-num');
  if(!c||!n) return null;
  return 'ws_'+document.title+fp+'::'+c+'-'+n;
}}
// 지문 도입 이전(=구키)에 저장된 답은, 빈칸 개수가 그대로일 때만 이어받는다.
//   같으면 단순 재발행이므로 학생이 쓰던 답을 살리고, 다르면 구조가 바뀐 것이므로 버린다.
function _migrateOldKey(newKey){{
  const oldKey = EXAM_MODE
    ? 'ws_'+document.title+'::'+_siv('si-cls')+'-'+_siv('si-num')
    : 'ws_'+document.title;
  let raw; try{{ raw=localStorage.getItem(oldKey); }}catch(e){{ return; }}
  if(!raw) return;
  try{{
    const p=JSON.parse(raw), d=p.data||{{}};
    const nowN=document.querySelectorAll('.blank-input:not(.activity-input)').length;
    const oldN=Object.keys(d).filter(k=>/^\d+$/.test(k)).length;
    if(oldN===nowN) localStorage.setItem(newKey, raw);   // 구조 동일 → 이어받기
  }}catch(e){{}}
  try{{ localStorage.removeItem(oldKey); }}catch(e){{}}  // 구키는 어느 쪽이든 정리
}}
// 2026-11-03 오후 천대현 «반·번호 입력해도 안 살아난다» — 복원을 보류한 사이 이름을 치거나 반만 고르면 'input' 자동저장이
//   빈 화면을 저장본 위에 덮어썼다(재현: 이름 먼저·반 고르고 2초 뒤 번호 → 빈칸). 보류 중이고 화면에 쓴 답이 하나도 없으면 덮지 않는다.
let _restoreHeld=false;
let _restoredOwner=null;   // 화면에 저장본을 되살렸을 때 그 주인(반·번호) — 다른 반·번호로 바꾸면 화면 답을 비운다(11/3 저녁)
function _anyAnswer(){{
  if([...document.querySelectorAll('.blank-input,.ox-input,.essay-input')].some(el=>el.value&&el.value.trim())) return true;
  return [...document.querySelectorAll('.ox-group,.choice-group')].some(g=>g.dataset.selected);
}}
// 화면의 답만 비운다(이 기기 저장본은 건드리지 않는다). 채점 표시·점수도 reset()이 함께 지운다.
function _clearScreenAnswers(){{
  try{{ reset(); }}catch(e){{}}
  document.querySelectorAll('.ox-input').forEach(el=>{{ el.value=''; }});
}}
function _persist(){{
  const key=_wsKey(); if(!key) return;
  if(_restoreHeld && !_anyAnswer()) return;
  const data={{}};
  document.querySelectorAll('.blank-input,.ox-input,.essay-input').forEach((el,i)=>{{
    data[el.dataset.id||el.dataset.answer||('input_'+i)]=el.value;
  }});
  document.querySelectorAll('.ox-group').forEach((g,i)=>{{ data['__sel_'+(g.dataset.id||('ox_'+i))]=g.dataset.selected||''; }});
  document.querySelectorAll('.choice-group').forEach((g,i)=>{{ data['__sel_'+(g.dataset.id||('choice_'+i))]=g.dataset.selected||''; }});
  const info={{class:_siv('si-cls'),number:_siv('si-num'),name:_siv('si-name')}};
  try{{ localStorage.setItem(key, JSON.stringify({{info,data,ts:Date.now()}})); }}catch(e){{}}
}}
function saveProgress(){{ _persist(); alert('저장되었습니다! 같은 기기에서 반·번호를 고르면 이어서 쓸 수 있어요.\\n※ 제출을 마치면 이 기기에 남긴 답은 지워집니다.'); }}
let _autosaveT;
function autosave(){{ clearTimeout(_autosaveT); _autosaveT=setTimeout(_persist,1200); }}
// 2026-11-03 천대현 «저장을 눌러도 새로고침하면 날아간다» — 실제로는 반·번호를 고를 때까지 복원을 보류한 것(9/4 신원 대조)인데
//   화면에 아무 말이 없어 날아간 것으로 보였다. 보류 중이면 반·번호 칸 옆에 한 줄 안내를 띄운다(누구 답인지는 말하지 않는다).
function _restoreHint(on){{
  let h=document.getElementById('ws-restore-hint');
  if(!on){{ if(h) h.remove(); return; }}
  if(h) return;
  const anchor=_siEl('si-cls'); if(!anchor) return;
  h=document.createElement('div'); h.id='ws-restore-hint'; h.setAttribute('role','status');
  h.style.cssText='margin:8px 0;padding:8px 12px;border-radius:8px;background:#fff6d6;color:#5a4300;border:1px solid #e8cf7a;font-size:15px;line-height:1.5';
  h.textContent='💾 이 기기에 저장해 둔 답이 있어요. 반·번호를 고르면 이어서 쓸 수 있어요.';
  const box=anchor.closest('div')||anchor.parentNode; box.parentNode.insertBefore(h, box.nextSibling);
}}
function loadProgress(){{
  // 2026-11-03 저녁 천대현 «제출 전 베끼기도 막자» — 앞 주인 답을 되살려 둔 화면에서 반·번호만 바꾸면 그 답이 그대로 남아
  //   다른 학생 이름으로 제출될 수 있었다. 화면 답이 앞 주인 저장본에서 온 경우에만 화면을 비운다(저장본은 둔다 — 주인이 다시 고르면 돌아온다).
  //   스스로 쓰던 답(복원한 적 없음)은 건드리지 않는다. 평가지는 키가 반·번호마다 달라 새 키엔 저장본이 없으므로
  //   이 검사를 키 조회보다 앞에 둔다(역사 검토 11/3 🟡). 밀린 자동저장이 앞 주인 답을 새 반·번호로 쓰지 않게 타이머도 끊는다.
  const c0=_siv('si-cls'), n0=_siv('si-num');
  if(_restoredOwner && c0 && n0 && (String(_restoredOwner.class)!==String(c0) || String(_restoredOwner.number)!==String(n0))){{
    clearTimeout(_autosaveT); _clearScreenAnswers(); _restoredOwner=null;
  }}
  const key=_wsKey(); if(!key) return;  // 평가 모드: 반·번호 입력 전엔 복원 없음
  _migrateOldKey(key);
  let saved; try{{ saved=localStorage.getItem(key); }}catch(e){{}}
  if(!saved) return;
  let parsed; try{{ parsed=JSON.parse(saved); }}catch(e){{ return; }}
  const info=parsed.info, data=parsed.data;
  // 🔒 2026-09-04 — 복원 전에 **신원을 대조한다**.
  //   종전에는 저장된 반·번호·이름을 화면에 그대로 채워 넣었다. 그래서 친구 노트북을 빌린 학생이
  //   열면 **남의 답과 남의 이름이 이미 적혀 있었고, 이름만 바꾸면 그대로 제출**됐다(천대현 관찰).
  //   이제 저장된 주인과 지금 앉은 사람이 같을 때만 복원한다.
  if(info && (info.class||info.number)){{
    const c=_siv('si-cls'), n=_siv('si-num');
    if(!c || !n){{ _restoreHeld=true; _restoreHint(true); return; }}          // 아직 신원을 안 넣었다 → 보류(넣으면 리스너가 다시 부른다)
    if(String(info.class)!==String(c) || String(info.number)!==String(n)){{ _restoreHeld=true; _restoreHint(false); return; }}  // 주인이 다르다 → 복원 안 함(안내도 지운다 — 남의 답이 있다는 신호가 되지 않게, 역사 검토 11/3)
  }}
  _restoreHeld=false; _restoreHint(false);
  if(!data) return;
  if(info && (info.class||info.number)) _restoredOwner={{class:info.class,number:info.number}};
  document.querySelectorAll('.blank-input,.ox-input,.essay-input').forEach((el,i)=>{{
    const k=el.dataset.id||el.dataset.answer||('input_'+i);
    if(data[k]!==undefined&&data[k]!=='') el.value=data[k];
  }});
  document.querySelectorAll('.ox-group').forEach((g,i)=>{{
    const v=data['__sel_'+(g.dataset.id||('ox_'+i))];
    if(v){{ const b=[...g.querySelectorAll('.ox-btn')].find(x=>x.textContent.trim()===v); if(b) selectOX(b,v); }}
  }});
  document.querySelectorAll('.choice-group').forEach((g,i)=>{{
    const v=data['__sel_'+(g.dataset.id||('choice_'+i))];
    if(v){{ const b=[...g.querySelectorAll('.choice-btn')].find(x=>x.textContent.trim()===v); if(b) selectChoice(b,v); }}
  }});
}}
// 모든 입력칸에서 Enter→다음칸 이동
const allInputs=[...document.querySelectorAll('.blank-input')];
allInputs.forEach((el,i)=>{{
  el.addEventListener('keydown',e=>{{
    if(e.key==='Enter'){{e.preventDefault();if(i+1<allInputs.length)allInputs[i+1].focus();else check();}}
  }});
}});
// 제출
const SUBMIT_URL='{submit_url}';
// 모든 입력값 수집 — 빈칸·OX·서술형·활동·choice 통합 (5/21 patch)
function collectAnswers(){{
  const ans={{}};
  document.querySelectorAll('.blank-input,.ox-input,.essay-input').forEach((el,i)=>{{
    const k=el.dataset.id||el.dataset.answer||('input_'+i);
    ans[k]=(el.value||'').trim();
  }});
  // 2026-10-20 정답(__key)·OX 문장도 함께 — 정리 시트가 학생 답 옆에 모범답안을 나란히 둔다. 정답은 이미 페이지 속성에 있던 값이라 새로 드러나는 것은 없다
  const lbl={{}}, key={{}};
  document.querySelectorAll('.blank-input:not(.no-score),.ox-input').forEach(el=>{{
    const k=el.dataset.id||el.dataset.answer; if(k && el.dataset.answer) key[k]=el.dataset.answer;
  }});
  document.querySelectorAll('.ox-group,.choice-group').forEach((g,i)=>{{
    const k=g.dataset.id||('group_'+i);
    ans[k]=g.dataset.selected||'';
    const a=g.dataset.answer||(g.querySelector('[data-answer]')||{{dataset:{{}}}}).dataset.answer;
    if(a) key[k]=a;
    if(g.dataset.label) lbl[k]=g.dataset.label;
  }});
  // 2026-06-24: data-label을 __labels로 동승 → 정리시트가 act-N 대신 문항 텍스트 표시 (doPost 변경 불요·답(JSON)에 라이드)
  document.querySelectorAll('[data-label]').forEach(el=>{{
    const k=el.dataset.id; if(k && el.dataset.label) lbl[k]=el.dataset.label;
  }});
  if(Object.keys(lbl).length) ans['__labels']=lbl;
  if(Object.keys(key).length) ans['__key']=key;
  return ans;
}}
// 진행 탭 — 5/27 비활성화 (제출 학생만 수집·진행 탭 noise 차단)
// 함수 자체는 NO-OP으로 유지 (이벤트 리스너 호환성)
function scheduleProgress(){{ /* disabled — 제출 시점에만 데이터 전송 */ }}
// 🔴 전송 중 재진입 가드 (2026-09-02) — 사회(중3) 세션이 시트에서 발견한 중복 제출의 원인.
//   종전엔 버튼이 한 번도 disabled 되지 않았고, 텍스트는 fetch **응답 후**에야 바뀌었다.
//   그 왕복 사이에 한 번 더 누르면 그대로 두 번 전송된다 — mode:'no-cors'라 실패해도 조용하다.
//   실측 중복: 사회 125=126행(8/31 08:16·6반23번) · 역사 21=23행(8/31 14:12·1반18번).
//   시각·점수·답이 전부 같아 재제출이 아니라 '버튼 두 번'이다. 집계에서 인원이 부푼다.
let _submitting = false;
function submitResult(){{
  if(_submitting) return;                     // 전송 중 두 번째 클릭은 무시
  if(!SUBMIT_URL){{alert('제출 URL이 설정되지 않았습니다.');return;}}
  const cls=_siv('si-cls'), num=_siv('si-num'), name=_siv('si-name');
  if(!cls||!num||!name){{alert('반, 번호를 고르고 이름을 적어주세요. (학습지 빈칸은 일부만 채워도 OK)');return;}}
  // 이름 칸에 번호를 적는 오기 차단 (6/25 채점 로그: 3-3반 3번 이름이 "23"으로 들어옴)
  if(/^[0-9\s]+$/.test(name)){{alert('이름 칸에 숫자가 들어갔어요. 이름을 적어주세요.');return;}}
  if(usedReveal){{alert('⚠️ 정답 보기를 사용했기 때문에 제출할 수 없습니다. 초기화 후 다시 풀어주세요.');return;}}
  check(); // 먼저 채점
  const _g=id=>{{const e=document.getElementById(id);return e?parseInt(e.textContent)||0:0;}};
  const bs=_g('score');
  const os=_g('ox-score');
  const ts=_g('total-score');
  const answers=collectAnswers();
  const data={{
    type:'final',
    worksheet:document.title,
    studentClass:cls,studentNumber:num,studentName:name,
    blankScore:bs,oxScore:os,totalScore:ts,
    answers:answers
  }};
  // 여기서부터 실제 전송 — 잠그고 버튼도 즉시 비활성화한다(응답을 기다리지 않는다).
  _submitting = true;
  const _btn=document.getElementById('submitBtn');
  _btn.disabled = true; _btn.textContent = '전송 중…';
  try{{ _persist(); }}catch(e){{}}            // 실패해도 답은 이 기기에 남게 먼저 저장
  // 2026-11-03 밤 시스템(학교 AI 지적) 🟡 — 성공 뒤 지울 키를 그때 다시 계산하면, «전송 중…» 사이에 반·번호를 바꾼 평가지는
  //   엉뚱한 키를 지우고 제출한 학생 저장본이 남았다. 보낸 순간의 키를 잡아 두고, 전송 중에는 반·번호·이름 칸을 잠근다(finally에서 푼다).
  let _subKey=null; try{{ _subKey=_wsKey(); }}catch(e){{}}
  const _siLock=on=>['si-cls','si-num','si-name'].forEach(id=>{{ const el=_siEl(id); if(el) el.disabled=on; }});
  _siLock(true);
  // 2026-11-03 오후 시스템 진단: 학교망 차단이 아니라 Apps Script가 간헐적으로 40초 넘게 멈춘다(맥미니 실측 12회 중 7회).
  //   no-cors는 그 멈춤·실패를 «성공»으로 받아 왔다 → 헤더 없이 POST하면 CORS로 응답을 읽을 수 있다(서버 allow-origin:*).
  //   Content-Type: application/json을 붙이면 preflight에 서버가 답을 못 해 바로 실패하므로 헤더는 넣지 않는다.
  //   판정: 본문 ok:true만 성공 · 네트워크 오류/ok:false는 2초·5초 뒤 재시도 · 30초 멈춤은 재시도 없이 «다시 제출».
  //   제출 번호(__sid)는 성공할 때까지 같은 번호를 쓴다 — 멈춘 요청이 뒤늦게 적혀 행이 겹쳐도 집계(Code_review_*·Code_essay_extract)는
  //   반·번호별 최신 제출 하나만 쓰므로 채점엔 영향이 없다. __sid를 직접 읽는 코드는 아직 없다(역사 검토 11/3 🟡).
  window._wsSid = window._wsSid || (Date.now().toString(36)+Math.random().toString(36).slice(2,7));
  answers['__sid']=window._wsSid;
  const _once=()=>{{
    const ac=(typeof AbortController!=='undefined')?new AbortController():null;
    // 30초 멈춤 판정은 타이머가 직접 거부한다 — AbortController가 없는 옛 브라우저에서도 «전송 중…»에 영영 남지 않게(시스템 ℹ️ 11/3 밤).
    let tm=null;
    const to=new Promise((_,rej)=>{{ tm=setTimeout(()=>{{ if(ac) ac.abort(); const e=new Error('stall'); e.kind='stall'; rej(e); }},30000); }});
    const req=fetch(SUBMIT_URL,{{method:'POST',body:JSON.stringify(data),signal:ac?ac.signal:undefined}})
      .then(r=>r.json())
      .then(j=>{{ if(!j||j.ok!==true){{ const e=new Error('busy'); e.kind='busy'; throw e; }} return j; }})
      .catch(e=>{{ if(e&&e.name==='AbortError') e.kind='stall'; else if(!e.kind) e.kind='net'; throw e; }});
    req.catch(()=>{{}});                         // 경주에서 진 쪽의 거부가 처리 안 된 오류로 남지 않게
    return Promise.race([req,to]).finally(()=>{{ clearTimeout(tm); }});
  }};
  const _send=(n)=>_once().catch(e=>{{
    if(e.kind==='stall'||n>=3) throw e;
    _btn.textContent='다시 보내는 중… ('+(n+1)+'/3)';
    return new Promise(r=>setTimeout(r,n===1?2000:5000)).then(()=>_send(n+1));
  }});
  _send(1)
  .then(()=>{{
    window._wsSid=null;                           // 다음 제출은 새 번호
    // 🔒 2026-11-03 저녁 천대현 «제출 후 리셋은 유지, 제출 전엔 보존» — 시트가 ok:true로 받았다고 답한 **이 가지에서만** 지운다.
    //   지우는 것: 이 기기 저장본·화면 답·반·번호·이름(친구 노트북에서 이름만 바꿔 대리 제출하는 일을 막는다, 9/4 천대현 관찰).
    //   오전(91068cb)에 뺀 까닭은 no-cors 거짓 성공 뒤 답까지 지우는 통로였기 때문 — bb175c1로 성공 판정이 응답 본문이 되어 그 통로가 없다.
    //   실패·멈춤·확인 못 함 가지(아래 catch)에서는 절대 지우지 않는다.
    clearTimeout(_autosaveT);                     // 지운 뒤 밀린 자동저장이 다시 쓰지 않게
    try{{                                         // 여기서 예외가 나도 아래 catch(«시트가 바빠요»)로 새지 않게(역사 검토 11/3 ℹ️)
      try{{ if(_subKey) localStorage.removeItem(_subKey); }}catch(e){{}}   // 보낸 순간의 키(평가지는 반·번호에 묶인다)
      _clearScreenAnswers();
      ['si-cls','si-num','si-name'].forEach(id=>{{ const el=_siEl(id); if(el) el.value=''; }});
      _restoredOwner=null; _restoreHeld=false; _restoreHint(false);
    }}catch(e){{}}
    _btn.textContent='✅ 제출 완료';
    _btn.classList.add('btn-submitted');
    setTimeout(()=>{{
      _btn.textContent='📤 제출';
      _btn.classList.remove('btn-submitted');
    }}, 2000);
    alert('제출됐어요. 이 기기에서 답을 지웠어요.');
  }})
  .catch(e=>{{
    if(e&&e.kind==='net'){{
      // 응답을 끝내 못 읽었다 — 이 브라우저가 응답 읽기 자체를 막는 경우까지 생각해 예전 방식으로 한 번 더 보낸다(확인은 못 한다).
      fetch(SUBMIT_URL,{{method:'POST',mode:'no-cors',body:JSON.stringify(data)}}).catch(()=>{{}});
      _btn.textContent='📤 다시 제출';
      alert('제출을 보냈지만 들어갔는지 확인하지 못했어요(인터넷이 불안정해요).\\n답은 이 기기에 저장돼 있어요. 잠시 뒤 «다시 제출»을 한 번 더 눌러 주세요.');
      return;
    }}
    _btn.textContent='📤 다시 제출';         // «전송 중…»에 멈춰 있지 않게
    alert((e&&e.kind==='stall')
      ? '학교 시트 쪽이 지금 응답이 늦어요.\\n답은 이 기기에 저장돼 있으니 1~2분 뒤 «다시 제출»을 눌러 주세요.'
      : '제출이 안 됐어요(시트가 바빠요).\\n답은 이 기기에 저장돼 있으니 잠시 뒤 «다시 제출»을 눌러 주세요.');
  }})
  .finally(()=>{{                              // 성공·실패 모두 반드시 푼다 — 안 그러면 재제출이 영영 막힌다
    _submitting = false;
    _btn.disabled = false;
    _siLock(false);
  }});
}}
// 페이지 로드 시 저장된 진행 불러오기
loadProgress();
// 신원(반·번호)을 넣거나 바꾸면 다시 복원을 시도한다.
//   위 대조 때문에 처음엔 보류될 수 있고, 본인이 반·번호를 고른 순간 자기 답이 돌아와야 한다.
['si-cls','si-num'].forEach(id=>{{
  const el=_siEl(id);
  if(el) el.addEventListener('change', ()=>{{ try{{ loadProgress(); }}catch(e){{}} }});
}});
// 자동저장 — 입력/선택 시 1.2초 후 자동 보존(저장 버튼 안 눌러도 껐다 켜면 그대로). 6/8
document.addEventListener('input', autosave, true);
document.addEventListener('click', e=>{{ if(e.target.closest && e.target.closest('.ox-group,.choice-group')) autosave(); }}, true);
// 입력 이벤트 → 진행 탭 실시간 누적 (5/21 patch)
document.querySelectorAll('.blank-input,.ox-input,.essay-input').forEach(el=>{{
  el.addEventListener('input',scheduleProgress);
}});
document.querySelectorAll('.ox-btn,.choice-btn').forEach(b=>{{
  b.addEventListener('click',()=>setTimeout(scheduleProgress,100));
}});
['si-cls','si-num','si-name'].forEach(id=>{{
  const el=_siEl(id); if(!el) return;
  el.addEventListener('input',scheduleProgress);
  el.addEventListener('change',scheduleProgress);   // <select>는 input 대신 change가 확실
}});
// 평가 모드: 반·번호를 다 입력한 시점에 *본인 키*의 저장본만 복원 (이어쓰기)
if(EXAM_MODE){{
  ['si-cls','si-num','si-name'].forEach(id=>{{
    const el=_siEl(id); if(!el) return;
    el.addEventListener('change',()=>{{ if(_wsKey()) loadProgress(); }});
  }});
}}

/* 🎯 방사형 펼침 — 중심 클릭으로 펼치고, 칩 클릭으로 설명을 연다 */
document.querySelectorAll('.ws-rad').forEach(function(rad){{
  var core = rad.querySelector('.rd-core') || rad.querySelector('.rd-hot');
  var chips = rad.querySelectorAll('.rd-chip');
  var panels = rad.querySelectorAll('.rd-panel');
  function hideAll(){{ panels.forEach(function(p){{ p.hidden = true; }});
                       chips.forEach(function(c){{ c.classList.remove('sel'); }}); }}
  core.addEventListener('click', function(){{
    rad.classList.toggle('on');
    if(!rad.classList.contains('on')) hideAll();
  }});
  chips.forEach(function(c){{
    c.addEventListener('click', function(){{
      var i = c.getAttribute('data-i');
      var was = !panels[i].hidden;
      hideAll();
      if(!was){{ panels[i].hidden = false; c.classList.add('sel'); }}
    }});
  }});
  rad.querySelectorAll('.rd-go').forEach(function(g){{
    g.addEventListener('click', function(){{
      var t = document.querySelector(g.getAttribute('data-sel'));
      if(!t) return;
      t.scrollIntoView({{behavior:'smooth', block:'center'}});
      t.classList.add('rd-flash');
      setTimeout(function(){{ t.classList.remove('rd-flash'); }}, 1600);
    }});
  }});
}});
</script>
</body>
</html>'''


def main():
    if len(sys.argv) < 3:
        print("Usage: python3 worksheet-gen.py <개념편.md> <개념편_정답.md> [output.html] [submit_url]")
        sys.exit(1)

    blank_file = sys.argv[1]
    answer_file = sys.argv[2]
    output_file = sys.argv[3] if len(sys.argv) > 3 else 'worksheet.html'

    print(f"📄 빈칸 파일: {os.path.basename(blank_file)}")
    print(f"📝 정답 파일: {os.path.basename(answer_file)}")

    answers = extract_answers(answer_file)
    ox_answers = extract_ox_answers(answer_file)
    print(f"📋 추출된 정답: 빈칸 {len(answers)}개, OX {len(ox_answers)}개")

    title, content, total, total_ox = build_html_from_blank(blank_file, answers, ox_answers, answer_file, out_path=output_file)
    print(f"🔍 매칭된 빈칸: {total}개, OX: {total_ox}개")

    # 2026-08-27: 원문 빈칸을 직접 세어 대조한다.
    # 종전 검사는 `total`(=실제로 만든 input 수)을 비교했는데, 정답이 모자라면
    # 그만큼만 만들고 그만큼만 세므로 **항상 일치**했다 → 남는 빈칸이 괄호로
    # 방치돼도 경고가 안 떴다(5-4 ⑩ 입력 불가 사고). 이제 소스에서 직접 센다.
    _bp = re.compile(r'\(\s*[　\s]+\)')   # build_html_from_blank의 blank_pattern과 동일 (그쪽은 지역 변수라 여기서 안 보임)
    _skip = re.compile(r'\*\*반:\*\*.*\*\*번:\*\*.*\*\*이름:\*\*')
    _raw = open(blank_file, encoding='utf-8').read()
    _lm, _gl, _lm_warn = parse_linkmap(_raw)
    _pins, _pin_warn = parse_pins(_raw)
    for _w in _pin_warn:
        print(f'⚠️  :::그림 해설 — {_w}')
    if _pins:
        print(f"📍 그림 해설: 그림 {len(_pins)}·번호 {sum(len(v) for v in _pins.values())}")
    for _w in _lm_warn:
        print(f'⚠️  :::개념 잇기 — {_w}')
    if _lm or _gl:
        print(f"🔗 개념 잇기: 노드 {len((_lm or {}).get('nodes', {}))}·선 {len((_lm or {}).get('lines', []))}·말풍선 {len(_gl or [])}")
    src_blanks = sum(len(_bp.findall(l)) for l in _raw.split('\n') if not _skip.search(l))

    if src_blanks != len(answers):
        gap = src_blanks - len(answers)
        print(f"🔴 빈칸/정답 불일치 — 개념편 빈칸 {src_blanks}개 vs 정답 {len(answers)}개")
        if gap > 0:
            print(f"   ⚠️  빈칸 {gap}개가 입력칸이 되지 못하고 괄호로 남습니다(학생이 답을 쓸 수 없음).")
            print(f"   → 개념편에 번호가 중복된 빈칸이 있는지, 정답편에 빠진 항목이 있는지 확인하세요.")
        else:
            print(f"   ⚠️  정답 {-gap}개가 쓰이지 않습니다(정답편 prose의 ( **굵게** ) 오검출 가능).")
    else:
        # 🔴 2026-09-03: 종전엔 build_html_from_blank가 돌려준 `total`을 비교했는데,
        #   그 값이 *실제로 생성된 채점 input 수와 달라* 3건(3-3-3·3-3-5·2-2-2)에서
        #   멀쩡한 발행본에 경고가 떴다. 오탐이 상시로 뜨면 "경고가 뜨면 멈춘다"는 룰이
        #   무력해진다(늑대소년). → 생성 결과물에서 직접 센다.
        _made = len(re.findall(r'class="blank-input(?![^"]*no-score)', content))
        if _made != len(answers):
            print(f"⚠️  생성된 채점 입력칸({_made})과 정답({len(answers)}) 수 불일치")

    DEFAULT_SUBMIT_URL = os.environ.get('WORKSHEET_SUBMIT_URL', 'https://script.google.com/macros/s/AKfycbwh0_ECTCNjuIq_hOhP_51XpEg2UWlu_nOI5EEpnK_QZBAYEAb6pVUpr3OcKim4m6OSqg/exec')
    submit_url = sys.argv[4] if len(sys.argv) > 4 else DEFAULT_SUBMIT_URL

    hero = extract_hero_meta(blank_file)
    # 평가지 모드 (frontmatter exam_mode: true) — 공용 노트북 이전 답 잔존 방지
    with open(blank_file, 'r', encoding='utf-8') as _f:
        exam_mode = bool(re.search(r'^exam_mode:\s*true', _f.read()[:3000], re.M | re.I))
    if exam_mode:
        print('🔒 평가지 모드(exam_mode): 저장/복원 키를 반-번호에 묶음')
    # 2026-10-28 천대현(역사 4-3-2) «디자인 업그레이드 — 시험판 반영해 푸시» — opt-in.
    #   frontmatter `design: v2` 이면 ws_design/v2.css·v2.js 를 덧씌운다:
    #   본문 17px·줄간격 1.85·단계 카드·입담/교과서/질문 목소리 구분·오늘의 길(접기·왼쪽/위 고르기·채운 칸).
    #   입력칸·data-id·정답은 건드리지 않는다(배치·모양만). 키가 없는 차시는 출력이 이전과 같다.
    with open(blank_file, 'r', encoding='utf-8') as _f:
        _dm = re.search(r'^design:[ \t]*["\']?(v2|v3)["\']?[ \t]*$', _f.read()[:3000], re.M)
    _design = _design0 = _dm.group(1) if _dm else None
    # 2026-10-28 천대현(사회 7-4 시험판 → «사회는 샘플대로 7-5차시부터») — v2 위의 사회 층, opt-in.
    #   frontmatter `design_layer: 사회교재` 이면 ws_design/v2s(표지 세 층·넘김 카드뉴스·교과서 상자 결 맞춤)와
    #   v2t(『Human Mosaic』식 다섯 렌즈·장 끝 상자)를 덧씌운다. 렌즈는 `lens: "1단계=지역,이동; 활동 1=경관"`,
    #   표지 사진으로 돌아오는 넘김이 있으면 `seeing: <넘김 머리 글 일부>`·`seeing_go: <표지 안내 한 줄>`.
    #   입력칸·data-id·정답 불변. design: v2 가 없거나 키가 없으면 출력은 이전과 같다.
    with open(blank_file, 'r', encoding='utf-8') as _f:
        _fm_head = _f.read()[:3000]
    _layer = bool(_design) and bool(re.search(r'^design_layer:[ \t]*["\']?사회교재["\']?[ \t]*$', _fm_head, re.M))
    def _fm_val(k):
        m = re.search(r'^' + k + r':[ \t]*["\']?(.*?)["\']?[ \t]*$', _fm_head, re.M)
        return m.group(1).strip() if m else ''
    _layer_cfg = None
    if _layer:
        _lens = []
        for part in [x.strip() for x in _fm_val('lens').split(';') if x.strip()]:
            if '=' in part:
                k, v = part.split('=', 1)
                _lens.append([k.strip(), [t.strip() for t in v.split(',') if t.strip()]])
        _layer_cfg = {'lens': _lens,
                      'boxes': [['OX 퀴즈', '확인하기'], ['핵심 3줄', '이 차시를 마치며']]}
        if _fm_val('seeing'):
            _layer_cfg['seeing'] = _fm_val('seeing')
            _layer_cfg['seeingGo'] = _fm_val('seeing_go')
    _rd_design = lambda n: open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ws_design', n), encoding='utf-8').read()
    def _apply_design(h, linkmap=True):
        _dd = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ws_design')
        h = _apply_look(h, _dd)
        # :::그림 해설 — 확대 창(zoom.js)이 실린 학생 판에만. 정답편은 그림 아래 해설을 그대로 둔다.
        if linkmap and _pins and 'id="ws-zoom-js"' in h:
            _rp = lambda n: open(os.path.join(_dd, n), encoding='utf-8').read()
            h = h.replace('</head>', '<style id="pin-css">' + _rp('pins.css') + '</style>\n</head>', 1)
            i = h.rfind('</body>')
            h = h[:i] + '<script type="application/json" id="pin-data">' + json.dumps(_pins, ensure_ascii=False).replace('</', '<\\/') + '</script>\n<script id="pin-js">' + _rp('pins.js') + '</script>\n' + h[i:]
        # :::개념 잇기 — 디자인 층(v2·사회교재)이 단계 카드를 다 만든 뒤에 돌도록 맨 끝에 붙인다. 정답편은 빼고.
        if linkmap and (_lm or _gl):
            _rd = lambda n: open(os.path.join(_dd, n), encoding='utf-8').read()
            _j = lambda o: json.dumps(o, ensure_ascii=False).replace('</', '<\\/')
            css, js = '', ''
            if _gl:
                css += '<style id="gl-css">' + _rd('gloss.css') + '</style>\n'
                js += '<script type="application/json" id="gl-data">' + _j(_gl) + '</script>\n<script id="gl-js">' + _rd('gloss.js') + '</script>\n'
                if any(g.get('audio') for g in _gl):   # 소리를 넣은 차시에만(없는 차시는 출력 그대로)
                    css += '<style id="gl-aud-css">' + _rd('gloss_audio.css') + '</style>\n'
                    js += '<script id="gl-aud-js">' + _rd('gloss_audio.js') + '</script>\n'
                if any(g.get('img') for g in _gl):     # 사진을 넣은 차시에만(2026-11-17, 없는 차시는 출력 그대로)
                    css += '<style id="gl-img-css">' + _rd('gloss_img.css') + '</style>\n'
                    js += '<script id="gl-img-js">' + _rd('gloss_img.js') + '</script>\n'
            if _lm:
                css += '<style id="lm-css">' + _rd('linkmap.css') + '</style>\n'
                js += '<script type="application/json" id="lm-data">' + _j(_lm) + '</script>\n<script id="lm-js">' + _rd('linkmap.js') + '</script>\n'
            h = h.replace('</head>', css + '</head>', 1)
            i = h.rfind('</body>')
            h = h[:i] + js + h[i:]
        return h
    def _apply_look(h, _dd):
        # 2026-11-06 천대현(사회② 8-1~2 검토판 «확대 축소는 안되나?») — 그림이 있는 모든 차시에
        #   학습지 안 확대 창(ws_design/zoom.*)을 붙인다. 링크 href는 그대로라 스크립트가 안 돌면 예전처럼 새 탭.
        if any(k in h for k in ('class="ws-fig-zoom"', 'class="ws-tb-fig"', 'class="ipd-fig"', 'class="ws-figrow-item"')):
            h = h.replace('</head>', '<style id="ws-zoom-css">' + open(os.path.join(_dd, 'zoom.css'), encoding='utf-8').read() + '</style>\n</head>', 1)
            i = h.rfind('</body>')
            h = h[:i] + '<script id="ws-zoom-js">' + open(os.path.join(_dd, 'zoom.js'), encoding='utf-8').read() + '</script>\n' + h[i:]
        # 2026-11-10 천대현 «저장 누르려다 초기화 누르는 학생들이 있음» — 초기화를 저장 옆에서 떼고(단추 줄 위),
        #   답이 있으면 한 번 묻는다(ws_design/reset.*). 저장·제출 단추 자리는 그대로. 정답편엔 초기화 단추가 없어 안 붙는다.
        if 'onclick="askReset()"' in h:
            h = h.replace('</head>', '<style id="ws-reset-css">' + open(os.path.join(_dd, 'reset.css'), encoding='utf-8').read() + '</style>\n</head>', 1)
            i = h.rfind('</body>')
            h = h[:i] + '<script id="ws-reset-js">' + open(os.path.join(_dd, 'reset.js'), encoding='utf-8').read() + '</script>\n' + h[i:]
        # 2026-11-11 천대현 «카드 고르는 것은 맞고 틀리고 카운트가 안 되는데 카운트되도록» — 고르기 카드(:::인물선택)가 있고
        #   점수 줄이 있는 판(수업용·복습용)에 ws_design/pickscore.js. 다 고른 묶음만 «고르기 N/M»으로 따로 세고(총점엔 안 더함), 저장·초기화·정답 보기에 잇는다.
        if 'class="ws-pick"' in h and 'id="score"' in h:
            i = h.rfind('</body>')
            h = h[:i] + '<script id="ws-pickscore-js">' + open(os.path.join(_dd, 'pickscore.js'), encoding='utf-8').read() + '</script>\n' + h[i:]
        # 2026-11-18 천대현(사회 9-1~2 검토판) — :::인물선택카드 «의견»(정답 없는 공감/비공감 카드)을 쓴 판에만 ws_design/opinion.*.
        if 'class="ws-opin"' in h:
            h = h.replace('</head>', '<style id="ws-opin-css">' + open(os.path.join(_dd, 'opinion.css'), encoding='utf-8').read() + '</style>\n</head>', 1)
            i = h.rfind('</body>')
            h = h[:i] + '<script id="ws-opin-js">' + open(os.path.join(_dd, 'opinion.js'), encoding='utf-8').read() + '</script>\n' + h[i:]
        # 2026-11-12 천대현(사회 8-7~8) — 표지 전/후 비교(frontmatter hero_before)가 있는 판에만 ws_design/hero_ba.*.
        if 'class="hero-ba"' in h:
            h = h.replace('</head>', '<style id="ws-hero-ba-css">' + open(os.path.join(_dd, 'hero_ba.css'), encoding='utf-8').read() + '</style>\n</head>', 1)
            i = h.rfind('</body>')
            h = h[:i] + '<script id="ws-hero-ba-js">' + open(os.path.join(_dd, 'hero_ba.js'), encoding='utf-8').read() + '</script>\n' + h[i:]
        # 다른 창에 갔다 오면 뜨던 «하던 곳» 안내(ws_design/refocus.*, 11/10)는 2026-11-11 천대현 «계속 뜨는데 실효성이 별로 없다 → 끄자»로 뺐다.
        #   노트북 덮기·화면 꺼짐·알림 클릭도 15초 넘으면 다 떠 딴짓과 못 가르고, 학생만 보고 닫으면 끝이라 남는 게 없었다. 되살리려면 vault-rag b6fb9d5.
        # 2026-12-13 디자인 지시 — 단추·입력이 있는 판(수업용·복습용·정답편)에 ws_design/touch.css. 손가락 화면에서만 누를 곳 44px.
        if '<button' in h:
            h = h.replace('</head>', '<style id="ws-touch-css">' + open(os.path.join(_dd, 'touch.css'), encoding='utf-8').read() + '</style>\n</head>', 1)
        # 2026-12-25 폰 읽기: 낱말 카드 글자·빈칸 크기·표지 흔들림(phone.css), 빈칸 이름(blank_label.js)
        h = h.replace('</head>', '<style id="ws-phone-css">' + open(os.path.join(_dd, 'phone.css'), encoding='utf-8').read() + '</style>\n</head>', 1)
        if 'blank-input' in h:
            i = h.rfind('</body>')
            h = h[:i] + '<script id="ws-blank-label">' + open(os.path.join(_dd, 'blank_label.js'), encoding='utf-8').read() + '</script>\n' + h[i:]
        # 2026-12-26 천대현 «195편 새 틀로 바꿔 올려» — 학생 판(수업용·복습용, 채점 줄이 있는 것)은 원고의 design 값과 상관없이 v3(한 쪽씩 넘기는 책).
        #   평가지(exam_mode)와 정답편은 전과 같다. 옛 모양이 필요하면 환경변수 WS_OLD_LOOK=1.
        _design = _design0
        if 'id="score"' in h and not exam_mode and os.environ.get('WS_OLD_LOOK') != '1':
            _design = 'v3'
        if not _design:
            return h
        _css = open(os.path.join(_dd, _design + '.css'), encoding='utf-8').read()
        _js = open(os.path.join(_dd, _design + '.js'), encoding='utf-8').read()
        # 2026-12-25 시험 — design: v3 = 한 쪽씩 넘기는 책(ws_design/v3.*). v2 층 자리에 들어가고, 뒤 층(v2s·v2t·gloss·linkmap)은 그대로 얹힌다.
        if _design == 'v3':
            h = h.replace('</head>', '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@600;700&display=swap">\n</head>', 1)
        h = h.replace('</head>', '<style id="ws-design-' + _design + '">' + _css + '</style>\n</head>', 1)
        i = h.rfind('</body>')
        h = h[:i] + '<script id="ws-design-' + _design + '-js">' + _js + '</script>\n' + h[i:]
        # 움직이는 활동: 원고에 <div data-fx="이름"></div>, 원고 곁에 화면.js(필수)·화면.css(선택). v3에서만.
        if _design == 'v3' and re.search(r'<div data-fx="', h):
            _sd = os.path.dirname(os.path.abspath(blank_file)); _rd = lambda p: open(p, encoding='utf-8').read() if os.path.exists(p) else ''
            _fj = _rd(os.path.join(_sd, '화면.js'))
            _miss = [k for k in re.findall(r'<div data-fx="([^"]+)"', h) if not re.search(r'\.on\(\s*["\']' + re.escape(k) + r'["\']', _fj)]
            if _miss:
                print('🔴 화면.js에 없는 활동:', ', '.join(_miss))
            h = h.replace('</head>', '<style id="ws-fx-css">' + _rd(os.path.join(_dd, 'fx.css')) + _rd(os.path.join(_sd, '화면.css')) + '</style>\n</head>', 1)
            i = h.rfind('</body>')
            h = h[:i] + '<script id="ws-fx-js">' + _rd(os.path.join(_dd, 'fx.js')) + _fj + '\n' + _rd(os.path.join(_dd, 'fx_run.js')) + '</script>\n' + h[i:]
        # 2026-11-11 천대현(4-3-3 검토판 «선생님 입담에 비율을 그대로 두되 어울리는 선생님 캐릭터를 넣고 그 선생님이 말하는 것처럼») — opt-in.
        #   frontmatter `voice_avatar: <images 안 파일 이름>` 이면 입담 상자 왼쪽 🎙️ 자리에 그 얼굴을 두고, 상자를 그 사람이 말하는
        #   말풍선(꼬리 달린 상자)으로 바꾼다. 상자 폭·글자 크기는 그대로. 키가 없는 차시는 출력이 이전과 같다.
        _av = _fm_val('voice_avatar')
        if _av:
            h = h.replace('</head>', '<style id="ws-voice-avatar">' + _rd_design('voice_avatar.css').replace('__AV__', _av) + '</style>\n</head>', 1)
        if _layer_cfg is not None:
            _rd = lambda n: open(os.path.join(_dd, n), encoding='utf-8').read()
            h = h.replace('</head>', '<link id="v2t-font" rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@700;900&display=swap">\n'
                          '<style id="v2s">' + _rd('v2s.css') + '</style>\n<style id="v2t">' + _rd('v2t.css') + '</style>\n</head>', 1)
            i = h.rfind('</body>')
            h = (h[:i] + '<script id="v2s-js">' + _rd('v2s.js') + '</script>\n'
                 '<script type="application/json" id="v2t-cfg">' + json.dumps(_layer_cfg, ensure_ascii=False).replace('</', '<\\/') + '</script>\n'
                 '<script id="v2t-js">' + _rd('v2t.js') + '</script>\n' + h[i:])
        return h
    if _design:
        print(f'🎨 디자인 {_design} 덧씌움' + (' + 사회 교재형 층' if _layer_cfg is not None else ''))
    if any([hero.get('keywords'), hero.get('image'), hero.get('hook')]):
        print(f"🎨 hero 섹션: image={'O' if hero.get('image') else 'X'}, keywords={len(hero.get('keywords') or [])}, hook={'O' if hero.get('hook') else 'X'}")

    # 수업용 (제출O, 정답보기X)
    html_class = generate_html(title, content, total, total_ox, submit_url, mode='class', hero=hero, exam=exam_mode)
    with open(blank_file, 'r', encoding='utf-8') as _f:
        _raw_md = _f.read()
    _finish = lambda h: _webp(_apply_3d(h, _raw_md, output_file), output_file)   # 3D 블록(opt-in) → .webp 주소
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(_finish(_apply_design(html_class)))
    print(f"✅ 수업용 생성: {output_file}")

    # 복습용 (제출X, 정답보기O)
    review_file = output_file.replace('.html', '_복습용.html')
    html_review = generate_html(title, content, total, total_ox, submit_url, mode='review', hero=hero, exam=exam_mode)
    with open(review_file, 'w', encoding='utf-8') as f:
        f.write(_finish(_apply_design(html_review)))
    print(f"✅ 복습용 생성: {review_file}")

    # 정답편 (교사용·제출X·채점X) — 정답.md를 *본문*으로 렌더(교사섹션 유지) → 빈칸 볼드 정답+OX 해설+모범답안+교사 메타 전부 노출.
    # 2026-06-03: 기존 정답편은 개념편 본문에 답만 보여줘 '정답만' 나가는 문제(로마 사고) → 정답.md 본문 직접 렌더로 교정.
    teacher_file = output_file.replace('.html', '_정답.html')
    t_title, t_content, t_total, t_total_ox = build_html_from_blank(answer_file, [], [], answer_file, teacher=True, out_path=output_file)
    html_teacher = generate_html(t_title, t_content, t_total, t_total_ox, submit_url, mode='teacher', hero=hero, exam=exam_mode)
    with open(teacher_file, 'w', encoding='utf-8') as f:
        f.write(_webp(_apply_design(html_teacher, linkmap=False), output_file))
    print(f"✅ 정답편(교사용) 생성: {teacher_file}")


if __name__ == '__main__':
    main()
