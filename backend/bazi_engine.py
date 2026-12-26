import hashlib, re, datetime

STEMS    = list('甲乙丙丁戊己庚辛壬癸')
BRANCHES = list('子丑寅卯辰巳午未申酉戌亥')

STEM_ELEM   = dict(zip(STEMS,    '木木火火土土金金水水'))
BRANCH_ELEM = dict(zip(BRANCHES, '水土木木土火火土金金土水'))
STEM_YIN    = {s: i % 2 for i, s in enumerate(STEMS)}

GENERATES = {'木':'火','火':'土','土':'金','金':'水','水':'木'}
CONTROLS  = {'木':'土','火':'金','土':'水','金':'木','水':'火'}

ELEM_DIR   = {'木':'东方','火':'南方','土':'中央','金':'西方','水':'北方'}
ELEM_COLOR = {'木':'青绿','火':'赤红','土':'明黄','金':'白银','水':'墨黑'}
ELEM_BODY  = {'木':'肝胆目','火':'心脉舌','土':'脾胃口','金':'肺肠鼻','水':'肾骨耳'}
ELEM_ZODIAC = {
    '木':['虎','兔'],'火':['蛇','马'],
    '土':['牛','龙','羊','狗'],'金':['猴','鸡'],'水':['猪','鼠'],
}

STEM_TRAIT = {
    '甲':('参天大木','雄健刚直，志存高远，领导气质天成'),
    '乙':('柔韧藤蔓','柔中带刚，细腻善变，随机应变'),
    '丙':('骄阳烈日','热情开朗，光明磊落，贵人缘深'),
    '丁':('温暖烛火','聪慧内秀，持之以恒，以柔克刚'),
    '戊':('巍峨高山','沉稳厚重，包容大度，信誉卓著'),
    '己':('田园沃土','踏实勤恳，处事周全，稳中求进'),
    '庚':('锋利宝刀','果断刚毅，执行力强，勇于改革'),
    '辛':('精炼宝玉','精致完美，自尊心强，追求极致'),
    '壬':('奔涌大江','思维活跃，包容万象，灵活机变'),
    '癸':('绵绵细雨','细腻敏感，直觉准确，谋略深远'),
}

BRANCH_TRAIT = {
    '子':'机智灵动，善于谋划','丑':'沉稳持重，耐力持久',
    '寅':'威猛果敢，魄力十足','卯':'温雅秀丽，灵巧细心',
    '辰':'博学多识，思维深邃','巳':'洞察敏锐，善于谋算',
    '午':'热情奔放，行动力强','未':'温柔重情，重义气',
    '申':'机敏善变，善于沟通','酉':'精致细腻，追求完美',
    '戌':'忠诚可靠，重情重义','亥':'睿智深沉，富有远见',
}

CAREER_MAP = {
    '甲':('管理、创业、建筑','开创型事业为宜，领导岗位最佳'),
    '乙':('教育、设计、医疗','辅助协调类工作，斡旋能力出众'),
    '丙':('媒体、销售、公关','展示类职业最宜，口才为天赋'),
    '丁':('科研、艺术、IT', '专注深耕，技术或创意型工作最适'),
    '戊':('地产、金融、政务','稳健型职业，长期积累见成效'),
    '己':('服务、食品、会计','务实型岗位，细心踏实是优势'),
    '庚':('律师、军警、工程','需决断力的职业，执行力为核心'),
    '辛':('珠宝、美容、审计','精细化工作，品质标准极高'),
    '壬':('贸易、传媒、旅游','流动广联的工作，善于拓展'),
    '癸':('研究、外交、策划','幕后运筹型，谋略是最大优势'),
}


def parse_gz(gz):
    gz = re.sub(r'[年月日时\s]', '', gz or '')
    s = gz[0] if gz and gz[0] in STEMS    else None
    b = gz[1] if len(gz)>1 and gz[1] in BRANCHES else None
    return s, b


def analyze(bazi_str):
    parts   = [p for p in re.split(r'[\s年月日时]+', (bazi_str or '').strip()) if p]
    pillars = [parse_gz(p) for p in parts[:4]]
    while len(pillars) < 4: pillars.append((None, None))

    sc = {'木':0,'火':0,'土':0,'金':0,'水':0}
    for s, b in pillars:
        if s in STEM_ELEM:   sc[STEM_ELEM[s]]   += 10
        if b in BRANCH_ELEM: sc[BRANCH_ELEM[b]] += 8

    total = sum(sc.values()) or 1
    pct   = {e: sc[e]/total for e in sc}
    se    = sorted(sc.items(), key=lambda x: -x[1])

    ds, db_ = pillars[2]
    de = STEM_ELEM.get(ds, '土')
    dy = STEM_YIN.get(ds, 0)

    dom, weak = se[0][0], se[-1][0]
    if pct.get(de, 0) < 0.15:
        useful = GENERATES[weak]
    elif pct.get(dom, 0) > 0.38:
        useful = CONTROLS[dom]
    else:
        useful = GENERATES[de]

    return dict(pillars=pillars, sc=sc, pct=pct, dom=dom, weak=weak,
                ds=ds, db=db_, de=de, dy=dy, useful=useful)


def seed(bazi, svc):
    return int(hashlib.md5(f"{bazi}|{svc}".encode()).hexdigest()[:8], 16)


def p(lst, s, off=0):
    return lst[(s + off) % len(lst)] if lst else ''


# ═══════════════════════════════════════════════════════════════════════════
# ── Fortune Generators ─────────────────────────────────────────────────────

def gen_mahjong(d, az, sd):
    de, useful, dom = az['de'], az['useful'], az['dom']
    yi  = '、'.join((d.get('yi') or [])[:4]) or '诸事皆宜'
    ji  = '、'.join((d.get('ji') or [])[:4]) or '无大凶忌'
    cai = d.get('cai', '正南')
    game = d.get('game_name', '麻将')

    luck = p(['大吉，胜算颇高','中上，稳中有进','平稳，守多攻少',
              '尚可，见好就收','略有波折，需沉住气'], sd, 0)
    tslot = p(['卯时（5-7时）','午时（11-13时）','申时（15-17时）',
               '酉时（17-19时）','亥时（21-23时）'], sd, 1)
    seat  = p([ELEM_DIR[useful], ELEM_DIR[dom], '面南背北', '东南角落'], sd, 2)
    tip   = p(['得手即收，切勿贪多，留余地方能长赢。',
               '今日宜守不宜攻，伺机而动，一击即中。',
               '若连输两局，宜休息片刻，换换气场再战。',
               '入局前静心调息三次，稳定心神最为关键。'], sd, 3)
    verse = p(['顺天应时，得失随缘，心安即是胜。',
               '胜不骄败不馁，把握当下，福自来。',
               '智者善弈，知进退，方为长赢之道。',
               '一张一弛，文武之道，胜负皆有时。'], sd, 4)

    return (f"【今日牌运】\n命主日元{de}性，今日{game}运势{luck}。"
            f"日柱{az['ds'] or ''}{''.join([az['db'] or ''])}主{BRANCH_TRAIT.get(az['db'], '蓄势待发')}，"
            f"宜把握出手时机，莫因小失大。\n\n"
            f"【入局吉时】\n{tslot}乃今日入局最佳时辰，此时五行与命局相合，"
            f"思维清明，判断精准。{p(['日照当头，阳气旺盛，利于主动进攻。','财星临位，顺势而为，可望颇有斩获。','时运当令，心平气和，出手稳准狠。','气场流通，贵人护佑，此时入局最吉。'], sd, 5)}\n\n"
            f"【财位坐向】\n今日财神位居{cai}，入局宜面朝{seat}而坐，"
            f"借{ELEM_COLOR[useful]}之气聚财。桌上可摆放{ELEM_COLOR[useful]}之物以助运势，"
            f"今日幸运数字与{useful}五行相应。\n\n"
            f"【趋吉化凶】\n今日宜{yi}，忌{ji}。{tip}\n\n"
            f"【大师寄语】\n{verse}")


def gen_wealth(d, az, sd):
    de, useful = az['de'], az['useful']
    cai = d.get('cai', '正南方')

    wtype = p(['偏财星入命，横财易得，投资副业可期，但财来财去需把握节奏。',
               '正财格局稳固，靠勤劳积累，月月有进账，财运踏实持久。',
               '财星坐库，财富潜藏，需借外力或转变思路方可开源进财。',
               '比劫夺财，竞争激烈，宜守住本业，避免轻信他人财路。'], sd, 0)
    dir_tip = p([f'面朝{cai}理财，可顺财神之势。',
                 f'{ELEM_DIR[useful]}方位为今日纳财吉方，可往此方向开拓。',
                 f'今日财气聚于{cai}，出行宜向此方，有助财运。'], sd, 1)
    lucky_day = p(['本月逢三、八日财气最旺，宜大胆出手。',
                   '本月逢六、九日正财星当令，适合谈合作、收款项。',
                   '今日申时（15-17时）为财气高峰，重要财务事宜宜在此时处理。',
                   '本周财气平稳，宜稳中求进，不宜大规模冒险投资。'], sd, 2)
    warn = p(['今日忌冲动消费与高风险投资，守住现有财富为上。',
              '防口舌招财损，少言多做，方能积累真财。',
              '注意防小人破财，贵重财物妥善保管。',
              '今日钱财流动较快，收支需仔细记录，避免糊涂账。'], sd, 3)
    verse = p(['财随德聚，厚积薄发，富贵自来。',
               '君子爱财，取之有道，守之有方。',
               '勤是摇钱树，俭是聚宝盆，财源广进。',
               '积善之家，必有余庆，福财双至。'], sd, 4)

    return (f"【财运总断】\n命主{de}日元，{wtype}\n\n"
            f"【进财方位】\n{dir_tip}{p(['今日出行、签约均可选此方向，财气顺势而来。','沿此方位行事，财门洞开，贵人相助。','此方今日气场旺盛，经营拓展皆宜。'], sd, 5)}\n\n"
            f"【财运吉日】\n{lucky_day}\n\n"
            f"【破财警示】\n{warn}\n\n"
            f"【大师寄语】\n{verse}")


