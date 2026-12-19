/*!
 * 운세복주머니 · 스토리텔링 롱폼 스튜디오 공유 코어 (longform-core.js)
 * ─ 60갑자 일진 · 12띠 전통 상성 계산 (쇼츠 스튜디오 docs/index.html 과 동일 로직)
 * ─ 오늘의 개운 포인트(행운 색·음식·숫자·피해야 할 말/행동)
 * ─ 《심리를 부탁해》 스타일 4장 스토리텔링 대본 + 장면 이미지/Pexels 프롬프트
 * ─ 롱폼 유튜브 제목·설명·타임스탬프·고정댓글 빌더
 * 쇼츠 스튜디오(index.html)와 롱폼 스튜디오(longform.html)가 함께 불러 씁니다.
 * (전역 오염을 피하려고 window.LongformCore 하나만 노출합니다.)
 */
(function (global) {
  'use strict';

  /* =====================================================================
     0. 기본 상수 (index.html 과 동일)
     ===================================================================== */
  const ZODIAC = [
    { key: 'rat', name: '쥐띠', animal: '쥐' }, { key: 'ox', name: '소띠', animal: '소' },
    { key: 'tiger', name: '호랑이띠', animal: '호랑이' }, { key: 'rabbit', name: '토끼띠', animal: '토끼' },
    { key: 'dragon', name: '용띠', animal: '용' }, { key: 'snake', name: '뱀띠', animal: '뱀' },
    { key: 'horse', name: '말띠', animal: '말' }, { key: 'goat', name: '양띠', animal: '양' },
    { key: 'monkey', name: '원숭이띠', animal: '원숭이' }, { key: 'rooster', name: '닭띠', animal: '닭' },
    { key: 'dog', name: '개띠', animal: '개' }, { key: 'pig', name: '돼지띠', animal: '돼지' },
  ];
  const GRADE_LABEL = { '○': '대길', '△': '무난', '!': '조심' };
  const STEMS = ['갑', '을', '병', '정', '무', '기', '경', '신', '임', '계'];
  const STEMS_HANJA = ['甲', '乙', '丙', '丁', '戊', '己', '庚', '辛', '壬', '癸'];
  const BRANCHES = ['자', '축', '인', '묘', '진', '사', '오', '미', '신', '유', '술', '해'];
  const BRANCHES_HANJA = ['子', '丑', '寅', '卯', '辰', '巳', '午', '未', '申', '酉', '戌', '亥'];
  const BRANCH_ANIMALS = ['쥐', '소', '호랑이', '토끼', '용', '뱀', '말', '양', '원숭이', '닭', '개', '돼지'];
  const WEEKDAYS = ['일', '월', '화', '수', '목', '금', '토'];
  const STEM_ELEMENTS = ['wood', 'wood', 'fire', 'fire', 'earth', 'earth', 'metal', 'metal', 'water', 'water'];
  const ELEMENT_META = {
    wood: { key: 'wood', ko: '목', hanja: '木', name: '나무', tone: '청록·비취 한옥 톤' },
    fire: { key: 'fire', ko: '화', hanja: '火', name: '불', tone: '단청 홍색 톤' },
    earth: { key: 'earth', ko: '토', hanja: '土', name: '흙', tone: '황금·황토 톤' },
    metal: { key: 'metal', ko: '금', hanja: '金', name: '쇠', tone: '먹색·은빛+금테 톤' },
    water: { key: 'water', ko: '수', hanja: '水', name: '물', tone: '깊은 남색·청자 톤' },
  };
  const ELEMENT_ORDER = ['wood', 'fire', 'earth', 'metal', 'water'];
  const ELEMENT_SPOKEN = {
    wood: '싱그러운 나무 기운이 도는', fire: '따뜻한 불기운이 도는', earth: '든든한 흙기운이 도는',
    metal: '단단한 쇠기운이 도는', water: '맑은 물기운이 도는',
  };
  const SEASON_BY_MONTH = { 12: 'winter', 1: 'winter', 2: 'winter', 3: 'spring', 4: 'spring', 5: 'spring', 6: 'summer', 7: 'summer', 8: 'summer', 9: 'autumn', 10: 'autumn', 11: 'autumn' };

  /* 전통 상성 정보 (index.html 과 동일) */
  const REL_INFO = {
    same: { relation: '본명일', grade: '○', labelName: '내 띠 날', summary: '오늘의 일진이 내 띠와 같아 기운과 존재감이 살아나는 날', help: '오늘의 일진 지지가 내 띠와 같은 날 (본명일)' },
    yukhap: { relation: '육합', grade: '○', labelName: '육합', summary: '오늘의 기운과 단짝처럼 잘 맞아 귀인·협력이 따르는 날', help: '오늘 기운과 단짝처럼 잘 맞는 관계 (자축·인해·묘술·진유·사신·오미)' },
    samhap: { relation: '삼합', grade: '○', labelName: '삼합', summary: '세 기운이 한 방향으로 모여 추진력과 성취가 잘 붙는 날', help: '세 기운이 한 방향으로 모이는 관계 (신자진·해묘미·인오술·사유축)' },
    chung: { relation: '상충', grade: '!', labelName: '상충', summary: '정반대 기운이 부딪히는 날이라 말실수·이동·성급한 결정을 피할 날', help: '정반대 기운이 부딪히는 관계 (자오·축미·인신·묘유·진술·사해)' },
    hyeong: { relation: '형', grade: '!', labelName: '형', summary: '기운이 다소 엇갈려 사소한 오해나 컨디션·약속을 한 번 더 살필 날', help: '기운이 서로 얽히며 예민해지기 쉬운 관계 (자묘·인사신·축술미 등)' },
    hae: { relation: '해', grade: '!', labelName: '해', summary: '기운이 다소 엇갈려 사소한 오해나 컨디션·약속을 한 번 더 살필 날', help: '기운이 엇갈려 오해가 생기기 쉬운 관계 (자미·축오·인사·묘진·신해·유술)' },
    pa: { relation: '파', grade: '△', labelName: '파', summary: '기운이 살짝 어긋나 일정·지출을 여유 있게 조정하면 좋은 날', help: '기운이 살짝 어긋나는 관계 (자유·축진·인해·묘오·사술·미신)' },
    pyeong: { relation: '평', grade: '△', labelName: '평', summary: '크게 부딪히지 않아 하던 일을 차분히 정리하기 좋은 무난한 날', help: '크게 부딪히지 않는 무난한 관계' },
  };
  const YUKHAP_PAIRS = [[0, 1], [2, 11], [3, 10], [4, 9], [5, 8], [6, 7]];
  const SAMHAP_GROUPS = [[8, 0, 4], [11, 3, 7], [2, 6, 10], [5, 9, 1]];
  const CHUNG_PAIRS = [[0, 6], [1, 7], [2, 8], [3, 9], [4, 10], [5, 11]];
  const HYEONG_PAIRS = [[0, 3, '자묘'], [2, 5, '인사'], [5, 8, '사신'], [2, 8, '인신'], [1, 10, '축술'], [7, 10, '술미'], [1, 7, '축미']];
  const HAE_PAIRS = [[0, 7], [1, 6], [2, 5], [3, 4], [8, 11], [9, 10]];
  const PA_PAIRS = [[0, 9], [1, 4], [2, 11], [3, 6], [5, 10], [7, 8]];
  const pairKey = (a, b) => (a < b ? a + '-' + b : b + '-' + a);
  const YUKHAP_MAP = {}; YUKHAP_PAIRS.forEach(([a, b]) => { YUKHAP_MAP[pairKey(a, b)] = `${BRANCHES[a]}${BRANCHES[b]} 육합`; });
  const CHUNG_MAP = {}; CHUNG_PAIRS.forEach(([a, b]) => { CHUNG_MAP[pairKey(a, b)] = `${BRANCHES[a]}${BRANCHES[b]} 상충`; });
  const HYEONG_MAP = {}; HYEONG_PAIRS.forEach(([a, b, l]) => { HYEONG_MAP[pairKey(a, b)] = `${l} 형`; });
  const HAE_MAP = {}; HAE_PAIRS.forEach(([a, b]) => { HAE_MAP[pairKey(a, b)] = `${BRANCHES[a]}${BRANCHES[b]} 해`; });
  const PA_MAP = {}; PA_PAIRS.forEach(([a, b]) => { PA_MAP[pairKey(a, b)] = `${BRANCHES[a]}${BRANCHES[b]} 파`; });
  function samhapGroupOf(b) { for (let i = 0; i < SAMHAP_GROUPS.length; i++) { if (SAMHAP_GROUPS[i].includes(b)) return i; } return -1; }

  /* =====================================================================
     1. 60갑자 일진 · 12띠 상성 계산 (index.html 과 동일)
     ===================================================================== */
  function dayGanji(dateStr) {
    const parts = String(dateStr).split('-').map(Number);
    const y = parts[0], m = parts[1], d = parts[2];
    const delta = Math.round((Date.UTC(y, m - 1, d) - Date.UTC(2000, 0, 1)) / 86400000);
    const idx = ((54 + delta) % 60 + 60) % 60;
    const stemIdx = idx % 10, branchIdx = idx % 12;
    const stem = STEMS[stemIdx], branch = BRANCHES[branchIdx];
    const hanja = STEMS_HANJA[stemIdx] + BRANCHES_HANJA[branchIdx];
    const animal = BRANCH_ANIMALS[branchIdx];
    const element = STEM_ELEMENTS[stemIdx];
    const em = ELEMENT_META[element];
    return {
      dateStr, idx, stemIdx, branchIdx, stem, branch, hanja, animal,
      element, elementKo: em.ko, elementHanja: em.hanja, elementName: em.name,
      elementLabel: `${em.ko}(${em.hanja})`,
      name: stem + branch,
      dayLabel: `${stem}${branch}(${hanja})일`,
      animalLabel: `${animal}의 날`,
      fullLabel: `${stem}${branch}(${hanja})일 · ${animal}의 날`,
    };
  }

  function zodiacRelation(g, zi) {
    const d = g.branchIdx, z = zi, k = pairKey(d, z);
    let cat, label;
    if (d === z) { cat = 'same'; label = `내 띠 날(${BRANCHES[d]}일)`; }
    else if (YUKHAP_MAP[k]) { cat = 'yukhap'; label = YUKHAP_MAP[k]; }
    else if (samhapGroupOf(d) === samhapGroupOf(z)) {
      cat = 'samhap';
      label = `${SAMHAP_GROUPS[samhapGroupOf(d)].map(i => BRANCHES[i]).join('')} 삼합`;
    }
    else if (CHUNG_MAP[k]) { cat = 'chung'; label = CHUNG_MAP[k]; }
    else if (HYEONG_MAP[k]) { cat = 'hyeong'; label = HYEONG_MAP[k]; }
    else if (HAE_MAP[k]) { cat = 'hae'; label = HAE_MAP[k]; }
    else if (PA_MAP[k]) { cat = 'pa'; label = PA_MAP[k]; }
    else { cat = 'pyeong'; label = `${BRANCHES[Math.min(d, z)]}${BRANCHES[Math.max(d, z)]} 평`; }
    const info = REL_INFO[cat];
    return { category: cat, relation: info.relation, grade: info.grade, label, summary: info.summary, help: info.help };
  }
  function allRelations(dateStr) {
    const g = dayGanji(dateStr);
    return ZODIAC.map((z, i) => ({ zodiacIndex: i, key: z.key, name: z.name, animal: z.animal, ...zodiacRelation(g, i) }));
  }

  function computeBirthYears(zi, targetYear) {
    const mod = (zi + 4) % 12;
    let latest = targetYear - 27;
    while (((latest % 12) + 12) % 12 !== mod) latest--;
    const count = latest >= 1994 ? 5 : 4;
    const years = [];
    for (let i = count - 1; i >= 0; i--) years.push(latest - 12 * i);
    return years;
  }
  function shortYears(years) { return years.map(y => String(y % 100).padStart(2, '0')).join('·'); }

  function dateLabelOf(dateStr) {
    const [y, m, d] = String(dateStr).split('-').map(Number);
    const wd = new Date(Date.UTC(y, m - 1, d)).getUTCDay();
    return `${m}월 ${d}일 ${WEEKDAYS[wd]}요일`;
  }
  function weekdayOf(dateStr) {
    const [y, m, d] = String(dateStr).split('-').map(Number);
    return WEEKDAYS[new Date(Date.UTC(y, m - 1, d)).getUTCDay()];
  }
  function todayStr() {
    const now = new Date();
    const kst = new Date(now.getTime() + (now.getTimezoneOffset() * 60000) + 9 * 3600000);
    const y = kst.getFullYear(), m = String(kst.getMonth() + 1).padStart(2, '0'), d = String(kst.getDate()).padStart(2, '0');
    return `${y}-${m}-${d}`;
  }
  function isValidDateStr(v) {
    const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(v || '').trim());
    if (!m) return false;
    const yy = Number(m[1]), mo = Number(m[2]), dd = Number(m[3]);
    const dt = new Date(Date.UTC(yy, mo - 1, dd));
    return yy >= 1900 && yy <= 2100 && dt.getUTCFullYear() === yy && dt.getUTCMonth() === mo - 1 && dt.getUTCDate() === dd;
  }

  /* =====================================================================
     2. 기본 문구 뱅크 (직접 만든 날짜일 때 로컬 폴백)
     ===================================================================== */
  const RELATION_BANK = {
    same: [
      ['내 띠 날, 기운이 활짝 열려요', '하고 싶던 일 자신 있게 해 봐요'],
      ['내 띠 날, 힘과 자신감이 넘쳐요', '평소 망설인 일 도전해 봐요'],
      ['내 기운이 가장 밝게 빛나요', '좋아하는 사람에게 마음 표현해요'],
      ['운이 내 편으로 기우는 날', '잡히는 기회 놓치지 마세요'],
    ],
    yukhap: [
      ['귀인이 도와주는 날이에요', '먼저 손 내밀면 더 좋아요'],
      ['사람과 사람이 잘 이어져요', '오래된 인연에 연락해 봐요'],
      ['반가운 소식이 귀를 두드려요', '메시지 한 번 더 확인해 보세요'],
      ['가족과의 대화가 순조로워요', '저녁에 한 끼 같이 나눠요'],
    ],
    samhap: [
      ['일이 술술 풀려 나가는 날이에요', '밀려 있던 일 순서대로 해요'],
      ['추진력이 좋아 결실이 보여요', '중요한 일은 오전에 밀고 가요'],
      ['기회가 여러 길로 열려요', '망설인 제안 받아들여 봐요'],
      ['협력운이 좋아 함께하면 커요', '동료에게 먼저 의논해 봐요'],
    ],
    chung: [
      ['변동이 생기기 쉬운 날이에요', '일정은 여유 있게 잡아 두세요'],
      ['말 한마디에 오해가 생겨요', '답장은 한 박자 늦게 보내요'],
      ['약속 시간이 엇갈릴 수 있어요', '조금 일찍 나서면 여유로워요'],
      ['중요한 결정은 내일로 미뤄요', '오늘은 한 템포 쉬어 가요'],
    ],
    hyeong: [
      ['감정이 날카로워지기 쉬워요', '말끝에 웃음을 붙여 보세요'],
      ['약속이나 규칙을 꼭 확인하세요', '서류와 계약은 꼼꼼히 봐요'],
      ['사소한 말다툼이 생길 수 있어요', '한 박자 쉬고 말해요'],
      ['몸의 피로가 감정으로 올라와요', '푹 쉬고 천천히 움직여요'],
    ],
    hae: [
      ['배신감을 느낄 수 있는 날이에요', '비밀은 가슴에 묻어 두세요'],
      ['뒤에서 말이 오갈 수 있어요', '구설에는 대꾸하지 않아요'],
      ['믿었던 사람에게 서운할 수 있어요', '좋은 쪽으로 들어 보세요'],
      ['약속이 어긋날 수 있어요', '확인 문자 한 번 더 보내요'],
    ],
    pa: [
      ['작은 일이 살짝 어긋날 수 있어요', '순서를 바꾸면 오히려 수월해요'],
      ['계획이 조금 틀어져도 전진하세요', '여유를 두고 다시 맞춰요'],
      ['지출이 살짝 새어 나갈 수 있어요', '필요한 것만 골라서 써요'],
      ['컨디션이 들쑥날쑥한 날이에요', '무리하지 말고 페이스 조절해요'],
    ],
    pyeong: [
      ['무난하게 흘러가는 하루예요', '서두르지 않고 순서대로 해요'],
      ['평소처럼만 하면 괜찮아요', '루틴을 지키면 마음이 편해요'],
      ['무난하지만 조용한 하루예요', '차 한 잔의 여유를 즐겨요'],
      ['주변과 비교하기 쉬운 날이에요', '내 걸음이면 충분해요'],
    ],
  };

  const TIP_OPENERS = {
    wood: {
      spring: ['새싹처럼 마음이 쑥쑥 트이는 날이에요', '봄볕처럼 기분이 환해지는 날이에요'],
      summer: ['푸른 나무 그늘이 반가운 날이에요', '초록빛처럼 생각이 맑아지는 날이에요'],
      autumn: ['결실을 향해 한 뼘 자라기 좋은 날이에요', '가을 나무처럼 차분히 익어 가는 날이에요'],
      winter: ['겨울 나무처럼 속을 단단히 채우는 날이에요', '눈 덮인 소나무처럼 곧은 마음이 드는 날이에요'],
    },
    fire: {
      spring: ['따뜻한 봄 햇살처럼 기분이 오르는 날이에요', '꽃샘추위를 녹이는 온기가 도는 날이에요'],
      summer: ['뜨거운 열정이 잘 통하는 날이에요', '활기찬 기분이 주변까지 번지는 날이에요'],
      autumn: ['따뜻한 온기가 결실을 밝혀 주는 날이에요', '가을 햇살처럼 포근한 날이에요'],
      winter: ['찬 바람 속에 온기를 나누기 좋은 날이에요', '모닥불처럼 마음이 따뜻해지는 날이에요'],
    },
    earth: {
      spring: ['새 흙을 만지는 듯 마음이 든든해지는 날이에요', '씨앗을 품은 흙처럼 넉넉한 날이에요'],
      summer: ['넉넉한 마음이 편안해지는 날이에요', '대지처럼 묵직한 중심이 잡히는 날이에요'],
      autumn: ['알찬 결실을 차분히 거두기 좋은 날이에요', '가을 들판처럼 넉넉한 날이에요'],
      winter: ['따뜻한 방처럼 포근한 날이에요', '겨울 창고를 채우듯 차곡차곡 쌓기 좋은 날이에요'],
    },
    metal: {
      spring: ['단단한 마음이 새 결심을 벼려 주는 날이에요', '깔끔하게 정리하면 길이 열리는 날이에요'],
      summer: ['반짝이는 기운이 재물을 부르는 날이에요', '칼날처럼 맑은 집중력이 돋는 날이에요'],
      autumn: ['결실을 단단히 묶기 좋은 날이에요', '깔끔한 마무리가 빛을 보는 날이에요'],
      winter: ['차가운 바람이 마음을 맑게 해 주는 날이에요', '단단한 마음으로 결정하기 좋은 날이에요'],
    },
    water: {
      spring: ['맑은 봄물처럼 생각이 잘 흐르는 날이에요', '봄비처럼 부드럽게 스며드는 날이에요'],
      summer: ['시원한 물줄기가 더위를 식혀 주는 날이에요', '계곡물처럼 시원하게 트이는 날이에요'],
      autumn: ['고요한 호수처럼 마음이 맑아지는 날이에요', '깊은 물처럼 생각이 익어 가는 날이에요'],
      winter: ['따뜻한 차 한 잔이 복을 부르는 날이에요', '맑은 물줄기가 마음을 씻어 주는 날이에요'],
    },
  };
  const TIP_ACTIONS = {
    wood: ['서두르지 말고 오늘 할 일 하나를 새로 시작해 보세요.', '오래 미뤄 둔 공부나 연락을 하나씩 챙겨 보세요.', '따뜻한 말 한마디를 먼저 건네 보세요.'],
    fire: ['고마운 마음을 솔직하게 표현해 보세요.', '따뜻한 차 한 잔으로 마음을 가라앉혀 보세요.', '귀한 사람에게 먼저 안부를 전해 보세요.'],
    earth: ['식사를 정해진 시간에 챙겨 먹어 보세요.', '가족이나 오랜 친구에게 연락해 보세요.', '하던 일을 끝까지 마무리하면 복이 와요.'],
    metal: ['책상과 서류를 깔끔하게 정리해 보세요.', '미뤄 둔 결정은 오늘 또렷하게 내려 보세요.', '지출 내역을 한 번 점검해 보세요.'],
    water: ['물 한 잔을 자주 마시고 잠깐 쉬어 가세요.', '망설이던 일은 작은 것부터 시작해 보세요.', '생각이 많을 땐 종이에 적어 정리해 보세요.'],
  };
  const seasonKeyOf = dateStr => SEASON_BY_MONTH[Number(String(dateStr).split('-')[1])] || 'winter';
  const dayOfYear = dateStr => {
    const [y, m, d] = String(dateStr).split('-').map(Number);
    return Math.round((Date.UTC(y, m - 1, d) - Date.UTC(y, 0, 1)) / 86400000) + 1;
  };
  function buildDailyTip(dateStr, salt = 0) {
    const g = dayGanji(dateStr);
    const season = seasonKeyOf(dateStr);
    const openers = (TIP_OPENERS[g.element] && TIP_OPENERS[g.element][season]) || TIP_OPENERS[g.element].winter;
    const actions = TIP_ACTIONS[g.element] || TIP_ACTIONS.earth;
    const yday = dayOfYear(dateStr), year = Number(String(dateStr).split('-')[0]);
    const s1 = g.idx * 37 + yday * 13 + year * 3 + salt * 7;
    const s2 = g.idx * 53 + yday * 17 + year * 7 + salt * 11;
    let opener = openers[((s1 % openers.length) + openers.length) % openers.length];
    const action = actions[((s2 % actions.length) + actions.length) % actions.length];
    if (!/[.!?]$/.test(opener)) opener += '.';
    if (!/[.!?]$/.test(action)) action += '.';
    return `${g.name}일인 오늘은 ${opener} ${action}`;
  }

  /* =====================================================================
     3. 오늘의 개운 포인트 (오행·일진 기반)
     ===================================================================== */
  const ELEMENT_OPENING = {
    wood: {
      luckyColor: { name: '초록·연두빛', hex: '#3F8F5C', desc: '초록색 소품이나 연두빛 차 한 잔을 곁들여 보세요' },
      luckyFoods: ['나물 비빔밥', '시금치 된장국', '녹차', '키위'],
      foodEn: 'green tea and a bowl of herb rice',
      foodPhrase: '녹차 한 잔',
      luckyNumber: '3 · 8',
      avoidTalk: '"그건 절대 안 돼요"처럼 단정해서 자르는 말',
      avoidAction: '밤늦게까지 뒤척이며 큰 결정을 내리기',
      luckyItem: '작은 화분이나 초록색 손수건',
      oneLiner: '초록빛을 곁에 두고, 오늘 할 일 하나만 가볍게 새로 시작해 보세요.',
      artGlow: 'fresh emerald green',
    },
    fire: {
      luckyColor: { name: '따뜻한 주황·복숭아빛', hex: '#E2724B', desc: '주황빛 머그컵이나 복숭아색 카드 한 장이 좋아요' },
      luckyFoods: ['호박죽', '생강차', '구운 고구마', '대추차'],
      foodEn: 'warm ginger tea and pumpkin porridge',
      foodPhrase: '생강차 한 잔',
      luckyNumber: '2 · 7',
      avoidTalk: '"왜 이제야 말해?"처럼 감정을 그대로 쏟아내는 말',
      avoidAction: '충동적으로 지르는 결제나 늦은 밤 야식',
      luckyItem: '따뜻한 차 한 잔이나 작은 조명',
      oneLiner: '따뜻한 차 한 잔으로 마음의 온도를 먼저 올려 보세요.',
      artGlow: 'warm amber-orange',
    },
    earth: {
      luckyColor: { name: '노랑·황토빛', hex: '#D9A441', desc: '노란색 메모지나 황토빛 소품을 눈에 띄는 곳에 두세요' },
      luckyFoods: ['누룽지', '단호박죽', '찹쌀떡', '미역국'],
      foodEn: 'roasted rice tea and sweet pumpkin porridge',
      foodPhrase: '누룽지 한 그릇',
      luckyNumber: '5 · 0',
      avoidTalk: '"다 내가 알아서 할게"처럼 혼자 다 떠안는 말',
      avoidAction: '끼니를 거르거나 중요한 결정을 서두르기',
      luckyItem: '노란색 메모지나 작은 손수건',
      oneLiner: '따뜻한 밥 한 끼를 천천히 챙겨 먹고, 중심을 잡아 보세요.',
      artGlow: 'golden honey',
    },
    metal: {
      luckyColor: { name: '흰색·은빛', hex: '#DDE3EC', desc: '흰 셔츠나 은빛 작은 액세서리를 하나 챙겨 보세요' },
      luckyFoods: ['배', '도라지 무침', '맑은 무국', '흰쌀밥'],
      foodEn: 'sliced Korean pear and clear radish soup',
      foodPhrase: '배 한 조각',
      luckyNumber: '4 · 9',
      avoidTalk: '날카롭게 틀린 점을 짚고 따지는 말',
      avoidAction: '뒤죽박죽인 책상·서류를 그대로 두기',
      luckyItem: '깔끔한 흰 손수건이나 금속 시계',
      oneLiner: '책상 위를 세 가지만 남기고 정리하면 머리가 맑아져요.',
      artGlow: 'cool silver-blue',
    },
    water: {
      luckyColor: { name: '파랑·남색', hex: '#3B6FB6', desc: '파란 펜이나 남색 머그컵을 오늘 곁에 두세요' },
      luckyFoods: ['미역국', '조개탕', '생선구이', '보리차'],
      foodEn: 'warm seaweed soup and barley tea',
      foodPhrase: '보리차 한 잔',
      luckyNumber: '1 · 6',
      avoidTalk: '"어차피 안 될 거야" 같은 부정적인 말을 먼저 던지기',
      avoidAction: '밤새 생각만 쌓아 두고 잠들지 못하기',
      luckyItem: '파란 펜이나 작은 물병',
      oneLiner: '물 한 잔을 천천히 마시며, 생각을 종이에 적어 흘려보내 보세요.',
      artGlow: 'deep calm blue',
    },
  };
  function openingPoints(elementKey) {
    const base = ELEMENT_OPENING[elementKey] || ELEMENT_OPENING.fire;
    return {
      element: elementKey,
      luckyColor: base.luckyColor,
      luckyFood: base.luckyFoods[0],
      luckyFoods: base.luckyFoods,
      foodEn: base.foodEn,
      foodPhrase: base.foodPhrase,
      luckyNumber: base.luckyNumber,
      avoidTalk: base.avoidTalk,
      avoidAction: base.avoidAction,
      luckyItem: base.luckyItem,
      oneLiner: base.oneLiner,
      artGlow: base.artGlow,
      // 화면 표시용 요약
      cards: [
        { icon: '🎨', label: '행운의 색', value: base.luckyColor.name, sub: base.luckyColor.desc, hex: base.luckyColor.hex },
        { icon: '🍲', label: '추천 음식', value: base.luckyFoods.slice(0, 2).join(' · '), sub: base.luckyFoods.slice(2).join(' · ') },
        { icon: '🔢', label: '행운의 숫자', value: base.luckyNumber, sub: '전화번호·시간·자리번호에 우연히 보이면 좋아요' },
        { icon: '💬', label: '피해야 할 말', value: base.avoidTalk, sub: '한 박자 쉬고 부드럽게 바꿔 말해 보세요' },
        { icon: '🚶', label: '피해야 할 행동', value: base.avoidAction, sub: '오늘은 여기서 한 번만 멈춰요' },
        { icon: '🧿', label: '개운 아이템', value: base.luckyItem, sub: base.oneLiner },
      ],
    };
  }

  /* =====================================================================
     4. 팩(pack) 정규화 — 쇼츠 스튜디오 핸드오프 / 직접 날짜 계산 공용
     ===================================================================== */
  function makeDefaultRows(dateStr) {
    const g = dayGanji(dateStr);
    const rels = allRelations(dateStr);
    const [y] = String(dateStr).split('-').map(Number);
    return rels.map((r, i) => {
      const bank = RELATION_BANK[r.category] || RELATION_BANK.pyeong;
      const pick = bank[((g.idx * 7 + i * 5 + y) % bank.length + bank.length) % bank.length];
      return {
        zodiacIndex: i, name: ZODIAC[i].name, animal: ZODIAC[i].animal,
        yearsText: shortYears(computeBirthYears(i, y)),
        line1: pick[0], line2: pick[1], icon: r.grade, grade: GRADE_LABEL[r.grade],
        relation: r.relation, category: r.category, basis: r.label, summary: r.summary,
      };
    });
  }
  function normalizePack(input, fallbackDate) {
    const inp = (input && typeof input === 'object') ? input : null;
    const date = isValidDateStr(inp && inp.date) ? inp.date : (isValidDateStr(fallbackDate) ? fallbackDate : todayStr());
    const g = dayGanji(date);
    const rels = allRelations(date);
    const base = makeDefaultRows(date);
    let rows = base;
    if (inp && Array.isArray(inp.rows) && inp.rows.length) {
      rows = base.map((def, i) => {
        const src = inp.rows.find(r => r && Number(r.zodiacIndex) === i) || inp.rows[i];
        if (!src || typeof src !== 'object') return def;
        const icon = ['○', '△', '!'].includes(src.icon) ? src.icon : def.icon;
        return {
          zodiacIndex: i, name: ZODIAC[i].name, animal: ZODIAC[i].animal,
          yearsText: String(src.yearsText || def.yearsText || '').trim(),
          line1: String(src.line1 || def.line1 || '').trim() || def.line1,
          line2: String(src.line2 || def.line2 || '').trim() || def.line2,
          icon, grade: GRADE_LABEL[icon] || def.grade,
          relation: String(src.relation || rels[i].relation || def.relation),
          category: String(src.category || rels[i].category || def.category),
          basis: String(src.basis || rels[i].label || def.basis),
          summary: String(src.summary || rels[i].summary || def.summary),
        };
      });
    }
    const tipRaw = inp && typeof inp.daily_tip === 'string' ? inp.daily_tip.trim() : '';
    const daily_tip = tipRaw || buildDailyTip(date);
    return {
      version: 1,
      date,
      dateLabel: dateLabelOf(date),
      savedAt: (inp && inp.savedAt) || null,
      ganji: {
        idx: g.idx, name: g.name, hanja: g.hanja, stem: g.stem, branch: g.branch,
        animal: g.animal, element: g.element, elementLabel: g.elementLabel,
        elementName: g.elementName, elementKo: g.elementKo, elementHanja: g.elementHanja,
        dayLabel: g.dayLabel, animalLabel: g.animalLabel, fullLabel: g.fullLabel,
      },
      daily_tip,
      rows,
    };
  }
  function groupRows(pack) {
    const rows = (pack && pack.rows) || [];
    return {
      caution: rows.filter(r => r.icon === '!'),
      great: rows.filter(r => r.icon === '○'),
      neutral: rows.filter(r => r.icon !== '!' && r.icon !== '○'),
    };
  }

  /* =====================================================================
     5. 《심리를 부탁해》 스타일 4장 스토리텔링 대본 + 장면 프롬프트
     ===================================================================== */
  const SCRIPT_READ_CPS = 7.8;
  function scriptReadSeconds(text) {
    const n = String(text || '').replace(/\s+/g, ' ').trim().length;
    return n ? n / SCRIPT_READ_CPS : 0;
  }
  const stripEnd = s => String(s || '').trim().replace(/[\s.。!?]+$/g, '');
  const sentence = s => { const t = String(s || '').trim(); return t ? (/[.!?。]$/.test(t) ? t : t + '.') : ''; };
  const shortName = name => String(name || '').replace(/띠$/, '');
  const clampText = (s, max) => { s = String(s || ''); return s.length > max ? s.slice(0, max - 1) + '…' : s; };

  function buildChapters(pack) {
    const g = pack.ganji;
    const [y, m, d] = pack.date.split('-').map(Number);
    const wd = weekdayOf(pack.date);
    const dateLabel = dateLabelOf(pack.date);
    const op = openingPoints(g.element);
    const grp = groupRows(pack);
    const cautionNames = grp.caution.map(r => r.name);
    const greatNames = grp.great.map(r => r.name);
    const cautionShort = grp.caution.map(r => shortName(r.name));
    const greatShort = grp.great.map(r => shortName(r.name));
    const spoken = ELEMENT_SPOKEN[g.element] || '좋은 기운이 도는';
    const tip = sentence(pack.daily_tip || buildDailyTip(pack.date));

    /* ── 1장: 오프닝 & 오늘의 일진·오행 총평 ── */
    const ch1 = {
      id: 'ch1', index: 0, badge: '1장 · 오늘의 기운',
      title: `1장 · ${m}월 ${d}일 ${wd}요일, 오늘의 기운`,
      subtitle: `${dateLabel} · ${g.name}(${g.hanja})일\n${g.elementKo}(${g.elementHanja}) ${g.elementName} 기운 · ${g.animal}의 날`,
      narration: `안녕하세요, 운세복주머니입니다. ${dateLabel}, 오늘은 ${g.name}일이에요. ${spoken} ${g.animal}의 날이죠. ${tip} 그럼 오늘의 열두 띠 이야기, 천천히 함께 시작해 볼게요.`,
      prompt: `Cozy hanok window with soft winter morning sunlight, a steaming cup of tea on a warm wooden table, a small brass teapot and a folded letter, ${op.artGlow} tones in the gentle light, quiet storytelling atmosphere, 16:9 cinematic photography, photorealistic, shallow depth of field, no text, no watermark`,
    };

    /* ── 2장: 오늘 '조심' 띠 이야기 & 개운법 ── */
    let ch2;
    if (grp.caution.length) {
      const first = grp.caution[0], second = grp.caution[1];
      ch2 = {
        id: 'ch2', index: 1, badge: '2장 · 조심 띠 & 개운법',
        title: `2장 · 오늘 조심할 띠 — ${cautionNames.join('·')}`,
        subtitle: `오늘 조심할 띠: ${cautionShort.join(' · ')}\n행운 색 ${op.luckyColor.name} · 추천 음식 ${op.luckyFoods[0]}`,
        narration: `오늘은 ${cautionNames.join(', ')}가 한 박자 마음을 살펴야 해요. ${first.name}는 ${stripEnd(first.line1)}. ${first.line2}. ${second ? `또 ${second.name}는 ${stripEnd(second.line1)}. ` : ''}아침에 서둘러 나가다 약속 시간을 착각하거나, 짧은 문자 한 줄에 괜히 서운해질 수 있거든요. 이럴 땐 답장을 한 박자 늦게 보내고, ${op.foodPhrase}을 곁들여 마음을 데워 보세요. 오늘의 행운 색은 ${op.luckyColor.name}이에요.`,
        prompt: `Quiet warm kitchen in the morning, a person pausing to enjoy ${op.foodEn} beside a sunlit window, smartphone face down on the wooden table, calm and reassuring mood, ${op.artGlow} accents, cozy Korean apartment, 16:9 cinematic photography, photorealistic, no text, no watermark`,
      };
    } else {
      ch2 = {
        id: 'ch2', index: 1, badge: '2장 · 마음 다스리기',
        title: '2장 · 오늘은 흔들림 없이 잔잔한 날',
        subtitle: `오늘은 조심 등급 띠가 없어요\n그래도 한 박자 여유는 챙겨요`,
        narration: `오늘은 유독 조심해야 할 띠가 없을 만큼 잔잔한 기운이 흐르는 날이에요. 그래도 마음이 살짝 예민해질 수 있으니, 대답을 한 박자 늦추고 ${op.foodPhrase}을 곁들여 마음을 데워 보세요. 오늘의 행운 색은 ${op.luckyColor.name}이에요.`,
        prompt: `Calm Korean kitchen at a quiet morning, ${op.foodEn} on a wooden table, soft sunlight through the window, peaceful and steady mood, ${op.artGlow} accents, 16:9 cinematic photography, photorealistic, no text, no watermark`,
      };
    }

    /* ── 3장: 오늘 '대길' 띠 이야기 & 기회 잡는 법 ── */
    let ch3;
    if (grp.great.length) {
      const gf = grp.great[0], gs = grp.great[1];
      ch3 = {
        id: 'ch3', index: 2, badge: '3장 · 대길 띠 & 기회',
        title: `3장 · 오늘 대길 띠 — ${greatNames.join('·')}`,
        subtitle: `오늘 대길: ${greatShort.join(' · ')}\n${clampText(stripEnd(gf.line2), 26)} — 작은 용기가 복을 불러요`,
        narration: `반대로 오늘 기운이 활짝 열리는 띠도 있어요. 바로 ${greatNames.join(', ')}예요. ${gf.name}는 ${stripEnd(gf.line1)}. ${gf.line2}. ${gs ? `또 ${gs.name}는 ${stripEnd(gs.line1)}. ` : ''}미뤄 두었던 연락을 먼저 건네거나, 점심시간에 동료에게 따뜻한 한마디를 건네는 작은 용기가 오늘의 복을 키워 줘요. 기회가 보이면 한 박자만 더 앞으로 나서 보세요.`,
        prompt: `Bright afternoon street in Seoul, two friends smiling and greeting each other with takeaway coffee cups, warm sunlight and ${op.artGlow} accents, tiny golden sparkles in the air, hopeful storytelling mood, 16:9 cinematic photography, photorealistic, no text, no watermark`,
      };
    } else {
      ch3 = {
        id: 'ch3', index: 2, badge: '3장 · 작은 기회 잡기',
        title: '3장 · 오늘의 작은 기회를 잡는 법',
        subtitle: `오늘은 대길 띠가 따로 없어요\n평범한 하루 속 작은 기회를 봐요`,
        narration: `오늘은 유독 대길 등급이 붙은 띠는 없지만, 평범한 하루 속에도 작은 기회는 숨어 있어요. 행운의 숫자 ${op.luckyNumber}을 떠올리거나 ${op.luckyItem}을 챙겨 보고, 미뤄 둔 연락 하나를 먼저 건네 보세요. 작은 용기가 복을 불러옵니다.`,
        prompt: `Warm afternoon street in Seoul, a person smiling while sending a message on the phone outside a small cafe, ${op.artGlow} accents, subtle hopeful light, 16:9 cinematic photography, photorealistic, no text, no watermark`,
      };
    }

    /* ── 4장: 12띠 전체 핵심 요약 & 따뜻한 마무리 ── */
    const summary = pack.rows.map(r => `${r.name}는 ${stripEnd(r.line1)}.`).join(' ');
    const groupBits = [];
    if (greatNames.length) groupBits.push(`대길은 ${greatNames.join(', ')}`);
    if (cautionNames.length) groupBits.push(`조심은 ${cautionNames.join(', ')}`);
    const groupLine = groupBits.length ? `정리하면 ${groupBits.join(', ')}예요.` : '';
    const ch4 = {
      id: 'ch4', index: 3, badge: '4장 · 12띠 요약 & 마무리',
      title: '4장 · 12띠 전체 핵심 요약 & 따뜻한 마무리',
      subtitle: `대길 ${greatShort.join('·') || '-'} · 조심 ${cautionShort.join('·') || '-'}\n오늘도 당신 편인 따뜻한 하루가 되길`,
      narration: `마지막으로 오늘의 열두 띠를 한 줄씩 정리해 드릴게요. ${summary} ${groupLine} 오늘도 당신 편인 따뜻한 하루가 되길 바랄게요. 좋아요와 구독은 큰 힘이 됩니다.`,
      prompt: `Cozy winter evening living room lit by a warm lamp, twelve small zodiac animal figurines arranged on a wooden table beside a cup of tea, peaceful and grateful storytelling mood, ${op.artGlow} tones, 16:9 cinematic photography, photorealistic, no text, no watermark`,
    };

    return [ch1, ch2, ch3, ch4];
  }

  /* =====================================================================
     6. 전체 대본·프롬프트 복사 텍스트 / 유튜브 메타데이터
     ===================================================================== */
  function fmtSec(s) { return `${Math.max(0, Number(s) || 0).toFixed(1)}초`; }
  function fmtClock(sec) {
    const s = Math.max(0, Math.round(Number(sec) || 0));
    const mm = String(Math.floor(s / 60)).padStart(2, '0');
    const ss = String(s % 60).padStart(2, '0');
    return `${mm}:${ss}`;
  }
  function buildFullScriptText(pack, chapters, durations) {
    const g = pack.ganji;
    const op = openingPoints(g.element);
    const grp = groupRows(pack);
    const dur = Array.isArray(durations) && durations.length === chapters.length ? durations : chapters.map(() => 15);
    const lines = [];
    lines.push('🧧 운세복주머니 · 스토리텔링 롱폼 대본 & 장면 프롬프트');
    lines.push(`📅 ${dateLabelOf(pack.date)} · ${g.fullLabel} · ${g.elementLabel} ${g.elementName} 기운`);
    lines.push(`💡 오늘의 한 줄 팁: ${pack.daily_tip}`);
    lines.push('');
    lines.push('■ 오늘의 개운 포인트');
    lines.push(`· 행운의 색: ${op.luckyColor.name} — ${op.luckyColor.desc}`);
    lines.push(`· 추천 음식: ${op.luckyFoods.join(', ')}`);
    lines.push(`· 행운의 숫자: ${op.luckyNumber}`);
    lines.push(`· 피해야 할 말: ${op.avoidTalk}`);
    lines.push(`· 피해야 할 행동: ${op.avoidAction}`);
    lines.push(`· 개운 한마디: ${op.oneLiner}`);
    lines.push('');
    lines.push('■ 오늘의 띠');
    lines.push(`· 대길: ${grp.great.map(r => r.name).join(', ') || '없음'}`);
    lines.push(`· 조심: ${grp.caution.map(r => r.name).join(', ') || '없음'}`);
    lines.push(`· 무난: ${grp.neutral.map(r => r.name).join(', ') || '없음'}`);
    lines.push('');
    let elapsed = 0;
    chapters.forEach((ch, i) => {
      const d = Number(dur[i]) || 15;
      const read = scriptReadSeconds(ch.narration);
      lines.push('════════════════════════════════════');
      lines.push(`[${ch.title || (i + 1) + '장'}]`);
      lines.push(`⏱ 타임스탬프 ${fmtClock(elapsed)} · 영상 길이 ${fmtSec(d)} · 예상 낭독 ${fmtSec(read)} (${String(ch.narration || '').replace(/\s+/g, ' ').trim().length}자)`);
      lines.push('');
      lines.push('▶ 자막 (2줄)');
      lines.push(String(ch.subtitle || '').trim());
      lines.push('');
      lines.push('▶ 나레이션 대본');
      lines.push(String(ch.narration || '').trim());
      lines.push('');
      lines.push('▶ 장면 이미지 / Pexels 프롬프트');
      lines.push(String(ch.prompt || '').trim());
      lines.push('');
      elapsed += d;
    });
    lines.push('════════════════════════════════════');
    lines.push(`총 길이 약 ${fmtSec(elapsed)} (${fmtClock(elapsed)}) · 운세복주머니`);
    return lines.join('\n');
  }

  function buildYoutubeMeta(pack, chapters, durations) {
    const g = pack.ganji;
    const dur = Array.isArray(durations) && durations.length === chapters.length ? durations : chapters.map(() => 15);
    const grp = groupRows(pack);
    const dateLabel = dateLabelOf(pack.date);
    const [, m] = pack.date.split('-').map(Number);
    let title = `${dateLabel} 오늘의 띠별 운세 | ${g.name}일 ${g.animal}의 날 · 운세복주머니`;
    if (title.length > 100) title = title.slice(0, 99) + '…';
    let elapsed = 0;
    const stamps = chapters.map((ch, i) => {
      const stamp = `${fmtClock(elapsed)} ${ch.title || `${i + 1}장`}`;
      elapsed += Number(dur[i]) || 15;
      return stamp;
    });
    const hashtags = ['#오늘의운세', '#띠별운세', '#' + m + '월운세', '#운세복주머니', '#12띠운세', '#이야기운세', '#오늘운세'];
    const greatNames = grp.great.map(r => r.name).join(', ') || '없음';
    const cautionNames = grp.caution.map(r => r.name).join(', ') || '없음';
    const descLines = [
      `${dateLabel}, 운세복주머니가 오늘의 기운을 따뜻한 이야기로 풀어 드립니다.`,
      '',
      `오늘은 ${g.fullLabel}, ${g.elementLabel} ${g.elementName} 기운이 도는 날이에요.`,
      pack.daily_tip,
      '',
      `🍀 대길 띠: ${greatNames}`,
      `🧡 조심 띠: ${cautionNames}`,
      '',
      '⏱ 타임스탬프',
      ...stamps,
      '',
      '일진과 12띠 전통 상성으로 계산한 재미와 참고용 콘텐츠입니다. 오늘도 따뜻한 하루 보내세요!',
      hashtags.join(' '),
    ];
    const description = descLines.join('\n').slice(0, 5000);
    const comment = '오늘 내 띠는 대길인가요, 조심인가요? 댓글에 띠와 함께 "복 받아 갑니다!" 남겨 주시면 기분 좋은 일이 찾아올 거예요 🧧';
    const text = [
      '[제목]', title, '',
      '[설명]', description, '',
      '[타임스탬프]', stamps.join('\n'), '',
      '[고정 댓글]', comment, '',
      '[해시태그]', hashtags.join(' '), '',
    ].join('\n');
    return { title, description, timestamps: stamps, timestampText: stamps.join('\n'), comment, hashtags, text };
  }

  /* =====================================================================
     7. 내보내기
     ===================================================================== */
  global.LongformCore = {
    // constants
    ZODIAC, GRADE_LABEL, ELEMENT_META, ELEMENT_ORDER, ELEMENT_SPOKEN, WEEKDAYS, ELEMENT_OPENING,
    SCRIPT_READ_CPS,
    // ganji
    dayGanji, allRelations, computeBirthYears, shortYears, dateLabelOf, weekdayOf, todayStr, isValidDateStr,
    // pack
    makeDefaultRows, normalizePack, groupRows, buildDailyTip, openingPoints,
    // story
    buildChapters, buildFullScriptText, buildYoutubeMeta,
    scriptReadSeconds, fmtSec, fmtClock, shortName, stripEnd,
  };
})(typeof window !== 'undefined' ? window : globalThis);
