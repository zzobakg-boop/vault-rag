/**
 * 학습지 제출 서버 v5 (2026-12-26)
 *
 * v4 → v5 변경 (천대현 12/26 "제출 서버 고치기"):
 *   - 수식으로 읽힐 글(= + - @ 로 시작)은 앞에 '를 붙여 글자로 적는다(시트에는 ' 가 보이지 않는다)
 *   - 모르는 학습지 이름은 버리지 않고 '확인 필요' 탭에 모은다(답은 답(JSON) 칸에 모두 남고, 학생에게는 제출 성공)
 *   - act-숫자 만 열로 만든다
 *
 * v3.2 → v4 변경: 제출을 *학습지별 탭*으로 분리
 *   - 기존: 모든 학습지가 '제출' 탭 1개에 섞임 → 2·3학년 여러 차시 같이 들어가면 확인 어려움
 *   - v4: 탭 이름 = data.worksheet(= 학습지 document.title) 정제본 → 학습지마다 개별 탭
 *   - 같은 학습지 안에서 학년/반은 '반' 컬럼으로 구분 (학생이 입력한 반 값)
 *   - act-N 동적 컬럼은 각 탭별로 유지 (학습지마다 활동 수 달라도 OK)
 *
 * v3.2 유지: data.type 없으면 'final' 취급(옛 학습지 호환)·'progress'만 skip
 *
 * ⚠️ 마이그레이션: 기존 '제출' 탭의 과거 데이터는 그대로 남음(건드리지 않음).
 *    v4 배포 후 *새 제출분*부터 학습지별 탭으로 들어감.
 */

function sanitizeTabName_(name) {
  // Google Sheet 탭 이름 제약: [ ] : \ / ? * 금지 · 100자 이하 · 빈값 불가
  var t = String(name || '제출').replace(/[\[\]:\\\/?*]/g, ' ').replace(/\s+/g, ' ').trim();
  if (!t) t = '제출';
  if (t.length > 80) t = t.slice(0, 80);   // 여유 두고 80자 cap
  return t;
}

var UNKNOWN_TAB_ = '확인 필요';

/** 새 탭을 만들어도 되는 학습지 이름. 새 학습지도 '역사① … 5-1-1'·'사회② … 8-1차시' 꼴이면 그대로 통과한다. */
var KNOWN_WS_ = [
  /^(역사|사회)\s?[①②③④].*(\d+\s*[-~]\s*\d+|\d+\s*차시|단원)/,
  /^20\d\d학년도 .*(역사|사회)\s?[①②③④]/,
  /^문항피드백_/, /^시험 문항 피드백/, /^값과 놀이 —/, /^삼국지, 왜 우리 반은 모를까/
];

/** 이 제출을 적을 탭 이름. 아는 이름이거나, 이미 제출을 받아 온 탭(첫 칸이 '시각')이면 그 탭, 아니면 '확인 필요'. */
function tabFor_(ss, ws) {
  var name = sanitizeTabName_(ws);
  if (KNOWN_WS_.some(function (re) { return re.test(name); })) return name;
  if (/^(📋|📝|📊|📑)/.test(name)) return UNKNOWN_TAB_;      // 메뉴가 만드는 출력 탭에는 적지 않는다
  var tab = ss.getSheetByName(name);
  if (tab && tab.getLastRow() > 0 && String(tab.getRange(1, 1).getValue()) === '시각') return name;
  return UNKNOWN_TAB_;
}

/** 수식으로 읽힐 글을 글자로. 숫자와 보통 글은 그대로 돌려준다. */
function literal_(v) {
  if (v === null || v === undefined) return v;
  if (typeof v === 'object') v = JSON.stringify(v);
  return (typeof v === 'string' && /^\s*[=+\-@]/.test(v)) ? "'" + v : v;
}

