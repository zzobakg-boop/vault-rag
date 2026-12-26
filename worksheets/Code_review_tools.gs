/**
 * 제출 열람 도구 (통합판) — Code_review_sheet.gs + Code_essay_extract.gs
 * ────────────────────────────────────────────────────────────
 * 통증(천대현 2026-09-03): "단답은 그렇다 치더라도 **서술형까지 옆으로 길게 들어오면
 *   확인하기가 힘들다.** 들어오는 대로 반·번호별로 한눈에 파악할 방법."
 *
 * 🔴 왜 통합했나 — 두 파일이 각각 onOpen() 을 정의하고 있었다.
 *   Apps Script 는 동명 함수가 여러 파일에 있으면 하나만 살아남으므로
 *   **메뉴 하나가 조용히 사라진다.** 도구가 있는데도 못 쓰던 이유다.
 *   (시스템 세션 1차 파일 확인 2026-09-03)
 *
 * 🔴 열 이름은 탭마다 다르다 — 상수로 박지 말 것
 *   doPost v4 가 만드는 탭 = 시각·학습지·반·번호·이름·빈칸·OX·총점·답(JSON)
 *   v4 이전 옛 탭        = 제출시각·반·번호·이름·빈칸 점수·OX 점수·총점
 *   → 한쪽 문구로 고정하면 다른 쪽이 깨진다. ALIAS 로 찾는다.
 *   (Code_notify_v1.gs 가 같은 문제를 이미 이렇게 풀었다 — 그 테이블을 가져왔다)
 *
 * 설치: 제출 수합 스프레드시트 → 확장 프로그램 → Apps Script
 *   → 이 파일 추가 → **Code_review_sheet.gs · Code_essay_extract.gs 는 삭제**
 *   → 저장 → 스프레드시트 새로고침 → 상단 [📋 제출 보기] 메뉴
 *
 * 2026-10-21 Code_review_sheet.gs의 10/20 개선(3열: 문항|학생 답|모범답안, 확신도·첫 제출, 틀린 답 연한 빨강)을
 *   이 파일로 옮겼다. 시트에는 이 파일 하나만 둔다.
 *
 * 메뉴 3종 (🗂 두 줄은 Code_tab_tidy.gs 것):
 *   ① 이 탭 → 정리 시트   — 학생 1명 = 세로 블록. 한 학생을 통째로 읽을 때
 *   ② 서술형만 모아 보기  — essay-N 만 반·번호 순. 한 문항을 학생끼리 비교할 때
 *   ③ 반 누적표           — 행은 번호, 열은 학습지, 칸은 마지막 제출의 총점. 분홍은 안 낸 것 (2026-12-26)
 *   ※ ①과 ②는 정반대 용도다. 목적에 따라 고른다.
 */

// ── 열 이름 별칭 (notify_v1 에서 흡수·2026-09-03) ─────────────
var ALIAS_ = {
  '시각':     ['시각', '제출시각', '제출 시각', '타임스탬프', 'Timestamp'],
  '학습지':   ['학습지', '제목'],
  '반':       ['반', '학급'],
  '번호':     ['번호', '출석번호'],
  '이름':     ['이름', '성명'],
  '빈칸':     ['빈칸', '빈칸 점수', '빈칸점수'],
  'OX':       ['OX', 'OX 점수', 'OX점수'],
  '총점':     ['총점', '합계'],
  '답(JSON)': ['답(JSON)', '답', 'answers', 'JSON']
};
var META_KEYS_ = ['시각', '학습지', '반', '번호', '이름', '빈칸', 'OX', '총점', '답(JSON)'];

/** 별칭까지 훑어 열 번호를 찾는다. 못 찾으면 -1. */
function col_(head, key) {
  var cands = ALIAS_[key] || [key];
  for (var i = 0; i < cands.length; i++) {
    var at = head.indexOf(cands[i]);
    if (at >= 0) { return at; }
  }
  return -1;
}

/**
 * 헤더 행이 어디인가 — 보통 1행이지만 정렬을 한 번 돌리면 밀린다
 * (2026-08-30 실측: 11차시 탭은 마지막 줄이 헤더였다). 앞 5줄·끝 3줄을 본다.
 */
function headerRow_(values) {
  var probe = [], i, j;
  for (i = 0; i < Math.min(5, values.length); i++) { probe.push(i); }
  for (j = Math.max(0, values.length - 3); j < values.length; j++) {
    if (probe.indexOf(j) < 0) { probe.push(j); }
  }
  for (var k = 0; k < probe.length; k++) {
    var row = values[probe[k]].map(function (v) { return String(v).trim(); });
    if (col_(row, '시각') >= 0 && col_(row, '번호') >= 0) { return probe[k]; }
  }
  return -1;
}

