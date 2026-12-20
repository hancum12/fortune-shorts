"""중국어(zh)·영어(en) 버전 운세 문구 뱅크 · 오늘의 팁 · 나레이션 대본 문구.

한국어(ko) 문구 뱅크는 기존처럼 generator.RELATION_BANK / fortune_generator.py 에 있고,
이 모듈은 글로벌 버전(zh: 十二生肖, en: 12 Western Zodiac signs)의 문구만 담는다.
"""
from __future__ import annotations

# --------------------------------------------------------------------------- #
# 1) 중국어(简体中文) — 十二生肖 상성별 두 줄 운세 (8개 상성 × 12쌍)
#    same=本命日(○大吉), yukhap=六合(○), samhap=三合(○),
#    chung=冲(!注意), hyeong=刑(!), hae=害(!), pa=破(△平稳), pyeong=平(△)
# --------------------------------------------------------------------------- #
ZH_RELATION_BANK: dict[str, list[tuple[str, str]]] = {
    "same": [
        ("本命日气场全开", "想做的事大胆去试"),
        ("今天就是你的主场", "自信与活力满满"),
        ("好运主动找上门", "记得笑着接住它"),
        ("干劲十足的今天", "重要的事大胆推进"),
        ("为自己花点心思", "喜欢的就放心去做"),
        ("好运站在你这边", "机会来了别犹豫"),
        ("状态在线效率高", "迈出第一步正好"),
        ("心情明朗笑口开", "把好气分享给身边人"),
        ("气场最旺的一天", "关键决定放心拍板"),
        ("身心轻盈精神好", "出门走走更顺心"),
        ("做事干脆又利落", "拖很久的事今天定"),
        ("属你最亮的今天", "喜欢的人多聊几句"),
    ],
    "yukhap": [
        ("贵人在暗中相助", "主动开口更顺利"),
        ("人缘特别旺的一天", "老朋友联系一下"),
        ("互相帮忙效率高", "有事直说别客气"),
        ("好消息悄悄传来", "消息再看一眼别漏"),
        ("和气生财的日子", "笑着说好准没错"),
        ("一句话就能暖心", "记得把感谢说出口"),
        ("合作起来特别顺", "专注自己那部分"),
        ("新的缘分悄悄来", "聚会时容易遇到好事"),
        ("长辈贵人很照顾", "谦虚道谢更添福"),
        ("家人沟通很顺畅", "晚上一起吃顿饭"),
        ("洽谈签约都顺", "合同条款细心核对"),
        ("你能给别人力量", "夸一句对方更开心"),
    ],
    "samhap": [
        ("事情推进特别顺", "积压的事按顺序做"),
        ("合作运很旺", "先和同事商量一下"),
        ("行动力带来成果", "重要的事上午搞定"),
        ("多条路通向机会", "别拒绝新提议"),
        ("财运跟着来", "计划好的开销再核对"),
        ("人脉带你开路", "约见朋友有好消息"),
        ("专注力很在线", "先远离干扰源"),
        ("努力开始见回报", "把手尾收好更圆满"),
        ("思路清晰办法多", "一件一件慢慢解"),
        ("适合向前一步", "先从小目标做起"),
        ("好口碑传得快", "大方展示你的成果"),
        ("团队里闪闪发光", "发挥彼此的长处"),
    ],
    "chung": [
        ("计划容易有变动", "行程别排太满"),
        ("一句话容易生误会", "回复慢半拍更稳"),
        ("出门别太赶时间", "路口一定看清楚"),
        ("约期可能被打乱", "再发条消息确认"),
        ("情绪容易上头", "深呼吸再开口"),
        ("开车出行多留意", "慢一点更安全"),
        ("遇事别硬碰硬", "今天先缓一缓"),
        ("计划可能跑偏", "提前备好备选方案"),
        ("时间容易对不上", "早点出门更从容"),
        ("电话消息别漏看", "通知再确认一遍"),
        ("随身物品别落下", "出门前摸一摸口袋"),
        ("心情起伏易出错", "重要决定留到明天"),
    ],
    "hyeong": [
        ("情绪容易变急", "说话带上三分笑"),
        ("小事上容易敏感", "深呼吸再回应"),
        ("约定规则要看清", "文件和合同仔细读"),
        ("别让误会越积越深", "今天先忍一句"),
        ("小事容易拌嘴", "慢半拍再说话"),
        ("累了情绪容易上来", "好好休息慢慢走"),
        ("和前辈意见可能不合", "谦虚听一听"),
        ("细心检查少出错", "慢一点最稳妥"),
        ("心情容易低落", "听听喜欢的歌转换一下"),
        ("有理也让人三分", "争执能避就避"),
        ("安抚一下敏感的心", "出门散散步就好"),
        ("不守规矩易出错", "照章办事最稳"),
    ],
    "hae": [
        ("别把心事全说出去", "秘密留在心里更稳"),
        ("背后可能有人议论", "闲话不必去理会"),
        ("信任的人可能让你失望", "往好处想一想"),
        ("别轻易听信传言", "再多方确认一下"),
        ("饮食用药多注意", "辛辣刺激少吃一点"),
        ("信任的事要留心", "沟通确认做仔细"),
        ("陌生链接别乱点", "谈钱要多留个心眼"),
        ("受点委屈也别计较", "笑一笑就过去了"),
        ("约期可能对不上", "再发条消息确认"),
        ("容易被人误解", "话说得再体贴些"),
        ("别被流言带着走", "只看事实再判断"),
        ("多和同伴核对", "别一个人硬扛"),
    ],
    "pa": [
        ("小事可能有点不顺", "换个顺序反而更顺"),
        ("计划略有偏差", "留点余量慢慢调"),
        ("状态起伏不定", "别勉强自己注意节奏"),
        ("事情可能中途被打断", "先把手头的做完"),
        ("花销容易悄悄溜走", "只买真正需要的"),
        ("有时注意力难集中", "歇一会儿再继续"),
        ("周围有点乱糟糟", "一次只做一件事"),
        ("结果也许没想象中好", "小确幸也值得开心"),
        ("约定可能推迟", "先把别的事做好"),
        ("想的事有点多", "写下来理一理"),
        ("下午容易没精神", "喝杯水伸伸懒腰"),
        ("照顾好身体状态", "早点睡最实在"),
    ],
    "pyeong": [
        ("平平安安的一天", "按顺序慢慢来就好"),
        ("身体可能有点沉", "穿暖和些慢慢走"),
        ("熟悉的路最安心", "新事可以下周再做"),
        ("照平常来就很好", "保持节奏心里踏实"),
        ("手头的活先放一放", "挑最重要的先做"),
        ("情绪有点小起伏", "决定放到晚上以后"),
        ("周围热闹心有点乱", "深呼吸按自己的步调"),
        ("小失误别太在意", "谁都会有拍拍灰就好"),
        ("想得有点多的一天", "把想法写在纸上"),
        ("平淡安静的一天", "享受一杯茶的悠闲"),
        ("事情没按快慢来", "别催自己等一等"),
        ("和昨天差不多", "听听喜欢的歌放松"),
    ],
}

