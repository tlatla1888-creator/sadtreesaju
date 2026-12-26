/* newyear2027.js — 「2027 정미년 신년운세」 만세력 풀이 문장과 화면
 *
 * 이 파일은 AI를 부르지 않습니다. manseryeok.js 가 계산한 값(2027 세운·월운·길일)을
 * 받아(§ window.NewYear2027Raw — index.html의 모듈 스크립트가 채웁니다) 쉬운 해요체 문장과
 * 화면 조각으로 바꿔 줍니다. 그래서 방문자가 늘어도 무료 AI 한도를 쓰지 않습니다.
 * AI 심층 풀이는 화면단의 버튼을 눌렀을 때만 따로 부릅니다.
 *
 * window.NY2027 = {
 *   build(raw)        -> model   (계산값 → 문장 모델)
 *   panelHTML(model)  -> string  (첫 화면의 2027 칸 안쪽)
 *   summaryHTML(model)-> string  (결과 화면 맨 위 요약)
 *   payload(model)    -> object  (api/saju 로 보낼 2027 계산값)
 * }
 */
(function () {
  'use strict';

  var EL_KO = ['목', '화', '토', '금', '수'];
  var EL_PLAIN = { 목: '나무', 화: '불', 토: '흙', 금: '쇠', 수: '물' };
  var EL_TIP = {
    목: '아침 산책과 창가의 화분처럼 자라나는 것을 곁에 두며 하루를 천천히 시작해 보세요',
    화: '햇볕을 쬐고 좋아하는 사람과 웃으며 이야기하는 시간을 하루에 한 번 두세요',
    토: '끼니 시간을 일정하게 두고 흙길을 천천히 걷는 것이 가장 좋은 생활 리듬이에요',
    금: '서류와 지출을 정리하고, 미뤄 둔 결정 하나를 매듭지어 보세요',
    수: '물을 자주 마시고 밤은 일찍 눕는 것이 그해의 힘을 지켜 줘요',
  };
  /* v90 — 장기·증상 이름 대신 오행 컨디션의 결로 안내한다 */
  var EL_BODY = {
    목: '성장·시작의 기운',
    화: '열정·표현의 기운',
    토: '안정·중심의 기운',
    금: '결단·정리의 기운',
    수: '지혜·휴식의 기운',
  };
  var FIT_PHRASE = {
    '아주 좋아요': '흐름이 아주 좋은 달',
    '좋아요': '흐름이 좋은 달',
    '무난해요': '무난한 달',
    '살짝 조심': '살짝 조심할 달',
    '조심하세요': '조심할 달',
  };

  /* v74 — 초대장 카드·절단선이 쓰는 주소. 새 주소를 지어내지 않고 앱의 기존 주소를 그대로 쓴다. */
  var NY_SITE_URL = 'https://sadtreesaju.vercel.app';          /* index.html SITE_URL · og:url */
  var NY_DONATE_URL = 'https://litt.ly/sadtree/sale/DwG7WiV';  /* index.html #donateBtn(후원하기 · 복채 1,000원 단독 상품) */
  var NY_LITTLY_URL = 'https://litt.ly/sadtree';               /* saju.html 「사주·상담 안내 페이지 보기」 리틀리 */

  /* v76 — 절기월 안내 · 면책 한 줄 · 연초 ‘올해’ 분기용 문구 */
  var NY_TERM_NOTE = '※ 사주의 달은 절기 기준입니다(예: 2월 = 2/4~3/5)';
  var NY_MEDICAL_NOTE = '건강·재물 풀이는 참고용이며, 의료·투자·법률 판단을 대신하지 않습니다.';

  /* 한국 시간 기준 연도 — 2027-01-01 00:00 KST부터 2027 정미년이 ‘내년’이 아니라 ‘올해’가 된다. */
  function kstYearOf(ms) {
    var t = (typeof ms === 'number' && ms > 0) ? ms : Date.now();
    return new Date(t + 9 * 3600000).getUTCFullYear();
  }
  function nyIsThisYear(ms) { return kstYearOf(ms) >= 2027; }
  function nyBannerHot(ms) { return nyIsThisYear(ms) ? '올해 인기' : '연말 인기'; }
  function nyBannerSub(ms) {
    return '내 사주로 보는 ' + (nyIsThisYear(ms) ? '올해' : '내년') + ' 총운·좋은 달·길일 한눈에';
  }

  /* v73 — 2027 한 장 요약 성적표 · 승부 2달 · 귀인일 · 현실 4대 체크용 표기.
     모두 만세력 계산값(십성·오행·합충·용신·월운 기간·길일)만으로 만든다. */
  var EL_COLOR = { 목: '푸른색·초록', 화: '붉은색·주황', 토: '노란색·갈색', 금: '흰색·은색', 수: '검정·짙은 남색' };
  var EL_DIR = { 목: '동쪽', 화: '남쪽', 토: '집 안·중앙', 금: '서쪽', 수: '북쪽' };
  var EL_HABIT_SHORT = {
    목: '아침 산책과 푸른 잎 채소',
    화: '햇볕과 따뜻한 차, 웃으며 이야기하기',
    토: '끼니를 거르지 않고 흙길 걷기',
    금: '서류와 지출을 정리해 매듭짓기',
    수: '물을 자주 마시고 일찍 눕기',
  };
  var GOD_SHORT = {
    비견: '내 힘', 겁재: '경쟁·지출', 식신: '베풀며 편안함', 상관: '말·재주',
    편재: '큰 돈의 흐름', 정재: '성실한 수입', 편관: '책임', 정관: '질서·이름',
    편인: '배움·문서', 정인: '배움·도움',
  };
  var GOD_ACTION = {
    비견: '미뤄 둔 내 일을 직접 꺼내 보세요',
    겁재: '돈 거래·동업은 조건을 먼저 적어 두세요',
    식신: '먹고 나누는 자리·새로운 시도를 꺼내 보세요',
    상관: '말·글·홍보로 풀어 보되 윗사람과의 언쟁은 피하세요',
    편재: '영업·견적·소개 이야기를 꺼내 보세요',
    정재: '수입·거래·장부를 챙겨 보세요',
    편관: '책임이 실리는 달이니 무리한 추진보다 확인 위주로 가세요',
    정관: '공적인 일·서류·면접을 잡아 보세요',
    편인: '혼자 정리하고 공부하기 좋아요',
    정인: '부탁·상담·서류 제출을 이 달에 몰아 보세요',
  };

  var STEM_PRED = {
    비견: '내 힘으로 밀고 나가는 달이에요',
    겁재: '경쟁과 지출이 따라붙는 달이에요',
    식신: '먹이고 베풀며 편안해지는 달이에요',
    상관: '말과 재주가 앞서 나가는 달이에요',
    편재: '크게 벌고 크게 쓰는 달이에요',
    정재: '성실하게 모으는 달이에요',
    편관: '책임과 압박이 실리는 달이에요',
    정관: '질서와 이름을 얻는 달이에요',
    편인: '혼자 깊어지고 생각이 많은 달이에요',
    정인: '배움과 도움을 받는 달이에요',
  };
  var BRANCH_PRED = {
    비견: '내 자리를 지키는 힘이 생겨요',
    겁재: '사람 사이에서 힘을 견주게 돼요',
    식신: '살림이 넉넉해지고 입이 즐거워져요',
    상관: '하고 싶은 말이 앞서게 돼요',
    편재: '돈이 크게 도는 자리가 생겨요',
    정재: '살림이 단단해져요',
    편관: '책임이 무거워져요',
    정관: '질서가 잡히고 이름이 붙어요',
    편인: '생각이 깊어지고 혼자 있는 시간이 늘어요',
    정인: '도움과 배움이 붙어요',
  };
  var STEM_KW = {
    비견: '내 힘으로 세우는 해',
    겁재: '경쟁과 지출을 가르는 해',
    식신: '먹이고 나누며 편해지는 해',
    상관: '말과 재주가 트이는 해',
    편재: '크게 벌고 크게 쓰는 해',
    정재: '성실하게 모으는 해',
    편관: '책임이 실리는 해',
    정관: '이름과 자리를 얻는 해',
    편인: '혼자 깊어지는 해',
    정인: '배움과 도움을 받는 해',
  };
  var BRANCH_KW = {
    비견: '내 자리를 지키는 뿌리',
    겁재: '사람 사이 힘을 견주는 자리',
    식신: '생활이 넉넉해지는 자리',
    상관: '표현이 앞서는 자리',
    편재: '돈이 도는 자리',
    정재: '살림이 단단해지는 자리',
    편관: '책임이 무거워지는 자리',
    정관: '질서가 잡히는 자리',
    편인: '생각이 깊어지는 자리',
    정인: '도움과 배움이 붙는 자리',
  };

  var WEEK = ['일', '월', '화', '수', '목', '금', '토'];

  function esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  /* 받침에 맞춰 조사를 고른다 — '흙이' / '쇠가' */
  function josa(word, withBatchim, withoutBatchim) {
    var s = String(word || '');
    var ch = s.charAt(s.length - 1);
    var code = ch.charCodeAt(0) - 0xac00;
    if (code < 0 || code > 11171) return withoutBatchim;
    return (code % 28 === 0) ? withoutBatchim : withBatchim;
  }

  function elFit(el, yongsin, gisin) {
    if (!el) return 0;
    if ((yongsin || []).indexOf(el) >= 0) return 0.8;
    if ((gisin || []).indexOf(el) >= 0) return -0.8;
    return 0;
  }

  function fitLabel(fit) {
    if (fit >= 2.0) return '아주 좋아요';
    if (fit >= 1.0) return '좋아요';
    if (fit > -1.0) return '무난해요';
    if (fit > -2.0) return '살짝 조심';
    return '조심하세요';
  }

  function fitTone(fit) {
    if (fit >= 1.0) return 'good';
    if (fit <= -1.0) return 'bad';
    return 'mid';
  }

  function halfVerdict(sum) {
    if (sum >= 4) return '흐름이 좋아요';
    if (sum >= 1) return '무난히 흘러가요';
    if (sum > -1) return '잠잠하게 지나가요';
    if (sum > -4) return '조금 무거워요';
    return '속도를 늦춰야 해요';
  }

  function relPlain(notes, unit) {
    var list = notes || [], out = [], i, t;
    var u = (unit === '해') ? '해' : '달';
    for (i = 0; i < list.length; i++) {
      t = String((list[i] && list[i].text) || list[i] || '');
      if (t.indexOf('육합') >= 0) out.push(u === '해' ? '태어난 자리와 잘 맞물리는 해예요' : '태어난 자리와 잘 맞물리는 달이에요');
      else if (t.indexOf('반합') >= 0) out.push(u === '해' ? '기운이 모여 도움이 붙는 해예요' : '기운이 모여 도움이 붙는 달이에요');
      else if (t.indexOf('충') >= 0) out.push(u === '해' ? '태어난 자리와 부딪히는 해라 큰일은 미루는 게 좋아요' : '부딪히는 자리가 있어 큰일은 미루는 게 좋아요');
      else if (t.indexOf('형') >= 0) out.push(u === '해' ? '말과 서류에서 다툼이 나기 쉬운 해예요' : '말실수와 다툼이 나기 쉬운 달이에요');
      else if (t.indexOf('파') >= 0) out.push(u === '해' ? '약속이 어긋나기 쉬운 해예요' : '약속이 어긋나기 쉬운 달이에요');
      else if (t.indexOf('해') >= 0) out.push(u === '해' ? '구설이 돌기 쉬운 해예요' : '뒤에서 말이 돌기 쉬운 달이에요');
    }
    return out.length ? out[0] + '.' : '';
  }

  function seunRelationLine(sewun) {
    var notes = sewun.relations || [], i, t, text = '';
    /* 여러 자리가 걸려도 한 해를 읽는 데 가장 중요한 한 가지만 고른다 —
       부딪히는 자리를 먼저, 이어 주는 자리를 그다음에 본다. */
    var order = ['충', '형', '파', '해', '육합', '반합'];
    for (var k = 0; k < order.length && !text; k++) {
      for (i = 0; i < notes.length; i++) {
        t = String((notes[i] && notes[i].text) || '');
        if (t.indexOf(order[k]) < 0) continue;
        if (order[k] === '충') text = '태어난 자리와 부딪히는 해예요';
        else if (order[k] === '형') text = '말과 서류에서 다툼이 나기 쉬운 해예요';
        else if (order[k] === '파') text = '약속이 어긋나기 쉬운 해예요';
        else if (order[k] === '해') text = '구설이 돌기 쉬운 해예요';
        else if (order[k] === '육합') text = '태어난 자리와 손을 잡는 해예요';
        else text = '태어난 자리와 기운이 모이는 해예요';
        break;
      }
    }
    return text || '내 사주와 크게 부딪히는 자리는 없어요';
  }

  function weekdayOf(d) {
    try {
      return WEEK[new Date(Date.UTC(d.year, d.month - 1, d.day)).getUTCDay()];
    } catch (e) { return ''; }
  }

  /* 그날의 계산 근거에서 한 줄을 골라 짧게 쓴다 — '천을귀인(天乙貴人)이 드는 날 — 막힌 일이 풀리고…' → '막힌 일이 풀리고 도와주는 사람이 나타나요' */
  function reasonShort(reasons, kinds) {
    var list = reasons || [], i, k, text;
    for (k = 0; k < kinds.length; k++) {
      for (i = 0; i < list.length; i++) {
        text = String(list[i] || '');
        if (text.indexOf(kinds[k]) < 0) continue;
        var dash = text.indexOf('—');
        var tail = dash >= 0 ? text.slice(dash + 1).trim() : text.trim();
        return plainEnd(tail);
      }
    }
    return '';
  }

  /* 만세력 계산 문장(…습니다)을 화면 말투(…해요)로 바꾼다 */
  var END_FIX = [
    [/나타납니다\.?$/, '나타나요'],
    [/풀립니다\.?$/, '풀려요'],
    [/붙습니다\.?$/, '붙어요'],
    [/좋습니다\.?$/, '좋아요'],
    [/쉽습니다\.?$/, '쉬워요'],
    [/날입니다\.?$/, '날이에요'],
    [/됩니다\.?$/, '돼요'],
    [/입니다\.?$/, '이에요'],
  ];
  function plainEnd(text) {
    var out = String(text || '').trim(), i;
    for (i = 0; i < END_FIX.length; i++) {
      if (END_FIX[i][0].test(out)) { out = out.replace(END_FIX[i][0], END_FIX[i][1]); break; }
    }
    return out;
  }

  function dayText(day) {
    var d = (day && day.date) || {};
    if (!d.month || !d.day) return '';
    var w = weekdayOf(d);
    return d.month + '월 ' + d.day + '일' + (w ? '(' + w + ')' : '');
  }

  /* 좋은 날·조심할 날을 한 해에 고르게 건진다 — 비슷한 때에 몰리지 않게,
     같은 간지의 날만 되풀이되지 않게. 자리가 모자라면 간격을 차춬 줄여 채운다.
     mustMonths를 주면 그 달(가장 좋은 달)에서 좋은 날을 먼저 한 날씩 건져,
     ‘가장 좋은 달인데 좋은 날은 하나도 없다’는 어긋남을 막는다. */
  function spreadPick(list, days, mustMonths) {
    var out = [], used = {}, gaps = [21, 14, 7, 0], gi, i, mi, d, ok, j, stamp, g;
    for (mi = 0; mi < (mustMonths || []).length && out.length < days; mi++) {
      for (i = 0; i < list.length; i++) {
        if (list[i]._used) continue;
        d = list[i].date || {};
        if (d.month !== mustMonths[mi]) continue;
        stamp = Date.UTC(d.year, d.month - 1, d.day) / 86400000;
        g = list[i].ganjiKo || '';
        list[i]._used = true;
        if (g) used[g] = (used[g] || 0) + 1;
        list[i]._stamp = stamp;
        out.push(list[i]);
        break;
      }
    }
    for (gi = 0; gi < gaps.length && out.length < days; gi++) {
      for (i = 0; i < list.length && out.length < days; i++) {
        if (list[i]._used) continue;
        d = list[i].date || {};
        stamp = Date.UTC(d.year, d.month - 1, d.day) / 86400000;
        g = list[i].ganjiKo || '';
        if (g && (used[g] || 0) >= 2 && gi < gaps.length - 1) continue;
        ok = true;
        for (j = 0; j < out.length; j++) {
          if (Math.abs(stamp - out[j]._stamp) < gaps[gi]) { ok = false; break; }
        }
        if (!ok) continue;
        list[i]._used = true;
        if (g) used[g] = (used[g] || 0) + 1;
        list[i]._stamp = stamp;
        out.push(list[i]);
      }
    }
    return out;
  }

  /* ---------------- v73 요약(성적표·2달·귀인일·4대 체크·함정/팁) ---------------- */

  function relTextOf(list) {
    var out = [], i, t;
    for (i = 0; i < (list || []).length; i++) {
      t = (list[i] && list[i].text) ? list[i].text : String(list[i] || '');
      if (t) out.push(t);
    }
    return out.join(' · ');
  }

  function relWeightOf(list) {
    var sum = 0, i;
    for (i = 0; i < (list || []).length; i++) {
      if (list[i] && typeof list[i].weight === 'number') sum += list[i].weight;
    }
    return sum;
  }

  function dot(t) {
    var s = String(t == null ? '' : t).trim();
    if (!s) return '';
    return /[.!?]$/.test(s) ? s : s + '.';
  }

  function signalOf(score) {
    if (score >= 1.5) return { key: 'green', icon: '🟢', label: '좋음' };
    if (score <= -1.5) return { key: 'red', icon: '🔴', label: '조심' };
    return { key: 'yellow', icon: '🟡', label: '무난' };
  }

  /* 신호등 4칸 + 궁합 한 줄 — 십성(세운 천간·지지) · 오행(용신/기신) · 합충 · 월운 흐름만으로 점수를 낸다.
     단정형 예언이 아니라 '무엇을 먼저 하면 좋은지' 행동 문장으로만 쓴다. */
  function scorecardOf(c) {
    var s = c.sewun || {};
    var gods = [s.stemTenGod || '', s.branchTenGod || ''];
    function has(g) { return gods.indexOf(g) >= 0; }
    var groups = {
      bi: has('비견') || has('겁재'),
      sik: has('식신') || has('상관'),
      jae: has('정재') || has('편재'),
      gwan: has('정관') || has('편관'),
      in: has('정인') || has('편인'),
    };
    var relTxt = relTextOf(s.relations);
    var relW = relWeightOf(s.relations);
    var hasHyung = relTxt.indexOf('형') >= 0;
    var hasChung = relTxt.indexOf('충') >= 0;
    var hasPaHae = relTxt.indexOf('파') >= 0 || relTxt.indexOf('해') >= 0;
    var badRel = hasHyung || hasChung || hasPaHae;
    var goodRel = relTxt.indexOf('육합') >= 0 || relTxt.indexOf('반합') >= 0;
    var yong = c.yongsin || [], gisin = c.gisin || [];
    var stemEl = s.stemElement || '', branchEl = s.branchElement || '';
    var els = [stemEl, branchEl];
    var yongHit = 0, gisinHit = 0, yongEl = '', gisinEl = '', i, e;
    for (i = 0; i < els.length; i++) {
      e = els[i];
      if (e && yong.indexOf(e) >= 0) { yongHit++; if (!yongEl) yongEl = e; }
      if (e && gisin.indexOf(e) >= 0) { gisinHit++; if (!gisinEl) gisinEl = e; }
    }
    var bestNames = c.best.map(function (b) { return b.month + '월'; }).join('·');
    var cautionNames = c.caution.map(function (x) { return x.month + '월'; }).join('·');
    var rowBy = {}, j, cr, br;
    for (j = 0; j < c.rows.length; j++) rowBy[c.rows[j].month] = c.rows[j];
    var monthBadRel = 0;
    for (j = 0; j < c.caution.length; j++) {
      cr = rowBy[c.caution[j].month];
      if (cr && /충|형|파|해/.test(relTextOf(cr.relations))) monthBadRel++;
    }

    /* 재물 — 재성·겁재·상관 + 용신/기신 + 합충 */
    var money = 0;
    if (groups.jae) money += 2.5;
    if (has('겁재')) money -= 2;
    if (has('상관')) money -= 0.5;
    money += yongHit * 0.7 - gisinHit * 0.7;
    if (badRel) money -= 1;
    if (goodRel) money += 0.5;

    /* 건강 — 기신 오행이 들어오는지 · 용신이 받쳐 주는지 · 조심할 달에 충형이 있는지 */
    var health = 0;
    health += yongHit * 0.8 - gisinHit * 1.5;
    if (badRel) health -= 0.5;
    if (goodRel) health += 0.5;
    if (c.isBenmyeong) health -= 0.5;
    if (monthBadRel > 0) health -= 1.0;

    /* 가족 — 세운 지지 합충 가중치 + 인성(조언) · 비겁(견줌) */
    var family = 0;
    family += relW * 1.5;
    if (groups.in) family += 1;
    if (has('비견') || has('겁재')) family -= 1;
    if (has('정관')) family += 0.5;
    if (monthBadRel > 0) family -= 0.5;
    if (c.best.length) family += 0.5;

    /* 일(문서) — 관성·인성·식상 + 형충(말·서류 다툼) + 용신/기신 */
    var work = 0;
    if (has('정관')) work += 2;
    if (has('편관')) work += 0.5;
    if (groups.in) work += 1.5;
    if (groups.sik) work += 1;
    if (hasHyung) work -= 1.5;
    if (hasChung) work -= 1;
    if (hasPaHae) work -= 0.5;
    work += yongHit * 0.5 - gisinHit * 0.5;
    if (monthBadRel > 0) work -= 0.5;

    var moneySig = signalOf(money), healthSig = signalOf(health);
    var familySig = signalOf(family), workSig = signalOf(work);
    var gisinBody = gisinEl ? EL_BODY[gisinEl] : '';
    var bodyMain = EL_BODY[stemEl] || EL_BODY[branchEl] || '몸';

    var moneyC;
    if (moneySig.key === 'green') moneyC = bestNames + '에 수입·견적을 꺼내고,' + (cautionNames ? ' ' + cautionNames + ' 큰 지출은 한 번 더 확인하세요' : ' 들어온 돈은 장부에 남기세요');
    else if (moneySig.key === 'red') moneyC = '지출·보증이 새기 쉬워요.' + (cautionNames ? ' ' + cautionNames : '') + ' 큰돈 거래는 한 달 두고 서면으로 남기세요';
    else moneyC = (groups.jae ? bestNames + '에 수입·견적을 꺼내되 ' : '새 수입보다 새는 돈부터. ') + (cautionNames ? cautionNames + ' 큰 지출·보증은 한 번 더 확인하세요' : '큰 지출·보증은 한 번 더 확인하세요');

    var healthC;
    var focusBody = gisinBody || bodyMain;
    if (healthSig.key === 'red') healthC = focusBody + '부터. 상반기 검진과 과로 줄이기를 미루지 마세요';
    else if (healthSig.key === 'green') healthC = '몸이 크게 흔들리는 자리는 적어요. 잠·식사 챙기고 상반기 검진 한 번';
    else healthC = focusBody + ' 쪽을 살펴보세요. 밤잠·식사를 규칙으로, 상반기 검진 한 번';

    var familyC;
    var familyLead = groups.in ? '조언해 주는 사람이 붙어요. ' : (goodRel ? '사람 사이가 부드럽게 풀려요. ' : '');
    if (familySig.key === 'green') familyC = familyLead + bestNames + '에 먼저 연락하고 안부를 나눠 보세요';
    else if (familySig.key === 'red') familyC = '부딪히는 자리가 있어요.' + (cautionNames ? ' ' + cautionNames + '에는' : '') + ' 다툼을 미루고 서운함을 말로 확인하세요';
    else familyC = '말과 약속이 어긋나기 쉬워요.' + (cautionNames ? ' ' + cautionNames + '에는' : '') + ' 말을 아끼고 구두 약속은 문자로 남기세요';

    var workC;
    if (workSig.key === 'green') workC = ((groups.gwan || groups.in) ? '책임과 배움이 함께 와요. ' : '') + bestNames + '에 서류·상담·공식 일을 몰아 보세요';
    else if (workSig.key === 'red') workC = (hasHyung ? '말·서류에서 다툼이 나기 쉬워요. ' : '서류·일에서 막히는 자리가 있어요. ') + (cautionNames ? cautionNames + '에는' : '') + ' 구두 약속 대신 서면으로 남기세요';
    else workC = (hasHyung ? '말·서류 다툼이 나기 쉬워요. ' : '새 일보다 정리·확인이 먼저예요. ') + (cautionNames ? cautionNames + '에는' : '') + ' 서두른 서명을 피하고 서류를 한 번 더 읽으세요';

    var items = [
      { domain: 'money', key: '재물', icon: moneySig.icon, signal: moneySig.key, label: moneySig.label, score: Math.round(money * 10) / 10, comment: moneyC },
      { domain: 'health', key: '건강', icon: healthSig.icon, signal: healthSig.key, label: healthSig.label, score: Math.round(health * 10) / 10, comment: healthC },
      { domain: 'family', key: '가족', icon: familySig.icon, signal: familySig.key, label: familySig.label, score: Math.round(family * 10) / 10, comment: familyC },
      { domain: 'work', key: '일(문서)', icon: workSig.icon, signal: workSig.key, label: workSig.label, score: Math.round(work * 10) / 10, comment: workC },
    ];

    /* 궁합 한 줄 — 일간 기준 정미년 십성 · 합충 · 본명년/복음(계산된 값만) */
    var fitChips = [];
    if (c.dayMaster) fitChips.push('일간 ' + c.dayMaster + (c.dayMasterElement ? '(' + c.dayMasterElement + ')' : ''));
    if (s.stemTenGod) fitChips.push((s.stemChar || '丁') + ' ' + s.stemTenGod);
    if (s.branchTenGod) fitChips.push((s.branchChar || '未') + ' ' + s.branchTenGod);
    for (j = 0; j < (s.relations || []).length; j++) {
      var rt = String((s.relations[j] && s.relations[j].text) || '');
      if (rt) fitChips.push(rt.replace(/^.*와\s*/, ''));
    }
    if (c.isBenmyeong) fitChips.push('본명년(회갑)');
    else if (c.isBogeum) fitChips.push('일주 복음');

    var stemGodTxt = s.stemTenGod ? s.stemTenGod + (GOD_SHORT[s.stemTenGod] ? '(' + GOD_SHORT[s.stemTenGod] + ')' : '') + josa(s.stemTenGod, '이', '가') : '';
    var branchGodTxt = s.branchTenGod ? s.branchTenGod + (GOD_SHORT[s.branchTenGod] ? '(' + GOD_SHORT[s.branchTenGod] + ')' : '') + josa(s.branchTenGod, '이', '가') : '';
    var gs = [];
    if (stemGodTxt) gs.push('위로 ' + stemGodTxt);
    if (branchGodTxt) gs.push('아래로 ' + branchGodTxt);
    var line1 = '정미년 丁未는 ' + (gs.length ? gs.join(', ') + ' 들어오는 해예요.' : '들어오는 해예요.');
    if (c.dayMaster) line1 = '일간 ' + c.dayMaster + (c.dayMasterElement ? '(' + c.dayMasterElement + ')' : '') + '에게 ' + line1;

    var whyParts = [];
    if (stemEl && gisin.indexOf(stemEl) >= 0) whyParts.push('위의 ' + EL_PLAIN[stemEl] + '(' + stemEl + ') 기운은 조심할 기운이라 서두르지 말고');
    else if (stemEl && yong.indexOf(stemEl) >= 0) whyParts.push('위의 ' + EL_PLAIN[stemEl] + '(' + stemEl + ') 기운이 힘을 보태 주고');
    if (branchEl && yong.indexOf(branchEl) >= 0) whyParts.push('아래의 ' + EL_PLAIN[branchEl] + '(' + branchEl + ') 기운이 바닥을 받쳐 줘요');
    else if (branchEl && gisin.indexOf(branchEl) >= 0) whyParts.push('아래의 ' + EL_PLAIN[branchEl] + '(' + branchEl + ') 기운은 조심해서 써야 해요');
    var why1 = whyParts.length ? dot(whyParts.join(', ')) : '';
    var tails = [];
    if (c.isBenmyeong) tails.push('태어난 해와 같은 간지가 60년 만에 돌아온 본명년이에요');
    else if (c.isBogeum) tails.push('태어난 날과 같은 간지가 돌아오는 복음의 해예요');
    if (relTxt) tails.push(c.relationLine || seunRelationLine(s));
    var line2 = [why1].concat(tails.map(dot)).filter(Boolean).join(' ');

    return {
      keywords: [],
      items: items,
      fit: { title: '내 사주 × 2027 정미년(丁未) 궁합', chips: fitChips, line1: line1, line2: line2 },
    };
  }

  function rangeOf(row) {
    var p = row && row.period;
    if (!p || !p.from || !p.to) return '';
    return p.from.month + '월 ' + p.from.day + '일~' + p.to.month + '월 ' + p.to.day + '일';
  }

  function whyTail(why) {
    var t = String(why || '').trim();
    var i = t.indexOf('. ');
    t = i >= 0 ? t.slice(i + 2) : t;
    var j = t.indexOf('. ');
    if (j >= 0) t = t.slice(0, j + 1);
    return dot(t);
  }

  /* 승부 걸 2달(유리) / 몸 사릴 2달(조심) — 만세력 월운 기간·이유에서 그대로 만든다 */
  function twoMonthsOf(rows, best, caution) {
    var by = {}, i;
    for (i = 0; i < rows.length; i++) by[rows[i].month] = rows[i];
    function make(list, kind) {
      var out = [], k, row, action;
      for (k = 0; k < list.length; k++) {
        row = by[list[k].month];
        if (!row) continue;
        if (kind === 'win') {
          action = GOD_ACTION[row.stemTenGod] || GOD_ACTION[row.branchTenGod] || '미뤄 둔 일을 꺼내 보세요';
        } else {
          action = '새 계약·큰 지출·이사는 이 달을 피하세요';
        }
        out.push({
          month: row.month, pillar: row.pillar, range: rangeOf(row),
          fitLabel: row.fitLabel, tone: row.tone,
          why: whyTail(list[k].why || row.note), action: action,
        });
      }
      return out;
    }
    return { win: make(best, 'win'), rest: make(caution, 'rest') };
  }

  function goodHint(why) {
    var tokens = String(why || '').split(' · '), got = [], i, t;
    for (i = 0; i < tokens.length; i++) {
      t = tokens[i];
      if (!t) continue;
      if (t === '귀인일' || t === '문창일') continue;
      if (/일$/.test(t) && t.length <= 4) continue;   /* 갑인일 같은 간지 이름 */
      got.push(t);
    }
    return got.slice(0, 2).join(' · ') || '부탁·상담·중요한 약속';
  }

  /* 귀인일 — goodDays(계산된 좋은 날)에서 천을귀인·문창성 날을 고르게 2~4개 */
  function guiinOf(goodDays) {
    var list = goodDays || [], pool = [], i, why, tag, d;
    for (i = 0; i < list.length; i++) {
      why = String(list[i].why || '');
      tag = why.indexOf('귀인일') >= 0 ? '귀인일' : (why.indexOf('문창일') >= 0 ? '문창일' : '');
      if (!tag) continue;
      pool.push({ text: list[i].text, tag: tag, hint: goodHint(why) });
    }
    if (!pool.length) {
      for (i = 0; i < list.length; i++) {
        pool.push({ text: list[i].text, tag: '좋은 날', hint: goodHint(list[i].why) });
      }
    }
    if (pool.length <= 4) return pool;
    var n = pool.length;
    var idx = [0, Math.round((n - 1) / 3), Math.round(2 * (n - 1) / 3), n - 1];
    var out = [], seen = {};
    for (i = 0; i < idx.length; i++) {
      d = pool[idx[i]];
      if (!d || seen[idx[i]]) continue;
      seen[idx[i]] = 1;
      out.push(d);
    }
    return out;
  }

  /* 5060 현실 4대 체크 — 돈·문서 / 건강 / 가족·관계 / 새 일·이사 */
  function checksOf(c) {
    var s = c.sewun || {};
    var gods = [s.stemTenGod || '', s.branchTenGod || ''];
    function has(g) { return gods.indexOf(g) >= 0; }
    var yong = c.yongsin || [], gisin = c.gisin || [];
    var els = [s.stemElement || '', s.branchElement || ''];
    var gisinEl = '', yongEl = '', i;
    for (i = 0; i < els.length; i++) {
      if (!gisinEl && els[i] && gisin.indexOf(els[i]) >= 0) gisinEl = els[i];
      if (!yongEl && els[i] && yong.indexOf(els[i]) >= 0) yongEl = els[i];
    }
    var bestNames = c.best.map(function (b) { return b.month + '월'; }).join('·');
    var cautionNames = c.caution.map(function (x) { return x.month + '월'; }).join('·');
    var good = bestNames ? bestNames + '에' : '흐름 좋은 달에';
    var care = cautionNames ? cautionNames + '에' : '조심할 달에';
    var relTxt = relTextOf(s.relations);
    var hasJae = has('정재') || has('편재');
    var gisinBody = gisinEl ? EL_BODY[gisinEl] : '';

    var docLine = (hasJae ? '돈이 움직이는 자리가 세운에 들어와요. ' : '새로 크게 벌이기보다 나가는 돈을 막는 해예요. ')
      + '수입·견적은 ' + good + ' 꺼내고, 큰 지출·보증은 ' + care + ' 미루세요. '
      + (/형|충/.test(relTxt) ? '계약서는 서명 전에 한 번 더 읽고 문자로 남기세요.' : '계약서는 서명 전에 한 번 더 읽으세요.');

    var healthLine = (gisinBody ? gisinBody + '이 조심할 기운이에요. ' : '')
      + '상반기 검진을 잡고 밤잠·끼니를 규칙적으로 챙기세요.'
      + (yongEl ? ' 힘은 ' + EL_HABIT_SHORT[yongEl] + '에서 보태요.' : '');

    var famLine = (has('정인') || has('편인') ? '조언을 주는 사람이 붙어요. ' : '')
      + good + ' 먼저 연락하고 마음을 나누기 좋아요. '
      + care + ' 말을 아끼고 서운함을 미루지 마세요.';

    var newLine = '새 계약·이사·먼 길은 ' + good + ' 잡고, ' + care + ' 미루세요. '
      + (c.isBenmyeong ? '회갑 해라 크게 벌이기보다 지나온 삶을 돌아보고 새로 세우는 쪽이 좋아요.'
        : (c.isBogeum ? '태어난 날과 같은 간지가 돌아오니 그날의 마음가짐을 돌아보며 시작하세요.'
          : '큰일 날짜는 위 흐름 좋은 달 안에서 고르세요.'));

    return [
      { k: '돈·문서', t: docLine },
      { k: '건강', t: healthLine },
      { k: '가족·관계', t: famLine },
      { k: '새 일·이사', t: newLine },
    ];
  }

  /* 2027 피할 함정 1개 + 개운 팁(용신 기반 색·방향·습관) */
  function trapTipOf(c) {
    var s = c.sewun || {};
    var gods = [s.stemTenGod || '', s.branchTenGod || ''];
    function has(g) { return gods.indexOf(g) >= 0; }
    var relTxt = relTextOf(s.relations);
    var yong = c.yongsin || [], gisin = c.gisin || [];
    var stemEl = s.stemElement || '', branchEl = s.branchElement || '';
    var gisinEl = '';
    if (stemEl && gisin.indexOf(stemEl) >= 0) gisinEl = stemEl;
    else if (branchEl && gisin.indexOf(branchEl) >= 0) gisinEl = branchEl;

    var trap;
    if (has('겁재')) trap = '보증·동업·큰 지출을 그때 기분 따라 정하는 것';
    else if (has('상관')) trap = '말이 앞서 윗사람·가족과 다투거나 구두로만 약속하는 것';
    else if (/형|충/.test(relTxt)) trap = '구두 약속만 믿고 서류·확인을 미뤄 두는 것';
    else if (gisinEl) trap = EL_PLAIN[gisinEl] + ' 기운이 앞설 때 흥분해서 그 자리에서 바로 결정하는 것';
    else if (c.isBenmyeong) trap = '회갑 해라며 한꺼번에 크게 벌이는 것';
    else trap = '큰 결정을 하루 두고 보지 않고 바로 정하는 것';

    var colors = [], dirs = [], i;
    for (i = 0; i < yong.length; i++) {
      if (EL_COLOR[yong[i]]) colors.push(EL_COLOR[yong[i]]);
      if (EL_DIR[yong[i]]) dirs.push(EL_DIR[yong[i]]);
    }
    var y = yong[0] || '토';
    return {
      trap: trap,
      trapAction: '큰 지출·계약은 하루 두고 서면으로 확인하세요.',
      tip: {
        el: yong.length ? yong.join('·') : '토',
        color: colors.join(', ') || EL_COLOR[y] || '흰색·은색',
        dir: dirs.join(', ') || EL_DIR[y] || '서쪽',
        habit: EL_TIP[y] || '규칙적인 잠과 식사',
      },
    };
  }

  /* ---------------- v74 — 무료 전면 1달씩 · 초대장 문구 · 오프라인 QR ---------------- */

  function shortDomain(key) {
    return String(key || '').replace(/\(문서\)/, '');
  }

  /* 승부 걸 1달(가장 fit이 높은 달) · 몸 사릴 1달(가장 낮은 달) — 만세력 월운 계산값에서 고른다.
     같으면 앞 달이 먼저다(계산 순서 1~12월 그대로). */
  function pickOne(twoMonths, rows) {
    var hi = null, lo = null, i;
    for (i = 0; i < (rows || []).length; i++) {
      if (!hi || rows[i].fit > hi.fit) hi = rows[i];
      if (!lo || rows[i].fit < lo.fit) lo = rows[i];
    }
    function from(list, month) {
      for (var k = 0; k < (list || []).length; k++) if (list[k].month === month) return list[k];
      return (list && list.length) ? list[0] : null;
    }
    return {
      win: from(twoMonths && twoMonths.win, hi ? hi.month : -1),
      rest: from(twoMonths && twoMonths.rest, lo ? lo.month : -1),
      winMonth: hi ? hi.month : 0,
      restMonth: lo ? lo.month : 0,
      winFit: hi ? hi.fit : 0,
      restFit: lo ? lo.fit : 0,
    };
  }

  /* 초대장 문구 — 계산된 값(세운 키워드 + 가장 무거운 신호등)만으로 만든다.
     예) “나는 2027년 [책임이 실리는 해 · 건강 조심] 나왔어요! / 당신의 2027 키워드는?” */
  function inviteOf(report, keywords) {
    var items = (report && report.items) || [];
    var kws = (report && report.keywords && report.keywords.length) ? report.keywords : (keywords || []);
    var kw = String(kws[0] || '한 해를 세우는 해');
    var worst = null, i;
    for (i = 0; i < items.length; i++) {
      if (!worst || items[i].score < worst.score) worst = items[i];
    }
    var tail;
    if (worst && worst.signal === 'red') tail = shortDomain(worst.key) + ' 조심';
    else if (worst && worst.signal === 'yellow') tail = shortDomain(worst.key) + ' 무난';
    else tail = '흐름 좋은 해';
    var tag = kw + ' · ' + tail;
    return {
      keyword: kw,
      warn: tail,
      tag: tag,
      line1: '나는 2027년 [' + tag + '] 나왔어요!',
      line2: '당신의 2027 키워드는?',
      url: NY_SITE_URL,
    };
  }

  /* 초대장 QR 코드 — 외부 CDN·서버 없이 브라우저 안에서 만든다.
     byte 모드 · 오류정정 M · 버전 1~10 자동(29바이트면 버전 3, 29×29 모듈).
     표준 QR(ISO/IEC 18004) 마스크 8종을 모두 재어 가장 읽기 좋은 것을 고른다. */
  var QRCode = (function () {
    var ECC_PER_BLOCK = [0, 10, 16, 26, 18, 24, 16, 18, 22, 22, 26];
    var BLOCK_LENS = [null, [16], [28], [44], [32, 32], [43, 43], [27, 27, 27, 27],
      [31, 31, 31, 31], [38, 38, 39, 39], [36, 36, 36, 37, 37], [43, 43, 43, 43, 44]];
    var ALIGN = [null, [], [6, 18], [6, 22], [6, 26], [6, 30], [6, 34],
      [6, 22, 38], [6, 24, 42], [6, 26, 46], [6, 28, 50]];

    function utf8Bytes(str) {
      var out = [], i, c;
      for (i = 0; i < str.length; i++) {
        c = str.charCodeAt(i);
        if (c < 0x80) out.push(c);
        else if (c < 0x800) { out.push(0xc0 | (c >> 6), 0x80 | (c & 0x3f)); }
        else { out.push(0xe0 | (c >> 12), 0x80 | ((c >> 6) & 0x3f), 0x80 | (c & 0x3f)); }
      }
      return out;
    }
    function gfMul(x, y) {
      var z = 0;
      for (var i = 7; i >= 0; i--) {
        z = (z << 1) ^ ((z >>> 7) * 0x11d);
        z ^= ((y >>> i) & 1) * x;
      }
      return z & 0xff;
    }
    function rsDivisor(degree) {
      var result = [], i, j, root = 1;
      for (i = 0; i < degree; i++) result.push(0);
      result[degree - 1] = 1;
      for (i = 0; i < degree; i++) {
        for (j = 0; j < degree; j++) {
          result[j] = gfMul(result[j], root);
          if (j + 1 < degree) result[j] ^= result[j + 1];
        }
        root = gfMul(root, 2);
      }
      return result;
    }
    function rsRemainder(data, divisor) {
      var out = [], i, j;
      for (i = 0; i < divisor.length; i++) out.push(0);
      for (i = 0; i < data.length; i++) {
        var factor = data[i] ^ out.shift();
        out.push(0);
        for (j = 0; j < divisor.length; j++) out[j] ^= gfMul(divisor[j], factor);
      }
      return out;
    }
    function dataCodewords(bytes, ver) {
      var lens = BLOCK_LENS[ver], ecLen = ECC_PER_BLOCK[ver], i, k;
      var total = 0;
      for (i = 0; i < lens.length; i++) total += lens[i];
      var bits = [];
      function push(val, len) { for (var b = len - 1; b >= 0; b--) bits.push((val >>> b) & 1); }
      push(4, 4);
      push(bytes.length, ver <= 9 ? 8 : 16);
      for (i = 0; i < bytes.length; i++) push(bytes[i], 8);
      var cap = total * 8;
      for (i = 0; i < 4 && bits.length < cap; i++) bits.push(0);
      while (bits.length % 8 !== 0) bits.push(0);
      var pad = [0xec, 0x11], pi = 0;
      while (bits.length < cap) { push(pad[pi], 8); pi ^= 1; }
      var data = [];
      for (i = 0; i < bits.length; i += 8) {
        var v = 0;
        for (k = 0; k < 8; k++) v = (v << 1) | bits[i + k];
        data.push(v);
      }
      var blocks = [], off = 0;
      for (i = 0; i < lens.length; i++) { blocks.push(data.slice(off, off + lens[i])); off += lens[i]; }
      var div = rsDivisor(ecLen);
      var ecs = [];
      for (i = 0; i < blocks.length; i++) ecs.push(rsRemainder(blocks[i], div));
      var out = [], maxLen = 0;
      for (i = 0; i < blocks.length; i++) if (blocks[i].length > maxLen) maxLen = blocks[i].length;
      for (k = 0; k < maxLen; k++) for (i = 0; i < blocks.length; i++) if (k < blocks[i].length) out.push(blocks[i][k]);
      for (k = 0; k < ecLen; k++) for (i = 0; i < blocks.length; i++) out.push(ecs[i][k]);
      return out;
    }
    function maskHit(mask, x, y) {
      switch (mask) {
        case 0: return (x + y) % 2 === 0;
        case 1: return y % 2 === 0;
        case 2: return x % 3 === 0;
        case 3: return (x + y) % 3 === 0;
        case 4: return (Math.floor(x / 3) + Math.floor(y / 2)) % 2 === 0;
        case 5: return (x * y) % 2 + (x * y) % 3 === 0;
        case 6: return ((x * y) % 2 + (x * y) % 3) % 2 === 0;
        default: return ((x + y) % 2 + (x * y) % 3) % 2 === 0;
      }
    }
    function penalty(mod, size) {
      var result = 0, x, y, k;
      var pat1 = [true, false, true, true, true, false, true, false, false, false, false];
      var pat2 = [false, false, false, false, true, false, true, true, true, false, true];
      for (y = 0; y < size; y++) {
        var rc = mod[y][0], rl = 1;
        for (x = 1; x < size; x++) {
          if (mod[y][x] === rc) { rl++; if (rl === 5) result += 3; else if (rl > 5) result += 1; }
          else { rc = mod[y][x]; rl = 1; }
        }
      }
      for (x = 0; x < size; x++) {
        rc = mod[0][x]; rl = 1;
        for (y = 1; y < size; y++) {
          if (mod[y][x] === rc) { rl++; if (rl === 5) result += 3; else if (rl > 5) result += 1; }
          else { rc = mod[y][x]; rl = 1; }
        }
      }
      for (y = 0; y < size - 1; y++) for (x = 0; x < size - 1; x++) {
        var c = mod[y][x];
        if (mod[y][x + 1] === c && mod[y + 1][x] === c && mod[y + 1][x + 1] === c) result += 3;
      }
      for (y = 0; y < size; y++) for (x = 0; x <= size - 11; x++) {
        var ok1 = true, ok2 = true;
        for (k = 0; k < 11; k++) {
          if (mod[y][x + k] !== pat1[k]) ok1 = false;
          if (mod[y][x + k] !== pat2[k]) ok2 = false;
        }
        if (ok1) result += 40;
        if (ok2) result += 40;
      }
      for (x = 0; x < size; x++) for (y = 0; y <= size - 11; y++) {
        var ok3 = true, ok4 = true;
        for (k = 0; k < 11; k++) {
          if (mod[y + k][x] !== pat1[k]) ok3 = false;
          if (mod[y + k][x] !== pat2[k]) ok4 = false;
        }
        if (ok3) result += 40;
        if (ok4) result += 40;
      }
      var dark = 0, total = size * size;
      for (y = 0; y < size; y++) for (x = 0; x < size; x++) if (mod[y][x]) dark++;
      result += Math.floor(Math.abs(dark * 20 - total * 10) / total) * 10;
      return result;
    }
    function buildMatrix(ver, codewords) {
      var size = ver * 4 + 17, x, y, i, j;
      var mod = [], fn = [];
      for (y = 0; y < size; y++) {
        var mr = [], fr = [];
        for (x = 0; x < size; x++) { mr.push(false); fr.push(false); }
        mod.push(mr); fn.push(fr);
      }
      function setFn(px, py, dark) {
        if (px < 0 || py < 0 || px >= size || py >= size) return;
        mod[py][px] = !!dark; fn[py][px] = true;
      }
      function finder(cx, cy) {
        for (var dy = -4; dy <= 4; dy++) for (var dx = -4; dx <= 4; dx++) {
          var dist = Math.max(Math.abs(dx), Math.abs(dy));
          setFn(cx + dx, cy + dy, dist !== 2 && dist !== 4);
        }
      }
      for (i = 0; i < size; i++) { setFn(6, i, i % 2 === 0); setFn(i, 6, i % 2 === 0); }
      finder(3, 3); finder(size - 4, 3); finder(3, size - 4);
      var ap = ALIGN[ver], last = ap.length - 1;
      for (i = 0; i < ap.length; i++) for (j = 0; j < ap.length; j++) {
        if ((i === 0 && j === 0) || (i === 0 && j === last) || (i === last && j === 0)) continue;
        for (var ady = -2; ady <= 2; ady++) for (var adx = -2; adx <= 2; adx++) {
          setFn(ap[i] + adx, ap[j] + ady, Math.max(Math.abs(adx), Math.abs(ady)) !== 1);
        }
      }
      function formatBits(mask) {
        var data = mask; /* EC level M = 00 */
        var rem = data;
        for (var b = 0; b < 10; b++) rem = (rem << 1) ^ ((rem >>> 9) * 0x537);
        return ((data << 10) | rem) ^ 0x5412;
      }
      function drawFormat(mask) {
        var bits = formatBits(mask);
        function bit(k) { return ((bits >>> k) & 1) !== 0; }
        for (var k = 0; k <= 5; k++) setFn(8, k, bit(k));
        setFn(8, 7, bit(6)); setFn(8, 8, bit(7)); setFn(7, 8, bit(8));
        for (k = 9; k < 15; k++) setFn(14 - k, 8, bit(k));
        for (k = 0; k < 8; k++) setFn(size - 1 - k, 8, bit(k));
        for (k = 8; k < 15; k++) setFn(8, size - 15 + k, bit(k));
        setFn(8, size - 8, true);
      }
      drawFormat(0);
      if (ver >= 7) {
        var vrem = ver;
        for (i = 0; i < 12; i++) vrem = (vrem << 1) ^ ((vrem >>> 11) * 0x1f25);
        var vbits = (ver << 12) | vrem;
        for (i = 0; i < 18; i++) {
          var vb = ((vbits >>> i) & 1) !== 0;
          var va = size - 11 + (i % 3), vc = Math.floor(i / 3);
          setFn(va, vc, vb); setFn(vc, va, vb);
        }
      }
      var bitIdx = 0, totalBits = codewords.length * 8;
      for (var right = size - 1; right >= 1; right -= 2) {
        if (right === 6) right = 5;
        for (var vert = 0; vert < size; vert++) {
          for (var jj = 0; jj < 2; jj++) {
            var xx = right - jj;
            var upward = ((right + 1) & 2) === 0;
            var yy = upward ? size - 1 - vert : vert;
            if (!fn[yy][xx] && bitIdx < totalBits) {
              mod[yy][xx] = ((codewords[bitIdx >>> 3] >>> (7 - (bitIdx & 7))) & 1) !== 0;
              bitIdx++;
            }
          }
        }
      }
      var bestMask = 0, bestPen = Infinity, bestMod = null;
      for (var m = 0; m < 8; m++) {
        for (y = 0; y < size; y++) for (x = 0; x < size; x++) {
          if (!fn[y][x] && maskHit(m, x, y)) mod[y][x] = !mod[y][x];
        }
        drawFormat(m);
        var pen = penalty(mod, size);
        if (pen < bestPen) {
          bestPen = pen; bestMask = m;
          bestMod = mod.map(function (row) { return row.slice(); });
        }
        for (y = 0; y < size; y++) for (x = 0; x < size; x++) {
          if (!fn[y][x] && maskHit(m, x, y)) mod[y][x] = !mod[y][x];
        }
      }
      return { version: ver, size: size, mask: bestMask, modules: bestMod };
    }
    function encode(text) {
      var bytes = utf8Bytes(String(text || '')), ver = 0, i;
      for (var v = 1; v <= 10; v++) {
        var cw = 0;
        for (i = 0; i < BLOCK_LENS[v].length; i++) cw += BLOCK_LENS[v][i];
        var countBits = (v <= 9) ? 8 : 16;
        if (bytes.length <= Math.floor((cw * 8 - 4 - countBits) / 8)) { ver = v; break; }
      }
      if (!ver) return null;
      return buildMatrix(ver, dataCodewords(bytes, ver));
    }
    return { encode: encode };
  })();

  /* ---------------- 계산값 → 문장 모델 ---------------- */

  function build(raw) {
    raw = raw || {};
    var yong = raw.yongsin || [];
    var gisin = raw.gisin || [];
    var seun = raw.sewun || {};
    var months = raw.monthly || [];
    var i, m;

    /* 달마다 '내 사주에 맞춘 무게' — 만세력 점수 + 힘이 되는/조심할 기운 */
    var rows = [];
    for (i = 0; i < months.length; i++) {
      m = months[i];
      var fit = Math.round(((m.score || 0)
        + elFit(m.stemElement, yong, gisin)
        + elFit(m.branchElement, yong, gisin)) * 10) / 10;
      rows.push({
        month: m.month,
        pillar: m.pillarText,
        stemTenGod: m.stemTenGod,
        branchTenGod: m.branchTenGod,
        grade: m.grade,
        score: m.score,
        fit: fit,
        fitLabel: fitLabel(fit),
        tone: fitTone(fit),
        stemElement: m.stemElement,
        branchElement: m.branchElement,
        relations: m.relations || [],
        period: m.period || null,
        range: rangeOf({ period: m.period || null }),
      });
    }

    var byFit = rows.slice().sort(function (a, b) { return b.fit - a.fit; });
    var best = byFit.slice(0, 2);
    var caution = byFit.slice(-2).reverse();

    /* 달마다 한두 문장 설명 */
    for (i = 0; i < rows.length; i++) {
      rows[i].note = monthNote(rows[i], yong, gisin);
    }
    best = best.map(function (r) {
      return { month: r.month, pillar: r.pillar, why: monthWhy(r, true), note: r.note, tone: r.tone, range: r.range };
    }).sort(function (a, b) { return a.month - b.month; });
    caution = caution.map(function (r) {
      return { month: r.month, pillar: r.pillar, why: monthWhy(r, false), note: r.note, tone: r.tone, range: r.range };
    }).sort(function (a, b) { return a.month - b.month; });

    function findRow(mon) {
      for (var k = 0; k < rows.length; k++) { if (rows[k].month === mon) return rows[k]; }
      return null;
    }

    var firstHalf = 0, secondHalf = 0;
    for (i = 0; i < rows.length; i++) {
      if (rows[i].month <= 6) firstHalf += rows[i].fit;
      else secondHalf += rows[i].fit;
    }
    firstHalf = Math.round(firstHalf * 10) / 10;
    secondHalf = Math.round(secondHalf * 10) / 10;

    /* 달의 무게(fit)를 날 고르기에도 얹는다 — 좋은 달에 좋은 날이 몰리고, 조심할 달에는
       좋은 날이 하나도 없는 어긋남을 줄인다. 가장 좋은 달 두 곳은 좋은 날을 꼭 한 날씩 건진다. */
    var fitByMonth = {};
    for (i = 0; i < rows.length; i++) fitByMonth[rows[i].month] = rows[i].fit;
    function fitOf(d) { return fitByMonth[((d && d.date) || {}).month] || 0; }

    var goodPick = spreadPick((raw.good || []).slice().sort(function (a, b) {
      return (b.score + fitOf(b) * 1.5) - (a.score + fitOf(a) * 1.5);
    }), 6, best.map(function (b) { return b.month; }));
    var badPick = spreadPick((raw.caution || []).slice().sort(function (a, b) {
      return (a.score + fitOf(a) * 1.5) - (b.score + fitOf(b) * 1.5);
    }), 6);
    goodPick.sort(function (a, b) { return a._stamp - b._stamp; });
    badPick.sort(function (a, b) { return a._stamp - b._stamp; });

    var goodDays = goodPick.map(function (d) {
      var why = (d.ganjiKo ? d.ganjiKo + '일 · ' : '');
      var joined = (d.reasons || []).join(' ');
      if (joined.indexOf('천을귀인') >= 0) why += '귀인일 · ';
      else if (joined.indexOf('문창성') >= 0) why += '문창일 · ';
      why += (d.good && d.good.length) ? d.good.slice(0, 2).join(' · ') : '부탁과 약속에 좋은 날';
      return { text: dayText(d), why: why };
    });
    /* v88 — 한 해의 좋은 날 가운데 천을귀인·문창성이 드는 날 수 (히어로 배지용) */
    var guiinCounts = { cheoneul: 0, munchang: 0 };
    for (i = 0; i < (raw.good || []).length; i++) {
      var rsGood = (raw.good[i].reasons || []).join(' ');
      if (rsGood.indexOf('천을귀인') >= 0) guiinCounts.cheoneul++;
      if (rsGood.indexOf('문창성') >= 0) guiinCounts.munchang++;
    }
    var cautionDays = badPick.map(function (d) {
      var why = (d.ganjiKo ? d.ganjiKo + '일 · ' : '');
      why += reasonShort(d.reasons, ['충', '형', '파', '해'])
        || ((d.avoid && d.avoid.length) ? d.avoid[0] : '기운이 무거운 날');
      return { text: dayText(d), why: why };
    });

    var stemEl = seun.stemElement;
    var branchEl = seun.branchElement;
    var keywords = [
      STEM_KW[seun.stemTenGod] || '한 해를 세우는 해',
      BRANCH_KW[seun.branchTenGod] || '생활의 뿌리를 다지는 자리',
      elementKeyword(stemEl, branchEl, yong, gisin),
      relationKeyword(seun),
    ];

    var bestNames = best.map(function (b) { return b.month + '월'; });
    var canNames = caution.map(function (c) { return c.month + '월'; });

    var oneLine = '2027년은 ' + String(STEM_KW[seun.stemTenGod] || '한 해를 세우는 해').replace(/\s*해$/, '') + ' 한 해예요. '
      + '힘은 ' + bestNames.join('·') + '에 실리고, ' + canNames.join('·') + '에는 속도를 늦추시면 좋아요.';

    var relationLine = seunRelationLine(seun);
    var report = scorecardOf({
      dayMaster: raw.dayMaster || '', dayMasterElement: raw.dayMasterElement || '',
      sewun: seun, yongsin: yong, gisin: gisin, rows: rows, best: best, caution: caution,
      relationLine: relationLine,
      isBenmyeong: !!seun.isBenmyeong, isBogeum: !!seun.isBogeum,
    });
    report.keywords = keywords.slice(0, 2);
    var twoMonths = twoMonthsOf(rows, best, caution);
    var pick = pickOne(twoMonths, rows);
    var guiinDays = guiinOf(goodDays);
    var checks4 = checksOf({ sewun: seun, yongsin: yong, gisin: gisin, best: best, caution: caution, isBenmyeong: !!seun.isBenmyeong, isBogeum: !!seun.isBogeum });
    var trapTip = trapTipOf({ sewun: seun, yongsin: yong, gisin: gisin, isBenmyeong: !!seun.isBenmyeong });

    var model = {
      year: raw.year || 2027,
      yearTitle: '2027 정미년(丁未年)',
      animal: '양',
      ganzhi: seun.pillarText || '丁未',
      age: raw.age,
      ageText: (typeof raw.age === 'number') ? '만 ' + raw.age + '세가 되는 해예요' : '',
      dayMaster: raw.dayMaster || '',
      dayMasterElement: raw.dayMasterElement || '',
      pillarsText: raw.pillarsText || '',
      daewun: raw.daewun || '',
      yongsin: yong,
      gisin: gisin,
      sewun: {
        pillarText: seun.pillarText || '',
        stemChar: seun.stemChar || '',
        branchChar: seun.branchChar || '',
        stemTenGod: seun.stemTenGod || '',
        branchTenGod: seun.branchTenGod || '',
        stemElement: stemEl,
        branchElement: branchEl,
        grade: seun.grade || '',
        score: seun.score,
        isBenmyeong: !!seun.isBenmyeong,
        isBogeum: !!seun.isBogeum,
        relations: seun.relations || [],
      },
      seunLine: seunSentence(seun, stemEl, branchEl, yong, gisin),
      relationLine: relationLine,
      special: seun.isBenmyeong
        ? '태어난 해와 같은 간지가 60년 만에 돌아오는 본명년이에요. 회갑을 맞는 자리라, 한 해를 크게 벌이기보다 지나온 삶을 돌아보고 새로 세우기 좋아요.'
        : (seun.isBogeum ? '태어난 날과 같은 간지가 돌아오는 해예요. 그날의 마음가짐이 그대로 다시 오니, 스스로를 다독이며 시작하면 좋아요.' : ''),
      oneLine: oneLine,
      keywords: keywords,
      half: {
        first: { label: '상반기 (1~6월)', verdict: halfVerdict(firstHalf), text: halfSentence('상반기', firstHalf, rows, 1, 6) },
        second: { label: '하반기 (7~12월)', verdict: halfVerdict(secondHalf), text: halfSentence('하반기', secondHalf, rows, 7, 12) },
      },
      months: rows,
      best: best,
      caution: caution,
      goodDays: goodDays,
      cautionDays: cautionDays,
      money: moneyText(seun, stemEl, branchEl, yong, gisin, best, caution),
      health: healthText(stemEl, branchEl, yong, gisin, seun),
      relation: relationText(seun, yong, gisin, best, caution),
      tips: tipsText(yong, gisin, best, caution),
      report: report,
      guiinCounts: guiinCounts,
      twoMonths: twoMonths,
      pick: pick,
      guiinDays: guiinDays,
      checks4: checks4,
      trapTip: trapTip,
    };
    model.invite = inviteOf(model.report, keywords);
    /* 결과 화면 요약에도 같은 계산값을 그대로 쓴다 — AI 프롬프트에 넘길 값. */
    model.payload = payloadOf(model);
    return model;
  }

  function elementKeyword(stemEl, branchEl, yong, gisin) {
    var good = [], bad = [];
    if (stemEl) {
      if (yong.indexOf(stemEl) >= 0) good.push(stemEl);
      else if (gisin.indexOf(stemEl) >= 0) bad.push(stemEl);
    }
    if (branchEl) {
      if (yong.indexOf(branchEl) >= 0) good.push(branchEl);
      else if (gisin.indexOf(branchEl) >= 0) bad.push(branchEl);
    }
    if (good.length && bad.length) {
      return EL_PLAIN[bad[0]] + josa(EL_PLAIN[bad[0]], '은', '는') + ' 앞세우고 '
        + EL_PLAIN[good[0]] + josa(EL_PLAIN[good[0]], '은', '는') + ' 받쳐 주는 해';
    }
    if (good.length) return EL_PLAIN[good[0]] + ' 기운이 힘을 보태는 해';
    if (bad.length) return EL_PLAIN[bad[0]] + ' 기운을 다스려야 하는 해';
    return '기운이 잔잔히 지나가는 해';
  }

  function relationKeyword(seun) {
    if (seun.isBenmyeong) return '60년 만에 돌아온 본명년';
    if (seun.isBogeum) return '일주가 다시 오는 복음의 해';
    var notes = seun.relations || [], i, t;
    for (i = 0; i < notes.length; i++) {
      t = String((notes[i] && notes[i].text) || '');
      if (t.indexOf('육합') >= 0) return '인연이 이어지는 해';
      if (t.indexOf('반합') >= 0) return '기운이 모이는 해';
      if (t.indexOf('충') >= 0) return '자리가 흔들리는 해';
    }
    return '잔잔히 지나는 해';
  }

  function seunSentence(seun, stemEl, branchEl, yong, gisin) {
    var s = '';
    if (stemEl && branchEl) {
      s = '위로는 ' + EL_PLAIN[stemEl] + '(' + stemEl + ') 기운이 들어와 '
        + (seun.stemTenGod || '') + ' 자리가 되고, 아래로는 '
        + EL_PLAIN[branchEl] + '(' + branchEl + ') 기운이 들어와 '
        + (seun.branchTenGod || '') + ' 자리를 받쳐요.';
    } else if (stemEl) {
      s = '위로는 ' + EL_PLAIN[stemEl] + '(' + stemEl + ') 기운이 들어와 '
        + (seun.stemTenGod || '') + ' 자리가 돼요.';
    } else if (branchEl) {
      s = '아래로는 ' + EL_PLAIN[branchEl] + '(' + branchEl + ') 기운이 들어와 '
        + (seun.branchTenGod || '') + ' 자리를 받쳐요.';
    }
    if (stemEl && gisin.indexOf(stemEl) >= 0) s += ' 위의 ' + EL_PLAIN[stemEl] + ' 기운은 조심할 기운이라, 앞서 나가려는 마음을 한 번 눌러 주세요.';
    if (branchEl && yong.indexOf(branchEl) >= 0) s += ' 아래의 ' + EL_PLAIN[branchEl] + ' 기운은 힘이 되는 기운이라, 생활의 바닥이 든든해져요.';
    return s;
  }

  function monthNote(row, yong, gisin) {
    var s = [];
    if (row.stemTenGod) s.push(row.stemTenGod + josa(row.stemTenGod, '이', '가') + ' 놓여 ' + STEM_PRED[row.stemTenGod] + '.');
    if (row.branchTenGod) s.push(row.branchTenGod + ' 자리가 함께 와서 ' + BRANCH_PRED[row.branchTenGod] + '.');
    var rel = relPlain(row.relations, '달');
    if (rel) s.push(rel);
    var yongHit = (yong.indexOf(row.stemElement) >= 0 ? 1 : 0) + (yong.indexOf(row.branchElement) >= 0 ? 1 : 0);
    var gisinHit = (gisin.indexOf(row.stemElement) >= 0 ? 1 : 0) + (gisin.indexOf(row.branchElement) >= 0 ? 1 : 0);
    if (yongHit && !gisinHit) s.push('힘이 되는 기운이 함께 와서 몸과 마음이 한결 수월해요.');
    if (gisinHit && !yongHit) s.push('조심할 기운이 함께 와서 일을 벌일 때 한 번 더 셈하게 돼요.');
    if (yongHit && gisinHit) s.push('힘 되는 기운과 조심할 기운이 함께 와서, 되는 일과 미룰 일을 나눠 보세요.');
    if (row.fit >= 2.0) s.push('큰일을 몰아 두기 좋은 달이에요.');
    else if (row.fit <= -2.0) s.push('새 계약과 큰 지출은 다음 달로 미루시면 좋아요.');
    return s.join(' ');
  }

  function monthWhy(row, good) {
    var s = [];
    s.push(row.month + '월(' + row.pillar + ')은 ' + (FIT_PHRASE[row.fitLabel] || '무난한 달') + '이에요.');
    if (good) {
      if (row.stemTenGod === '정재' || row.stemTenGod === '편재') s.push('돈이 움직이는 자리가 함께 와서 수입과 계약 이야기를 꺼내기 좋아요.');
      else if (row.stemTenGod === '정인' || row.stemTenGod === '편인') s.push('배움과 도움을 받는 자리라, 부탁하고 알아보기 좋은 때예요.');
      else if (row.stemTenGod === '정관' || row.stemTenGod === '편관') s.push('이름과 자리가 붙는 자리라, 공적인 일과 서류에 힘이 실려요.');
      else if (row.stemTenGod === '식신' || row.stemTenGod === '상관') s.push('표현과 재주가 살아나는 자리라, 말과 글로 풀어 보기 좋아요.');
      else s.push('내 힘이 살아나는 자리라, 미뤄 둔 일을 꺼내기 좋아요.');
      var rel = relPlain(row.relations, '달');
      if (rel) s.push(rel);
    } else {
      if (row.stemTenGod === '겁재') s.push('경쟁과 지출이 따라붙는 자리라, 보증과 동업 이야기는 피하세요.');
      else if (row.stemTenGod === '상관') s.push('말이 앞서기 쉬운 자리라, 윗사람과의 언쟁을 조심하세요.');
      else if (row.stemTenGod === '편관') s.push('책임과 압박이 실리는 자리라, 무리한 추진을 줄이세요.');
      else s.push('기운이 무거운 자리라, 큰 결정은 하루 두고 보세요.');
      var rel2 = relPlain(row.relations, '달');
      if (rel2) s.push(rel2);
    }
    return s.join(' ');
  }

  function halfSentence(name, sum, rows, from, to) {
    var list = [], i;
    for (i = 0; i < rows.length; i++) {
      if (rows[i].month >= from && rows[i].month <= to) list.push(rows[i]);
    }
    var local = list.slice().sort(function (a, b) { return b.fit - a.fit; });
    var top = local[0], low = local[local.length - 1];
    var s = name + '는 ' + halfVerdict(sum) + '.';
    if (top) s += ' 가운데 ' + top.month + '월이 가장 가벼워요.';
    if (low && low.fit < 1.0) s += ' ' + low.month + '월은 조금 무거우니 그달의 큰일은 앞뒤로 옮겨 보세요.';
    return s;
  }

  function moneyText(seun, stemEl, branchEl, yong, gisin, best, caution) {
    var gods = [seun.stemTenGod, seun.branchTenGod];
    var hasJae = gods.indexOf('정재') >= 0 || gods.indexOf('편재') >= 0;
    var s = [];
    if (hasJae) {
      s.push('2027년에는 돈이 직접 움직이는 자리가 세운에 들어와요. 미뤄 둔 수입과 계약 이야기를 꺼내기 좋은 해예요.');
    } else {
      s.push('2027년은 돈이 새로 굴러들어오는 자리(재물 자리)보다 책임과 배움이 앞서는 해예요. 새로 크게 벌이기보다 나가는 돈을 막는 쪽이 남아요.');
    }
    if (yong.length) {
      s.push('힘이 되는 ' + yong.join('·') + ' 기운을 돈에도 쓰세요. ' + (yong.indexOf('금') >= 0 ? '통장과 서류로 남기는 습관이 재물을 지켜 줘요.' : '오래 두는 저축과 작은 약속이 재물을 지켜 줘요.'));
    }
    s.push('돈이 붙는 때는 ' + best.map(function (b) { return b.month + '월'; }).join('·') + '이에요. '
      + caution.map(function (c) { return c.month + '월'; }).join('·') + '에는 큰 지출과 보증을 미루세요.');
    return s.join(' ');
  }

  function healthText(stemEl, branchEl, yong, gisin, seun) {
    var s = [];
    var body = [];
    if (stemEl) body.push(EL_BODY[stemEl]);
    if (branchEl && EL_BODY[branchEl] !== EL_BODY[stemEl]) body.push(EL_BODY[branchEl]);
    if (body.length) s.push('2027년에는 ' + body.join(', ') + '의 리듬을 먼저 살펴보시면 좋아요.');
    if (stemEl && gisin.indexOf(stemEl) >= 0) {
      s.push(EL_PLAIN[stemEl] + ' 기운이 조심할 기운으로 들어오니, 수면 리듬과 휴식을 미리 챙겨 두세요. ' +
        '흥분하거나 밤늦게까지 깨어 있는 날이 이어지면 몸이 먼저 신호를 보내요.');
    }
    if (branchEl && yong.indexOf(branchEl) >= 0) {
      s.push('아래에서 ' + EL_PLAIN[branchEl] + ' 기운이 받쳐 주니, 끼니와 산책을 규칙적으로 하시면 회복이 빨라요.');
    }
    if (!s.length) s.push('2027년은 몸이 크게 흔들리는 자리는 적어요. 다만 계절이 바뀔 때 잠과 식사를 먼저 챙기세요.');
    s.push('검진은 ' + (seun.isBenmyeong ? '회갑을 맞는 해인 만큼 상반기에 한 번 ' : '상반기에 한 번 ') + '받아 두시면 마음이 편해요.');
    return s.join(' ');
  }

  function relationText(seun, yong, gisin, best, caution) {
    var s = [];
    if (seun.stemTenGod === '편관' || seun.stemTenGod === '정관') {
      s.push('사람 사이에서는 맡은 자리와 책임이 늘어나는 해예요. 직장이나 모임에서 중간에 서는 일이 생겨요.');
    } else if (seun.stemTenGod === '비견' || seun.stemTenGod === '겁재') {
      s.push('사람 사이에서 힘을 견주는 일이 생기는 해예요. 함께하는 일은 조건을 먼저 적어 두세요.');
    } else {
      s.push('사람 사이는 크게 부딪히지 않고 잔잔하게 흘러가는 해예요.');
    }
    if (seun.branchTenGod === '편인' || seun.branchTenGod === '정인') {
      s.push('배움과 조언을 주는 사람이 붙어요. 귀한 말을 해 주는 사람의 이야기를 오래 들어 보세요.');
    }
    var rel = relPlain(seun.relations, '해');
    if (rel) s.push(rel);
    s.push(best.map(function (b) { return b.month + '월'; }).join('·') + '에는 먼저 연락하고 마음을 나누기 좋아요. '
      + caution.map(function (c) { return c.month + '월'; }).join('·') + '에는 말을 아끼고 서두르지 마세요.');
    return s.join(' ');
  }

  function tipsText(yong, gisin, best, caution) {
    var tips = [];
    var y = yong[0] || '토';
    tips.push('힘이 되는 ' + y + ' 기운을 생활에 두세요. ' + EL_TIP[y] + '.');
    if (gisin.length) {
      tips.push('조심할 ' + gisin.join('·') + ' 기운은 서두르지 마세요. 큰 지출과 큰 결정은 하루 두고 보고, 저녁 카페인과 늦은 약속을 줄이세요.');
    } else {
      tips.push('큰 지출과 큰 결정은 하루 두고 보세요. 하루를 두면 마음이 훨씬 가벼워져요.');
    }
    tips.push('달력에 미리 표시해 두세요. ' + best.map(function (b) { return b.month + '월'; }).join('·')
      + '에 큰일을 몰아 두고, ' + caution.map(function (c) { return c.month + '월'; }).join('·')
      + '에는 새 계약·이사·큰 지출을 미루시면 좋아요.');
    return tips;
  }

  function payloadOf(model) {
    return {
      year: model.year,
      ganzhi: model.ganzhi,
      age: model.age,
      dayMaster: model.dayMaster,
      dayMasterElement: model.dayMasterElement,
      oneLine: model.oneLine,
      keywords: model.keywords,
      yongsin: model.yongsin,
      gisin: model.gisin,
      sewun: {
        pillarText: model.sewun.pillarText,
        stemTenGod: model.sewun.stemTenGod,
        branchTenGod: model.sewun.branchTenGod,
        stemElement: model.sewun.stemElement,
        branchElement: model.sewun.branchElement,
        grade: model.sewun.grade,
        isBenmyeong: model.sewun.isBenmyeong,
        isBogeum: model.sewun.isBogeum,
        relations: (model.sewun.relations || []).map(function (r) { return r.text || ''; }),
      },
      seunLine: model.seunLine,
      relationLine: model.relationLine,
      half: {
        first: model.half.first.verdict + ' — ' + model.half.first.text,
        second: model.half.second.verdict + ' — ' + model.half.second.text,
      },
      best: model.best.map(function (b) {
        return { month: b.month, pillar: b.pillar, why: b.why, periodText: b.range || '' };
      }),
      caution: model.caution.map(function (c) {
        return { month: c.month, pillar: c.pillar, why: c.why, periodText: c.range || '' };
      }),
      months: model.months.map(function (m) {
        return { month: m.month, pillar: m.pillar, stemTenGod: m.stemTenGod, branchTenGod: m.branchTenGod,
                 fitLabel: m.fitLabel, periodText: m.range || '' };
      }),
      termNote: NY_TERM_NOTE,
      goodDays: model.goodDays.map(function (d) { return d.text + ' — ' + d.why; }),
      cautionDays: model.cautionDays.map(function (d) { return d.text + ' — ' + d.why; }),
      money: model.money,
      health: model.health,
      relation: model.relation,
      tips: model.tips,
    };
  }

  /* ---------------- 화면 조각 ---------------- */

  function keywordChipsHTML(list) {
    var html = '', i;
    for (i = 0; i < list.length; i++) html += '<span class="ny-kw">' + esc(list[i]) + '</span>';
    return '<div class="ny-kws">' + html + '</div>';
  }

  function monthsGridHTML(rows) {
    var html = '<p class="ny-term-note">' + esc(NY_TERM_NOTE) + '</p>';
    html += '<div class="ny-months">';
    for (var i = 0; i < rows.length; i++) {
      var r = rows[i];
      html += '<details class="ny-m ny-m--' + r.tone + '">' +
        '<summary><span class="ny-m__no">' + r.month + '월</span>' +
          '<span class="ny-m__pillar">' + esc(r.pillar) + '</span>' +
          (r.range ? '<span class="ny-m__range">' + esc(r.range) + '</span>' : '') +
          '<span class="ny-m__fit">' + esc(r.fitLabel) + '</span></summary>' +
        '<p class="ny-m__note">' + esc(r.note) + '</p>' +
      '</details>';
    }
    return html + '</div>' +
      '<p class="ny-legend">' +
        '<span class="ny-dot ny-dot--great"></span>아주 좋아요' +
        '<span class="ny-dot ny-dot--good"></span>좋아요' +
        '<span class="ny-dot ny-dot--mid"></span>무난해요' +
        '<span class="ny-dot ny-dot--warn"></span>살짝 조심' +
        '<span class="ny-dot ny-dot--bad"></span>조심하세요' +
        ' — 달을 하나 누르면 그달 이야기가 열려요</p>';
  }

  function monthCardsHTML(rows, kind) {
    var html = '<div class="ny-cards">', i, r;
    for (i = 0; i < rows.length; i++) {
      r = rows[i];
      html += '<details class="ny-bc ny-bc--' + kind + '">' +
        '<summary><span class="ny-bc__m">' + r.month + '월</span>' +
          '<span class="ny-bc__p">' + esc(r.pillar) + '</span>' +
          '<span class="ny-bc__fit">' + esc(r.why.split('.')[0]) + '</span></summary>' +
        '<p class="ny-bc__why">' + esc(r.why) + '</p>' +
      '</details>';
    }
    return html + '</div>';
  }

  function daysHTML(list, kind) {
    var html = '<ul class="ny-days ny-days--' + kind + '">', i, d;
    for (i = 0; i < list.length; i++) {
      d = list[i];
      html += '<li><b>' + esc(d.text) + '</b><span>' + esc(d.why) + '</span></li>';
    }
    return html + '</ul>';
  }

  function factsHTML(model) {
    var s = model.sewun;
    var rows = [
      ['세운', s.pillarText],
      ['위 글자', EL_PLAIN[s.stemElement] + ' 기운 · ' + s.stemTenGod],
      ['아래 글자', EL_PLAIN[s.branchElement] + ' 기운 · ' + s.branchTenGod],
      ['흐름의 무게', (s.grade || '중') + (typeof s.score === 'number' ? ' (' + s.score + ')' : '')],
      ['나와의 자리', model.relationLine],
    ];
    var html = '<ul class="ny-facts">', i;
    for (i = 0; i < rows.length; i++) {
      html += '<li><span class="ny-facts__k">' + esc(rows[i][0]) + '</span><span class="ny-facts__v">' + esc(rows[i][1]) + '</span></li>';
    }
    return html + '</ul>';
  }

  /* ---------- v73 보강 화면 조각 — 한 장 요약 성적표 · 2달 · 귀인일 · 4대 체크 ---------- */

  function reportHTML(model) {
    var r = model.report;
    if (!r) return '';
    var html = '<section class="ny-report" id="nyReport">';
    html += '<div class="ny-report__head"><p class="ny-report__t">📊 2027 한 장 요약 성적표</p><div class="ny-report__kw">';
    for (var i = 0; i < r.keywords.length; i++) html += '<span class="ny-kw">' + esc(r.keywords[i]) + '</span>';
    html += '</div></div>';
    html += '<div class="ny-signals">';
    for (i = 0; i < r.items.length; i++) {
      var it = r.items[i];
      html += '<div class="ny-sig ny-sig--' + it.signal + '" data-domain="' + it.domain + '" data-signal="' + it.signal + '">' +
        '<div class="ny-sig__top"><span class="ny-sig__ico" aria-hidden="true">' + it.icon + '</span>' +
          '<span class="ny-sig__k">' + esc(it.key) + '</span>' +
          '<span class="ny-sig__label">' + esc(it.label) + '</span></div>' +
        '<p class="ny-sig__t">' + esc(it.comment) + '</p></div>';
    }
    html += '</div>';
    html += '<div class="ny-fit">' +
      '<p class="ny-fit__t">' + esc(r.fit.title) + '</p>' +
      '<div class="ny-fit__chips">' +
        r.fit.chips.map(function (x) { return '<span class="ny-fit__chip">' + esc(x) + '</span>'; }).join('') +
      '</div>' +
      '<p class="ny-fit__line">' + esc(r.fit.line1) + '</p>' +
      '<p class="ny-fit__why">' + esc(r.fit.line2) + '</p>' +
    '</div>';
    html += '</section>';
    return html;
  }

  function movesHTML(model) {
    var tm = model.twoMonths;
    if (!tm) return '';
    function card(kind, icon, title, sub, list) {
      var h = '<div class="ny-move ny-move--' + kind + '">' +
        '<p class="ny-move__h"><span aria-hidden="true">' + icon + '</span>' + title +
          ' <span class="ny-move__sub">' + sub + '</span></p>';
      for (var i = 0; i < list.length; i++) {
        var m = list[i];
        h += '<div class="ny-mo">' +
          '<div class="ny-mo__no"><span class="ny-mo__m">' + m.month + '월</span>' +
            '<span class="ny-mo__p">' + esc(m.pillar) + '</span></div>' +
          '<div class="ny-mo__body">' +
            (m.range ? '<span class="ny-mo__range">' + esc(m.range) + '</span>' : '') +
            '<p class="ny-mo__why">' + esc(m.why) + '</p>' +
            '<p class="ny-mo__act">→ ' + esc(m.action) + '</p>' +
          '</div></div>';
      }
      return h + '</div>';
    }
    return '<section class="ny-sec" id="nyMoves">' +
      '<p class="ny-sec__t">승부 걸 2달 · 몸 사릴 2달</p>' +
      '<div class="ny-moves">' +
      card('win', '🔥', '승부 걸 2달', '움직이기 좋은 달', tm.win) +
      card('rest', '🧘', '몸 사릴 2달', '멈춰 두기 좋은 달', tm.rest) +
      '</div></section>';
  }

  function guiinHTML(model) {
    var list = model.guiinDays || [];
    var html = '<section class="ny-sec" id="nyGuiin"><p class="ny-sec__t">2027 귀인일 — 부탁·상담·약속에 좋은 날</p>';
    if (!list.length) {
      var bestNames = (model.best || []).map(function (b) { return b.month + '월'; }).join('·');
      html += '<p class="ny-empty">이 사주에는 2027년에 ‘길’ 등급으로 계산된 날이 없어요. 흐름 좋은 달(' + esc(bestNames) + ') 안에서 날짜를 골라 잡아 보세요.</p>';
    } else {
      html += '<ul class="ny-guiin">';
      for (var i = 0; i < list.length; i++) {
        html += '<li><b>' + esc(list[i].text) + '</b>' +
          '<span class="ny-guiin__tag">' + esc(list[i].tag) + '</span>' +
          '<span class="ny-guiin__hint">' + esc(list[i].hint) + '</span></li>';
      }
      html += '</ul>';
      html += '<p class="ny-fine">천을귀인·문창성이 드는 날 가운데 한 해에 고르게 건진 날이에요. 중요한 부탁·상담·약속을 이 날에 잡아 보세요.</p>';
    }
    return html + '</section>';
  }

  function checksHTML(model) {
    var list = model.checks4 || [], tt = model.trapTip;
    var html = '<section class="ny-sec" id="nyChecks"><p class="ny-sec__t">5060 현실 4대 체크</p><ul class="ny-checks">';
    for (var i = 0; i < list.length; i++) {
      html += '<li><span class="ny-checks__k">' + esc(list[i].k) + '</span><p class="ny-checks__t">' + esc(list[i].t) + '</p></li>';
    }
    html += '</ul>';
    if (tt) {
      html += '<div class="ny-trap">' +
        '<div class="ny-trap__box ny-trap__box--tip" id="nyTip"><p class="ny-trap__k">🍀 개운 팁 — 용신 ' + esc(tt.tip.el) + ' 기운</p>' +
          '<p class="ny-trap__t">색은 ' + esc(tt.tip.color) + ' · 방향은 ' + esc(tt.tip.dir) + ' · 습관은 ' + esc(tt.tip.habit) + '</p></div>' +
      '</div>';
    }
    return html + '</section>';
  }

  /* v74 — 무료 전면에 남기는 ‘2027 피할 함정 1개’ */
  function trapHTML(model) {
    var tt = model.trapTip;
    if (!tt) return '';
    return '<section class="ny-sec" id="nyTrap">' +
      '<div class="ny-trap__box ny-trap__box--trap"><p class="ny-trap__k">⚠️ 2027 피할 함정 1개</p>' +
        '<p class="ny-trap__t"><b>' + esc(tt.trap) + '</b> — ' + esc(tt.trapAction) + '</p></div>' +
    '</section>';
  }

  /* v74 — 무료 전면: 승부 걸 1달(가장 fit 높은 달) · 몸 사릴 1달(가장 낮은 달)만 남긴다 */
  function pickHTML(model) {
    var p = model.pick;
    if (!p) return '';
    function card(kind, icon, title, sub, m) {
      if (!m) return '';
      return '<div class="ny-move ny-move--' + kind + ' ny-pickcard" data-kind="' + kind + '" data-month="' + m.month + '">' +
        '<p class="ny-move__h"><span aria-hidden="true">' + icon + '</span>' + title +
          ' <span class="ny-move__sub">' + sub + '</span></p>' +
        '<div class="ny-mo">' +
          '<div class="ny-mo__no"><span class="ny-mo__m">' + m.month + '월</span>' +
            '<span class="ny-mo__p">' + esc(m.pillar) + '</span></div>' +
          '<div class="ny-mo__body">' +
            (m.range ? '<span class="ny-mo__range">' + esc(m.range) + '</span>' : '') +
            '<p class="ny-mo__why">' + esc(m.why) + '</p>' +
            '<p class="ny-mo__act">→ ' + esc(m.action) + '</p>' +
          '</div>' +
        '</div></div>';
    }
    return '<section class="ny-sec ny-sec--pick" id="nyPick">' +
      '<p class="ny-sec__t">2027 승부 걸 1달 · 몸 사릴 1달</p>' +
      '<div class="ny-picks">' +
        card('win', '🔥', '승부 걸 1달', '움직이기 좋은 달', p.win) +
        card('rest', '🧘', '몸 사릴 1달', '멈춰 두기 좋은 달', p.rest) +
      '</div></section>';
  }

  /* ---------------- v88 — 2027 1년 전체 운세 한눈에 (히어로 배지 · 4대 테마 · 1~12월 흐름) ---------------- */

  /* 일주 두 글자 (`일 辛未` 에서 뽑는다) */
  function iljuOf(model) {
    var m = /일\s+([^\s\/]+)/.exec(model.pillarsText || '');
    return (m && m[1]) ? m[1] : '';
  }

  /* 히어로 배지 — 계산된 값만: 천을귀인·문창성 날 수, 세운 합충, 본명년/복음 */
  function heroBadgesHTML(model) {
    var out = [], i;
    var gc = model.guiinCounts || null;
    var gui = gc ? gc.cheoneul : 0, mun = gc ? gc.munchang : 0, gd = model.guiinDays || [];
    if (!gc) {
      for (i = 0; i < gd.length; i++) {
        if (gd[i].tag === '귀인일') gui++;
        else if (gd[i].tag === '문창일') mun++;
      }
    }
    if (gui) out.push('<span class="ny88-badge ny88-badge--guiin">🍀 천을귀인 ' + gui + '일</span>');
    if (mun) out.push('<span class="ny88-badge ny88-badge--munchang">✒️ 문창성 ' + mun + '일</span>');
    if (!gui && !mun) out.push('<span class="ny88-badge">🍀 좋은 날 ' + (model.goodDays || []).length + '일</span>');
    var rels = (model.sewun && model.sewun.relations) || [], shown = 0;
    for (i = 0; i < rels.length && shown < 3; i++) {
      var t = String((rels[i] && rels[i].text) || rels[i] || '').replace(/^.*와\s*/, '');
      if (!t) continue;
      out.push('<span class="ny88-badge ny88-badge--rel">' + esc(t) + '</span>');
      shown++;
    }
    if (!rels.length) out.push('<span class="ny88-badge ny88-badge--rel">합충 없음</span>');
    if (model.sewun && model.sewun.isBenmyeong) out.push('<span class="ny88-badge ny88-badge--special">🎂 본명년</span>');
    else if (model.sewun && model.sewun.isBogeum) out.push('<span class="ny88-badge ny88-badge--special">복음</span>');
    return '<div class="ny88-badges" id="ny88Badges">' + out.join('') + '</div>';
  }

  /* 4대 테마 — 재물 · 일 · 인연 · 건강 (계산된 문장 그대로 · 14px~14.5px 한지 카드) */
  function themesHTML(model) {
    var items = (model.report && model.report.items) || [];
    function sigOf(domain) {
      for (var k = 0; k < items.length; k++) if (items[k].domain === domain) return items[k];
      return null;
    }
    var cards = [
      { key: 'money', ico: '💰', label: '재물', sig: sigOf('money'), text: model.money },
      { key: 'work', ico: '💼', label: '일', sig: sigOf('work'), text: (sigOf('work') || {}).comment || '' },
      { key: 'relation', ico: '💞', label: '인연', sig: sigOf('family'), text: model.relation },
      { key: 'health', ico: '🌿', label: '건강', sig: sigOf('health'), text: model.health }
    ];
    var html = '<section class="ny88-block ny88-themes-block" id="ny88Themes">' +
      '<p class="ny88-block__t"><span>2027 4대 흐름</span><em>재물 · 일 · 인연 · 건강</em></p>' +
      '<div class="ny88-themes">';
    for (var i = 0; i < cards.length; i++) {
      var c = cards[i], sg = c.sig;
      html += '<article class="ny88-theme ny88-theme--' + c.key + '" data-domain="' + c.key + '">' +
        '<div class="ny88-theme__top"><span class="ny88-theme__ico" aria-hidden="true">' + c.ico + '</span>' +
          '<h3 class="ny88-theme__k">' + c.label + '</h3>' +
          (sg ? '<span class="ny88-theme__sig ny88-sig--' + sg.signal + '" data-signal="' + sg.signal + '">' + esc(sg.icon + ' ' + sg.label) + '</span>' : '') +
        '</div>' +
        '<p class="ny88-theme__t">' + esc(c.text || '') + '</p>' +
      '</article>';
    }
    return html + '</div></section>';
  }

  /* 1~12월 월별 흐름 — 달마다 좋음/무난/조심을 한눈에, 좋은 달·조심할 달 표시 */
  function months88HTML(model) {
    var rows = model.months || [];
    var best = (model.best || []).map(function (b) { return b.month + '월'; });
    var can = (model.caution || []).map(function (c) { return c.month + '월'; });
    var html = '<section class="ny88-block ny88-months-block" id="ny88Months">' +
      '<p class="ny88-block__t"><span>1~12월 월별 흐름</span><em>좋은 달과 조심할 달을 한눈에</em></p>' +
      '<div class="ny88-month-sum">' +
        '<span class="ny88-msum ny88-msum--good">🍀 좋은 달 <b>' + esc(best.join(' · ')) + '</b></span>' +
        '<span class="ny88-msum ny88-msum--bad">⚠️ 조심할 달 <b>' + esc(can.join(' · ')) + '</b></span>' +
      '</div>' +
      '<div class="ny88-months" role="list">';
    for (var i = 0; i < rows.length; i++) {
      var r = rows[i];
      var tone = (r.tone === 'good') ? (r.fit >= 2 ? 'great' : 'good') : (r.tone === 'bad' ? (r.fit <= -2 ? 'bad' : 'warn') : 'mid');
      var isBest = best.indexOf(r.month + '월') >= 0;
      var isCan = can.indexOf(r.month + '월') >= 0;
      html += '<div class="ny88-m ny88-m--' + tone + (isBest ? ' ny88-m--best' : '') + (isCan ? ' ny88-m--can' : '') + '" role="listitem" data-month="' + r.month + '" data-tone="' + tone + '">' +
        '<span class="ny88-m__no">' + r.month + '월</span>' +
        '<span class="ny88-m__p">' + esc(r.pillar) + '</span>' +
        '<span class="ny88-m__fit">' + esc(r.fitLabel) + '</span>' +
      '</div>';
    }
    html += '</div>' +
      '<p class="ny88-months__legend"><i class="ny88-dot ny88-dot--good"></i>좋아요<i class="ny88-dot ny88-dot--mid"></i>무난해요<i class="ny88-dot ny88-dot--bad"></i>조심할 달</p>' +
      '</section>';
    return html;
  }

  function panelHTML(model) {
    if (!model) return '';
    var html = '<div class="ny-out">';

    /* v88 — 히어로 총평 카드: 일간·일주 · 2027 정미년(丁未) 총평 + 천을귀인/문창성/합충 배지 + 1년 핵심 한 줄 */
    var ilju = iljuOf(model);
    html += '<div class="ny-hero ny88-hero" id="ny88Hero">' +
      '<p class="ny-hero__eyebrow">만세력으로 바로 계산 · AI 없이</p>' +
      '<p class="ny-hero__title">' + esc(model.yearTitle) + ' · ' + esc(model.animal) + '의 해</p>' +
      (model.ageText ? '<p class="ny-hero__age">' + esc(model.ageText) + '</p>' : '') +
      '<p class="ny88-hero__who">일간 ' + esc(model.dayMaster) + (model.dayMasterElement ? '(' + esc(model.dayMasterElement) + ')' : '')
        + (ilju ? ' · 일주 ' + esc(ilju) + '일' : '') + '</p>' +
      heroBadgesHTML(model) +
      '<p class="ny-hero__one">' + esc(model.oneLine) + '</p>' +
      '</div>';

    /* v88 — 1년 전체 운세 한눈에: 4대 테마(재물·일·인연·건강) → 1~12월 월별 흐름 */
    html += themesHTML(model);
    html += months88HTML(model);

    /* ── 무료 전면 (v74 다이어트 — 강렬하게 딱 이것만) ──
       ① 2027 한 장 요약 성적표: 키워드 + 재물·건강·가족·일 신호등 4칸 + 정미년 궁합 한 줄
       ② 승부 걸 1달(최고) · 몸 사릴 1달(최저)
       ③ 2027 피할 함정 1개 */
    html += reportHTML(model);
    html += pickHTML(model);
    html += trapHTML(model);

    /* ── 공유·연쇄 유입 (1차 목표): 초대장형 카드 저장 + 배우자·자식 바로 보기 ── */
    html += '<section class="ny-share" id="nyShare">' +
      '<p class="ny-share__t">📣 단톡방에 올릴 2027 초대장</p>' +
      '<p class="ny-share__sub">내 결과를 초대장 한 장으로 저장해 가족·친구에게 보내 보세요. 받은 사람이 QR을 찍으면 10초 만에 자기 2027 키워드를 봐요.</p>' +
      '<div class="ny-actions2">' +
        '<button type="button" class="btn btn-gold ny-save" id="nyInviteSave">📸 초대장형 2027 한 장 카드 저장</button>' +
        '<button type="button" class="btn btn-ghost ny-family" id="nyFamily">👨‍👩‍👧 배우자·자식 2027년 바로 보기</button>' +
      '</div>' +
      '<p class="ny-save-msg" id="nyInviteMsg" role="status" hidden></p>' +
    '</section>';

    /* ── 아래 가벼운 절단선 (작은 수금통): 12개월 전체·귀인일·피할 날짜 안내 + 리틀리 보조 버튼 ── */
    html += '<section class="ny-cut" id="nyCut" aria-label="12개월 전체 체크리스트 · 보조 후원">' +
      '<p class="ny-cut__seam" aria-hidden="true"><span>✂</span></p>' +
      '<p class="ny-cut__t">12개월 전체 날짜 체크리스트 · 귀인일 · 피할 날짜</p>' +
      '<p class="ny-cut__sub">달마다 날짜까지 정리한 상세본이에요. 무료로 보시려면 아래 ‘더 자세히 보기’를 펼쳐 주세요. 종이로 간직하거나 더 깊이 보고 싶을 때만 아래 버튼을 눌러 주세요.</p>' +
      '<div class="ny-cut__btns">' +
        '<a class="btn ny-cut__btn ny-cut__btn--pay" id="nySupport" href="' + NY_DONATE_URL + '" target="_blank" rel="noopener noreferrer">복채 1,000원 보내기</a>' +
        '<a class="btn ny-cut__btn" id="nyPdf" href="' + NY_LITTLY_URL + '" target="_blank" rel="noopener noreferrer">2027 상세 체크리스트 PDF 보기</a>' +
      '</div>' +
      '<button type="button" class="btn btn-primary ny-cta" id="nyDeep">🔮 타로로 2027년 심층 풀이 보기</button>' +
    '</section>';

    html += '<p class="ny-fine">무료 AI 사용량이 다 찬 날에는 심층 풀이가 잠시 비어 있을 수 있어요. 그때는 위 만세력 풀이만으로도 한 해를 보실 수 있어요.</p>';

    /* 12달 전체 표·2번째 달·귀인일·5060 현실 4대 체크·개운 팁·좋은 날 전체는 접힘으로 내린다 */
    html += '<details class="ny-fold" id="nyMore"><summary>더 자세히 보기 — 12달 전체 표 · 귀인일 · 5060 현실 4대 체크 · 개운 팁</summary><div class="ny-fold__body">';
    html += '<div class="ny-hero__special" style="margin-top:10px">🐑 ' + esc(model.yearTitle) + ' · ' + esc(model.oneLine) + '</div>';

    html += movesHTML(model);
    html += guiinHTML(model);
    html += checksHTML(model);

    html += '<section class="ny-sec">' +
      '<p class="ny-sec__t">2027년 세운 — 내 사주에 이렇게 들어와요</p>' +
      '<p class="ny-sec__lead">' + esc(model.seunLine) + '</p>' +
      factsHTML(model) +
      '</section>';

    html += '<section class="ny-sec">' +
      '<p class="ny-sec__t">상반기 · 하반기</p>' +
      '<div class="ny-half">' +
        '<div class="ny-half__box"><p class="ny-half__k">' + esc(model.half.first.label) + '</p>' +
          '<p class="ny-half__v">' + esc(model.half.first.verdict) + '</p>' +
          '<p class="ny-half__t">' + esc(model.half.first.text) + '</p></div>' +
        '<div class="ny-half__box"><p class="ny-half__k">' + esc(model.half.second.label) + '</p>' +
          '<p class="ny-half__v">' + esc(model.half.second.verdict) + '</p>' +
          '<p class="ny-half__t">' + esc(model.half.second.text) + '</p></div>' +
      '</div></section>';

    html += '<section class="ny-sec">' +
      '<p class="ny-sec__t">월별 흐름 12달</p>' +
      monthsGridHTML(model.months) +
      '</section>';

    html += '<section class="ny-sec">' +
      '<p class="ny-sec__t">가장 좋은 달 두 곳</p>' +
      monthCardsHTML(model.best, 'good') +
      '<p class="ny-sec__t ny-sec__t--gap">조심할 달 두 곳</p>' +
      monthCardsHTML(model.caution, 'bad') +
      '</section>';

    html += '<section class="ny-sec">' +
      '<p class="ny-sec__t">2027년 좋은 날 · 조심할 날</p>' +
      '<p class="ny-sub-t">큰일을 잡아 두기 좋은 날</p>' +
      daysHTML(model.goodDays, 'good') +
      '<p class="ny-sub-t">계약·먼 길을 피하면 좋은 날</p>' +
      daysHTML(model.cautionDays, 'bad') +
      '</section>';

    html += '<section class="ny-sec">' +
      '<p class="ny-sec__t">재물 · 건강 · 인간관계</p>' +
      '<div class="ny-three">' +
        '<div class="ny-three__row"><span class="ny-three__k">재물</span><p class="ny-three__t">' + esc(model.money) + '</p></div>' +
        '<div class="ny-three__row"><span class="ny-three__k">건강</span><p class="ny-three__t">' + esc(model.health) + '</p></div>' +
        '<div class="ny-three__row"><span class="ny-three__k">인간관계</span><p class="ny-three__t">' + esc(model.relation) + '</p></div>' +
      '</div></section>';

    html += '<section class="ny-sec">' +
      '<p class="ny-sec__t">2027년에 해 보면 좋은 세 가지</p>' +
      '<ol class="ny-tips">' +
        '<li>' + esc(model.tips[0]) + '</li>' +
        '<li>' + esc(model.tips[1]) + '</li>' +
        '<li>' + esc(model.tips[2]) + '</li>' +
      '</ol></section>';

    html += '</div></details>';

    html += '</div>';
    return html;
  }

  /* 요약 카드는 날을 세 개만 보여 주니, 나머지는 「외 3일」로 알린다. */
  function moreText(total) {
    var more = total - 3;
    return more > 0 ? ' 외 ' + more + '일' : '';
  }

  function summaryHTML(model) {
    if (!model) return '';
    var s = model.sewun;
    var html = '<section class="ny-sum rstage">' +
      '<header class="rstage-head">' +
        '<span class="rstage-no">🐑</span>' +
        '<div class="rstage-title"><p class="rstage-kicker">2027 정미년 신년운세</p>' +
          '<p class="rstage-sub">만세력으로 먼저 계산한 2027년 요약 — AI 없이 바로 나온 값이에요</p></div>' +
        '<span class="rstage-tag">' + esc(s.pillarText) + '</span>' +
      '</header>' +
      '<p class="ny-sum__one">' + esc(model.oneLine) + '</p>' +
      keywordChipsHTML(model.keywords) +
      (model.special ? '<p class="ny-hero__special">🐑 ' + esc(model.special) + '</p>' : '') +
      '<div class="ny-sum__grid">' +
        '<div class="ny-sum__box"><p class="ny-sum__k">가장 좋은 달</p><p class="ny-sum__v">' +
          esc(model.best.map(function (b) { return b.month + '월'; }).join(' · ')) + '</p></div>' +
        '<div class="ny-sum__box"><p class="ny-sum__k">조심할 달</p><p class="ny-sum__v">' +
          esc(model.caution.map(function (c) { return c.month + '월'; }).join(' · ')) + '</p></div>' +
        '<div class="ny-sum__box"><p class="ny-sum__k">좋은 날</p><p class="ny-sum__v">' +
          esc(model.goodDays.slice(0, 3).map(function (d) { return d.text; }).join(' · ') + moreText(model.goodDays.length)) + '</p></div>' +
        '<div class="ny-sum__box"><p class="ny-sum__k">조심할 날</p><p class="ny-sum__v">' +
          esc(model.cautionDays.slice(0, 3).map(function (d) { return d.text; }).join(' · ') + moreText(model.cautionDays.length)) + '</p></div>' +
      '</div>' +
      '<p class="ny-term-note">' + esc(NY_TERM_NOTE) + '</p>' +
      '<p class="ny-note">아래 ①~③은 방금 뽑은 카드 세 장과 이 2027 계산값을 겹쳐 쓴 풀이예요. AI가 쓴 글은 「✦ AI 통합 풀이」로 표시돼요.</p>' +
    '</section>';
    return html;
  }

  window.NY2027 = {
    build: build,
    panelHTML: panelHTML,
    summaryHTML: summaryHTML,
    payload: payloadOf,
    termNote: NY_TERM_NOTE,
    medicalNote: NY_MEDICAL_NOTE,
    kstYearOf: kstYearOf,
    isThisYear: nyIsThisYear,
    bannerHot: nyBannerHot,
    bannerSub: nyBannerSub,
    qr: function (text) {
      try { return QRCode.encode(String(text == null ? '' : text)); } catch (e) { return null; }
    },
    urls: { site: NY_SITE_URL, donate: NY_DONATE_URL, littly: NY_LITTLY_URL },
  };
})();
