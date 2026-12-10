/**
 * 탭 정리 (2026-12-10) — 학습지 제출 시트의 탭을 과목별로 모으고 맨 앞에 목차를 둔다.
 * ────────────────────────────────────────────────────────────
 * 통증(천대현 2026-12-10): "구글시트로 제출된 학습지가 많아지니까 찾기가 힘들다."
 *   제출 서버(doPost v4)는 새 학습지가 처음 제출될 때 탭을 만든다. 탭이 79개가 되었고
 *   사회②·역사①·정리 시트·1학기 평가가 만든 차례대로 섞여 있다.
 *
 * 하는 일 (탭 이름·내용은 바꾸지 않는다 — 순서·색·목차만):
 *   1) 탭을 다섯 무리로 모은다: 📑 목차 → 사회② → 역사① → 평가·기타 → 📋 정리·📝 서술형 출력
 *   2) 무리 안에서는 처음 제출이 들어온 날이 최근인 탭이 위로 온다(지금 수업 중인 학습지가 맨 위).
 *   3) 탭 색: 사회② 파랑 · 역사① 주황 · 평가·기타 회색 · 출력 시트 연회색 · 목차 초록
 *   4) 맨 앞 「📑 목차」 탭: 무리별로 학습지 이름(누르면 그 탭으로)·제출 수·처음/마지막 제출 날짜
 *
 * 왜 이름은 안 바꾸나: fetch_submissions.py·doPost가 탭을 이름으로 찾는다. 이름을 바꾸면
 *   다음 제출이 새 탭을 또 만든다. 순서·색은 아무 도구도 기대지 않는다(12/10 메인 확인).
 * 목차 탭 A열에는 날짜를 두지 않는다 — Code_notify_v1의 _scanTab_이 A열 날짜를 보고
 *   «헤더 없는 제출 탭»으로 경보하기 때문이다.
 *
 * 설치: 제출 스프레드시트 → 확장 프로그램 → Apps Script → 파일 추가(+) → 이름 Code_tab_tidy
 *   → 이 내용 붙여 넣기 → 저장. 그리고 Code_review_tools의 onOpen에 메뉴 두 줄을 더한다
 *   (아래 «메뉴에 더할 줄»). 이 파일에는 onOpen을 두지 않는다 — 두 개면 하나가 조용히 사라진다.
 *   웹 앱 «새 배포»는 필요 없다(학생 제출 경로를 건드리지 않음).
 *
 * 메뉴에 더할 줄 (Code_review_tools.gs onOpen 안, .addToUi() 앞):
 *     .addSeparator()
 *     .addItem('🗂 탭 정리하기 (과목별 + 목차)', 'tidyTabs')
 *     .addItem('🗂 매일 아침 자동 정리 켜기/끄기', 'toggleTidyTrigger')
 */

var TIDY_INDEX = '📑 목차';
var TIDY_GROUPS = [
  {key: 'index', label: '📑 목차',            color: '#6aa84f'},
  {key: 'soc',   label: '📘 사회② 학습지',     color: '#3c78d8'},
  {key: 'his',   label: '📕 역사① 학습지',     color: '#e69138'},
  {key: 'etc',   label: '📎 평가·기타',        color: '#999999'},
  {key: 'out',   label: '📋 정리·서술형 출력', color: '#d9d9d9'}
];

/** 탭 이름 → 무리. 순수 함수(맥미니에서 node로 시험한다). */
function tidyGroupOf_(name) {
  var n = String(name).trim();
  if (n === TIDY_INDEX) { return 'index'; }
  if (n.indexOf('📋') === 0 || n.indexOf('📝') === 0) { return 'out'; }
  if (/수행평가|명렬|LIVE|피드백|^제출$|^진행$/.test(n)) { return 'etc'; }
  if (n.indexOf('사회②') === 0) { return 'soc'; }
  if (n.indexOf('역사①') === 0) { return 'his'; }
  if (/^3-\d반/.test(n) || /^\S+\s*\d+차시 — 법/.test(n)) { return 'soc'; }   // 1학기 3학년 사회 옛 탭
  return 'etc';
}

/** [{name, first(ms|null), pos}] → 정리된 차례. 순수 함수. */
function tidyOrder_(tabs) {
  var rank = {};
  TIDY_GROUPS.forEach(function (g, i) { rank[g.key] = i; });
  return tabs.slice().sort(function (a, b) {
    var ga = rank[tidyGroupOf_(a.name)], gb = rank[tidyGroupOf_(b.name)];
    if (ga !== gb) { return ga - gb; }
    var fa = a.first == null ? -1 : a.first, fb = b.first == null ? -1 : b.first;
    if (fa !== fb) { return fb - fa; }          // 처음 제출이 최근인 것이 위
    return a.pos - b.pos;                       // 같으면 지금 차례 유지
  });
}

function tidyTime_(v) {
  if (v instanceof Date) { return v.getTime(); }
  var d = new Date(v);
  return isNaN(d.getTime()) ? null : d.getTime();
}

/** 탭 하나의 처음·마지막 제출 시각과 제출 수. 헤더 행(첫 칸 '시각'·'제출시각')을 찾는다. */
function tidyStats_(sh) {
  var last = sh.getLastRow();
  if (last < 2) { return {first: null, latest: null, count: 0}; }
  var col = sh.getRange(1, 1, Math.min(last, 5), 1).getValues();
  var hr = -1;
  for (var i = 0; i < col.length; i++) {
    var h = String(col[i][0]).trim();
    if (h === '시각' || h === '제출시각') { hr = i; break; }
  }
  if (hr < 0) {
    // 헤더가 날아간 옛 탭(8월 사고) — 첫 칸이 날짜면 그 행부터 제출로 본다
    if (!(col[0][0] instanceof Date)) { return {first: null, latest: null, count: 0}; }
    return {first: col[0][0].getTime(), latest: tidyTime_(sh.getRange(last, 1).getValue()), count: last};
  }
  var n = last - (hr + 1);
  if (n <= 0) { return {first: null, latest: null, count: 0}; }
  var first = tidyTime_(sh.getRange(hr + 2, 1).getValue());
  var latest = tidyTime_(sh.getRange(last, 1).getValue());
  return {first: first, latest: latest, count: n};
}

