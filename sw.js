/* sw.js — 홈 화면 앱(PWA)용 기본 서비스 워커
 * - 정적 자산은 미리 받아 두고 캐시에서 먼저 꺼내 쓴다. (오프라인에서도 화면이 열린다)
 * - /api/ 로 가는 요청은 캐시하지 않고 그대로 네트워크로 넘긴다. (사주 풀이는 항상 새로)
 * - 화면(HTML) 문서는 네트워크를 먼저 보고, 안 되면 같은 주소의 캐시 → 첫 화면 순서로 준다.
 * - v94.1 — 새 버전이 설치되면 skipWaiting 으로 바로 활성화하고, activate 에서 이전 캐시(saju-web-v94 등)를
 *   지우고 clients.claim 으로 열려 있는 탭까지 넘겨받는다. HTML 네비게이션은 HTTP 캐시도 거치지 않고
 *   (cache:"no-store") 네트워크에서 새로 받는다.
 * - v94.2 — 뽀송이 검증 5건 수정(대문 폼 숫자 잘림 · 10시→9시 표시 · 12월 ‘올해’=2027 표기 · 조자시·야자시 안내 · 용신 표기)과 함께 캐시 이름을 올린다.
 * - v95 — 「2027년 운세」 화면에 2027년 전반 통합 풀이(여섯 갈래 장문) + AI 통합 2027 신년사주 깊이 읽기를 더하고,
 *   접혀 있던 알맹이(12달 전체 표·귀인일·5060 현실 4대 체크·개운 팁)를 기본으로 펼쳐 둔 것과 함께 캐시 이름을 올린다.
 * - v95.1 — 「2027년 운세」에서 통합 풀이와 겹치던 상단 4대 흐름 카드를 걷어 내고, 통합 풀이·안내 문구의
 *   기계적인 ‘계산’ 표현을 다듬었다. 2027 타로 카드 3장도 펼친 화면에서 가로 3열로 보이게 고쳤다.
 * - v95.2 — 「2027년 운세」 화면 맨 아래에 1:1 맞춤 심화 리포트(오픈 특가 소책자 PDF 배너 · 리틀리 직링크)를
 *   더하면서 캐시 이름을 올린다. 표지 견본 이미지 assets/premium-2027-cover.webp 도 미리 받아 둔다.
 * - v96 — 첫 화면(대문)을 달빛 한지(밤하늘) 시안으로 새로 입히고 입력 없이 바로 카드 3장을 뽑는 입구·안심 문구를
 *   더했다. 결과 맨 위 핵심 요약·맨 아래 '오늘 해볼 일'·복사 버튼, 새해 OG 이미지와 함께 캐시 이름을 올린다.
 *   대문 배경 img/gate-v96-sky.webp 도 미리 받아 둔다.
 * - v96.1 — 첫 화면 대문의 사주·타로 균형을 50:50으로 맞춘다. 상단 카피를 '사주의 큰 흐름과 타로의 오늘 한마디'로
 *   바꾸고, 중앙 그림을 왼쪽 사주 오행 명반(원형 배지) + 오른쪽 타로 카드 팬으로 나란히 두었다.
 *   가운데 메인 버튼도 '📜 내 사주 바로 보기'(?tab=saju)와 '✦ 카드 3장 바로 뽑기'(#gateQuickDraw) 두 개를
 *   같은 폭·같은 높이로 나란히 두고, 하단 세 갈래 타일을 조금 낮춰 여백을 주었다. 함께 캐시 이름을 올린다.
 * - v96.2 — 첫 화면 대문에서 밑의 중복 3칸 타일을 걷어 내고, ‘내 사주보기’·‘내 타로보기’·‘★ 인기 · 내 사주·타로 함께보기’ 한 줄로 정리했다.
 *   ‘내 타로보기’는 바로 뽑지 않고 카드 뽑기 화면(?tab=tarot)으로 간다. 2027 신년운세 배너를 정미년(붉은 양의 해) 일러스트
 *   img/jungmi-sheep-2027.webp 와 ‘2027 丁未年 · 붉은 양의 해’ 배지가 있는 강조 카드로 바꾸고, 중복 문구 ‘광고·가입 없이 10초’를 걷어 냈다.
 *   함께 캐시 이름을 올리고 새 일러스트를 미리 받아 둔다.
 * - v96.3 — 첫 화면 두 버튼(내 사주보기·내 타로보기) 바로 아래 ‘★ 인기 · 내 사주·타로 함께보기’ 버튼을
 *   위 두 버튼과 한 세트로 통일했다. 어두운 남색 바 대신 연옥 한지빛→따뜻한 금빛 가로 그라디언트 · 어두운 굵은 글자 ·
 *   같은 둥근 모서리·테두리·입체감으로 바꾸고, ‘★ 인기’는 작은 버건디 알약 배지로 정리했다. 함께 캐시 이름을 올린다.
 * - v96.4 — 첫 화면의 ‘★ 인기 · 내 사주·타로 함께보기’로 들어올 때 예전 기록을 몰래 꺼내 오지 않고,
 *   카드 3장을 뽑아 곧바로 사주+타로 종합 해석으로 이어지게 했다(종합 탭 안 카드 뽑기 판).
 *   질문·주제 없이 내 사주보기·내 타로보기·함께보기를 누르면 기본 주제를 ‘오늘의 운세’(today)로 통일하고,
 *   결과·사주 화면 위에 ‘주제 · 오늘의 운세’ 배지를 보인다. 함께 캐시 이름을 올린다.
 */