function doPost(e) {
  try {
    var data = JSON.parse(e.postData.contents);

    // v3.2: type 없으면 final (옛 학습지 호환) · progress만 skip
    var type = data.type || 'final';
    if (type === 'progress') {
      return ContentService.createTextOutput(JSON.stringify({ok: true, skipped: 'progress'}))
        .setMimeType(ContentService.MimeType.JSON);
    }

    // ⚠️ 2026-08-25 근본 픽스: 동시 제출 경쟁 상태(race) 방어.
    // 잠금이 없으면 두 학생이 거의 동시에 제출할 때 둘 다 '탭 없음'을 보고,
    // 뒤 요청이 앞 요청이 만든 탭을 발견해 헤더 생성을 건너뛴다 →
    // 헤더 없는 탭에 데이터만 쌓인다(사회② 5-2 8/21 · 역사① 3-2-5 동일 증상).
    // 5-1이 멀쩡했던 것은 코드가 달라서가 아니라 제출이 몰리지 않았기 때문이다.
    var lock = LockService.getScriptLock();
    try {
      lock.waitLock(20000);
    } catch (lockErr) {
      return ContentService.createTextOutput(JSON.stringify({ok: false, error: 'busy'}))
        .setMimeType(ContentService.MimeType.JSON);
    }

    try {

    var ss = SpreadsheetApp.getActiveSpreadsheet();
    var ws = data.worksheet || '제출';
    var tabName = tabFor_(ss, ws);                 // ⭐ v4: 학습지별 탭 · v5: 모르는 이름은 '확인 필요'
    var tab = ss.getSheetByName(tabName);
    if (!tab) {
      tab = ss.insertSheet(tabName);
      tab.appendRow(['시각', '학습지', '반', '번호', '이름', '빈칸', 'OX', '총점', '답(JSON)']);
    } else if (tab.getLastRow() === 0 || String(tab.getRange(1, 1).getValue()) !== '시각') {
      // ⚠️ 2026-08-24 버그 픽스: 탭이 '이미 존재'하지만 헤더가 없는 경우
      // (예: 빈 탭이 사전에 만들어져 있던 경우) — 예전엔 header 생성 자체를 건너뛰어
      // act-N 동적 컬럼이 헤더 없는 시트의 2번째 열부터 붙으면서 헤더-데이터가
      // 완전히 어긋났다(역사① 3-2-5 사고). 헤더가 없거나 첫 칸이 '시각'이 아니면
      // 무조건 맨 위에 표준 헤더 행을 삽입한다.
      tab.insertRowBefore(1);
      tab.getRange(1, 1, 1, 9).setValues([['시각', '학습지', '반', '번호', '이름', '빈칸', 'OX', '총점', '답(JSON)']]);
    }

    var ts = new Date();
    var cls = String(data.studentClass || '');
    var num = String(data.studentNumber || '');
    var answers = data.answers || {};
    var answersJson = JSON.stringify(answers);

    // act-N 키 추출·번호 순 정렬
    var actEntries = tabName === UNKNOWN_TAB_ ? [] : Object.keys(answers)
      .filter(function (k) { return /^act-\d+$/.test(k); })
      .sort(function (a, b) { return parseInt(a.split('-')[1]) - parseInt(b.split('-')[1]); });

    // header 읽기 + 새 act-N 컬럼을 *답(JSON) 뒤*에 동적 추가 (탭별)
    var headers = tab.getRange(1, 1, 1, tab.getLastColumn()).getValues()[0];
    actEntries.forEach(function (k) {
      if (headers.indexOf(k) === -1) {
        tab.getRange(1, headers.length + 1).setValue(k);
        headers.push(k);
      }
    });

    // row: 9 기본 컬럼 + headers[9..]의 act-N 값
    var baseRow = [ts, ws, cls, num, data.studentName || '',
                   data.blankScore, data.oxScore, data.totalScore, answersJson];
    var actRow = headers.slice(9).map(function (h) { return answers[h] || ''; });
    tab.appendRow(baseRow.concat(actRow).map(function (v) { return v === ts ? v : literal_(v); }));

    return ContentService.createTextOutput(JSON.stringify({ok: true, tab: tabName}))
      .setMimeType(ContentService.MimeType.JSON);
    } finally {
      lock.releaseLock();
    }

  } catch (err) {
    return ContentService.createTextOutput(JSON.stringify({ok: false, error: err.toString()}))
      .setMimeType(ContentService.MimeType.JSON);
  }
}

function doGet(e) {
  return ContentService.createTextOutput(JSON.stringify({ok: true, msg: '학습지 제출 서버 v5 정상 (학습지별 탭)'}))
    .setMimeType(ContentService.MimeType.JSON);
}