/**
 * 교과서 전용 칸인가 (2026-08-31 학습지 구조 전환).
 * 공란의 뜻이 다르다 — 일반칸 = 못 했다/시간 없었다 · 교과서칸 = **교과서를 안 폈다**.
 * 교사가 취할 행동이 정반대라 화면에서도 갈라 놓는다(역사 세션 판단·2026-09-03).
 * ⚠️ startswith('교과서 ') 로 하면 "교과서 설명과 비교해 보자" 같은 일반 문장이 걸린다.
 */
var TEXTBOOK_RE_ = /^\s*(교과서\s*\d+\s*쪽에서\s*찾기\s*—|원문에서\s*확인\s*—)/;
function isTextbook_(label) { return TEXTBOOK_RE_.test(String(label || '')); }

/** 모범답안 대조용 — 공백 지우고 소문자 */
function norm_(v) { return String(v).replace(/\s+/g, '').toLowerCase(); }

/** 반·번호 숫자 정렬용 */
function n_(v) { var x = parseInt(String(v).replace(/\D/g, ''), 10); return isNaN(x) ? 9999 : x; }

/** 저장된 답을 다른 탭에 옮겨 적을 때 수식으로 되살아나지 않게 글자로 (2026-12-26) */
function lit_(v) { return (typeof v === 'string' && /^\s*[=+\-@]/.test(v)) ? "'" + v : v; }
function litAll_(rows) { return rows.map(function (r) { return r.map(lit_); }); }

// ── 메뉴 (단 하나의 onOpen) ─────────────────────────────────
function onOpen() {
  SpreadsheetApp.getUi()
    .createMenu('📋 제출 보기')
    .addItem('① 이 탭 → 정리 시트 (학생별 세로)', 'buildReviewSheet')
    .addItem('② 서술형만 모아 보기 (문항별 비교)', 'extractEssays')
    .addItem('③ 반 누적표 (낸 것·안 낸 것)', 'classTable')
    .addItem('④ 한 학생 모아 보기 (차시 순)', 'studentView')
    .addSeparator()
    .addItem('🗂 탭 정리하기 (과목별 + 목차)', 'tidyTabs')
    .addItem('🗂 매일 아침 자동 정리 켜기/끄기', 'toggleTidyTrigger')
    .addToUi();
}