function tidyTabs() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var res = tidyRun_(ss);
  ss.toast('탭 ' + res.total + '개를 과목별로 모으고 목차를 새로 만들었습니다. 옮긴 탭 ' + res.moved + '개.', '🗂 탭 정리', 8);
}

/** 시간 트리거용(화면 없이 돈다). */
function tidyTabsTrigger() { tidyRun_(SpreadsheetApp.getActiveSpreadsheet()); }

function tidyRun_(ss) {
  var lock = LockService.getDocumentLock();
  if (!lock.tryLock(20000)) { throw new Error('다른 작업이 시트를 쓰는 중입니다. 잠시 뒤 다시 누르세요.'); }
  try {
    var index = ss.getSheetByName(TIDY_INDEX) || ss.insertSheet(TIDY_INDEX, 0);
    var sheets = ss.getSheets();
    var tabs = sheets.map(function (sh, i) {
      var st = sh.getName() === TIDY_INDEX ? {first: null, latest: null, count: 0} : tidyStats_(sh);
      return {sh: sh, name: sh.getName(), pos: i, first: st.first, latest: st.latest, count: st.count, hidden: sh.isSheetHidden()};
    });
    var order = tidyOrder_(tabs);

    // 순서 맞추기 — 이미 제자리인 탭은 건드리지 않는다. 숨긴 탭은 옮긴 뒤 다시 숨긴다.
    var moved = 0, active = ss.getActiveSheet();
    order.forEach(function (t, want) {
      if (ss.getSheets()[want].getSheetId() === t.sh.getSheetId()) { return; }
      ss.setActiveSheet(t.sh);
      ss.moveActiveSheet(want + 1);
      if (t.hidden) { t.sh.hideSheet(); }
      moved++;
    });

    // 색
    var color = {};
    TIDY_GROUPS.forEach(function (g) { color[g.key] = g.color; });
    order.forEach(function (t) {
      var c = color[tidyGroupOf_(t.name)];
      if (t.sh.getTabColor() !== c) { t.sh.setTabColor(c); }
    });

    tidyWriteIndex_(ss, index, order);
    if (active && !active.isSheetHidden()) { ss.setActiveSheet(active); }
    return {total: order.length, moved: moved};
  } finally {
    lock.releaseLock();
  }
}

function tidyWriteIndex_(ss, index, order) {
  var tz = ss.getSpreadsheetTimeZone();
  var fmt = function (ms) { return ms == null ? '' : Utilities.formatDate(new Date(ms), tz, 'M/d'); };
  var rows = [['학습지 (누르면 그 탭으로)', '제출 수', '처음 제출', '마지막 제출']];
  var heads = [];
  TIDY_GROUPS.forEach(function (g) {
    if (g.key === 'index') { return; }
    var mine = order.filter(function (t) { return tidyGroupOf_(t.name) === g.key; });
    if (!mine.length) { return; }
    rows.push(['', '', '', '']);
    heads.push(rows.length);
    rows.push([g.label + ' (' + mine.length + ')', '', '', '']);
    mine.forEach(function (t) {
      var link = '=HYPERLINK("#gid=' + t.sh.getSheetId() + '","' + t.name.replace(/"/g, '""') + '")';
      rows.push([link, t.count || '', fmt(t.first), fmt(t.latest)]);
    });
  });
  rows.push(['', '', '', '']);
  rows.push(['🗂 정리한 때: ' + Utilities.formatDate(new Date(), tz, 'yyyy-MM-dd HH:mm') + ' · 메뉴 📋 제출 보기 → 🗂 탭 정리하기로 다시 정리', '', '', '']);

  index.clear();
  index.getRange(2, 3, rows.length - 1, 2).setNumberFormat('@');   // 날짜는 글자로(A열 아님) — 값보다 먼저 건다
  index.getRange(1, 1, rows.length, 4).setValues(rows);
  index.getRange(1, 1, 1, 4).setFontWeight('bold').setBackground('#f3f3f3');
  heads.forEach(function (r) { index.getRange(r, 1, 1, 4).setFontWeight('bold').setFontSize(12); });
  index.setColumnWidth(1, 620);
  index.setColumnWidths(2, 3, 90);
  index.setFrozenRows(1);
}

function toggleTidyTrigger() {
  var ui = SpreadsheetApp.getUi();
  var mine = ScriptApp.getProjectTriggers().filter(function (t) { return t.getHandlerFunction() === 'tidyTabsTrigger'; });
  if (mine.length) {
    mine.forEach(function (t) { ScriptApp.deleteTrigger(t); });
    ui.alert('매일 아침 자동 정리를 껐습니다.');
    return;
  }
  ScriptApp.newTrigger('tidyTabsTrigger').timeBased().everyDays(1).atHour(6).create();
  ui.alert('매일 아침 6시 무렵 탭을 정리하고 목차를 새로 만듭니다. 끄려면 같은 메뉴를 한 번 더 누르세요.');
}

if (typeof module !== 'undefined') { module.exports = {tidyGroupOf_: tidyGroupOf_, tidyOrder_: tidyOrder_}; }