const CACHE_NAME = 'saju-web-v96.4';

const PRECACHE_URLS = [
  './',
  './saju',
  './style.css',
  './app.js',
  './bgm.js',
  './manseryeok.js',
  './astro-data.js',
  './lunar-table.js',
  './lunar-convert.js',
  './newyear2027.js',
  './newyear2027-raw.js',
  './contents.js',
  './manifest.webmanifest',
  './icons/icon-192.png',
  './icons/icon-512.png',
  './cards/back.jpg',
  './img/bg-v5-saju.webp',
  './img/bg-v5-tarot.webp',
  './img/bg-v5-all.webp',
  './img/hero-card.jpg',
  './assets/premium-2027-cover.webp',
  './img/gate-v96-sky.webp',
  './img/jungmi-sheep-2027.webp',
];

self.addEventListener('install', (event) => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE_NAME);
    // 한 파일이 없어도 설치는 끝나도록 하나씩 담는다.
    await Promise.all(PRECACHE_URLS.map((url) => cache.add(url).catch(() => {})));
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    const names = await caches.keys();
    await Promise.all(names.filter((name) => name !== CACHE_NAME).map((name) => caches.delete(name)));
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', (event) => {
  const { request } = event;

  // GET 이 아니면 손대지 않는다. (AI 풀이 POST 등)
  if (request.method !== 'GET') return;

  const url = new URL(request.url);

  // 다른 곳(구글 폰트 등)과 /api/ 는 네트워크로 그대로 보낸다.
  if (url.origin !== self.location.origin) return;
  if (url.pathname === '/api' || url.pathname.startsWith('/api/')) return;

  // 배경음악(audio/)은 range 요청으로 조각조각 오가서 캐시에 담으면 깨질 수 있다.
  // 서비스 워커가 손대지 않고 브라우저가 서버에서 그대로 받아 가게 둔다.
  if (url.pathname.startsWith('/audio/') || request.headers.has('range')) return;

  // 화면 문서: 네트워크 우선, 실패하면 그 주소의 캐시 → 첫 화면 순서로 준다.
  // (예전 타로 주소(/tarot)는 첫 화면으로 넘어가므로, 첫 화면 캐시를 끝까지 남긴다)
  if (request.mode === 'navigate') {
    event.respondWith((async () => {
      try {
        /* v94.1 — HTML 은 HTTP 캐시도 건너뛰고 늘 서버에서 새로 받는다(옛 화면이 남지 않게). */
        const response = await fetch(request, { cache: 'no-store' });
        const cache = await caches.open(CACHE_NAME);
        cache.put(request, response.clone()).catch(() => {});
        return response;
      } catch (error) {
        return (await caches.match(request)) || (await caches.match('./')) || Response.error();
      }
    })());
    return;
  }

  // 그 밖의 정적 자산: 네트워크를 먼저 보고, 안 되면 캐시에서 꺼낸다.
  // (예전에는 캐시를 먼저 봐서, 새로 올린 화면이 늦게 바뀌는 일이 있었다.)
  event.respondWith((async () => {
    try {
      const response = await fetch(request);
      if (response && response.ok && response.type === 'basic') {
        const cache = await caches.open(CACHE_NAME);
        cache.put(request, response.clone()).catch(() => {});
      }
      return response;
    } catch (error) {
      const cached = await caches.match(request);
      return cached || Response.error();
    }
  })());
});
