"""
大运流年精确计算模块
使用 sxtwl（寿星万年历）获取精确节气时刻，按传统命理推算大运起运年龄与时间轴。
"""
import datetime
import sxtwl
from bazi_engine import STEMS, BRANCHES, STEM_YIN, ten_god

# sxtwl getJieQiByYear 返回的节气顺序（从冬至起）：
# 0冬至 1小寒 2大寒 3立春 4雨水 5惊蛰 6春分 7清明 8谷雨 9立夏 10小满 11芒种
# 12夏至 13小暑 14大暑 15立秋 16处暑 17白露 18秋分 19寒露 20霜降 21立冬 22小雪 23大雪
# 12个"节"（非气）位于奇数索引
JIE_INDICES = {1, 3, 5, 7, 9, 11, 13, 15, 17, 19, 21, 23}
JIE_NAMES   = {1:'小寒',3:'立春',5:'惊蛰',7:'清明',9:'立夏',11:'芒种',
               13:'小暑',15:'立秋',17:'白露',19:'寒露',21:'立冬',23:'大雪'}

HOUR_MAP = [0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22]  # hour_idx → 代表小时


def _jie_list(year):
    """返回某公历年内所有"节"的 (jqIndex, datetime) 列表，按时间排序"""
    result = []
    try:
        for jq in sxtwl.getJieQiByYear(year):
            if jq.jqIndex in JIE_INDICES:
                t = sxtwl.JD2DD(jq.jd)
                dt = datetime.datetime(int(t.Y), int(t.M), int(t.D),
                                       int(t.h), int(t.m))
                result.append((jq.jqIndex, dt))
    except Exception:
        pass
    result.sort(key=lambda x: x[1])
    return result


def _nearest_jie(birth_dt, is_forward):
    """找距出生最近的节气：顺排取下一个节，逆排取上一个节"""
    year = birth_dt.year
    all_jie = []
    for y in [year - 1, year, year + 1]:
        all_jie.extend(_jie_list(y))
    all_jie.sort(key=lambda x: x[1])

    if is_forward:
        for _, dt in all_jie:
            if dt > birth_dt:
                return dt
    else:
        for _, dt in reversed(all_jie):
            if dt < birth_dt:
                return dt
    return None


def calc_dayun(birth_year, birth_month, birth_day, birth_hour_idx,
               gender, year_stem, month_stem, month_branch, day_stem):
    """
    精确计算大运时间轴。

    参数：
        birth_*      : 出生年月日及时辰索引(0=子...11=亥)
        gender       : '男' or '女'
        year_stem    : 年干（如 '甲'）
        month_stem   : 月干
        month_branch : 月支
        day_stem     : 日干（用于计算十神）

    返回 dict：
        start_age_str  : 起运描述，如 "7岁3个月"
        start_year     : 起运公历年
        start_month    : 起运公历月
        is_forward     : 顺排 True / 逆排 False
        dayun          : list of dict，每步大运信息
        current_idx    : 当前处于第几步大运（0-based），-1表示未起运
    """
    # ── 1. 判断顺逆 ──────────────────────────────────────────────
    y_yin     = STEM_YIN.get(year_stem, 0)   # 0=阳 1=阴
    is_male   = (gender == '男')
    is_forward = (y_yin == 0) == is_male      # 阳男/阴女顺，阴男/阳女逆

    # ── 2. 出生时刻 ──────────────────────────────────────────────
    bh = HOUR_MAP[birth_hour_idx % 12]
    birth_dt = datetime.datetime(birth_year, birth_month, birth_day, bh, 0)

    # ── 3. 找最近"节" ─────────────────────────────────────────────
    jie_dt = _nearest_jie(birth_dt, is_forward)
    if jie_dt is None:
        # 兜底：无法找到节气时给默认值
        jie_dt = birth_dt + datetime.timedelta(days=21)

    # ── 4. 起运年龄 ──────────────────────────────────────────────
    days = abs((jie_dt - birth_dt).total_seconds()) / 86400.0
    start_age_f   = days / 3.0                # 3天=1年
    start_age_yr  = int(start_age_f)
    start_age_mo  = round((start_age_f - start_age_yr) * 12)
    if start_age_mo >= 12:
        start_age_yr += 1
        start_age_mo  = 0

    # ── 5. 起运公历年月 ───────────────────────────────────────────
    run_month = birth_month + start_age_mo
    run_year  = birth_year  + start_age_yr + (run_month - 1) // 12
    run_month = (run_month - 1) % 12 + 1

    # ── 6. 生成大运干支列表（8步）─────────────────────────────────
    si = STEMS.index(month_stem)   if month_stem   in STEMS    else 0
    bi = BRANCHES.index(month_branch) if month_branch in BRANCHES else 0
    d  = 1 if is_forward else -1

    today        = datetime.date.today()
    current_year = today.year
    current_idx  = -1
    dayun_list   = []

    for i in range(8):
        si = (si + d) % 10
        bi = (bi + d) % 12
        gz = STEMS[si] + BRANCHES[bi]

        dy_start = run_year + i * 10
        dy_end   = dy_start + 9
        is_cur   = (dy_start <= current_year <= dy_end)
        if is_cur:
            current_idx = i

        tg_name = ten_god(day_stem, gz[0]) if gz[0] in STEMS else '—'

        dayun_list.append({
            'gz'        : gz,
            'start_year': dy_start,
            'end_year'  : dy_end,
            'is_current': is_cur,
            'years_left': max(0, dy_end - current_year + 1) if is_cur else None,
            'tg'        : tg_name,
        })

    # ── 7. 未起运检查 ─────────────────────────────────────────────
    if run_year > current_year:
        current_idx = -1  # 尚未起运

    age_str = f"{start_age_yr}岁"
    if start_age_mo:
        age_str += f"{start_age_mo}个月"

    return {
        'is_forward'   : is_forward,
        'start_age_str': age_str,
        'start_year'   : run_year,
        'start_month'  : run_month,
        'dayun'        : dayun_list,
        'current_idx'  : current_idx,
    }


def calc_liunian(birth_year, birth_month, birth_day, birth_hour_idx,
                 gender, year_stem, month_stem, month_branch, day_stem,
                 years_range=5):
    """
    返回当前年份前后 years_range 年的流年太岁干支。
    """
    current_year = datetime.date.today().year
    result = []
    for y in range(current_year, current_year + years_range):
        stem_idx   = (y - 4) % 10
        branch_idx = (y - 4) % 12
        gz = STEMS[stem_idx] + BRANCHES[branch_idx]
        result.append({
            'year': y,
            'gz'  : gz,
            'is_current': y == current_year,
        })
    return result