// ── ① 학생 1명 = 세로 블록 ──────────────────────────────────
function buildReviewSheet() {
  var ui = SpreadsheetApp.getUi();
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var src = ss.getActiveSheet();
  var srcName = src.getName();
  if (srcName.indexOf('📋 정리') === 0 || srcName.indexOf('📝 서술형') === 0) {
    ui.alert('제출 탭(원본)을 선택한 뒤 다시 실행하세요. 지금은 출력 시트입니다.');
    return;
  }

  var values = src.getDataRange().getValues();
  if (values.length < 2) { ui.alert('이 탭에 제출 데이터가 없습니다.'); return; }

  var hr = headerRow_(values);
  if (hr < 0) {
    ui.alert('이 탭에서 헤더를 찾지 못했습니다.\n\n제출 탭이 맞다면 1행에\n'
           + '시각 · 학습지 · 반 · 번호 · 이름 · 빈칸 · OX · 총점 · 답(JSON)\n'
           + '이 있어야 합니다. (헤더 없이 쌓인 탭이면 조용히 잘못 읽느니 멈춥니다)');
    return;
  }
  var head = values[hr].map(function (v) { return String(v).trim(); });
  var ix = {};
  META_KEYS_.forEach(function (k) { ix[k] = col_(head, k); });

  // 답 칸 = 메타로 잡히지 않은 나머지 컬럼(act-N 동적 컬럼 등)
  var metaIdx = META_KEYS_.map(function (k) { return ix[k]; });
  var answerCols = [];
  head.forEach(function (h, i) {
    if (h !== '' && metaIdx.indexOf(i) === -1) { answerCols.push({ name: h, i: i }); }
  });

  // 학생별 최신 제출만
  var byStudent = {};
  for (var r = 0; r < values.length; r++) {
    if (r === hr) { continue; }
    var row = values[r];
    var cls = ix['반'] >= 0 ? row[ix['반']] : '';
    var num = ix['번호'] >= 0 ? row[ix['번호']] : '';
    if (cls === '' && num === '') { continue; }
    var key = cls + '-' + num;
    var ts = ix['시각'] >= 0 ? new Date(row[ix['시각']]).getTime() : r;
    if (isNaN(ts)) { ts = r; }
    if (!byStudent[key] || ts >= byStudent[key]._ts) { row._ts = ts; byStudent[key] = row; }
  }
  var keys = Object.keys(byStudent).sort(function (a, b) {
    var pa = a.split('-'), pb = b.split('-');
    return n_(pa[0]) - n_(pb[0]) || n_(pa[1]) - n_(pb[1]);
  });
  if (!keys.length) { ui.alert('정리할 제출이 없습니다.'); return; }

  var outName = '📋 정리·' + srcName;
  var out = ss.getSheetByName(outName);
  if (out) { out.clear(); } else { out = ss.insertSheet(outName); }

  var block = [], hdrRows = [], tbRows = [], blankRows = [], wrongRows = [];
  keys.forEach(function (key) {
    var row = byStudent[key];
    var name  = ix['이름'] >= 0 ? row[ix['이름']] : '';
    var score = ix['총점'] >= 0 ? row[ix['총점']] : '';
    var blank = ix['빈칸'] >= 0 ? row[ix['빈칸']] : '';
    var ox    = ix['OX']   >= 0 ? row[ix['OX']]   : '';
    block.push(['▎' + key + '  ' + name, '총점 ' + score + '  (빈칸 ' + blank + ' · OX ' + ox + ')', '모범답안']);
    hdrRows.push(block.length);

    var ans = {};
    if (ix['답(JSON)'] >= 0 && row[ix['답(JSON)']]) {
      try { ans = JSON.parse(row[ix['답(JSON)']]); } catch (e) { ans = {}; }
    }
    var labels = ans['__labels'] || {};
    // 2026-10-20 학습지가 제작 시점 정답(__key)을 실어 보내면 셋째 칸에 둔다(그 전 제출은 빈다).
    // 확인 문제(fbquiz)는 __types·__attempt·__conf(확신도)·__first(첫 제출)도 싣는다.
    var answerKey = ans['__key'] || {};
    var conf = ans['__conf'] || {}, first = ans['__first'] || {};
    var ansKeys = Object.keys(ans).filter(function (k) { return k.indexOf('__') !== 0; });
    if (ans['__types'] || ans['__attempt']) {
      block.push(['유형 · 제출', (ans['__types'] || '') + (ans['__attempt'] ? ' · ' + ans['__attempt'] + '번째 제출' : ''), '']);
    }

    // 📕 교과서 칸은 뒤로 몰아 별도 소구획 (일반 활동칸과 섞지 않는다)
    var normal = [], textbook = [];
    if (ansKeys.length) {
      ansKeys.forEach(function (k) {
        var v = ans[k];
        var label = labels[k] || k;
        var right = answerKey[k] != null ? String(answerKey[k]) : '';
        var empty = (v === '' || v == null);
        var shown = empty ? '(비어 있음)' : String(v) + (conf[k] ? '  (' + conf[k] + ')' : '')
          + (first[k] != null && String(first[k]) !== String(v) ? '  · 첫 제출: ' + (first[k] || '빈칸') : '');
        var item = [label, shown, right];
        item._wrong = !empty && right !== '' && norm_(v) !== norm_(right);
        if (isTextbook_(label)) { textbook.push(item); } else if (!empty) { normal.push(item); }
      });
    } else {
      answerCols.forEach(function (c) {
        var v = row[c.i];
        if (v === '' || v == null) { return; }
        normal.push([c.name, String(v), '']);
      });
    }
    var put = function (p) { block.push([p[0], p[1], p[2]]); if (p._wrong) { wrongRows.push(block.length); } };
    normal.forEach(put);
    if (textbook.length) {
      block.push(['📕 교과서에서 찾은 칸', '(비어 있으면 교과서를 안 편 것)', '']);
      tbRows.push(block.length);
      textbook.forEach(put);
    }
    block.push(['', '', '']);
    blankRows.push(block.length);
  });

  // 2026-10-20 3열: 문항 | 학생 답 | 모범답안(초록). 모범답안과 다른 답은 연한 빨강 — 공백·대소문자만 무시한 정확 일치라 유사답은 사람이 본다.
  var rng = out.getRange(1, 1, block.length, 3);
  rng.setValues(litAll_(block));
  out.setColumnWidth(1, 230);
  out.setColumnWidth(2, 460);
  out.setColumnWidth(3, 300);
  out.getRange(1, 1, block.length, 3).setWrapStrategy(SpreadsheetApp.WrapStrategy.WRAP)
     .setVerticalAlignment('top');
  out.getRange(1, 3, block.length, 1).setFontColor('#1a7f37');
  wrongRows.forEach(function (rn) { out.getRange(rn, 2).setBackground('#fde2e1'); });
  hdrRows.forEach(function (rn) {
    out.getRange(rn, 1, 1, 3).setFontWeight('bold').setBackground('#e8f0fe');
  });
  tbRows.forEach(function (rn) {
    out.getRange(rn, 1, 1, 3).setFontWeight('bold').setBackground('#fdf3e3');
  });
  out.autoResizeRows(1, block.length);
  out.activate();
  ui.alert('완료 — "' + outName + '" (' + keys.length + '명·최신 제출 기준)');
}