# --------------------------------------------------------------------------- #
# 2) 영어(en) — 12 Western zodiac signs 요소 상성별 두 줄 운세
#    trine=같은 원소(○ Great), boost=요일 지배 원소(○), flow=상생 원소(△),
#    clash=상극 원소(! Careful), neutral=중립(△)
# --------------------------------------------------------------------------- #
EN_RELATION_BANK: dict[str, list[tuple[str, str]]] = {
    "trine": [
        ("Your element is in full flow today", "Go after what you really want"),
        ("Everything lines up in your favor", "Say yes to the open door"),
        ("Your confidence is magnetic today", "Take the lead and shine"),
        ("Luck finds you right where you are", "Trust your first instinct"),
        ("This is your kind of day", "Make the bold move you've eyed"),
        ("You're in your element today", "Spend your energy on what matters"),
        ("Good news is headed your way", "Keep your phone close and smile"),
        ("Doors open when you knock today", "Reach out first, it pays off"),
        ("You feel grounded and ready", "Lock in the plan you love"),
        ("The odds are on your side today", "Treat yourself a little"),
        ("Your vibe draws good people in", "Start that conversation first"),
        ("A lucky day to make it official", "Commit to what you've planned"),
    ],
    "boost": [
        ("The ruling planet lights your path", "Show up and stand tall"),
        ("Extra spark from the day's ruler", "Say what you've held back"),
        ("Your energy turns heads today", "Take the spotlight for once"),
        ("A surge of drive pushes you on", "Tackle the hard thing first"),
        ("Warm applause is waiting for you", "Share your work with pride"),
        ("Ruling-planet power is on your side", "Make that call you've delayed"),
        ("Your inner flame burns bright today", "Go for the win you want"),
        ("Confidence and luck both get a boost", "Wear something bold"),
        ("The sky is cheering for you today", "Ask for the favor"),
        ("Your passion is contagious today", "Invite friends to join in"),
        ("A fire-up day for your big goals", "Double down on your plan"),
        ("Step forward, the spotlight is yours", "Challenge yourself a little"),
    ],
    "flow": [
        ("A gentle flow carries you along", "Ride the wave, don't force it"),
        ("Helpful people cross your path", "Accept the help you're offered"),
        ("Small steps add up nicely today", "Keep the rhythm going"),
        ("A calm pace keeps things smooth", "Do one thing at a time"),
        ("Good conversations come easy today", "Text someone you miss"),
        ("Steady progress beats rushing", "Finish what's already started"),
        ("Your mood stays even and clear", "Enjoy a quiet cup of tea"),
        ("Everything moves at a pleasant pace", "Stick with your routine"),
        ("A kind word lifts your whole day", "Give a compliment freely"),
        ("Plans go smoother with a little prep", "Check details before noon"),
        ("Balance is your superpower today", "Say no to one extra thing"),
        ("An easygoing day with a soft landing", "Wrap up early and relax"),
    ],
    "clash": [
        ("Your element meets a little friction", "Slow down and speak kindly"),
        ("Plans may not land as expected", "Keep a backup plan handy"),
        ("Small misunderstandings are likely", "Read that message twice"),
        ("Don't rush the morning commute", "Leave five minutes early"),
        ("Overthinking is a real temptation", "Stop and take three deep breaths"),
        ("People may not see things your way", "Listen first, then explain"),
        ("A pushy approach will backfire", "Take a step back and wait"),
        ("Impulse spending is a risk today", "Sleep on any big purchase"),
        ("Keep important decisions simple", "Write things down and verify"),
        ("Tempers can flare for no reason", "Reply an hour later instead"),
        ("Things may feel out of sync", "It's okay to do less today"),
        ("Watch out for dropped details", "Double-check keys and plans"),
    ],
    "neutral": [
        ("A calm, even day is ahead", "Keep moving at your own pace"),
        ("Nothing needs to be rushed today", "Cross one thing off your list"),
        ("A peaceful day to keep things steady", "Stay with your usual routine"),
        ("An ordinary day can be a good day", "Find a small thing to enjoy"),
        ("Your pace is just right today", "Block out distractions and focus"),
        ("A quiet day is good for the mind", "Clear your desk and calendar"),
        ("Not every day needs fireworks", "Rest well and recharge"),
        ("Clear your plate a little today", "Finish the smallest task first"),
        ("A steady mood keeps things easy", "Skip the drama, stay neutral"),
        ("Take time for a slow lunch", "Step outside for a short walk"),
        ("Do the basics and feel good", "Stay in and watch something fun"),
        ("A simple day with simple wins", "Be kind to yourself today"),
    ],
}

