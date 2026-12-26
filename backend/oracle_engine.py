import datetime
from knowledge import get_classic_excerpt, get_geju_note
from dayun_calc import calc_dayun, calc_liunian
from name_fortune import analyze_name
from bazi_engine import (
    STEMS, BRANCHES, STEM_ELEM, STEM_YIN, GENERATES, CONTROLS,
    ELEM_DIR, ELEM_COLOR, ELEM_ZODIAC, STEM_TRAIT, CAREER_MAP,
    SHEN_SHA_GUIREN, WENCHANGSTAR, TAOHUA, PALACE_NAMES,
    CHENGGU_YEAR, CHENGGU_MONTH, CHENGGU_DAY, CHENGGU_HOUR,
    analyze, seed, p, ten_god, gen_dayun_list, _nayin_ju, _chenggu_lookup,
    gen_sizhu, gen_ziwei, gen_chenggu, gen_hecan, solar_to_bazi,
)

# ═══════════════════════════════════════════════════════════════════════════
# ── Oracle Data Tables ──────────────────────────────────────────────────────



# ═══════════════════════════════════════════════════════════════════════════
# ── Fallback Rule-Based Oracle Report ──────────────────────────────────────

def gen_oracle_report(fd):
    name       = fd.get('name', '命主')
    gender     = fd.get('gender', '男')
    year       = int(fd.get('birth_year', 1990))
    month      = int(fd.get('birth_month', 6))
    day        = int(fd.get('birth_day', 15))
    hour_idx   = int(fd.get('birth_hour_idx', 6))
    order_id   = fd.get('order_id', 'TJ-000000')

    bazi_str  = solar_to_bazi(year, month, day, hour_idx)
    az        = analyze(bazi_str)
    sd        = seed(bazi_str, 'oracle')

    from bazi_engine import get_lunar_date
    lunar_month, lunar_day, y_stem, y_zhi = get_lunar_date(year, month, day)
    h_zhi       = BRANCHES[hour_idx % 12]

    pillars_tmp = az['pillars']
    y_stem_p_tmp = pillars_tmp[0][0] if pillars_tmp[0][0] else '甲'
    m_stem_p_tmp = pillars_tmp[1][0] if pillars_tmp[1][0] else '甲'
    m_bran_p_tmp = pillars_tmp[1][1] if pillars_tmp[1][1] else '子'
    ds_tmp       = az['ds'] or '甲'
    dy_data_tmp  = calc_dayun(year, month, day, hour_idx, gender,
                              y_stem_p_tmp, m_stem_p_tmp, m_bran_p_tmp, ds_tmp)

    data_dict = {
        'bazi': bazi_str, 'gender': gender,
        'lunar_month': lunar_month, 'lunar_day': lunar_day,
        'lunar_year_stem': y_stem, 'lunar_year_zhi': y_zhi,
        'hour_zhi': h_zhi,
        'year_gz': STEMS[(datetime.date.today().year - 4) % 10] + BRANCHES[(datetime.date.today().year - 4) % 12],
        'year_solar': f'{datetime.date.today().year}年',
        '_dayun': dy_data_tmp,
    }

    ds = az['ds'] or '甲'
    de = az['de']
    useful = az['useful']

    hour_names   = ['子','丑','寅','卯','辰','巳','午','未','申','酉','戌','亥']
    hour_display = hour_names[hour_idx % 12] + '时'

    sizhu_text   = gen_sizhu(data_dict, az, sd)
    ziwei_text   = gen_ziwei(data_dict, az, sd)
    chenggu_text = gen_chenggu(data_dict, az, sd)
    hecan_text   = gen_hecan(data_dict, az, sd)

    trait_name, trait_desc = STEM_TRAIT.get(ds, ('命格中正','五行平衡，运势稳健'))
    fields, forte = CAREER_MAP.get(ds, ('综合型职业','多方面发展'))

    city      = fd.get('birth_city', '')
    city_note = f'出生于{city}，' if city else ''

    report = f'''【天机编号】
{order_id}

命主：{name}（{gender}命）
生辰：{year}年{month}月{day}日{hour_display}
{city_note}分析维度：115项 · 体系：四柱·紫微·称骨·奇门遁甲·纳音五行

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

【命格全息总览】
天机推演引擎已完成对命主{name}的115维度命格矩阵建模。

命主八字：{bazi_str}，日元为{ds}（{trait_name}），五行属{de}，{trait_desc}。三命合参显示，命格总体{p(['格局清晰，先天禀赋良好，把握时机可成大器','中上之命，勤能补拙，后天努力决定人生高度','稳健厚重，大器晚成型，四十岁后运势显著提升','灵动多变，机缘频现，善于把握风口'], sd, 0)}。

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

{sizhu_text}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

{ziwei_text}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

{chenggu_text}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

{hecan_text}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

【开运行动指南】
基于115维度命格分析，天机推演引擎为命主{name}生成专属开运方案：

▸ 幸运方位：{ELEM_DIR.get(useful, '东方')}方，重要事项面朝此方行动
▸ 幸运色系：{ELEM_COLOR.get(useful, '白色')}色，重要场合着此色增强气场
▸ 幸运数字：与{useful}五行对应（{p(["1、6","2、7","3、8","4、9","5、0"], sd, 4)}）
▸ 贵人属相：{ELEM_ZODIAC.get(GENERATES.get(de, useful), ["龙"])[0]}年或{ELEM_ZODIAC.get(useful, ["虎"])[0]}年出生者
▸ 宜深化方向：{fields}
▸ 近期吉日：逢{p(["三、八","一、六","四、九","二、七","五、零"], sd, 5)}日行动，五行相合

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

【天机寄语】
{p(["天命所归，自强不息。命格是起点，德行定终点，把握每一个当下，方不负此生。","三千年命理精华，殊途同归——知命者不怨天，知己者不怨人，行动是唯一的回应。","知命者不怨天，知己者不怨人。天机已示，行动是唯一的回应。","五千年华夏命学，浓缩于此一卷——努力、善良、把握时机，是所有命格的共同答案。"], sd, 7)}

─────────────────────────────
本报告由天机推演引擎生成 · 天机编号：{order_id}
It Is Said · 天机所示 · 全息命格推演系统
─────────────────────────────'''

    return report