// ── ② 서술형만 모아 보기 ────────────────────────────────────
function extractEssays() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var ui = SpreadsheetApp.getUi();
  var OUT = '📝 서술형(세특)';

  var srcSheets = ss.getSheets().filter(function (sh) {
    var n = sh.getName();
    return n !== '진행' && n !== '명렬' && n !== OUT && n.indexOf('📋 정리') !== 0;
  });

  var rows = [], maxEssay = 0;
  srcSheets.forEach(function (sh) {
    var values = sh.getDataRange().getValues();
    if (values.length < 2) { return; }
    var hr = headerRow_(values);
    if (hr < 0) { return; }                       // 헤더 없는 탭은 조용히 skip
    var head = values[hr].map(function (v) { return String(v).trim(); });
    var iTime = col_(head, '시각'),  iWs  = col_(head, '학습지');
    var iCls  = col_(head, '반'),    iNum = col_(head, '번호');
    var iName = col_(head, '이름'),  iJson = col_(head, '답(JSON)');
    if (iJson < 0) { return; }

    for (var r = 0; r < values.length; r++) {
      if (r === hr) { continue; }
      var raw = values[r][iJson];
      if (!raw) { continue; }
      var obj;
      try { obj = JSON.parse(raw); } catch (e) { continue; }

      var essays = {}, has = false;
      Object.keys(obj).forEach(function (k) {
        var m = k.match(/^essay-(\d+)$/);
        if (m) {
          var i = parseInt(m[1], 10);
          essays[i] = obj[k];
          if (i > maxEssay) { maxEssay = i; }
          if (String(obj[k] || '').trim()) { has = true; }
        }
      });
      if (!has) { continue; }                     // 서술형이 전부 빈칸이면 제외

      rows.push({
        time: iTime >= 0 ? values[r][iTime] : '',
        ws:   iWs   >= 0 ? values[r][iWs]   : sh.getName(),
        cls:  iCls  >= 0 ? values[r][iCls]  : '',
        num:  iNum  >= 0 ? values[r][iNum]  : '',
        name: iName >= 0 ? values[r][iName] : '',
        essays: essays
      });
    }
  });
  if (!rows.length) { ui.alert('서술형(essay) 답안이 있는 제출이 없습니다.'); return; }

  var latest = {};
  rows.forEach(function (r) {
    var key = r.ws + '|' + r.cls + '|' + r.num;
    var t = (r.time instanceof Date) ? r.time.getTime() : new Date(r.time).getTime();
    r._t = isNaN(t) ? 0 : t;
    if (!latest[key] || r._t >= latest[key]._t) { latest[key] = r; }
  });
  var out = Object.keys(latest).map(function (k) { return latest[k]; });
  out.sort(function (a, b) {
    return String(a.ws).localeCompare(String(b.ws)) || n_(a.cls) - n_(b.cls) || n_(a.num) - n_(b.num);
  });

  var osh = ss.getSheetByName(OUT);
  if (osh) { osh.clear(); } else { osh = ss.insertSheet(OUT, 0); }

  var head2 = ['학습지', '반', '번호', '이름'];
  for (var i = 1; i <= maxEssay; i++) { head2.push('essay-' + i); }
  var table = [head2];
  out.forEach(function (r) {
    var row = [r.ws, r.cls, r.num, r.name];
    for (var j = 1; j <= maxEssay; j++) { row.push(r.essays[j] || ''); }
    table.push(row);
  });
  osh.getRange(1, 1, table.length, head2.length).setValues(litAll_(table));
  osh.getRange(1, 1, 1, head2.length).setFontWeight('bold').setBackground('#fff2cc');
  osh.setFrozenRows(1);
  osh.setFrozenColumns(4);                        // 반·번호·이름 고정 — 가로 스크롤해도 누구인지 보인다
  osh.setColumnWidth(1, 200);
  for (var c = 2; c <= 4; c++) { osh.setColumnWidth(c, 56); }
  for (var c2 = 5; c2 <= head2.length; c2++) { osh.setColumnWidth(c2, 360); }
  if (table.length > 1 && maxEssay > 0) {
    osh.getRange(2, 5, table.length - 1, maxEssay).setWrap(true).setVerticalAlignment('top');
  }
  osh.activate();
  ui.alert('완료 — ' + out.length + '명 추출 (탭: ' + OUT + ')');
}