# --------------------------------------------------------------------------- #
# 3) 중국어 오늘의 팁 (오행 5 × 계절 4 × 3개 도입 + 오행별 6개 실천 조언)
# --------------------------------------------------------------------------- #
ZH_TIP_OPENERS: dict[str, dict[str, list[str]]] = {
    "wood": {
        "spring": ["像新芽一样，心情悄悄舒展开来", "春天的气息让你整个人都轻快起来", "新的开始正适合今天"],
        "summer": ["绿树成荫，心里也多了份清凉", "像盛夏的枝叶一样充满生机", "清新的微风带来好心情"],
        "autumn": ["像秋天的树一样，稳稳地收获成长", "正是耕耘见成果的好时节", "秋高气爽，思路格外清晰"],
        "winter": ["像冬天的树一样，把根扎稳", "在寒冷里悄悄积蓄力量", "新春的种子正适合今天种下"],
    },
    "fire": {
        "spring": ["温暖的春光让人心情明亮", "一句暖心的话带来好运气", "充满活力的一天开始了"],
        "summer": ["热情挡不住，做什么都带劲", "记得给心情降降温", "阳光满满，干劲十足"],
        "autumn": ["温暖的光照亮了收获的路", "适合安静地发光发热", "秋日暖阳让人安心"],
        "winter": ["寒风中送出一份温暖正合适", "一句贴心话胜过千言万语", "像炉火一样把心里烤暖"],
    },
    "earth": {
        "spring": ["脚踏实地的感觉让人安心", "慢慢来，稳稳走，好运自然来", "像春雨润土一样，默默蓄力"],
        "summer": ["心宽日子稳，做事更从容", "汗水不会白流，收获正在路上", "大地一样的踏实感陪着你"],
        "autumn": ["正是收成入库的好日子", "适合守住钱包和成果", "像秋日的田野一样丰盈"],
        "winter": ["像暖屋一样让人踏实", "慢慢囤积，来年不愁", "注意保暖，福气自来"],
    },
    "metal": {
        "spring": ["清爽的决定带来新气象", "把计划理清楚，路就顺了", "果断一点，好运就来了"],
        "summer": ["思路清爽，财运跟着来", "整理收拾也能带来好成绩", "专注做事最有效率"],
        "autumn": ["秋风一吹，头脑格外清醒", "把成果收好，别留遗憾", "干净利落地收尾最加分"],
        "winter": ["冷风让人清醒果断", "把这一年好好理一理", "该拍板的事今天就定下"],
    },
    "water": {
        "spring": ["春水初生，思路也活络起来", "顺其自然，反而更顺", "像春雨一样温柔地滋润身边"],
        "summer": ["一捧凉水赶走暑气", "像水一样灵活，怎么走都行", "清澈的思路带来智慧"],
        "autumn": ["像平静的湖面一样心里透亮", "顺着水势走，事情自然解开", "想得越深，收获越大"],
        "winter": ["冰下细流，静静蓄力", "捧一杯热茶，福气就来了", "清水洗心，烦恼散去"],
    },
}