def gen_love(d, az, sd):
    de, dy = az['de'], az['dy']
    bazi2 = d.get('bazi2', '')

    if bazi2:
        az2   = analyze(bazi2)
        de2, dy2 = az2['de'], az2['dy']
        if de == de2:   compat_type, compat = 'same', '五行相同，志趣相投，性情相近，容易产生共鸣，感情基础扎实。'
        elif GENERATES.get(de) == de2: compat_type, compat = 'gen', f'命主{de}生对方{de2}，你主动滋养对方，感情中你付出更多，对方是你的作品。'
        elif GENERATES.get(de2) == de: compat_type, compat = 'gen2', f'对方{de2}生命主{de}，对方主动给予，你是被呵护的那一方，缘分温暖。'
        elif CONTROLS.get(de) == de2:  compat_type, compat = 'ctrl', f'命主{de}克对方{de2}，你主导关系走向，对方较为顺从，需留意不可过于强势。'
        else: compat_type, compat = 'ctrl2', f'对方{de2}克命主{de}，对方在关系中偏强势，你需保持独立，切勿迷失自我。'
        compat_extra = p(['两人缘分深厚，相处自然，无需刻意经营。',
                          '双方有一定磨合期，过了磨合期感情更加稳固。',
                          '感情需要双方共同用心浇灌，方能开花结果。',
                          '缘分已到，把握当下，莫错失良机。'], sd, 0)
    else:
        compat = p(['近期桃花运渐开，有机会遇见与命局相合之人。',
                    '感情运势平稳，旧缘可深化，新缘宜主动把握。',
                    '命局显示今年有重要感情机缘，留意身边变化。',
                    '单身者近期宜多参与社交，贵人带路，姻缘自来。'], sd, 0)
        compat_extra = ''

    timing = p(['近三个月内感情有重要进展，宜主动表达心意。',
                '今年春夏之际为感情高峰期，此时表白或求婚最吉。',
                '今年秋季后感情运转好，逢三、六、九月份缘分最旺。',
                '感情宜循序渐进，急则生变，待瓜熟蒂落为最佳。'], sd, 1)
    advice = p(['多倾听对方心声，少争辩，感情需要温度。',
                '保持自身独立，有自己的空间，感情才能长久。',
                '以真心换真情，坦诚沟通是感情保鲜的秘诀。',
                '多制造共同回忆，感情在共同经历中升温。'], sd, 2)
    verse = p(['有缘千里来相会，携手共赴好时光。',
               '红线牵月老，鸳鸯自成双，缘来不可挡。',
               '真情如美玉，历久弥珍贵，且行且珍惜。',
               '情深缘浅各安好，缘深情重共白头。'], sd, 3)

    return (f"【合盘总论】\n{compat}{compat_extra}\n\n"
            f"【情感走势】\n{p(['感情运势目前处于上升期，主动出击最为有利。','感情运势稳中有进，宜顺势而为，莫强求。','近期感情稍有波折，需多些耐心与包容。','感情运势平稳，维稳为主，深化感情为宜。'], sd, 4)}\n\n"
            f"【相处之道】\n{advice}\n\n"
            f"【婚配时机】\n{timing}\n\n"
            f"【大师寄语】\n{verse}")


def gen_career(d, az, sd):
    ds, de = az['ds'] or '甲', az['de']
    direction = d.get('direction', '求职')
    fields, forte = CAREER_MAP.get(ds, ('管理、创业', '开创型事业为宜'))

    compat = p([f'命主{ds}日元，{STEM_TRAIT.get(ds, ("",""))[1]}，先天格局与{direction}方向{p(["高度契合","较为适合","尚算匹配","需调整切入角度"], sd, 0)}。',
                f'{direction}方向与命局五行{p(["相生相合，前景看好","不相悖，可放手一试","略有冲克，需扬长避短"], sd, 1)}。'], sd, 0)
    guiren = p([f'今年贵人属相多为{ELEM_ZODIAC.get(GENERATES[de], ["龙"])[0]}或{ELEM_ZODIAC.get(de, ["虎"])[0]}，逢此属相之人宜多亲近。',
                f'来自{ELEM_DIR[GENERATES[de]]}方向的贵人最为得力，出行、面试宜朝此方向。',
                f'命局显示师长或上级中有贵人，宜主动求教，不可因自尊心放弃机会。',
                f'今年贵人多在同性中，同行同业中有提携之人，宜广结善缘。'], sd, 1)
    timing = p(['本月中旬至下旬为行动最佳时机，此期间申请或谈判成功率最高。',
                '今年三、四月份运势旺盛，宜在此期间主动出击，事半功倍。',
                '近期宜稳扎稳打，积累实力，六月后时机渐熟，届时发力最佳。',
                f'逢{p(["三","六","八","九"], sd, 6)}日行动，五行与命局相合，成功率较高。'], sd, 2)
    caution = p(['避免与强势者正面冲突，迂回进取方为上策。',
                 '切忌急于求成，循序渐进，一步一个脚印最为踏实。',
                 '今年有小人作梗之象，签合同务必仔细审阅，防文书之损。',
                 '保持低调，韬光养晦，功到自然成。'], sd, 3)
    verse = p(['鹏程万里，志在四方，时来运转，必成大器。',
               '千里之行，始于足下，积跬步以至千里。',
               '是金子总会发光，守正待时，前程似锦。',
               '人定胜天，勤能补拙，梦想终将照进现实。'], sd, 4)

    return (f"【前程总断】\n{compat}\n最宜从事领域：{fields}。{forte}。\n\n"
            f"【贵人方位】\n{guiren}\n\n"
            f"【吉日择取】\n{timing}\n\n"
            f"【注意事项】\n{caution}\n\n"
            f"【大师寄语】\n{verse}")


def gen_dream(d, az, sd):
    de   = az['de']
    text = (d.get('dream') or '').strip()

    DREAM_ELEMS = {
        '水':['水','海','河','游泳','洪水','下雨','湖','泉','船','溺'],
        '火':['火','燃烧','太阳','光','热','爆炸','灯','炎'],
        '木':['树','森林','花','草','植物','园','竹','木'],
        '金':['金','银','宝','刀','剑','铁','钱','铜','枪'],
        '土':['山','土','石','路','房','地','墙','泥'],
    }
    DREAM_THINGS = {
        '蛇': ('贵人或小人均有可能，近期须防口舌是非，但逢蛇多主财运有动。',
               '蛇入梦者，命局水或金气动象，近期可能有财务变动或人际暗流。'),
        '龙': ('龙入梦为大吉之兆，主贵人相助、官运或财运有大的突破。',
               '梦龙者，天助之象，近期当有好消息或贵人出现，把握机缘。'),
        '鱼': ('鱼主财，梦见鱼群游动，财运将有明显改善，正财偏财皆有来源。',
               '梦鱼者多主喜事，有求必应，近期所谋之事多半可成。'),
        '飞': ('飞翔入梦，主命主近期思维活跃，有突破现状的冲动，宜谨慎评估后行动。',
               '梦中飞翔，潜意识渴望自由，可能预示工作或生活上有转变契机。'),
        '死': ('梦见死亡不必惊恐，命理中多主转变、新生，旧事物结束、新机缘将临。',
               '死亡入梦为脱胎换骨之象，预示命主将经历一次重要的人生蜕变。'),
        '钱': ('梦见钱财，喜忧参半——梦得钱多主破财，梦失钱主反而有财进，勿对号入座。',
               '财物入梦，主命主近期对财务颇为在意，宜理性规划，莫因焦虑误判。'),
    }

    detected_elem, interp = None, ''
    for kw, meaning in DREAM_THINGS.items():
        if kw in text:
            interp = p(list(meaning), sd, 0)
            detected_elem = de
            break

    if not interp and text:
        for elem, kws in DREAM_ELEMS.items():
            if any(kw in text for kw in kws):
                detected_elem = elem
                break
        if detected_elem:
            interp = p([
                f'梦中{detected_elem}象显现，与命主五行{de}{"相合" if detected_elem==de else "相" + ("生" if GENERATES.get(de)==detected_elem else "克")}，',
            ], sd, 0) + p([
                '近期在此对应领域将有明显变化，宜细心感知。',
                '此梦为心境投射，命主内心对此方面颇为在意，宜疏导。',
                '此象预示近期有新机缘出现，留意相关信号。',
            ], sd, 1)
        else:
            interp = p(['此梦意象较为复杂，五行综合显示近期运势有所变动，宜顺势而为。',
                        '梦境隐晦，潜意识发出信号，近期宜多关注直觉感受。',
                        '此梦主近期情绪有所波动，调整心态，静待时机转好。'], sd, 0)
    elif not interp:
        interp = p(['梦境未述，以命局分析：近期五行平稳，整体运势无大波折。',
                    '无梦可解，命局显示近期适合静待观望，蓄势待发。'], sd, 0)

    wuxing = p([f'梦中意象与五行中{detected_elem or de}相对应，主命主在{"财运" if (detected_elem or de) in ["金","水"] else "情感" if (detected_elem or de)=="木" else "健康" if (detected_elem or de)=="火" else "事业"}方面将有变动。',
                f'此梦五行属{detected_elem or de}，应期在{ELEM_DIR.get(detected_elem or de,"中央")}方向之事，或与该方向之人相关。',
                f'梦中{detected_elem or de}气显象，与命主八字{de}日元{"同气相应" if detected_elem==de else "产生互动"}，预兆近期此方面有动静。'], sd, 2)

    dissolve = p(['若为凶兆，醒后向东方行走七步，心中默念三遍平安，可化解煞气。',
                  '若梦境令人不安，翌日清晨可于室内点燃檀香，静心调息，化解阴郁之气。',
                  '若为吉兆，切忌对人言说，独自把握，以免泄露机缘。',
                  '吉梦当顺势而为，凶梦当引以为戒，二者皆为天机提示，用心感悟。'], sd, 3)

    verse = p(['梦里乾坤大，醒来天地宽，把握当下，顺天应人。',
               '梦为心之镜，境随心而转，调好心态，万象更新。',
               '周公托梦言玄机，心诚则灵，静待应验。',
               '一梦黄粱醒，万事皆由心，莫执幻象，把握实境。'], sd, 4)

    return (f"【梦兆总解】\n{interp}\n\n"
            f"【五行对应】\n{wuxing}\n\n"
            f"【近期征兆】\n{p(['近期在事业与财务方面会有较明显的变化信号，宜提前布局。','感情与人际方面将迎来新动向，留意身边细微变化。','近一个月内，此梦所预示之事将逐步显现，宜静心等待。','命主近期直觉较为准确，多听从内心声音，不必过分依赖外部判断。'], sd, 5)}\n\n"
            f"【化解之法】\n{dissolve}\n\n"
            f"【大师寄语】\n{verse}")