// ── ③ 반 누적표 (2026-12-26 천대현 "누적표도 넣어") ─────────────
/**
 * 제출 탭은 읽기만 하고, 결과는 '📊 누적표 …' 탭에만 쓴다(다시 만들면 그 탭만 새로 쓴다).
 * 시트에 학년 칸이 없어 2학년 6반과 3학년 6반이 모두 '6'이다 → 과목을 꼭 함께 받는다.
 * 칸에는 점수와 낸 날짜를 보인다: 9 (11/3). 다시 냈으면 9 (11/1, 다시 11/3), 점수는 마지막 것. 칸 값은 숫자 그대로다.
 * '몰아서 냄' = 그 과목 학습지를 BURST_MIN_분 안에 서로 다른 BURST_N_편 이상 낸 적이 있음. 밀린 것을 한꺼번에 낸 학생도 걸린다(부정이라는 뜻이 아니다).
 * 단원을 골라 만들어도 이 표시는 그 과목 전체로 센다.
 * 명렬이 없으므로 행은 1번부터 '한 번이라도 낸 가장 큰 번호'까지다. 한 번도 안 낸 번호는 '제출 없음'(전출·결번일 수 있다).
 */
var BURST_MIN_ = 10, BURST_N_ = 3;

function classTable() {
  var ui = SpreadsheetApp.getUi();
  var ask = ui.prompt('반 누적표', '과목과 반을 적어 주세요. 예: 역사 6\n한 단원만 보려면 차시 앞 번호도: 역사 6 4-3', ui.ButtonSet.OK_CANCEL);
  if (ask.getSelectedButton() !== ui.Button.OK) { return; }
  var m = String(ask.getResponseText()).trim().match(/^(역사|사회)[①②]?\s*(\d)\s*반?(?:\s+(\S+))?$/);
  if (!m) { ui.alert('"역사 6"처럼 과목과 반을 적어 주세요.'); return; }
  var hide = ui.alert('반 누적표', '이름을 빼고 만들까요? (TV에 띄울 때는 "예")', ui.ButtonSet.YES_NO) === ui.Button.YES;
  ui.alert(buildClassTable_(m[1], m[2], m[3] || '', hide));
}

/** 표를 만들고 알림 글을 돌려준다 */
function buildClassTable_(subject, cls, unit, hide) {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var works = {}, names = {}, max = 0, sent = {};   // works[제목 열쇠] = { title, first, by: { 번호: {t, t0, total, n} } }, sent[번호] = [{t, key}] 과목 전체
  var tz = ss.getSpreadsheetTimeZone(), day = function (ms) { return ms ? Utilities.formatDate(new Date(ms), tz, 'M/d') : ''; };
  ss.getSheets().forEach(function (sh) {
    if (/^(📋|📝|📊)/.test(sh.getName()) || sh.getLastRow() < 2) { return; }
    var values = sh.getDataRange().getValues(), hr = headerRow_(values);
    if (hr < 0) { return; }
    var head = values[hr].map(function (v) { return String(v).trim(); });
    var iT = col_(head, '시각'), iW = col_(head, '학습지'), iC = col_(head, '반'), iN = col_(head, '번호'), iM = col_(head, '이름'), iS = col_(head, '총점');
    for (var r = 0; r < values.length; r++) {
      if (r === hr) { continue; }
      var row = values[r], num = n_(row[iN]);
      if (iC < 0 || String(row[iC]).replace(/\D/g, '') !== cls || num > 60) { continue; }
      var title = String((iW >= 0 && row[iW]) || sh.getName());
      if (subjectOf_(title) !== subject) { continue; }
      var key = title.replace(/[^0-9A-Za-z가-힣]/g, '');   // 물음표 하나 차이로 갈린 탭을 한 열로
      var t = iT >= 0 ? time_(row[iT]) : 0;
      if (t) { (sent[num] || (sent[num] = [])).push({ t: t, key: key }); }
      var code = (title.match(/\d+(?:-\d+)+(?:~\d+)?/) || title.match(/\d+(?:[~-]\d+)?(?=차시)/) || [''])[0];
      if (unit && code !== unit && code.indexOf(unit + '-') !== 0 && code.indexOf(unit + '~') !== 0) { continue; }
      var w = works[key] || (works[key] = { title: shortTitle_(title), first: Infinity, by: {} });
      if (t && t < w.first) { w.first = t; }
      var had = w.by[num];
      w.by[num] = { t: had && had.t > t ? had.t : t, t0: had && had.t0 && (!t || had.t0 < t) ? had.t0 : t, total: had && had.t > t ? had.total : (iS >= 0 ? row[iS] : ''), n: (had ? had.n : 0) + 1 };
      if (iM >= 0 && row[iM] && (!names[num] || t >= names[num].t)) { names[num] = { t: t, v: row[iM] }; }
      if (num > max) { max = num; }
    }
  });
  var list = Object.keys(works).map(function (k) { return works[k]; }).sort(function (a, b) { return a.first - b.first; });
  if (!list.length) { return subject + ' ' + cls + '반' + (unit ? ' ' + unit : '') + ' 제출을 찾지 못했습니다.'; }

  var table = [['번호', '이름'].concat(list.map(function (w) { return w.title; })).concat(['낸 수', '몰아서 냄 (' + BURST_MIN_ + '분 안에 ' + BURST_N_ + '편 이상)'])];
  var bg = [table[0].map(function () { return '#e8f0fe'; })], fmt = [table[0].map(function () { return 'General'; })], bursts = 0;
  for (var i = 1; i <= max; i++) {
    var line = [i, hide ? '' : (names[i] ? names[i].v : '제출 없음')], color = [null, null], f = ['0', 'General'], cnt = 0;
    list.forEach(function (w) {
      var g = w.by[i];
      if (!g) { line.push(''); color.push('#fde2e1'); f.push('General'); return; }
      cnt++; color.push(null);
      var a = day(g.t0), b = day(g.t), when = !b ? '' : ' (' + (a && a !== b ? a + ', 다시 ' + b : b) + ')';
      var score = g.total === '' || g.total == null ? '냄' : g.total;
      if (typeof score === 'number' && score % 1 === 0) { line.push(score); f.push('0"' + when + '"'); } else { line.push(score + when); f.push('General'); }
    });
    var hit = burst_(sent[i] || []);
    if (hit) { bursts++; }
    table.push(line.concat([cnt + '편', hit ? day(hit.t) + ' ' + hit.n + '편' : ''])); bg.push(color.concat([null, hit ? '#fff2cc' : null])); fmt.push(f.concat(['General', 'General']));
  }
  var outName = '📊 누적표 ' + subject + ' ' + cls + '반' + (unit ? ' ' + unit : ''), out = ss.getSheetByName(outName);
  if (out) { out.clear(); } else { out = ss.insertSheet(outName); }
  var rng = out.getRange(1, 1, table.length, table[0].length);
  rng.setNumberFormats(fmt).setValues(litAll_(table)).setBackgrounds(bg);
  out.getRange(1, 1, 1, table[0].length).setFontWeight('bold').setWrap(true).setVerticalAlignment('top');
  out.setFrozenRows(1); out.setFrozenColumns(2);
  out.setColumnWidth(1, 48); out.setColumnWidth(2, 80);
  for (var c = 3; c < 3 + list.length; c++) { out.setColumnWidth(c, 130); }
  out.setColumnWidth(4 + list.length, 130);
  out.activate();
  return '완료 — "' + outName + '" (학습지 ' + list.length + '편, 1~' + max + '번). 분홍은 안 낸 것, 괄호는 낸 날짜입니다.'
    + (bursts ? '\n노란 칸 ' + bursts + '명은 ' + subject + ' 학습지를 ' + BURST_MIN_ + '분 안에 ' + BURST_N_ + '편 이상 낸 적이 있습니다. 밀린 것을 한꺼번에 낸 학생도 들어가니 부정이라는 뜻은 아닙니다.' : '');
}