ZH_TIP_ACTIONS: dict[str, list[str]] = {
    "wood": [
        "别着急，今天先从小事开始做起。",
        "把一直拖着的事挑一件去完成。",
        "主动给身边的人一句温暖的问候。",
        "去户外呼吸几口新鲜空气吧。",
        "定个小计划，一步一步往前走。",
        "给自己充充电，学点新东西。",
    ],
    "fire": [
        "遇事慢半拍，说话温柔一点。",
        "把感谢大胆说出口，好运加倍。",
        "喝杯热茶，让心慢慢静下来。",
        "给重要的人发一句问候。",
        "做事一件一件来，别图快。",
        "冲动消费先放一放。",
    ],
    "earth": [
        "三餐要按时，好好吃饭。",
        "把家里收拾整洁，心情也会变好。",
        "大决定别急着做，多想一天。",
        "给家人或老朋友打个电话。",
        "注意保暖，晚上早点休息。",
        "花钱花在刀刃上，稳稳当当。",
    ],
    "metal": [
        "把桌面和文件整理得干干净净。",
        "一直犹豫的决定，今天干脆定下。",
        "说话简短又温柔，效果更好。",
        "看看账本，理一理开销。",
        "约好时间就提前五分钟出门。",
        "把不用的东西清理掉一件。",
    ],
    "water": [
        "多喝几杯温水，累了就歇一歇。",
        "拿不定主意的事，先从小处着手。",
        "思绪乱的时候，拿纸写下来。",
        "顺其自然，灵活应对。",
        "安静地散散步，放空一下。",
        "多听听身边人的建议。",
    ],
}

ZH_TIP_TAILS: dict[str, str] = {
    "wood": "小举动带来好运气。",
    "fire": "温暖的心会带来福气。",
    "earth": "稳稳当当自然有福。",
    "metal": "清爽利落好运来。",
    "water": "心静自然好运来。",
}

ZH_ELEMENT_SPOKEN: dict[str, str] = {
    "wood": "生机勃勃的木气",
    "fire": "温暖的火气",
    "earth": "稳重的土气",
    "metal": "清爽的金气",
    "water": "灵动的水气",
}

ZH_NARRATION_CTA = "找到你的生肖，双击接福！"
ZH_NARRATION_CTA_SHORT = "找到你的生肖，双击接福！"