def gen_phone(d, az, sd):
    num  = re.sub(r'\D', '', d.get('phone_number', ''))[-8:]
    de   = az['de']

    DM = {
        '0':'零（空灵通透，起点之数）','1':'一（独立开创，领袖之数）',
        '2':'二（合作协调，双喜之数）','3':'三（创意表达，生发之数）',
        '4':'四（稳固沉实，建设之数）','5':'五（变化自由，中枢之数）',
        '6':'六（和谐顺遂，吉祥之数）','7':'七（精神修炼，智慧之数）',
        '8':'八（发达兴旺，财富之数）','9':'九（圆满长久，成就之数）',
    }
    total = sum(int(c) for c in num if c.isdigit())
    while total > 9: total = sum(int(c) for c in str(total))

    count8 = num.count('8')
    count4 = num.count('4')
    count6 = num.count('6')

    score = 7 + count8 - count4//2 + count6//2
    score = max(4, min(10, score + (sd % 3 - 1)))
    stars = '★' * score + '☆' * (10 - score)

    overview = p([f'此号末八位数字气场{p(["旺盛","平衡","偏强","中正","偏弱"], sd, 0)}，整体能量格局{p(["清晰","明朗","复杂","单一"], sd, 1)}，与命主{de}日元{p(["相合","尚合","略有抵触"], sd, 2)}。',
                  f'号码数字组合呈{p(["上升","平稳","波动","先抑后扬"], sd, 3)}之势，整体气场对命主{p(["有利","中性","需调整"], sd, 4)}。'], sd, 0)

    wealth_num = p([f'含有{count8}个"8"（发）字，{"财气充足，财运绵延" if count8 >= 2 else "财运尚可，稳中有进"}。',
                    f'末尾数字{num[-1] if num else "8"}主{"聚财守财" if num and num[-1] in "689" else "财来财去，需注意留存"}。',
                    f'生命数字{total}对应{"正财" if total in [2,4,8] else "偏财" if total in [3,5,9] else "财运平稳"}格局。'], sd, 1)

    social = p([f'此号对人际关系{"助益颇大" if count6 >= 1 else "影响中性"}，{"含六者和谐，贵人缘旺" if count6 else "宜主动经营人脉"}。',
                f'号码气场对异性缘{"有助益" if (sd%3==0) else "影响有限"}，社交场合使用此号{"形象加分" if score >= 7 else "尚属中规中矩"}。',
                '此号适合用于商业往来，对外合作中使用可增强信任感。'], sd, 2)

    verse = p([f'此号综合评分：{score}/10分。{stars}',
               f'数字气场总评：{score}分（满分10分）。{stars}'], sd, 3)

    detail_digits = '、'.join([DM.get(c, c) for c in num[:4] if c in DM])

    return (f"【数字总论】\n{overview}末八位前四数字依次含义：{detail_digits}。\n\n"
            f"【财运数理】\n{wealth_num}\n\n"
            f"【人际磁场】\n{social}\n\n"
            f"【吉凶评分】\n{verse}\n\n"
            f"【大师寄语】\n{p(['好号码助运，更要主人翁精神，命由己造，相由心生。','数字是助力非决定力，善加运用，配合自身努力，事半功倍。','吉数加持，贵在知行合一，号码好，人更要努力。'], sd, 4)}")


def gen_yearly(d, az, sd):
    de, ds   = az['de'], az['ds'] or '甲'
    year_gz  = d.get('year_gz', '')
    year_sol = d.get('year_solar', '')

    year_elem = STEM_ELEM.get(year_gz[0] if year_gz else '', '土')
    interaction = ('相生' if GENERATES.get(de)==year_elem or GENERATES.get(year_elem)==de
                   else '相合' if de==year_elem else '相克')

    overall = p([f'今年{year_gz}年，流年干支之气与命主{de}日元{interaction}，整体运势{p(["顺遂昌盛","稳中有进","平稳守成","先苦后甜，下半年转好"], sd, 0)}。',
                 f'命主踏入{year_sol}年，流年之气{p(["助旺日元，精力充沛","克泄日元，需保存精力","与命局中和，平稳发展"], sd, 1)}，此年{p(["宜主动出击","宜守成积累","宜韬光养晦，待时而发"], sd, 2)}。'], sd, 0)

    career_w = p(['上半年事业运势稳步上升，三、四月份有重要机遇，把握出手。',
                  '今年事业整体平稳，下半年九、十月份迎来小高峰，可发力冲刺。',
                  '今年有变动之象，可能换岗或调整方向，变则通，宜积极应对。',
                  '贵人在今年频繁出现，主动建立新关系，事业将获重要助力。'], sd, 1)
    finance = p(['今年偏财运较旺，投资或副业可期，但需把控风险，勿孤注一掷。',
                 '今年正财稳健，薪资或主业收入有望提升，稳中有增。',
                 '财运上半年略有压力，下半年逐步改善，全年整体持平略升。',
                 '今年宜储蓄，不宜大额支出或借贷，为明年更大发展打基础。'], sd, 2)
    love_h = p(['今年桃花运旺，单身者有望遇见心仪之人，在关系者感情升温。',
                '今年感情平稳，有些许摩擦，需多包容理解，宜稳固现有感情。',
                '今年情感上有变动之象，旧缘或离或聚，新缘如有机缘把握。',
                '健康方面，注意'+ ELEM_BODY.get(de,'肝胆')+f'保养，{p(["勿过度劳累","规律作息","定期检查"], sd, 3)}。'], sd, 3)
    guiren = p([f'今年贵人多为{ELEM_ZODIAC.get(GENERATES[de], ["龙"])[0]}或{ELEM_ZODIAC.get(de, ["虎"])[0]}属相，逢此人宜多亲近合作。',
                f'来自{ELEM_DIR[GENERATES[de]]}方的贵人最为有力，出行、合作宜考量此方向。',
                f'今年师长或年长者多有助益，宜主动请教，不可自视过高错失提携。'], sd, 4)
    verse = p(['一年之计在于春，把握机遇，厚积薄发，此年必有所成。',
               '岁月不居，时节如流，善用今年每一天，来年必有回报。',
               '顺天应时，知进退，今年所种之因，明年自有收获。',
               '人生如棋，落子无悔，此年每一步皆是明年的基石。'], sd, 5)

    return (f"【流年总运】\n{overall}\n\n"
            f"【事业财运】\n{career_w}\n{finance}\n\n"
            f"【感情健康】\n{love_h}\n\n"
            f"【贵人与小人】\n{guiren}{p(['今年小人以利益为纽带，防合伙纠纷与文书之损。','今年小人多在职场，防同事背后使绊，做好保密工作。'], sd, 6)}\n\n"
            f"【大师寄语】\n{verse}")


def gen_life(d, az, sd):
    ds, de, dy = az['ds'] or '甲', az['de'], az['dy']
    dom, weak, useful = az['dom'], az['weak'], az['useful']
    trait_name, trait_desc = STEM_TRAIT.get(ds, ('未知格局', '五行平衡，运势中正'))
    fields, forte = CAREER_MAP.get(ds, ('综合型', '多方尝试，寻找最适'))

    geju = p([f'命主日元{ds}（{trait_name}），{trait_desc}。五行中{dom}气最旺，{weak}气偏弱，用神为{useful}，人生格局{p(["清晰开朗","颇具潜力","需磨砺方显","大器晚成"], sd, 0)}。',
              f'{ds}日生人，先天{trait_desc}，八字五行以{dom}为主，用{useful}扶身，命格{p(["积极进取","稳健厚实","灵动多变","刚柔并济"], sd, 1)}，人生发展有其独特轨迹。'], sd, 0)

    career = (f'最宜从事：{fields}。{forte}。'
              + p([f'命主一生中有{p(["两次","三次","一次重大"], sd, 2)}重要事业转折，把握{p(["30岁前后","35-45岁","40岁后"], sd, 3)}的关键窗口期。',
                   f'事业上宜专精一道，切勿频繁转行，积累到一定程度自然厚积薄发。',
                   f'适合与人合作共赢，独立创业亦可，但需有靠谱伙伴辅助。'], sd, 4))

    wealth = p([f'命局{p(["偏财入命，靠机遇进财，副业收入可观，但财来财去，宜理财积累。","正财为主，踏实积累，薪资稳定，财富增长稳健持久。","财星坐库，中年后财运明显改善，前期需积累实力。"], sd, 5)}',
                f'一生财运呈{p(["先苦后甜","稳步增长","起伏较大但总量可观","平稳略有波动"], sd, 6)}之势，{p(["40岁后财运最为旺盛。","中年为积累高峰期。","青年时奠定基础，中年收获。"], sd, 7)}'], sd, 2)

    _love_state = p(["入命", "坐旺", "入库"], sd, 8)
    _love_style = p(["来得快去得快，需珍惜缘分", "较为稳定，重感情", "内敛含蓄，需主动表达"], sd, 9)
    _love_feel  = p(["缘分深厚，婚姻运佳，宜早成家", "感情路较曲折，需历练方得真爱", "感情细腻，对伴侣要求较高，宜耐心寻觅"], sd, 80)
    love = p([f'命主感情{_love_feel}。',
              f'桃花星{_love_state}，感情{_love_style}。',
              f'婚配宜选{ELEM_ZODIAC.get(GENERATES[de], ["龙"])[0]}或{ELEM_ZODIAC.get(useful, ["虎"])[0]}属相之人，五行相合，感情融洽。'], sd, 3)

    health = (f'体质与{ELEM_BODY[de]}密切相关，需重点保养。'
              + p([f'一生中需注意{ELEM_BODY[weak]}相关健康，{p(["建议定期检查","保持运动习惯","注意饮食调理"], sd, 10)}。',
                   f'整体健康运较好，保持规律作息，注意情绪管理，可保身体安康。'], sd, 5))

    guiren = (f'命主一生贵人多在{ELEM_DIR[GENERATES[de]]}方向，'
              + f'属相为{ELEM_ZODIAC.get(GENERATES[de], ["龙"])[0]}、{ELEM_ZODIAC.get(useful, ["虎"])[0]}者多有提携之缘。'
              + p(['师长或年长者为最大贵人，虚心求教方得其助。',
                   '同龄中有志同道合者，合作可成大事。',
                   '异性贵人在命局中显现，某位关键异性将影响人生走向。'], sd, 6))

    verse_pool = [
        '天命所归，自强不息，厚德载物，前程似锦，大展宏图。',
        '命由天定运由己，把握当下，修身立德，福泽绵长，吉祥永伴。',
        '一命二运三风水，知命者不怨天，知己者不怨人，顺势而为，成就非凡。',
        '八字虽定格局，奋斗可改命运，心正则事成，德厚则福深，此生无憾。',
    ]
    verse = p(verse_pool, sd, 7)

    return (f"【命格总论】\n{geju}\n\n"
            f"【事业方向】\n{career}\n\n"
            f"【财富命格】\n{wealth}\n\n"
            f"【感情婚姻】\n{love}\n\n"
            f"【健康警示】\n{health}\n\n"
            f"【人生贵人】\n{guiren}\n\n"
            f"【命主寄语】\n{verse}")


# ═══════════════════════════════════════════════════════════════════════════
# ── 称骨算命 Engine ──────────────────────────────────────────────────────────

CHENGGU_YEAR = {
    '子':16,'丑':10,'寅':16,'卯':16,'辰':16,'巳':16,
    '午':21,'未':16,'申':21,'酉':21,'戌':16,'亥':21,
}
CHENGGU_MONTH = [0,9,5,8,8,8,3,3,6,10,5,5,6]
CHENGGU_DAY   = [0,11,11,10,9,12,11,4,15,15,12,12,10,8,13,14,
                  11,11,16,16,5,10,13,6,10,12,6,16,14,14,12]