/** BURST_MIN_분 안에 서로 다른 학습지를 가장 많이 낸 때 {t, n}. BURST_N_편이 안 되면 null. */
function burst_(list) {
  var s = list.slice().sort(function (a, b) { return a.t - b.t; }), best = null;
  s.forEach(function (x, i) {
    var seen = {}, n = 0;
    for (var j = i; j < s.length && s[j].t - x.t <= BURST_MIN_ * 60000; j++) { if (!seen[s[j].key]) { seen[s[j].key] = 1; n++; } }
    if (n >= BURST_N_ && (!best || n > best.n)) { best = { t: x.t, n: n }; }
  });
  return best;
}

/** 제목의 과목. '역사① … (서유럽 봉건 사회의 성립)'이 사회로 잡히지 않게 ①② 붙은 것을 먼저 본다 */
function subjectOf_(title) {
  var m = String(title).match(/(역사|사회)\s?[①②③④]/) || String(title).match(/(?:^|[ _])(역사|사회)/);
  return m ? m[1] : '';
}

/** 시각 칸 → ms. 날짜가 아니라 '2026. 11. 3 오후 2:05:00' 글로 남은 옛 줄도 읽는다. 못 읽으면 0 */
function time_(v) {
  var m = v instanceof Date ? null : String(v).match(/^(\d{4})\. ?(\d+)\. ?(\d+)\.? ?(오전|오후) ?(\d+):(\d+)(?::(\d+))?/);
  var t = m ? new Date(+m[1], m[2] - 1, +m[3], m[5] % 12 + (m[4] === '오후' ? 12 : 0), +m[6], +(m[7] || 0)).getTime() : new Date(v).getTime();
  return isNaN(t) ? 0 : t;
}

/** 열 머리용 짧은 제목: '역사① Ⅳ단원 4-3-2 — … (신항로 개척)' → '4-3-2 신항로 개척' */
function shortTitle_(t) {
  var a = String(t).match(/(\d+(?:-\d+)+(?:~\d+)?)(?:차시)?\s+—.*\(([^()]*)\)[^()]*$/);
  return a ? a[1] + ' ' + a[2] : String(t).replace(/^(역사|사회)[①②]\s*/, '').slice(0, 40);
}