# ═══════════════════════════════════════════════════════════════════════════
# ── AI Prompt Builder ───────────────────────────────────────────────────────

def _build_oracle_prompt_part1(fd, bazi_str, az, data_dict):
    name     = fd.get('name', '命主')
    gender   = fd.get('gender', '男')
    year     = int(fd.get('birth_year', 1990))
    month    = int(fd.get('birth_month', 6))
    day      = int(fd.get('birth_day', 15))
    hour_idx = int(fd.get('birth_hour_idx', 6))

    today    = datetime.date.today()
    age      = today.year - year - (1 if (today.month, today.day) < (month, day) else 0)
    is_minor = age < 18
    minor_note = """
【特别提示：命主尚未成年】
本报告面向未成年命主，写作要求额外注意：
- 全程使用模糊、引导性语言，不得出现「必定」「一定」「肯定」「注定」「必然」「将会」「无疑」等确定性词汇
- 所有判断均以「或许」「可能」「有望」「值得关注」「命理显示」「迹象显示」等模糊表述替代
- 感情婚姻章节改为「人际缘分」，内容聚焦友情、师生缘、家庭关系，不涉及恋爱婚姻
- 语气温和鼓励，突出潜力与可塑性，避免任何负面定论
- 财运章节改写为「学业与成长格局」
""" if is_minor else ''

    city   = fd.get('birth_city', '')

    ds = az['ds'] or '甲'
    de = az['de']
    dom, weak, useful = az['dom'], az['weak'], az['useful']
    sd_val = seed(bazi_str, 'oracle')

    hour_names   = ['子','丑','寅','卯','辰','巳','午','未','申','酉','戌','亥']
    hour_display = hour_names[hour_idx % 12] + '时'
    trait_name, trait_desc = STEM_TRAIT.get(ds, ('命格中正', '五行平衡'))
    fields, forte = CAREER_MAP.get(ds, ('综合型职业', '多方面发展'))

    pct = az['pct']
    wuxing_str = '、'.join(f'{e}{round(pct[e]*100)}%' for e in ['木','火','土','金','水'])

    pillars = az['pillars']
    tg_list = []
    for i, (s, b) in enumerate(pillars):
        if s and i != 2:
            tg_list.append(f'{["年","月","日","时"][i]}柱{s}为{ten_god(ds,s)}')
    tg_str = '，'.join(tg_list) or '格局中正'

    tg_counts = {}
    for i, (s, _) in enumerate(pillars):
        if s and i != 2:
            tg = ten_god(ds, s)
            tg_counts[tg] = tg_counts.get(tg, 0) + 1
    main_tg = max(tg_counts, key=tg_counts.get) if tg_counts else '正官'
    pattern_name = {
        '食神':'食神格','伤官':'伤官格','正财':'正财格','偏财':'偏财格',
        '正官':'正官格','七杀':'七杀格','正印':'正印格','偏印':'偏印格',
        '比肩':'建禄格','劫财':'羊刃格',
    }.get(main_tg, '普通格局')

    ds_strong = pct.get(de, 0) >= 0.25
    strength  = '身强' if ds_strong else '身弱'

    y_stem_p = pillars[0][0] if pillars[0][0] else '甲'
    y_yin    = STEM_YIN.get(y_stem_p, 0)
    m_stem_p = pillars[1][0] if pillars[1][0] else '甲'
    m_bran_p = pillars[1][1] if pillars[1][1] else '子'
    forward  = (gender == '男' and y_yin == 0) or (gender == '女' and y_yin == 1)
    dy_data  = calc_dayun(year, month, day, hour_idx, gender,
                          y_stem_p, m_stem_p, m_bran_p, ds)
    dy_list  = dy_data.get('dayun', [])
    start_a  = dy_data.get('start_age_str', '未知')
    dy_str   = ' → '.join(
        f'{dy.get("gz","")}({dy.get("start_year","?")}-{dy.get("end_year","?")}年{"★" if dy.get("is_current") else ""})'
        for dy in dy_list[:8]
    ) if dy_list else '暂无大运数据'
    ln_data  = calc_liunian(year, month, day, hour_idx, gender, y_stem_p, m_stem_p, m_bran_p, ds)
    ln_str   = ' '.join(f'{ln.get("year","?")}{"[" if ln.get("is_current") else ""}{ln.get("gz","")}{"当前]" if ln.get("is_current") else ""}' for ln in ln_data) if ln_data else ''

    sha_list = []
    all_b = [b for _, b in pillars if b]
    if any(b in SHEN_SHA_GUIREN.get(ds, []) for b in all_b): sha_list.append('天乙贵人入命')
    if WENCHANGSTAR.get(ds) in all_b: sha_list.append('文昌星临')
    first_b = pillars[0][1] if pillars[0][1] else '子'
    if TAOHUA.get(first_b) in all_b: sha_list.append('桃花入命')
    sha_str = '、'.join(sha_list) or '命局清净，无强煞'

    lm = data_dict.get('lunar_month', month)
    ld = data_dict.get('lunar_day', day)
    ys = data_dict.get('lunar_year_stem', STEMS[(year-4)%10])
    hz = data_dict.get('hour_zhi', BRANCHES[hour_idx%12])
    h_idx_zw = BRANCHES.index(hz) if hz in BRANCHES else 0
    m_idx_zw = (2 + lm - 1 - h_idx_zw) % 12
    ming_zhi = BRANCHES[m_idx_zw]
    ysi_zw   = STEMS.index(ys) if ys in STEMS else 0
    mss_zw   = [2,4,6,8,0][(ysi_zw//2) % 5]
    ming_si  = (mss_zw + (m_idx_zw-2)%12) % 10
    ju_zw    = _nayin_ju(ming_si, m_idx_zw)
    Z = (2 + (ld-1)//max(ju_zw,1)) % 12
    F = (13 - Z) % 12
    stars_pos = {
        '紫微':Z,'天机':(Z-1)%12,'太阳':(Z-3)%12,'武曲':(Z+2)%12,
        '天同':(Z+3)%12,'廉贞':(Z+4)%12,'天府':F,'太阴':(F+1)%12,
        '贪狼':(F+2)%12,'巨门':(F+3)%12,'天相':(F+4)%12,'天梁':(F+5)%12,
        '七杀':(F+6)%12,'破军':(Z+6)%12,
    }
    ps = {n: [] for n in PALACE_NAMES}
    for star, bi in stars_pos.items():
        ps[PALACE_NAMES[(bi-m_idx_zw)%12]].append(star)
    def _s(n): return '、'.join(ps.get(n,[])) or '空宫'

    yz  = data_dict.get('lunar_year_zhi', BRANCHES[(year-4)%12])
    if yz not in BRANCHES: yz = '子'
    if hz not in BRANCHES: hz = '子'
    cg_total = (CHENGGU_YEAR.get(yz,16) + CHENGGU_MONTH[min(lm,12)] +
                CHENGGU_DAY[min(ld,30)] + CHENGGU_HOUR.get(hz,13))
    cg_ws, cg_verse, _ = _chenggu_lookup(cg_total)

    city_note = f'，出生地：{city}' if city else ''

    # 姓名五格剖象
    nm_res = analyze_name(name, ds, useful, strength)
    nm_wuge = nm_res.get('wuge') or {}
    if nm_wuge:
        tg = nm_wuge.get('天格', '?'); tgx = nm_wuge.get('天格五行', '?')
        rg = nm_wuge.get('人格', '?'); rgx = nm_wuge.get('人格五行', '?')
        dg = nm_wuge.get('地格', '?'); dgx = nm_wuge.get('地格五行', '?')
        wg = nm_wuge.get('外格', '?'); wgx = nm_wuge.get('外格五行', '?')
        zg = nm_wuge.get('总格', '?'); zgx = nm_wuge.get('总格五行', '?')
        sc = nm_wuge.get('三才', '?')
        nm_text = (nm_res.get("text") or '').split("。", 1)[-1].strip() if nm_res.get("text") else ''
        nm_block = (
            f'五格数理：天{tg}({tgx}) '
            f'人{rg}({rgx}) '
            f'地{dg}({dgx}) '
            f'外{wg}({wgx}) '
            f'总{zg}({zgx})，'
            f'三才：{sc}。{nm_text}'
        )
    else:
        nm_block = '姓名数据不足，无法推算五格。'

    classic_context = get_classic_excerpt(ds, 'strong' if ds_strong else 'weak')
    geju_note       = get_geju_note(pattern_name)
    classic_block   = ''
    if classic_context or geju_note:
        parts = [x for x in [classic_context, geju_note] if x]
        classic_block = (
            '\n\n【古籍参考·仅供推演基准，禁止原文照搬入报告】\n'
            + '\n\n'.join(parts)
            + '\n'
        )

    return f"""你是一位精通华夏传统命理的顶级命格分析师，融会四柱推命、紫微斗数、称骨算命、纳音五行、神煞体系，以三命合参为核心推演法则。{classic_block}
请根据以下已推演完毕的命主数据，撰写一份完整深度、文风专业古雅的命格报告【第一部分：八大核心章节】。

【命主基本信息】
姓名：{name}（{gender}命）
生辰：{year}年{month}月{day}日{hour_display}{city_note}
八字：{bazi_str}

【四柱推命数据】
日元：{ds}（{trait_name}），五行属{de}，{strength}
命格：{pattern_name}  五行分布：{wuxing_str}
旺神：{dom}，衰神：{weak}，用神：{useful}
十神：{tg_str}
大运（{"顺" if forward else "逆"}排，{start_a}起运）：{dy_str}
近年流年太岁：{ln_str}
神煞：{sha_str}
适合领域：{fields}，{forte}

【紫微斗数数据】
命宫（{ming_zhi}）：{_s('命宫')}
财帛宫：{_s('财帛')}  官禄宫：{_s('官禄')}  夫妻宫：{_s('夫妻')}  福德宫：{_s('福德')}

【称骨数据】
骨重：{cg_ws}（合计{cg_total}钱）
称骨诗：{cg_verse}

【姓名五格剖象】
{nm_block}

---

★ 生成报告前的内部推导步骤（思维链，不要输出此部分内容）★

步骤一：锁定核心命局基调
- 日元{ds}，身{strength}，格局{pattern_name}，用神{useful}
- 财运基调：财星状态如何？近三年是旺财期还是破耗期？
- 感情基调：夫妻宫星曜 + 桃花情况，判断当前阶段
- 事业基调：官禄宫 + 大运，判断是上升期/平稳期/蛰伏期
- 得出一个统一主线词（如"蛰伏积累""转型突破""稳健扩张"），贯穿全文

步骤二：多体系校验融合
- 四柱财运结论 vs 紫微财帛宫星曜：是否方向一致？
  → 若一致：双重印证，加强叙述力度
  → 若有分歧：以四柱为主导基调，紫微作为"时间节点"层面的补充，不允许出现前后矛盾的结论
- 称骨格局 vs 四柱格局：验证人生阶段与际遇走势
- 纳音五行 vs 日元五行：找到性格与命运的深层共振

步骤三：确认全文统一基调
- 所有体系指向同一个方向后，确定报告情绪基调（积极进取/稳中有变/谨慎蛰伏）
- 每一个章节的结论必须与此基调一致，不允许出现"事业上升但财运大衰"此类自相矛盾的表述
- 如有体系间的轻微分歧，用"某方面需要注意"代替，不要将矛盾直接呈现给读者

（以上为内部思维链，不输出。以下为报告第一部分生成要求。）

---

报告第一部分结构与任务：
请直接输出报告的【第一部分】（共包含8个章节，每章约600~700字，总字数要求 5000 字以上，每章尽量写得极其详尽饱满，展开详细推论，杜绝敷衍草率）：

【命格全息总览】结合三命合参，给出命主一生的核心格局评级、性格核心底色与命运总基调
【四柱推命】详细解读日元强弱、八字金木水火土占比、月令格局喜忌与核心用神宜忌
【紫微斗数】结合十二宫位，重点解读命宫、财帛宫、官禄宫、夫妻宫、福德宫所落星曜的吉凶克应
【称骨算命】解读骨重数值，引用称骨诗原文，剖析其对早年中年晚年际遇的启示
【奇门遁甲】分析出生时辰的奇门开休生三门局势，指出一生贵人所在的方位、出现时机与克应特征
【纳音五行】分析年柱纳音五行的五行共鸣，揭示其最深层的性格特质与天赋本能
【神煞体系】点评天乙贵人、文昌、驿马、桃花、羊刃等神煞的分布及其对命运轨迹的加持与影响
【姓名五格】计算并分析天格、地格、人格、外格、总格的数理五行，评价姓名与八字先天命局的配合度

文风：命理大师口吻，专业古雅有力量感，每段直接切入核心，禁止程序腔。多次自然提及命主姓名"{name}"。
{minor_note}
注意：只输出上述 8 个章节，不要写第二部分的章节，不要写大师寄语，生成完【姓名五格】后直接结束。不要包含任何额外说明或前缀。"""


def _build_oracle_prompt_part2(fd, bazi_str, az, data_dict, part1_text):
    name     = fd.get('name', '命主')
    gender   = fd.get('gender', '男')
    year     = int(fd.get('birth_year', 1990))
    month    = int(fd.get('birth_month', 6))
    day      = int(fd.get('birth_day', 15))
    hour_idx = int(fd.get('birth_hour_idx', 6))

    today    = datetime.date.today()
    age      = today.year - year - (1 if (today.month, today.day) < (month, day) else 0)
    is_minor = age < 18
    minor_note = """
【特别提示：命主尚未成年】
本报告面向未成年命主，写作要求额外注意：
- 全程使用模糊、引导性语言，不得出现「必定」「一定」「肯定」「注定」「必然」「将会」「无疑」等确定性词汇
- 所有判断均以「或许」「可能」「有望」「值得关注」「命理显示」「迹象显示」等模糊表述替代
- 感情婚姻章节改为「人际缘分」，内容聚焦友情、师生缘、家庭关系，不涉及恋爱婚姻
- 语气温和鼓励，突出潜力与可塑性，避免任何负面定论
- 财运章节改写为「学业与成长格局」
""" if is_minor else ''

    ds = az['ds'] or '甲'
    de = az['de']
    useful = az['useful']

    pct = az['pct']
    ds_strong = pct.get(de, 0) >= 0.25

    classic_context = get_classic_excerpt(ds, 'strong' if ds_strong else 'weak')
    
    pillars = az['pillars']
    tg_counts = {}
    for i, (s, _) in enumerate(pillars):
        if s and i != 2:
            tg = ten_god(ds, s)
            tg_counts[tg] = tg_counts.get(tg, 0) + 1
    main_tg = max(tg_counts, key=tg_counts.get) if tg_counts else '正官'
    pattern_name = {
        '食神':'食神格','伤官':'伤官格','正财':'正财格','偏财':'偏财格',
        '正官':'正官格','七杀':'七杀格','正印':'正印格','偏印':'偏印格',
        '比肩':'建禄格','劫财':'羊刃格',
    }.get(main_tg, '普通格局')

    geju_note       = get_geju_note(pattern_name)
    classic_block   = ''
    if classic_context or geju_note:
        parts = [x for x in [classic_context, geju_note] if x]
        classic_block = (
            '\n\n【古籍参考·仅供推演基准，禁止原文照搬入报告】\n'
            + '\n\n'.join(parts)
            + '\n'
        )

    return f"""你是一位精通华夏传统命理的顶级命格分析师，融会四柱推命、紫微斗数、称骨算命、纳音五行、神煞体系，以三命合参为核心推演法则。{classic_block}
承接上文，请继续为命主撰写命格报告的【第二部分：四大核心人生课题与总结】。
前文你已经输出了 8 个核心章节。

【命主数据】
姓名：{name}
日元：{ds}，属{de}，{strength}
格局：{pattern_name}
大运：{dy_str}
流年：{ln_str}

上文内容（供你保持语境连贯）：
{part1_text}

---

请直接输出报告的【第二部分】（包含以下 4 个章节，每章约800字，总字数要求 3000 字以上）：

【大运详细解读】深入剖析各步大运吉凶走向、转换节点与人生黄金期/平稳期/蛰伏期
【流年太岁影响】逐年分析近年流年干支克应、岁运并临与关键节点预判
【财运婚姻事业全维度深析】结合八字与紫微星曜，展开财运格局、婚姻感情、事业成就的终极合参剖析
【大师寄语】作为总结，给予命主人生开运建议、趋吉避凶之道与开运方位指南

文风：命理大师口吻，专业古雅有力量感，每段直接切入核心，禁止程序腔。多次自然提及命主姓名"{name}"。
{minor_note}
注意：只输出上述 4 个章节，生成完【大师寄语】后直接结束。不要包含任何额外说明或前缀。"""


def _build_oracle_prompt(fd, bazi_str, az, data_dict):
    return _build_oracle_prompt_part1(fd, bazi_str, az, data_dict)