CHENGGU_HOUR  = {
    '子':9,'丑':10,'寅':14,'卯':14,'辰':14,'巳':14,
    '午':13,'未':13,'申':14,'酉':13,'戌':13,'亥':11,
}

CHENGGU_VERSES = [
    (26, 28, '2两6钱',
     '早年奔波苦无依，骨肉相离各东西。\n中年运程渐转好，晚景方知福禄齐。',
     '此命骨格偏轻，早年多磨砺，宜独立自强。然天道有常，苦尽必有甘来，中年后运势渐开，晚年可期安乐。'),
    (29, 31, '2两9钱',
     '身世飘零似浮云，半生辛苦半生贫。\n若逢贵人来相助，运来衣禄渐渐醇。',
     '骨格平淡，青年时期宜踏实积累，莫求一步登天。贵人缘在中年渐显，遇贵人当珍惜把握，方能改变命运走向。'),
    (32, 34, '3两2钱',
     '半世辛勤半世闲，中年过后福无边。\n晚岁安然享清福，儿孙绕膝乐天年。',
     '此命格局中正，一生不算大富大贵，然衣食无虞。中年后生活渐趋稳定，晚年子孙孝顺，家庭和睦，实乃知足常乐之命。'),
    (35, 37, '3两5钱',
     '为人一生平且顺，浮沉之中见性真。\n不须烦恼天自定，随遇而安福自临。',
     '骨格中等，命主性情平和，处事稳健。此命宜稳扎稳打，不急不躁，随遇而安反而能招来意外之福。中年后财运渐旺，生活怡然。'),
    (38, 40, '3两8钱',
     '此命生来有贵气，衣食丰足少忧虑。\n中运渐开多顺遂，晚来福禄添喜气。',
     '骨格颇佳，天生带贵气，处事圆融，人缘较好。中年后机遇较多，宜把握贵人扶持之机。晚年福禄双全，生活滋润。'),
    (41, 43, '4两1钱',
     '四两骨格属中上，一生衣禄自有方。\n事业渐进多顺遂，晚年福寿两相当。',
     '此命骨格上乘，命主聪慧，有进取心。事业上可望有一番作为，财运稳中有升。中年是发力关键期，晚年可享安康之福。'),
    (44, 46, '4两4钱',
     '骨格清奇命自贵，功名利禄不须愁。\n平生多遇贵人助，晚岁荣华锦上添。',
     '此命格局出众，命主才华横溢，贵人缘深厚。事业上多有助力，财运亨通。此乃福禄兼备之命，宜把握机缘，成就可期。'),
    (47, 49, '4两7钱',
     '命带贵星福无量，荣华富贵自天降。\n中年更有奇遇至，晚景风光胜寻常。',
     '骨格甚佳，命中带贵星，天生有领导气质，贵人缘极好。中年后事业腾飞，财源广进。此命宜早立志向，终成大器。'),
    (50, 52, '5两整',
     '骨重五两福无边，一生衣禄不用愁。\n金玉满堂家业旺，荣华富贵万年长。',
     '五两乃称骨中之上等命格，命主天生富贵之相，财禄丰厚。处事得当，贵人辈出，财富积累甚为顺遂，是难得的福命之人。'),
    (53, 55, '5两3钱',
     '英雄豪杰志凌云，苦尽甘来命自新。\n平生多得贵人力，晚年福寿喜盈门。',
     '此命骨格极佳，命主志向远大，具有领袖气质。虽早年略有磨砺，然越磨越亮，中年后大运加持，晚年福寿双全，尊荣无比。'),
    (56, 58, '5两6钱',
     '命入高格天自助，功名富贵随身至。\n贵人相扶步步高，衣食无忧享盛世。',
     '此命为高格命盘，天生带旺气，所到之处皆逢贵人，事业上一路顺遂。财富积累如滚雪球，越到晚年越显富贵之象。'),
    (59, 61, '6两以上',
     '骨重六两乃最贵，文章甲第万人传。\n一生富贵荣华满，子孙后代享万年。',
     '六两以上为称骨之最高格，此乃天赋异禀之命，命主生来富贵，才智超群。事业上可达人生巅峰，财富、地位、声名三者兼得，实属罕见之大贵命格。'),
]


def _chenggu_lookup(total_qian):
    for lo, hi, weight_str, verse, interp in CHENGGU_VERSES:
        if lo <= total_qian <= hi:
            return weight_str, verse, interp
    if total_qian < 26:
        return '2两5钱以下', CHENGGU_VERSES[0][3], CHENGGU_VERSES[0][4]
    return '6两以上', CHENGGU_VERSES[-1][3], CHENGGU_VERSES[-1][4]


def gen_chenggu(d, az, sd):
    year_zhi    = d.get('lunar_year_zhi', '子')
    lunar_month = max(1, min(12, int(d.get('lunar_month', 1) or 1)))
    lunar_day   = max(1, min(30, int(d.get('lunar_day',   1) or 1)))
    hour_zhi    = d.get('hour_zhi', '子') or '子'

    if year_zhi  not in BRANCHES: year_zhi  = '子'
    if hour_zhi  not in BRANCHES: hour_zhi  = '子'

    w_year  = CHENGGU_YEAR.get(year_zhi, 16)
    w_month = CHENGGU_MONTH[lunar_month]
    w_day   = CHENGGU_DAY[lunar_day]
    w_hour  = CHENGGU_HOUR.get(hour_zhi, 13)
    total   = w_year + w_month + w_day + w_hour

    liang = total // 10
    qian  = total % 10
    weight_str, verse, interp = _chenggu_lookup(total)

    zodiac = ['鼠','牛','虎','兔','龙','蛇','马','羊','猴','鸡','狗','猪']
    zodiac_name = zodiac[BRANCHES.index(year_zhi)] if year_zhi in BRANCHES else '龙'

    hour_names = {'子':'子时(23-1时)','丑':'丑时(1-3时)','寅':'寅时(3-5时)',
                  '卯':'卯时(5-7时)','辰':'辰时(7-9时)','巳':'巳时(9-11时)',
                  '午':'午时(11-13时)','未':'未时(13-15时)','申':'申时(15-17时)',
                  '酉':'酉时(17-19时)','戌':'戌时(19-21时)','亥':'亥时(21-23时)'}

    out  = '【称骨总重】\n'
    out += f'  生年（{year_zhi}年/{zodiac_name}）：{w_year}钱\n'
    out += f'  生月（农历{lunar_month}月）：{w_month}钱\n'
    out += f'  生日（农历{lunar_day}日）：{w_day}钱\n'
    out += f'  生时（{hour_names.get(hour_zhi, hour_zhi)}）：{w_hour}钱\n'
    out += f'  合计：{liang}两{qian}钱（{total}钱）\n\n'
    out += '【称骨诗】\n' + verse + '\n\n'
    out += '【大师批注】\n' + interp + '\n\n'

    heavy = '年' if w_year == max(w_year,w_month,w_day,w_hour) else \
            '月' if w_month== max(w_year,w_month,w_day,w_hour) else \
            '日' if w_day  == max(w_year,w_month,w_day,w_hour) else '时'
    light = '年' if w_year == min(w_year,w_month,w_day,w_hour) else \
            '月' if w_month== min(w_year,w_month,w_day,w_hour) else \
            '日' if w_day  == min(w_year,w_month,w_day,w_hour) else '时'

    out += '【骨重解析】\n'
    out += f'四柱骨重中，生{heavy}骨重最重，为命局之主力，此柱所代表之人生阶段运势最旺。'
    out += f'生{light}骨重偏轻，此阶段宜沉稳守成，不宜大动作。\n'
    out += p(['总体而言，骨重者天生气场强，处事果断，贵人易聚；骨轻者则需后天努力弥补，坚持定有所成。',
              '称骨之法源自唐代袁天罡，以骨重论命格高低，骨重者命自贵，福禄随之而来。',
              '命格高低在于骨重，骨重命好固然可喜，然骨轻者勤能补拙，德行可改命运。'], sd, 0)
    out += '\n\n'
    out += '【大师寄语】\n'
    out += p(['称骨论命，知晓自身骨格，顺天而为，积德行善，方能锦上添花。',
              '骨重者莫骄，骨轻者莫馁，命运在于把握，努力终有回报。',
              '袁天罡称骨歌流传千年，在于警示世人：命格是起点，德行定终点。'], sd, 1)
    return out


# ═══════════════════════════════════════════════════════════════════════════
# ── 四柱推命 & 紫微斗数 Engine ──────────────────────────────────────────────

NAYIN_30 = [4,6,3,5,4, 6,2,5,4,3, 2,5,6,3,2, 4,6,3,5,4, 6,2,5,4,3, 2,5,6,3,2]