// ── ④ 한 학생 모아 보기 (2026-12-26 천대현 "한 학생 모아 보기를 넣어") ─────────────
/**
 * 제출 탭은 읽기만 하고, 결과는 '📋 한 학생 보기' 탭 하나에만 쓴다(다시 열 때마다 그 탭만 새로 쓴다).
 * 번호를 잘못 고른 제출이 있어도 가려지지 않게:
 *   - 같은 번호에 이름이 다른 제출이 있으면 학습지마다 이름별로 나누어 모두 보인다(주황).
 *   - 같은 반에서 이름이 같은데 번호가 다른 제출도 찾아 함께 보인다(주황). 동명이인일 수 있어 판정은 선생님이 한다.
 */
var ONE_TAB_ = '📋 한 학생 보기';

function studentView() {
  var ui = SpreadsheetApp.getUi();
  var ask = ui.prompt('한 학생 모아 보기', '과목, 반, 번호를 적어 주세요. 예: 역사 6 2', ui.ButtonSet.OK_CANCEL);
  if (ask.getSelectedButton() !== ui.Button.OK) { return; }
  var m = String(ask.getResponseText()).trim().match(/^(역사|사회)[①②]?\s*(\d)\s*반?[\s-]+(\d{1,2})\s*번?$/);
  if (!m) { ui.alert('"역사 6 2"처럼 과목, 반, 번호를 적어 주세요.'); return; }
  ui.alert(buildStudentView_(m[1], m[2], Number(m[3])));
}

/** 한 반의 그 과목 제출을 모두 읽는다(읽기만) */
function subjectRows_(subject, cls) {
  var rows = [];
  SpreadsheetApp.getActiveSpreadsheet().getSheets().forEach(function (sh) {
    if (/^(📋|📝|📊|📑)/.test(sh.getName()) || sh.getLastRow() < 2) { return; }
    var values = sh.getDataRange().getValues(), hr = headerRow_(values);
    if (hr < 0) { return; }
    var head = values[hr].map(function (v) { return String(v).trim(); }), ix = {};
    META_KEYS_.forEach(function (k) { ix[k] = col_(head, k); });
    if (ix['반'] < 0) { return; }
    values.forEach(function (row, r) {
      var at = function (k) { return ix[k] >= 0 ? row[ix[k]] : ''; }, num = n_(at('번호'));
      if (r === hr || String(at('반')).replace(/\D/g, '') !== cls || num > 60) { return; }
      var title = String(at('학습지') || sh.getName());
      if (subjectOf_(title) !== subject) { return; }
      var ans = {};
      try { ans = JSON.parse(at('답(JSON)')) || {}; } catch (e) { ans = {}; }
      rows.push({ t: time_(at('시각')), title: title, key: title.replace(/[^0-9A-Za-z가-힣]/g, ''), num: num, name: String(at('이름')).trim(),
        who: String(at('이름')).replace(/\s/g, ''), total: at('총점'), blank: at('빈칸'), ox: at('OX'), ans: ans });
    });
  });
  return rows.sort(function (a, b) { return a.t - b.t; });
}