# --------------------------------------------------------------------------- #
# 4) 영어 오늘의 팁 (웨스턴 원소 4 × 계절 4 × 3개 도입 + 원소별 6개 실천 조언)
# --------------------------------------------------------------------------- #
EN_TIP_OPENERS: dict[str, dict[str, list[str]]] = {
    "fire": {
        "spring": ["A warm spark gets your ideas moving", "The spring sun lifts your energy today", "A little courage goes a long way today"],
        "summer": ["The summer heat matches your inner fire", "Passion runs high and things click today", "Your energy is contagious today"],
        "autumn": ["A warm glow lights up your goals today", "A steady flame keeps you going today", "Golden light makes everything clearer today"],
        "winter": ["A cozy fire warms the heart today", "Warm words melt the cold today", "Your inner spark keeps you bright today"],
    },
    "earth": {
        "spring": ["Fresh soil makes a solid start today", "Slow and steady roots you today", "A grounded heart brings good things today"],
        "summer": ["Rich earth keeps your feet planted today", "Steady habits pay off today", "Nature's calm patience guides you today"],
        "autumn": ["Harvest season rewards your steady work today", "It's a good day to gather what you've grown", "Solid ground makes savings grow today"],
        "winter": ["Warm shelter keeps you safe and calm today", "A quiet, grounded day restores your strength", "Slow down and rest like the frozen earth"],
    },
    "air": {
        "spring": ["A fresh breeze clears your mind today", "New ideas float in like spring air", "Light thoughts travel far today"],
        "summer": ["A cool breeze refreshes your thoughts today", "Clear air helps conversations flow today", "Curiosity opens new doors today"],
        "autumn": ["Crisp autumn air sharpens your focus", "A clear mind sees the big picture today", "Fresh ideas drift in with the wind"],
        "winter": ["Cold, clear air makes thinking sharp today", "A quiet mind hears its own voice today", "Let busy thoughts blow away today"],
    },
    "water": {
        "spring": ["Spring rain gently waters your dreams", "Let your feelings flow like a stream today", "A soft rain washes worries away today"],
        "summer": ["Cool water calms the summer heat today", "Go with the flow and things work out", "Clear blue water brings a fresh mood today"],
        "autumn": ["A calm lake reflects what matters today", "Quiet water runs deep and wise today", "Let go and drift like autumn clouds"],
        "winter": ["Still water beneath the ice keeps moving", "A warm cup of tea soothes your soul today", "Rest like nature and recharge today"],
    },
}

EN_TIP_ACTIONS: dict[str, list[str]] = {
    "fire": [
        "Take one small bold step today.",
        "Share a warm compliment with someone.",
        "Pause before reacting to a small annoyance.",
        "Put your energy into one important task.",
        "Call someone who always makes you smile.",
        "Skip impulse buys and keep your focus.",
    ],
    "earth": [
        "Eat at your usual time and keep it simple.",
        "Tidy one small corner of your space.",
        "Sleep on a big decision for one more day.",
        "Send a quick message to family or an old friend.",
        "Stick to your budget and spend with care.",
        "Finish one slow task you've been putting off.",
    ],
    "air": [
        "Write down the thoughts that keep circling.",
        "Ask a question instead of guessing.",
        "Take three deep breaths before replying.",
        "Read something new for ten minutes.",
        "Double-check plans and times before heading out.",
        "Share an idea with someone you trust.",
    ],
    "water": [
        "Drink a glass of water and slow down.",
        "Trust your gut on small choices today.",
        "Take a quiet walk to clear your head.",
        "Listen more than you speak today.",
        "Write down one feeling you've been carrying.",
        "Get cozy and rest a little earlier.",
    ],
}

EN_TIP_TAILS: dict[str, str] = {
    "fire": "Your spark is enough today.",
    "earth": "Steady steps bring luck today.",
    "air": "A clear mind brings luck today.",
    "water": "Going with the flow brings luck today.",
}

EN_NARRATION_CTA = "Double-tap your sign for good luck!"
EN_NARRATION_CTA_SHORT = "Double-tap your sign for good luck!"

__all__ = [
    "ZH_RELATION_BANK",
    "EN_RELATION_BANK",
    "ZH_TIP_OPENERS",
    "ZH_TIP_ACTIONS",
    "ZH_TIP_TAILS",
    "ZH_ELEMENT_SPOKEN",
    "ZH_NARRATION_CTA",
    "ZH_NARRATION_CTA_SHORT",
    "EN_TIP_OPENERS",
    "EN_TIP_ACTIONS",
    "EN_TIP_TAILS",
    "EN_NARRATION_CTA",
    "EN_NARRATION_CTA_SHORT",
]