def _jiazi_idx(si, bi):
    if si % 2 != bi % 2: return 0
    k = ((si - bi) // 2) % 6
    return si + 10 * k


def _nayin_ju(si, bi):
    return NAYIN_30[_jiazi_idx(si, bi) // 2]


def _elem_rel(de, te):
    if te == de:                  return 'same'
    if GENERATES.get(de) == te:   return 'gen'
    if GENERATES.get(te) == de:   return 'gen_r'
    if CONTROLS.get(de) == te:    return 'ctrl'
    if CONTROLS.get(te) == de:    return 'ctrl_r'
    return 'none'


TEN_GOD_TABLE = {
    ('same','T'): '比肩', ('same','F'): '劫财',
    ('gen', 'T'): '食神', ('gen', 'F'): '伤官',
    ('gen_r','T'):'偏印', ('gen_r','F'):'正印',
    ('ctrl','T'): '偏财', ('ctrl','F'): '正财',
    ('ctrl_r','T'):'七杀',('ctrl_r','F'):'正官',
}


def ten_god(day_stem, target_stem):
    if not day_stem or not target_stem or day_stem not in STEMS or target_stem not in STEMS:
        return '—'
    de  = STEM_ELEM[day_stem];  te  = STEM_ELEM[target_stem]
    dy  = STEM_YIN[day_stem];   ty  = STEM_YIN[target_stem]
    key = (_elem_rel(de, te), 'T' if dy == ty else 'F')
    return TEN_GOD_TABLE.get(key, '—')


BRANCH_HIDDEN = {
    '子':[('壬',10)],'丑':[('己',9),('癸',3),('辛',3)],
    '寅':[('甲',7),('丙',3),('戊',5)],'卯':[('乙',10)],
    '辰':[('戊',7),('乙',3),('癸',3)],'巳':[('丙',7),('庚',3),('戊',5)],
    '午':[('丁',7),('己',3)],'未':[('己',7),('丁',3),('乙',3)],
    '申':[('庚',7),('壬',3),('戊',5)],'酉':[('辛',10)],
    '戌':[('戊',7),('辛',3),('丁',3)],'亥':[('壬',7),('甲',3)],
}

TEN_GOD_DESC = {
    '比肩':'同类帮扶，竞争共存，适合合伙创业',
    '劫财':'夺财之星，竞争强烈，宜独立经营',
    '食神':'福星之神，才华横溢，衣食无忧，利于艺术',
    '伤官':'才华外露，创新思维，需防口舌是非',
    '偏印':'智慧之星，思维敏锐，宜学术研究',
    '正印':'贵人之星，长辈护佑，文凭学历加分',
    '偏财':'偏财横财，投资副业有缘，财来财去',
    '正财':'稳定财富，勤劳得财，适合固定收入',
    '七杀':'权威之星，魄力十足，宜掌权或军警',
    '正官':'官禄之星，循规蹈矩，仕途有望',
}

SHEN_SHA_GUIREN = {
    '甲':['丑','未'],'乙':['子','申'],'丙':['亥','酉'],
    '丁':['亥','酉'],'戊':['丑','未'],'己':['子','申'],
    '庚':['丑','未'],'辛':['寅','午'],'壬':['卯','巳'],'癸':['卯','巳'],
}
WENCHANGSTAR = {'甲':'巳','乙':'午','丙':'申','丁':'酉',
                '戊':'申','己':'酉','庚':'亥','辛':'子','壬':'寅','癸':'卯'}
TAOHUA = {'子':'酉','丑':'午','寅':'卯','卯':'子','辰':'酉','巳':'午',
          '午':'卯','未':'子','申':'酉','酉':'午','戌':'卯','亥':'子'}


def gen_dayun_list(ms, mb, forward, n=8):
    si = STEMS.index(ms) if ms in STEMS else 0
    bi = BRANCHES.index(mb) if mb in BRANCHES else 0
    result = []
    d = 1 if forward else -1
    for _ in range(n):
        si = (si + d) % 10
        bi = (bi + d) % 12
        result.append(STEMS[si] + BRANCHES[bi])
    return result


def gen_sizhu(d, az, sd):
    pillars   = az['pillars']
    ds        = az['ds'] or '甲'
    de        = az['de']
    dom, weak, useful = az['dom'], az['weak'], az['useful']
    gender    = d.get('gender', '男')

    pillar_names = ['年柱','月柱','日柱','时柱']
    rows = []
    for i, (s, b) in enumerate(pillars):
        if not s or not b: continue
        tg  = ten_god(ds, s) if i != 2 else '日主'
        hid = '、'.join(f'{h}({ten_god(ds,h)})' for h, _ in BRANCH_HIDDEN.get(b, []))
        rows.append(f'  {pillar_names[i]} {s}{b}  天干:{tg}  藏干:{hid or "—"}')

    tg_counts = {}
    for i, (s, _) in enumerate(pillars):
        if s and i != 2:
            tg = ten_god(ds, s)
            tg_counts[tg] = tg_counts.get(tg, 0) + 1
    main_tg = max(tg_counts, key=tg_counts.get) if tg_counts else '正官'
    pattern = {
        '食神':'食神格','伤官':'伤官格','正财':'正财格','偏财':'偏财格',
        '正官':'正官格','七杀':'七杀格','正印':'正印格','偏印':'偏印格',
        '比肩':'建禄格','劫财':'羊刃格',
    }.get(main_tg, '普通格局')
    pattern_desc = {
        '食神格':'才华横溢，衣食无忧，利于创作与服务业',
        '伤官格':'聪明外露，创新求变，宜技术或艺术型职业',
        '正财格':'勤劳踏实，财运稳健，适合稳定职业积累财富',
        '偏财格':'善于经营，偏财横财皆有，商业投资均宜',
        '正官格':'循规蹈矩，仕途光明，适合体制内或管理岗位',
        '七杀格':'魄力超群，勇于开创，军警商界均可建功',
        '正印格':'贵人缘深，学识渊博，文化教育或学术皆宜',
        '偏印格':'思维独特，直觉敏锐，研究策划类工作最适',
        '建禄格':'自强独立，靠实力打拼，合伙事业为宜',
        '羊刃格':'个性鲜明，魄力过人，宜掌权或竞争性行业',
    }.get(pattern, '命格中正平和，各方面均衡发展')

    y_stem  = pillars[0][0] if pillars[0][0] else '甲'
    y_yin   = STEM_YIN.get(y_stem, 0)
    m_stem  = pillars[1][0] if pillars[1][0] else '甲'
    m_bran  = pillars[1][1] if pillars[1][1] else '子'
    forward = (gender == '男' and y_yin == 0) or (gender == '女' and y_yin == 1)
    _dy     = d.get('_dayun', {})
    if _dy and _dy.get('dayun'):
        start_a_str = _dy['start_age_str']
        start_year  = _dy['start_year']
        dy_lines = [
            f'  {dy["start_year"]}-{dy["end_year"]}年  {dy["gz"]}（{ten_god(ds, dy["gz"][0])}/{dy["tg"]}）{"  ◀当前" if dy["is_current"] else ""}'
            for dy in _dy['dayun'][:6]
        ]
    else:
        start_a_str = f'{[5,6,7,4,8,3][sd % 6]}岁'
        start_year  = None
        dayun = gen_dayun_list(m_stem, m_bran, forward)
        dy_lines = [f'  {[5,6,7,4,8,3][sd%6]+i*10}-{[5,6,7,4,8,3][sd%6]+i*10+9}岁  {gz}（{ten_god(ds,gz[0])}/{ten_god(ds,gz[1]) if gz[1] in STEMS else "—"}）'
                    for i, gz in enumerate(dayun[:6])]

    all_b   = [b for _, b in pillars if b]
    sha     = []
    if any(b in SHEN_SHA_GUIREN.get(ds, []) for b in all_b):
        sha.append('天乙贵人入命，一生逢凶化吉，贵人相助')
    if WENCHANGSTAR.get(ds) in all_b:
        sha.append('文昌星临，聪慧好学，考试文凭顺遂')
    if TAOHUA.get(pillars[0][1] if pillars[0][1] else '子') in all_b:
        sha.append('桃花入命，人缘极佳，感情姻缘有缘')
    if not sha:
        sha.append(p(['命局格局中正，无强烈神煞，稳健发展为主','命宫清净，踏实积累，心正则事成'], sd, 1))

    ds_strong = az['pct'].get(de, 0) >= 0.25
    strength  = '身强' if ds_strong else '身弱'

    out  = '【四柱命盘】\n' + '\n'.join(rows) + '\n\n'
    out += f'【日主分析】\n命主日元{ds}（{STEM_TRAIT.get(ds,("",""))[0]}），五行属{de}，{strength}。命格为{pattern}，{pattern_desc}。\n\n'
    out += f'【十神格局】\n八字以{main_tg}为主，{TEN_GOD_DESC.get(main_tg,"命格中正")}。\n'
    out += p([f'命局用神{useful}，宜多接触{useful}五行相关之事物、方位、色彩以助运势。',
              f'日主{strength}，用神{useful}，五行调候以{useful}为先。'], sd, 2)
    out += '\n\n'
    out += f'【大运排盘】\n{"顺" if forward else "逆"}排大运，{start_a_str}起运：\n' + '\n'.join(dy_lines) + '\n\n'
    out += '【神煞断语】\n' + '；'.join(sha) + '。\n\n'
    out += '【人生总断】\n'
    out += p([f'命主{ds}日元，{strength}，一生运势{p(["前半生磨砺后半生收获，大器晚成","青年顺遂中年稳健晚年享福","起伏中见真章，每次低谷后必有高峰","稳健积累型，财运细水长流晚年可期"], sd, 3)}。',
              f'格局{pattern}，{p(["事业财官双美，一生颇有建树","感情事业兼顾，家庭和睦","精神富足物质随缘，内心圆满"], sd, 4)}。'], sd, 5)
    out += '\n\n'
    out += '【大师寄语】\n'
    out += p(['四柱定格局，大运改时运，流年决吉凶。把握每步大运，方能趋吉避凶。',
              '命中注定是起点，努力奋斗定终点，知命方能改命，此乃天命所归之道。',
              '八字如地图，大运是道路，流年是车况，驾驭好自己的人生之车。'], sd, 6)
    return out


# ── 紫微斗数 ─────────────────────────────────────────────────────────────────

PALACE_NAMES  = ['命宫','父母','福德','田宅','官禄','奴仆','迁移','疾厄','财帛','子女','夫妻','兄弟']
ZIWEI_JU_NAME = {2:'水二局',3:'木三局',4:'金四局',5:'土五局',6:'火六局'}

STAR_MEANING = {
    # 14主星
    '紫微':'帝星，主权贵尊荣，一生贵人提携，命格高贵',
    '天机':'智慧星，主聪明谋略，善于变通，宜技艺策划',
    '太阳':'官禄星，主事业功名，男命最喜，光明磊落',
    '武曲':'财星，主财富硬实，意志坚定，适合金融商业',
    '天同':'福星，主平和享受，一生少波折，晚年安康',
    '廉贞':'次桃花兼官星，主感情丰富，宜从政从军',
    '天府':'库星，主财富积累，善守成持家，稳健富足',
    '太阴':'田宅星，主地产不动产，女命最喜，宜守宜藏',
    '贪狼':'桃花星，主才艺人缘，感情多彩，好酒色财气',
    '巨门':'是非星，主口才出众，宜传媒法律，需防口舌',
    '天相':'印星，主贵人相助，文书印绶有利，品德端正',
    '天梁':'荫星，主长辈庇护，逢凶化吉，宜医学宗教',
    '七杀':'将星，主权威开创，先苦后甜，冲劲十足',
    '破军':'耗星，主变动改革，破旧立新，一生多变化',
    # 辅星
    '天魁':'天乙贵人（昼），贵人相助，一生逢凶化吉',
    '天钺':'天乙贵人（夜），暗中护佑，贵人多助',
    '禄存':'岁禄之星，主财富积蓄，财库充实，宜储蓄理财',
    '擎羊':'刃煞之星，主争斗决断，有制则建功，无制则冲突',
    '陀罗':'暗耗之星，主拖延纠缠，宜忍耐蛰伏，忌强行推进',
    '文昌':'文曜之一，主学术考试，文章诗赋，聪明秀气',
    '文曲':'文曜之二，主才艺口才，音乐表演，感情细腻',
    '左辅':'吉辅之星，主贵人相助，处事圆融，团队协作',
    '右弼':'吉辅之星，主暗助护持，逢难得援，贵人守护',
    '火星':'煞星之一，主意外冲劲，有制则爆发力强，无制则横祸',
    '铃星':'煞星之二，主内伤忧虑，无制则阴郁，有制则意志坚韧',
    '地劫':'劫夺之星，主财物耗散，防意外破财，宜居安思危',
    '地空':'空亡之星，主理想飘渺，宜学术哲学，忌执于财利',
}

# ── 四化表（年干 → 化禄/化权/化科/化忌）──────────────────────────────────────
SIHUA_TABLE = {
    '甲':{'禄':'廉贞','权':'破军','科':'武曲','忌':'太阳'},
    '乙':{'禄':'天机','权':'天梁','科':'紫微','忌':'太阴'},
    '丙':{'禄':'天同','权':'天机','科':'文昌','忌':'廉贞'},
    '丁':{'禄':'太阴','权':'天同','科':'天机','忌':'巨门'},
    '戊':{'禄':'贪狼','权':'太阴','科':'右弼','忌':'天机'},
    '己':{'禄':'武曲','权':'贪狼','科':'天梁','忌':'文曲'},
    '庚':{'禄':'太阳','权':'武曲','科':'太阴','忌':'天同'},
    '辛':{'禄':'巨门','权':'太阳','科':'文曲','忌':'文昌'},
    '壬':{'禄':'天梁','权':'紫微','科':'左辅','忌':'武曲'},
    '癸':{'禄':'破军','权':'巨门','科':'太阴','忌':'贪狼'},
}

# ── 天魁天钺（年干 → 魁宫位/钺宫位）─────────────────────────────────────────
KUIYUE_TABLE = {
    '甲':(1,7),'戊':(1,7),'庚':(1,7),
    '乙':(0,8),'己':(0,8),
    '丙':(11,9),'丁':(11,9),
    '辛':(6,2),
    '壬':(3,5),'癸':(3,5),
}

# ── 禄存（年干 → 宫位）───────────────────────────────────────────────────────
LUCUN_TABLE = {
    '甲':2,'乙':3,'丙':5,'丁':6,
    '戊':5,'己':6,'庚':8,'辛':9,
    '壬':11,'癸':0,
}

# ── 火星/铃星起始宫位（年支 → 起始index，按时支顺数）──────────────────────────
_HUOXING_START = {
    '寅':1,'午':1,'戌':1,
    '申':3,'子':3,'辰':3,
    '巳':9,'酉':9,'丑':9,
    '亥':6,'卯':6,'未':6,
}
_LIXING_START = {
    '寅':3,'午':3,'戌':3,
    '申':9,'子':9,'辰':9,
    '巳':3,'酉':3,'丑':3,
    '亥':9,'卯':9,'未':9,
}


def gen_ziwei(d, az, sd):
    l_month = max(1, min(12, int(d.get('lunar_month', 1) or 1)))
    l_day   = max(1, min(30, int(d.get('lunar_day',   1) or 1)))
    y_stem  = d.get('lunar_year_stem', '甲') or '甲'
    y_zhi   = d.get('lunar_year_zhi',  '子') or '子'
    h_zhi   = d.get('hour_zhi', '子') or '子'
    gender  = d.get('gender', '男') or '男'

    if y_stem not in STEMS:    y_stem = '甲'
    if y_zhi  not in BRANCHES: y_zhi  = '子'
    if h_zhi  not in BRANCHES: h_zhi  = '子'

    h_idx    = BRANCHES.index(h_zhi)
    m_idx    = (2 + l_month - 1 - h_idx) % 12
    ming_zhi = BRANCHES[m_idx]
    shen_idx = (2 + l_month - 1 + h_idx) % 12
    shen_zhi = BRANCHES[shen_idx]

    ysi  = STEMS.index(y_stem)
    ygrp = ysi // 2
    mss  = [2,4,6,8,0][ygrp % 5]
    moff = (m_idx - 2) % 12
    ming_si   = (mss + moff) % 10
    ming_stem = STEMS[ming_si]

    ju = _nayin_ju(ming_si, m_idx)

    Z = (2 + (l_day - 1) // ju) % 12
    F = (13 - Z) % 12

    # ── 14 主星 ─────────────────────────────────────────────────────────────
    main_stars = {
        '紫微':Z, '天机':(Z-1)%12, '太阳':(Z-3)%12,
        '武曲':(Z+2)%12, '天同':(Z+3)%12, '廉贞':(Z+4)%12,
        '天府':F, '太阴':(F+1)%12, '贪狼':(F+2)%12,
        '巨门':(F+3)%12, '天相':(F+4)%12, '天梁':(F+5)%12,
        '七杀':(F+6)%12, '破军':(Z+6)%12,
    }

    # ── 辅星 ────────────────────────────────────────────────────────────────
    kui_bi, yue_bi = KUIYUE_TABLE.get(y_stem, (1, 7))
    lu_bi = LUCUN_TABLE.get(y_stem, 2)
    fu_stars = {
        '天魁': kui_bi,
        '天钺': yue_bi,
        '禄存': lu_bi,
        '擎羊': (lu_bi + 1) % 12,
        '陀罗': (lu_bi - 1) % 12,
        '文昌': (10 - h_idx) % 12,
        '文曲': (4  + h_idx) % 12,
        '左辅': (4  + l_month - 1) % 12,
        '右弼': (11 - l_month) % 12,
        '火星': (_HUOXING_START.get(y_zhi, 1) + h_idx) % 12,
        '铃星': (_LIXING_START.get(y_zhi, 3)  + h_idx) % 12,
        '地劫': (11 + h_idx) % 12,
        '地空': (11 - h_idx) % 12,
    }

    # ── 四化 ────────────────────────────────────────────────────────────────
    sihua     = SIHUA_TABLE.get(y_stem, {})
    sihua_rev = {v: k for k, v in sihua.items()}   # star → 化禄/权/科/忌

    # ── 入宫 ────────────────────────────────────────────────────────────────
    palace_main = {n: [] for n in PALACE_NAMES}
    for star, bi in main_stars.items():
        palace_main[PALACE_NAMES[(bi - m_idx) % 12]].append(star)

    palace_fu = {n: [] for n in PALACE_NAMES}
    for star, bi in fu_stars.items():
        palace_fu[PALACE_NAMES[(bi - m_idx) % 12]].append(star)

    # 合并（含四化标注）
    _HUA_MARK = {'禄':'☆禄', '权':'☆权', '科':'☆科', '忌':'★忌'}
    def _fmt_star(s):
        mark = sihua_rev.get(s, '')
        return s + _HUA_MARK.get(mark, '') if mark else s

    def sd2(slist, fulist=None):
        parts = [_fmt_star(s) for s in slist]
        if fulist:
            parts += [f'[{_fmt_star(s)}]' for s in fulist]
        return '、'.join(parts) if parts else '空宫'

    ming_s  = palace_main.get('命宫', []);  ming_fu  = palace_fu.get('命宫', [])
    cai_s   = palace_main.get('财帛', []);  cai_fu   = palace_fu.get('财帛', [])
    guan_s  = palace_main.get('官禄', []);  guan_fu  = palace_fu.get('官禄', [])
    qi_s    = palace_main.get('夫妻', []);  qi_fu    = palace_fu.get('夫妻', [])

    # ── 命宫格局 ─────────────────────────────────────────────────────────────
    if '紫微' in ming_s or '天府' in ming_s:
        ming_grade = '尊贵显赫，一生贵人不断，命格上乘'
    elif '太阳' in ming_s or '天梁' in ming_s:
        ming_grade = '光明正大，事业有成，贵人荫护'
    elif '武曲' in ming_s or '天同' in ming_s:
        ming_grade = '财帛丰厚，享福命格，物质富足'
    elif '天机' in ming_s or '太阴' in ming_s:
        ming_grade = '聪慧灵动，善于变通，智慧出众'
    elif '贪狼' in ming_s or '廉贞' in ming_s:
        ming_grade = '才艺出众，感情丰富，人缘极佳'
    elif '七杀' in ming_s or '破军' in ming_s:
        ming_grade = '开创进取，敢作敢当，勇往直前'
    else:
        ming_grade = '命格平稳，步步为营，积累见长'

    # 天魁天钺是否坐命
    guiren_note = ''
    if '天魁' in ming_fu or '天钺' in ming_fu:
        guiren_note = '天乙贵人坐命，一生逢凶化吉，贵人相助尤为明显。'
    elif '天魁' in (palace_fu.get('官禄',[]) + palace_fu.get('财帛',[])):
        guiren_note = '贵人星坐官禄/财帛，职场财运均有贵人护佑。'

    # ── 紫微大限 ─────────────────────────────────────────────────────────────
    y_yang     = STEMS.index(y_stem) % 2 == 0
    is_male    = gender == '男'
    daxian_fwd = (y_yang and is_male) or (not y_yang and not is_male)
    dx_dir     = 1 if daxian_fwd else -1

    daxian_lines = []
    for i in range(8):
        pi       = (m_idx + i * dx_dir) % 12
        pname    = PALACE_NAMES[pi]
        age_s    = ju + i * 10
        age_e    = age_s + 9
        ms       = palace_main.get(pname, [])
        fs       = palace_fu.get(pname, [])
        stars_str = sd2(ms, fs) if (ms or fs) else '空宫'
        # 简要断语
        if any(s in ms for s in ('紫微','天府','太阳','天梁')):
            verdict = '旺运期，贵人扶持，事业财运均有突破'
        elif any(s in ms for s in ('七杀','破军','廉贞')):
            verdict = '变动期，需主动出击，蛰伏者反而失机'
        elif any(s in ms for s in ('贪狼','天同','太阴')):
            verdict = '享福期，人缘财运渐丰，情感生活充实'
        elif '擎羊' in fs or '陀罗' in fs or '火星' in fs or '铃星' in fs:
            verdict = '磨砺期，有小阻碍，磨合后方显成就'
        else:
            verdict = '平稳期，踏实积累，积小胜为大胜'
        daxian_lines.append(f'  {age_s}～{age_e}岁 [{pname}·{BRANCHES[pi]}] {stars_str}｜{verdict}')

    # ── 四化解析 ─────────────────────────────────────────────────────────────
    sihua_notes = []
    hua_desc = {'禄':'财禄丰盈，此宫事务顺遂，得财得助',
                '权':'权势彰显，此宫主动积极，掌控力强',
                '科':'名誉加分，学识才华得认可，贵人提携',
                '忌':'暗耗牵绊，此宫事务需格外谨慎，防纠纷'}
    for hua_type in ('禄','权','科','忌'):
        star = sihua.get(hua_type, '')
        if not star: continue
        # 找该星在哪个宫
        for pname, slist in palace_main.items():
            if star in slist:
                sihua_notes.append(f'{star}化{hua_type}坐{pname}：{hua_desc[hua_type]}')
                break
        else:
            for pname, slist in palace_fu.items():
                if star in slist:
                    sihua_notes.append(f'{star}化{hua_type}坐{pname}（辅星）：{hua_desc[hua_type]}')
                    break

    # ── 输出 ─────────────────────────────────────────────────────────────────
    out  = '【紫微斗数命盘】\n'
    out += f'命宫：{ming_zhi}宫  身宫：{shen_zhi}宫\n'
    out += f'命宫天干：{ming_stem}  五行局：{ZIWEI_JU_NAME.get(ju,"木三局")}（{ju}岁起大限）\n'
    out += f'紫微星坐：{BRANCHES[Z]}宫  天府星坐：{BRANCHES[F]}宫\n\n'

    out += '【十二宫星曜】（主星 | [辅星] | ☆禄☆权☆科★忌）\n'
    for i, pname in enumerate(PALACE_NAMES):
        bi  = (m_idx + i) % 12
        ms  = palace_main.get(pname, [])
        fs  = palace_fu.get(pname, [])
        out += f'  {pname}（{BRANCHES[bi]}）：{sd2(ms, fs)}\n'
    out += '\n'

    out += f'【四化解析】（{y_stem}年生，{y_stem}干四化）\n'
    for note in sihua_notes:
        out += f'  {note}\n'
    if not sihua_notes:
        out += '  四化入命宫位暂无特异，以主星论断为主。\n'
    out += '\n'

    out += f'【命宫详解】\n命宫{ming_zhi}，主星：{sd2(ming_s)}，辅星：{sd2(ming_fu) if ming_fu else "无"}\n'
    for star in ming_s:
        out += f'  {star}：{STAR_MEANING.get(star, "")}\n'
    if not ming_s:
        out += '  命宫空宫，性格多变，借对宫星论命，后天努力尤为重要。\n'
    if guiren_note:
        out += f'  {guiren_note}\n'
    out += f'{gender}命，命宫格局：{ming_grade}。\n\n'

    out += f'【财帛宫】\n财帛宫坐星：{sd2(cai_s, cai_fu)}。\n'
    if '武曲' in cai_s or '天府' in cai_s:
        out += '武曲/天府坐财帛，一生财源稳固，善于积累，不愁衣食。\n'
    elif '太阴' in cai_s or '天同' in cai_s:
        out += '财运缓进型，细水长流，中晚年财富积累最为显著。\n'
    elif '破军' in cai_s or '七杀' in cai_s:
        out += '财来财去，需注意理财规划，创业经商更有发挥空间。\n'
    elif '禄存' in cai_fu:
        out += '禄存坐财帛，财库稳固，宜储蓄守成，不宜冒进投机。\n'
    else:
        out += p(['财帛宫星曜中正，财运靠勤劳积累，踏实经营为要。',
                  '偏财运尚可，正财为主，稳定收入最为持久。'], sd, 3)
    out += '\n'

    out += f'【官禄宫】\n官禄宫坐星：{sd2(guan_s, guan_fu)}。\n'
    if '太阳' in guan_s or '紫微' in guan_s:
        out += '官禄宫旺盛，事业线清晰，职场贵人多，步步高升。\n'
    elif '天机' in guan_s or '巨门' in guan_s:
        out += '事业多变动，脑力工作最宜，传媒策划或自由职业有发挥空间。\n'
    elif '破军' in guan_s or '七杀' in guan_s:
        out += '事业开创型，自主创业或冲破体制有成就，切忌守旧。\n'
    elif '天魁' in guan_fu or '天钺' in guan_fu:
        out += '贵人星守官禄，职场贵人源源不断，升迁路上有人相助。\n'
    else:
        out += p(['官禄宫星曜平和，适合专注深耕，不宜频繁变动职业。',
                  '事业宜稳扎稳打，中年后职场地位明显提升。'], sd, 4)
    out += '\n'

    out += f'【夫妻宫】\n夫妻宫坐星：{sd2(qi_s, qi_fu)}。\n'
    if '天同' in qi_s or '太阴' in qi_s or '天府' in qi_s:
        qi_desc = '婚姻和谐，伴侣温柔体贴，感情稳定长久'
    elif '贪狼' in qi_s or '廉贞' in qi_s:
        qi_desc = '感情丰富多彩，另一半魅力十足，但需防感情纠纷'
    elif '七杀' in qi_s or '破军' in qi_s:
        qi_desc = '感情路有波折，伴侣个性强烈，磨合后方得稳固'
    elif '巨门' in qi_s:
        qi_desc = '夫妻易有口舌，需多沟通包容，方能白头偕老'
    else:
        qi_desc = '婚姻格局中正，缘分天注定，平稳守成为宜'
    out += qi_desc + '。\n\n'

    out += f'【紫微大限】（{ZIWEI_JU_NAME.get(ju,"木三局")}，{"阳" if y_yang else "阴"}年{"男" if is_male else "女"}，{"顺" if daxian_fwd else "逆"}布）\n'
    out += '\n'.join(daxian_lines[:6]) + '\n\n'

    out += '【大师寄语】\n'
    out += p(['紫微斗数揭示命盘格局，把握自身优势，趋吉避凶，方得圆满人生。',
              '斗数论命在于明晓长短，扬长避短，修身积德，命运自然改善。',
              '星曜入命各有其意，知命惜命，顺天应时，福泽绵长。'], sd, 5)
    return out


# ═══════════════════════════════════════════════════════════════════════════
# ── 三法合参 Engine ──────────────────────────────────────────────────────────

def gen_hecan(d, az, sd):
    """三法合参：称骨 + 四柱 + 紫微，综合输出直接答案"""
    pillars   = az['pillars']
    ds        = az['ds'] or '甲'
    de        = az['de']
    dom, weak, useful = az['dom'], az['weak'], az['useful']
    gender    = d.get('gender', '男')

    year_zhi    = d.get('lunar_year_zhi', '子') or '子'
    lunar_month = max(1, min(12, int(d.get('lunar_month', 1) or 1)))
    lunar_day   = max(1, min(30, int(d.get('lunar_day',   1) or 1)))
    hour_zhi    = d.get('hour_zhi', '子') or '子'
    if year_zhi not in BRANCHES: year_zhi = '子'
    if hour_zhi not in BRANCHES: hour_zhi = '子'

    w_total = (CHENGGU_YEAR.get(year_zhi, 16) +
               CHENGGU_MONTH[lunar_month] +
               CHENGGU_DAY[lunar_day] +
               CHENGGU_HOUR.get(hour_zhi, 13))
    cg_liang = w_total // 10
    cg_qian  = w_total % 10
    cg_ws, cg_verse, cg_interp = _chenggu_lookup(w_total)

    tg_counts = {}
    for i, (s, _) in enumerate(pillars):
        if s and i != 2:
            tg = ten_god(ds, s)
            tg_counts[tg] = tg_counts.get(tg, 0) + 1
    main_tg = max(tg_counts, key=tg_counts.get) if tg_counts else '正官'
    pattern = {
        '食神':'食神格','伤官':'伤官格','正财':'正财格','偏财':'偏财格',
        '正官':'正官格','七杀':'七杀格','正印':'正印格','偏印':'偏印格',
        '比肩':'建禄格','劫财':'羊刃格',
    }.get(main_tg, '普通格局')
    ds_strong = az['pct'].get(de, 0) >= 0.25
    strength  = '身强' if ds_strong else '身弱'

    y_stem   = pillars[0][0] if pillars[0][0] else '甲'
    y_yin    = STEM_YIN.get(y_stem, 0)
    m_stem   = pillars[1][0] if pillars[1][0] else '甲'
    m_bran   = pillars[1][1] if pillars[1][1] else '子'
    forward  = (gender == '男' and y_yin == 0) or (gender == '女' and y_yin == 1)
    start_a  = [5,6,7,4,8,3][sd % 6]
    dayun    = gen_dayun_list(m_stem, m_bran, forward)

    all_b    = [b for _, b in pillars if b]
    has_guiren   = any(b in SHEN_SHA_GUIREN.get(ds, []) for b in all_b)
    has_wenchang = WENCHANGSTAR.get(ds) in all_b
    has_taohua   = TAOHUA.get(pillars[0][1] if pillars[0][1] else '子') in all_b

    y_stem_zw = d.get('lunar_year_stem', '甲') or '甲'
    if y_stem_zw not in STEMS: y_stem_zw = '甲'
    h_idx    = BRANCHES.index(hour_zhi)
    m_idx    = (2 + lunar_month - 1 - h_idx) % 12
    ysi      = STEMS.index(y_stem_zw)
    mss      = [2,4,6,8,0][(ysi // 2) % 5]
    ming_si  = (mss + (m_idx - 2) % 12) % 10
    ju       = _nayin_ju(ming_si, m_idx)
    Z        = (2 + (lunar_day - 1) // max(ju, 1)) % 12
    F        = (13 - Z) % 12
    stars    = {
        '紫微':Z,'天机':(Z-1)%12,'太阳':(Z-3)%12,
        '武曲':(Z+2)%12,'天同':(Z+3)%12,'廉贞':(Z+4)%12,
        '天府':F,'太阴':(F+1)%12,'贪狼':(F+2)%12,
        '巨门':(F+3)%12,'天相':(F+4)%12,'天梁':(F+5)%12,
        '七杀':(F+6)%12,'破军':(Z+6)%12,
    }
    palace_stars = {n: [] for n in PALACE_NAMES}
    for star, bi in stars.items():
        palace_stars[PALACE_NAMES[(bi - m_idx) % 12]].append(star)

    ming_s  = palace_stars.get('命宫', [])
    cai_s   = palace_stars.get('财帛', [])
    guan_s  = palace_stars.get('官禄', [])
    qi_s    = palace_stars.get('夫妻', [])

    if w_total >= 50:
        cg_grade = '上乘'
    elif w_total >= 40:
        cg_grade = '中上'
    elif w_total >= 32:
        cg_grade = '中等'
    else:
        cg_grade = '偏轻'

    noble_stars    = {'紫微', '天府', '太阳', '天梁'}
    talent_stars   = {'天机', '太阴', '武曲', '天同'}
    volatile_stars = {'七杀', '破军', '贪狼', '廉贞'}
    ming_type = ('贵显' if any(s in noble_stars for s in ming_s) else
                 '才智' if any(s in talent_stars for s in ming_s) else
                 '进取' if any(s in volatile_stars for s in ming_s) else '平稳')

    cai_tg   = main_tg in ('正财', '偏财')
    cai_good = any(s in ('武曲','天府','太阴','天同') for s in cai_s)
    if cai_tg and cai_good and w_total >= 45:
        cai_level = '极旺'
    elif (cai_tg or cai_good) and w_total >= 38:
        cai_level = '旺盛'
    elif w_total >= 32:
        cai_level = '平稳'
    else:
        cai_level = '偏弱'

    cai_desc = {
        '极旺': f'三法同指财运极旺。四柱{main_tg}入格，天生财星入命；紫微财帛宫{"、".join(cai_s) or "清吉"}坐镇，财库充盈；骨重{cg_liang}两{cg_qian}钱属上乘，命中衣食丰足。正财偏财皆有来路，主业副业均可兼顾，中年后财富积累尤为显著。',
        '旺盛': f'三法合参，财运良好。{"四柱"+main_tg+"格，财路清晰；" if cai_tg else "四柱用神"+useful+"，宜"+useful+"相关行业进财；"}紫微财帛宫{"星曜吉利，财源稳定" if cai_good else "星象中正，踏实积累"}；骨重{cg_liang}两{cg_qian}钱，命格中上。整体财运稳中有进，宜稳扎稳打。',
        '平稳': f'三法合参，财运平稳。骨重{cg_liang}两{cg_qian}钱，命格中等，衣食无虞但不求暴富。四柱用神{useful}，遇{useful}相关机遇可进财；紫微财帛宫{"、".join(cai_s) if cai_s else "空宫"}，财运靠勤劳积累，正财为主线。',
        '偏弱': f'三法合参，财运偏弱，骨重{cg_liang}两{cg_qian}钱命格偏轻，财运需后天努力。切忌投机冒进，以稳定收入为主，规避高风险投资，守住本业方为上策。',
    }[cai_level]

    guan_good = any(s in ('太阳','紫微','武曲','天梁') for s in guan_s)
    career_desc_map = {
        '食神格': '创意型、服务型、艺术类', '伤官格': '技术型、艺术类、自由职业',
        '正财格': '稳定职业、金融会计、企业管理', '偏财格': '商业、投资、销售',
        '正官格': '政府机关、企业管理、体制内', '七杀格': '军警、创业、竞争性行业',
        '正印格': '教育、学术、文化传播', '偏印格': '研究、策划、技术研发',
        '建禄格': '合伙创业、自主经营', '羊刃格': '竞争性行业、军警、掌权岗位',
    }
    career_field = career_desc_map.get(pattern, '综合型职业')

    try:
        peak_idx = [i for i, gz in enumerate(dayun[:5])
                    if ten_god(ds, gz[0]) in ('正官','七杀','偏财','正财')]
        career_peak = f'{start_a + peak_idx[0]*10}-{start_a + peak_idx[0]*10+9}岁' if peak_idx else '中年'
    except Exception:
        career_peak = '中年'

    career_verdict = (
        f'三法合参，事业格局{"清晰，前景可期" if guan_good else "中正，稳步发展"}。'
        f'四柱{pattern}，命主{STEM_TRAIT.get(ds,("","天赋中正"))[1]}，'
        f'最宜从事{career_field}。'
        f'紫微官禄宫{"星曜旺盛，职场贵人多，升迁顺遂" if guan_good else "宜专注深耕，不宜频繁变动"}。'
        f'骨重{cg_liang}两{cg_qian}钱，命格{"支撑大事业" if w_total>=45 else "适合稳健发展"}。'
        f'事业高峰期约在{career_peak}，届时把握机遇，可有重要突破。'
    )

    qi_good  = any(s in ('天同','太阴','天府') for s in qi_s)
    qi_wave  = any(s in ('七杀','破军','贪狼','廉贞','巨门') for s in qi_s)
    love_sha = '桃花入命，人缘极佳' if has_taohua else '感情随缘'

    if qi_good and not qi_wave:
        love_verdict = f'三法合参，感情婚姻格局良好。紫微夫妻宫{"、".join(qi_s)}坐镇，另一半贤惠温柔，婚姻稳定。{love_sha}，{"宜早定终身" if gender=="男" else "缘分天注定，耐心等待"}。'
    elif qi_wave:
        love_verdict = f'三法合参，感情路略有波折。紫微夫妻宫{"、".join(qi_s)}，感情丰富但需磨合。{love_sha}，建议多包容沟通，婚后感情可趋稳定。'
    else:
        love_verdict = f'三法合参，感情平稳中正。夫妻宫{"、".join(qi_s) if qi_s else "空宫，另一半缘分天注定"}，{love_sha}。五行用神{useful}属相之人最为相配，感情自然融洽。'

    ji_s = palace_stars.get('疾厄', [])
    health_elem = weak
    health_body = ELEM_BODY.get(health_elem, '需注意整体调养')
    health_verdict = (
        f'三法合参，健康方面需重点关注{health_body}。'
        f'四柱五行中{health_elem}气偏弱，此为先天体质薄弱之处。'
        + (f'紫微疾厄宫{"、".join(ji_s)}，' + p(['宜定期检查，预防为主。','注意劳逸结合，勿过度疲劳。','保持运动习惯，强健体魄。'], sd, 10) if ji_s else '紫微疾厄宫清净，整体健康运尚佳，保持规律作息即可。') +
        (f'骨重{cg_liang}两{cg_qian}钱，{"命格旺盛，元气充足，康健可期。" if w_total>=45 else "注意养生，未雨绸缪为宜。"}')
    )

    lucky_tips = []
    lucky_tips.append(f'用神为{useful}，日常宜多接触{ELEM_COLOR[useful]}色系，居家或办公室可置{useful}五行相关摆件以助运')
    if has_guiren:
        lucky_tips.append(f'天乙贵人已入命，遇困难时主动求助贵人，切勿独自硬撑')
    if has_wenchang:
        lucky_tips.append(f'文昌星临命，考试求学运旺，学历与证书是重要加分项')
    if has_taohua:
        lucky_tips.append(f'桃花入命，善用人脉，人缘即是资源')
    lucky_tips.append(p([
        f'方位上，{ELEM_DIR[useful]}方最利，重要事项宜朝此方向行动',
        f'幸运色为{ELEM_COLOR[useful]}，重要场合着此色系服装可增气场',
        f'贵人属相多为{ELEM_ZODIAC.get(GENERATES[de], ["龙"])[0]}或{ELEM_ZODIAC.get(useful, ["虎"])[0]}，逢此人多亲近',
    ], sd, 11))

    out  = '【三法合参 · 综合命盘】\n'
    out += f'称骨：{cg_liang}两{cg_qian}钱（{cg_grade}）｜四柱：{ds}日元 {pattern} {strength}｜紫微：命宫{BRANCHES[m_idx]}（{ming_type}格）\n\n'

    out += '【命格总评】\n'
    out += f'三套古法同指，命主{gender}命，命格总体属{cg_grade}。'
    out += cg_interp[:40] + '……'
    out += p([f'四柱{pattern}，{STEM_TRAIT.get(ds,("",""))[1]}。',
              f'紫微命宫{ming_type}格，{ming_type == "贵显" and "天生贵气，一生贵人不断" or ming_type == "才智" and "聪慧灵动，靠才华立足" or ming_type == "进取" and "冲劲十足，勇于开创" or "步步为营，积累见长"}。'], sd, 0)
    out += '\n\n'
    out += '【财运】\n' + cai_desc + '\n\n'
    out += '【事业】\n' + career_verdict + '\n\n'
    out += '【感情婚姻】\n' + love_verdict + '\n\n'
    out += '【健康】\n' + health_verdict + '\n\n'

    out += '【开运建议】\n'
    for tip in lucky_tips:
        out += f'▸ {tip}\n'
    out += '\n'

    out += '【大运时间轴】\n'
    out += f'{"顺" if forward else "逆"}排大运，{start_a}岁起运：\n'
    for i, gz in enumerate(dayun[:5]):
        age_s = start_a + i * 10
        tg_label = ten_god(ds, gz[0])
        out += f'  {age_s}-{age_s+9}岁  {gz}（{tg_label}运）\n'
    out += '\n'

    out += '【称骨原诗】\n' + cg_verse + '\n\n'

    out += '【天命寄语】\n'
    out += p([
        '三法合参，古圣先贤之智慧共指一途。命格已定，运势可改，德行为上，努力为本。',
        '称骨知命格，四柱明运势，紫微定格局——三法皆言，命运掌握在自己手中。',
        '知命者不怨天，知己者不怨人。三套古法已为你指路，把握每一步，方不负此生。',
    ], sd, 7)
    return out


GEN_MAP = {
    'mahjong': gen_mahjong,
    'wealth':  gen_wealth,
    'love':    gen_love,
    'career':  gen_career,
    'dream':   gen_dream,
    'phone':   gen_phone,
    'yearly':  gen_yearly,
    'life':    gen_life,
    'sizhu':   gen_sizhu,
    'ziwei':   gen_ziwei,
    'chenggu': gen_chenggu,
    'hecan':   gen_hecan,
}

SERVICE_CREDITS = {
    'mahjong':1,'wealth':1,'love':1,
    'career':1,'dream':1,'phone':1,'yearly':2,'life':3,
    'sizhu':3,'ziwei':3,'chenggu':1,'hecan':5,
}


def solar_to_bazi(year, month, day, hour_idx):
    # 时柱：birth_hour_idx → 各时辰起始整点（子时跨日取23时）
    _IDX_TO_HOUR = [23, 1, 3, 5, 7, 9, 11, 13, 15, 17, 19, 21]
    try:
        import sxtwl
        d = sxtwl.fromSolar(year, month, day)
        actual_hour = _IDX_TO_HOUR[hour_idx % 12]
        yg = d.getYearGZ(True)   # True = 以立春为年界（命理标准）
        mg = d.getMonthGZ()
        dg = d.getDayGZ()
        hg = d.getHourGZ(actual_hour)
        return (STEMS[yg.tg] + BRANCHES[yg.dz] + ' ' +
                STEMS[mg.tg] + BRANCHES[mg.dz] + ' ' +
                STEMS[dg.tg] + BRANCHES[dg.dz] + ' ' +
                STEMS[hg.tg] + BRANCHES[hg.dz])
    except Exception:
        # sxtwl 异常时回退旧公式
        y_si = (year - 4) % 10
        y_bi = (year - 4) % 12
        m_bi = (month + 1) % 12
        m_si = (((year - 4) % 10) // 2 * 2 + month + 1) % 10
        ref  = datetime.date(2000, 1, 1)
        diff = (datetime.date(year, month, day) - ref).days
        d_si = (4 + diff) % 10
        d_bi = (4 + diff) % 12
        h_bi = hour_idx % 12
        h_si = (d_si * 2 + hour_idx) % 10
        return (STEMS[y_si] + BRANCHES[y_bi] + ' ' +
                STEMS[m_si] + BRANCHES[m_bi] + ' ' +
                STEMS[d_si] + BRANCHES[d_bi] + ' ' +
                STEMS[h_si] + BRANCHES[h_bi])


def get_lunar_date(year, month, day):
    """使用 sxtwl 精确转换公历到农历（含农历年月日的干支对应）"""
    try:
        import sxtwl
        d = sxtwl.fromSolar(year, month, day)
        ly = d.getLunarYear()
        lm = d.getLunarMonth()
        ld = d.getLunarDay()
        ys = STEMS[(ly - 4) % 10]
        yz = BRANCHES[(ly - 4) % 12]
        return lm, ld, ys, yz
    except Exception:
        # 兜底：伪农历
        lm = 12 if month == 1 else month - 1
        ld = max(1, min(30, day))
        ys = STEMS[(year - 4) % 10]
        yz = BRANCHES[(year - 4) % 12]
        return lm, ld, ys, yz