/** 표를 만들고 알림 글을 돌려준다 */
function buildStudentView_(subject, cls, num) {
  var ss = SpreadsheetApp.getActiveSpreadsheet(), tz = ss.getSpreadsheetTimeZone(), rows = subjectRows_(subject, cls);
  var label = subject + ' ' + cls + '반 ' + num + '번', mine = rows.filter(function (r) { return r.num === num; });
  if (!mine.length) { return label + ' 제출을 찾지 못했습니다.'; }

  // 이 번호로 여러 학습지에 적혔고 다른 번호로는 덜 적힌 이름을 이 학생으로 본다(같으면 먼저 낸 것)
  var here = {}, away = {}, main = '', shown = '';
  rows.forEach(function (r) { var c = r.num === num ? here : away; (c[r.who] = c[r.who] || {})[r.key] = 1; });
  var score = function (w) { return Object.keys(here[w] || {}).length - Object.keys(away[w] || {}).length; };
  mine.forEach(function (r) { if (r.who && (!main || score(r.who) > score(main))) { main = r.who; shown = r.name; } });
  var picked = rows.filter(function (r) { return r.num === num || (main && r.who === main); });

  // 학습지 → (이름, 번호)마다 마지막 제출 하나. 횟수도 센다
  var works = {}, all = {};
  rows.forEach(function (r) { all[r.key] = shortTitle_(r.title); });
  picked.forEach(function (r) {
    var w = works[r.key] || (works[r.key] = {}), id = r.who + '|' + r.num;
    w[id] = { r: r, n: (w[id] ? w[id].n : 0) + 1 };
  });
  var byTitle = function (a, b) { return all[a].localeCompare(all[b], undefined, { numeric: true }); };
  var keys = Object.keys(works).sort(byTitle), miss = Object.keys(all).filter(function (k) { return !works[k]; }).sort(byTitle);

  var block = [['▎' + label + '  ' + shown, '낸 학습지 ' + keys.length + '편', '모범답안']], heads = [1], warns = [], wrongs = [], other = 0;
  keys.forEach(function (k) {
    var list = Object.keys(works[k]).map(function (id) { return works[k][id]; });
    list.sort(function (a, b) { return (b.r.who === main && b.r.num === num) - (a.r.who === main && a.r.num === num) || b.r.t - a.r.t; });
    list.forEach(function (x) {
      var r = x.r, odd = r.num !== num ? '⚠️ ' + r.num + '번으로 낸 제출 (이름이 같음)' : r.who !== main ? '⚠️ 이 번호로 들어온 다른 이름: ' + (r.name || '(이름 없음)') : '';
      block.push([all[k], (r.t ? Utilities.formatDate(new Date(r.t), tz, 'M/d HH:mm') + ' · ' : '') + '총점 ' + r.total + ' (빈칸 ' + r.blank + ', OX ' + r.ox + ')' + (x.n > 1 ? ' · ' + x.n + '번 냄, 마지막 것' : ''), '']);
      heads.push(block.length);
      var near = r.num === num && r.who && main && (r.who.indexOf(main) >= 0 || main.indexOf(r.who) >= 0);
      if (odd) { other++; block.push([near ? '⚠️ 이름을 다르게 적음: ' + r.name : odd, near ? '같은 학생으로 보이지만 이름이 똑같지 않습니다. 확인해 주세요.' : '번호를 잘못 골랐을 수 있습니다. 누구 답인지 확인해 주세요.', '']); warns.push(block.length); }
      answerRows_(r.ans).forEach(function (a) { block.push(a.row); if (a.wrong) { wrongs.push(block.length); } });
    });
  });
  block.push(['반에서 나온 학습지 가운데 안 낸 것 ' + miss.length + '편', miss.map(function (k) { return all[k]; }).join('\n'), '']);

  var out = ss.getSheetByName(ONE_TAB_);
  if (out) { out.clear(); } else { out = ss.insertSheet(ONE_TAB_); }
  out.getRange(1, 1, block.length, 3).setValues(litAll_(block)).setWrap(true).setVerticalAlignment('top');
  out.setColumnWidth(1, 330); out.setColumnWidth(2, 560); out.setColumnWidth(3, 240);
  out.getRange(1, 3, block.length, 1).setFontColor('#1a7f37');
  heads.forEach(function (n) { out.getRange(n, 1, 1, 3).setFontWeight('bold').setBackground('#e8f0fe'); });
  warns.forEach(function (n) { out.getRange(n, 1, 1, 3).setFontWeight('bold').setBackground('#fce5cd'); });
  wrongs.forEach(function (n) { out.getRange(n, 2).setBackground('#fde2e1'); });
  out.getRange(block.length, 1, 1, 3).setBackground('#f3f3f3');
  out.setFrozenRows(1);
  out.activate();
  return '완료 — "' + ONE_TAB_ + '" (' + label + ', 학습지 ' + keys.length + '편).'
    + (other ? '\n주황 줄 ' + other + '건은 이름이나 번호가 어긋난 제출입니다. 누구 답인지 확인해 주세요.' : '')
    + '\n이름과 답이 보이니 TV에는 띄우지 마세요.';
}

/** 답 하나를 보일 줄로: 글로 쓴 답(essay, act)은 모두, 단답은 틀린 것만 */
function answerRows_(ans) {
  var labels = ans.__labels || {}, right = ans.__key || {}, out = [], wrong = [];
  var keys = Object.keys(ans).filter(function (k) { return k.indexOf('__') !== 0 && ans[k] !== '' && ans[k] != null; });
  var isText = function (k) { return /^(essay|act)-/.test(k) && right[k] == null; };
  keys.filter(isText).sort(function (a, b) { return (a[0] === 'e' ? 0 : 1) - (b[0] === 'e' ? 0 : 1) || n_(a) - n_(b); })
    .forEach(function (k) { out.push({ row: [labels[k] || k, String(ans[k]), ''] }); });
  keys.filter(function (k) { return right[k] != null; }).forEach(function (k) {
    if (String(right[k]).split('|').map(norm_).indexOf(norm_(ans[k])) < 0) { wrong.push({ row: ['틀린 단답 · ' + (labels[k] || k), String(ans[k]), String(right[k])], wrong: true }); }
  });
  if (!out.length && !wrong.length) { out.push({ row: [Object.keys(right).length ? '글로 쓴 답 없음, 틀린 단답 없음' : '글로 쓴 답 없음 (단답은 ① 정리 시트에서)', '', ''] }); }
  return out.concat(wrong);
}
