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
    목: '아침 산책과 푸른 잎 채소, 창가의 화분처럼 자라나는 것을 곁에 두세요',
    화: '햇볕을 쬐고 따뜻한 차 한 잔, 좋아하는 사람과 웃으며 이야기하는 시간이 좋아요',
    토: '끼니를 거르지 않고 흙길을 천천히 걷는 것이 가장 좋은 보약이에요',
    금: '서류와 지출을 정리하고, 미뤄 둔 결정 하나를 매듭지어 보세요',
    수: '물을 자주 마시고 밤은 일찍 눕는 것이 그해의 힘을 지켜 줘요',
  };
  var EL_BODY = {
    목: '간·눈·힘줄',
    화: '심장·혈압·잠',
    토: '위·소화기·근육',
    금: '폐·기관지·피부',
    수: '신장·방광·허리',
  };
  var FIT_PHRASE = {
    '아주 좋아요': '흐름이 아주 좋은 달',
    '좋아요': '흐름이 좋은 달',
    '무난해요': '무난한 달',
    '살짝 조심': '살짝 조심할 달',
    '조심하세요': '조심할 달',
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
      return { month: r.month, pillar: r.pillar, why: monthWhy(r, true), note: r.note, tone: r.tone };
    }).sort(function (a, b) { return a.month - b.month; });
    caution = caution.map(function (r) {
      return { month: r.month, pillar: r.pillar, why: monthWhy(r, false), note: r.note, tone: r.tone };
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
      relationLine: seunRelationLine(seun),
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
    };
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
    if (body.length) s.push('2027년에는 ' + body.join(', ') + ' 쪽을 먼저 살펴보시면 좋아요.');
    if (stemEl && gisin.indexOf(stemEl) >= 0) {
      s.push(EL_PLAIN[stemEl] + ' 기운이 조심할 기운으로 들어오니, 잠과 혈압을 미리 재 두세요. ' +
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
      best: model.best.map(function (b) { return { month: b.month, pillar: b.pillar, why: b.why }; }),
      caution: model.caution.map(function (c) { return { month: c.month, pillar: c.pillar, why: c.why }; }),
      months: model.months.map(function (m) {
        return { month: m.month, pillar: m.pillar, stemTenGod: m.stemTenGod, branchTenGod: m.branchTenGod, fitLabel: m.fitLabel };
      }),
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
    var html = '<div class="ny-months">', i, r;
    for (i = 0; i < rows.length; i++) {
      r = rows[i];
      html += '<details class="ny-m ny-m--' + r.tone + '">' +
        '<summary><span class="ny-m__no">' + r.month + '월</span>' +
          '<span class="ny-m__pillar">' + esc(r.pillar) + '</span>' +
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

  function panelHTML(model) {
    if (!model) return '';
    var s = model.sewun;
    var html = '<div class="ny-out">';

    html += '<div class="ny-hero">' +
      '<p class="ny-hero__eyebrow">만세력으로 바로 계산 · AI 없이</p>' +
      '<p class="ny-hero__title">' + esc(model.yearTitle) + ' · ' + esc(model.animal) + '의 해</p>' +
      (model.ageText ? '<p class="ny-hero__age">' + esc(model.ageText) + '</p>' : '') +
      '<p class="ny-hero__one">' + esc(model.oneLine) + '</p>' +
      keywordChipsHTML(model.keywords) +
      (model.special ? '<p class="ny-hero__special">🐑 ' + esc(model.special) + '</p>' : '') +
      '</div>';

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

    html += '<p class="ny-note">여기까지는 만세력 계산만으로 만든 풀이예요. 아래 버튼을 누르면 카드 세 장을 뽑아, 2027년을 타로와 사주로 겹쳐 더 깊이 풀어 드려요. (AI 풀이는 한 번만 불러요)</p>' +
      '<button type="button" class="btn btn-primary ny-cta" id="nyDeep">🔮 타로로 2027년 심층 풀이 보기</button>' +
      '<p class="ny-fine">무료 AI 사용량이 다 찬 날에는 풀이가 잠시 비어 있을 수 있어요. 그때는 위 만세력 풀이만으로도 한 해를 보실 수 있어요.</p>';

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
      '<p class="ny-note">아래 ①~③은 방금 뽑은 카드 세 장과 이 2027 계산값을 겹쳐 쓴 풀이예요. AI가 쓴 글은 「✦ AI 통합 풀이」로 표시돼요.</p>' +
    '</section>';
    return html;
  }

  window.NY2027 = {
    build: build,
    panelHTML: panelHTML,
    summaryHTML: summaryHTML,
    payload: payloadOf,
  };
})();
