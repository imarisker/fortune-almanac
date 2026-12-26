import json, time, datetime, secrets, threading, hashlib, re, hmac
from collections import defaultdict
from flask import Blueprint, request, Response, stream_with_context, jsonify

from config import VIP_PHONES, TEST_PHONES, PAY_AMOUNT
from database import get_db

# ── In-memory rate limiter ────────────────────────────────────────────────────
_rl_lock     = threading.Lock()
_ip_hits_min = defaultdict(list)
_ip_hits_hr  = defaultdict(list)

def _rate_ok(ip):
    now = time.time()
    with _rl_lock:
        _ip_hits_min[ip] = [t for t in _ip_hits_min[ip] if now - t < 60]
        _ip_hits_hr[ip]  = [t for t in _ip_hits_hr[ip]  if now - t < 3600]
        # 定期清理空 key 防止内存泄漏
        if not hasattr(_rate_ok, '_gc_counter'):
            _rate_ok._gc_counter = 0
        _rate_ok._gc_counter += 1
        if _rate_ok._gc_counter % 1000 == 0:
            for d in (_ip_hits_min, _ip_hits_hr):
                empty = [k for k, v in d.items() if not v]
                for k in empty:
                    del d[k]
        if len(_ip_hits_min[ip]) >= 30:
            return False, "操作过于频繁，请稍后再试"
        if len(_ip_hits_hr[ip]) >= 20:
            return False, "同一设备提交过于频繁，请稍后再试"
        _ip_hits_min[ip].append(now)
        _ip_hits_hr[ip].append(now)
        return True, ""
from bazi_engine import (STEMS, BRANCHES, STEM_TRAIT, STEM_YIN,
                         SHEN_SHA_GUIREN, WENCHANGSTAR, TAOHUA,
                         ELEM_DIR, ELEM_COLOR, ELEM_ZODIAC, GENERATES,
                         KUIYUE_TABLE, LUCUN_TABLE,
                         CHENGGU_YEAR, CHENGGU_MONTH, CHENGGU_DAY, CHENGGU_HOUR,
                         NAYIN_30,
                         solar_to_bazi, analyze, seed, p, ten_god, gen_dayun_list)
from oracle_engine import _build_oracle_prompt_part1, _build_oracle_prompt_part2, gen_oracle_report
from dayun_calc import calc_dayun, calc_liunian
from name_fortune import analyze_name
from ai_service import _call_sf_stream
from payment import _calc_amount, _create_payment, _epay_sign, _wechat_pay_url
from email_service import _send_resend_email

oracle_bp = Blueprint('oracle', __name__)

def _token_ok(row, supplied):
    expected = (row['access_token'] if row and 'access_token' in row.keys() else '') or ''
    return bool(expected and supplied and hmac.compare_digest(expected, str(supplied)))

def _order_token(data=None):
    data = data or {}
    return data.get('access_token') or request.headers.get('X-Order-Token') or request.args.get('access_token') or ''

def _private_order(order_id, data=None):
    row = get_db().execute("SELECT * FROM oracle_orders WHERE order_id=?", (order_id,)).fetchone()
    return row if row and _token_ok(row, _order_token(data)) else None

def _private_payload(row, **extra):
    out = {'order_id': row['order_id'], 'access_token': row['access_token'], 'share_token': row['share_token']}
    out.update(extra)
    return out


@oracle_bp.route("/api/oracle/query-report", methods=["POST"])
def oracle_query_report():
    data    = request.get_json(silent=True) or {}
    ip = request.headers.get('X-Real-IP') or request.remote_addr
    ok, msg = _rate_ok(ip)
    if not ok:
        return jsonify({"error": msg}), 429
    name    = data.get("name", "").strip()
    year    = data.get("birth_year", "")
    month   = data.get("birth_month", "")
    day     = data.get("birth_day", "")
    gender  = data.get("gender", "男")
    hour_idx= data.get("birth_hour_idx", 0)
    
    if not name or not year or not month or not day:
        return jsonify({"error": "请输入完整的查询信息"}), 400

    from bazi_engine import solar_to_bazi
    try:
        _bazi = solar_to_bazi(int(year), int(month), int(day), int(hour_idx))
        order_id = 'TJ-' + hashlib.md5(f"{name}|{gender}|{_bazi}".encode()).hexdigest()[:8].upper()
    except Exception:
        return jsonify({"error": "生辰数据无效"}), 400

    db = get_db()
    row = db.execute("SELECT order_id, paid, access_token, share_token FROM oracle_orders WHERE order_id=?", (order_id,)).fetchone()

    if row:
        if row["paid"]:
            return jsonify(_private_payload(row, found=True, paid=True))
        else:
            return jsonify(_private_payload(row, found=True, paid=False, error="该订单尚未支付"))

    return jsonify({"found": False, "error": "未找到匹配的已支付订单，请核对姓名和生辰是否与付款时完全一致"})





@oracle_bp.route("/api/oracle/send-email", methods=["POST"])
def oracle_send_email():
    data     = request.get_json(silent=True) or {}
    order_id = data.get("order_id", "")
    to_email = data.get("email", "").strip()
    if not order_id or not to_email or '@' not in to_email:
        return jsonify({"error": "参数错误"}), 400
    row = _private_order(order_id, data)
    if not row or not row["paid"] or not row["report_text"]:
        return jsonify({"error": "报告不存在或未完成"}), 404
    fd   = json.loads(row["form_data"])
    name = fd.get("name", "命主")
    result = _send_resend_email(to_email, name, row["report_text"])
    if result.get("error"):
        return jsonify({"error": result["error"]}), 500
    return jsonify({"ok": True})


@oracle_bp.route("/api/oracle/order", methods=["POST"])
def oracle_order():
    fd = request.get_json(silent=True) or {}
    if not (fd.get('name') or '').strip() or not fd.get('birth_year'):
        return jsonify({"error": "请填写完整信息"}), 400

    # 蜜罐检测：机器人会填隐藏字段
    if fd.get('_hp'):
        return jsonify({"error": "请填写完整信息"}), 400

    # 时间戳验证：页面必须打开至少3秒
    load_ts = fd.get('_ts', 0)
    if not isinstance(load_ts, (int, float)) or (time.time() - load_ts) < 3:
        return jsonify({"error": "请稍候再试"}), 429

    # 频率限制 (仅按 IP)
    ip = request.headers.get('X-Real-IP') or request.remote_addr
    ok, msg = _rate_ok(ip)
    if not ok:
        return jsonify({"error": msg}), 429

    try:
        by = int(fd['birth_year']); bm = int(fd['birth_month']); bd = int(fd['birth_day'])
        today = datetime.date.today()
        if not (1900 <= by <= today.year): raise ValueError
        if not (1 <= bm <= 12): raise ValueError
        if not (1 <= bd <= 31): raise ValueError
        if datetime.date(by, bm, min(bd, 28)) > today: raise ValueError
    except Exception:
        return jsonify({"error": "出生日期无效"}), 400

    contact  = ''
    is_vip   = 0
    is_test  = False
    db = get_db()

    amount = _calc_amount(fd)
    fd['_amount'] = amount
    _bazi_for_id = solar_to_bazi(
        int(fd.get('birth_year', 1990)), int(fd.get('birth_month', 1)),
        int(fd.get('birth_day', 1)),    int(fd.get('birth_hour_idx', 0))
    )
    _name_for_id   = fd.get('name', '').strip()
    _gender_for_id = fd.get('gender', '男')
    
    order_id = 'TJ-' + hashlib.md5(f"{_name_for_id}|{_gender_for_id}|{_bazi_for_id}".encode()).hexdigest()[:8].upper()

    # 以姓名+八字为唯一标识查找已有订单
    dup = db.execute("SELECT * FROM oracle_orders WHERE order_id=?", (order_id,)).fetchone()

    if dup:
        if is_test:
            # 测试账号每次清空结果重新推演
            db.execute(
                "UPDATE oracle_orders SET report_text=NULL, paid=1, contact=?, form_data=? WHERE order_id=?",
                (contact, json.dumps(fd, ensure_ascii=False), order_id)
            )
            db.commit()
            return jsonify(_private_payload(dup, amount=amount, status="pending", vip=True))
        # VIP 用户重复订单但未支付：自动标记为已支付
        if is_vip and not dup["paid"]:
            db.execute("UPDATE oracle_orders SET paid=1, contact=?, form_data=? WHERE order_id=?",
                       (contact, json.dumps(fd, ensure_ascii=False), order_id))
            db.commit()
            return jsonify(_private_payload(dup, amount=amount,
                            status="complete" if dup["report_text"] else "pending", vip=True))
        old_fd2 = {}
        try: old_fd2 = json.loads(dup["form_data"])
        except Exception: pass
        status = "complete" if dup["report_text"] else ("paid" if dup["paid"] else "pending")
        return jsonify(_private_payload(dup, amount=old_fd2.get('_amount', amount),
                        status=status, vip=bool(is_vip), existing=True))

    access_token = secrets.token_urlsafe(32)
    share_token = secrets.token_urlsafe(24)
    db.execute(
        "INSERT INTO oracle_orders (order_id, form_data, contact, paid, access_token, share_token) VALUES (?,?,?,?,?,?)",
        (order_id, json.dumps(fd, ensure_ascii=False), contact, is_vip, access_token, share_token)
    )
    db.commit()
    row = db.execute("SELECT * FROM oracle_orders WHERE order_id=?", (order_id,)).fetchone()
    return jsonify(_private_payload(row, amount=amount, status="pending", vip=bool(is_vip)))


@oracle_bp.route("/api/oracle/pay", methods=["POST"])
def oracle_pay():
    data     = request.get_json(silent=True) or {}
    order_id = data.get("order_id", "")
    if not order_id:
        return jsonify({"error": "缺少订单号"}), 400
    row = _private_order(order_id, data)
    if not row:
        return jsonify({"error": "订单不存在"}), 404
    if row["paid"]:
        return jsonify({"error": "已支付", "paid": True})
    fd     = json.loads(row["form_data"])
    name   = fd.get('name', '命主')
    amount = fd.get('_amount', PAY_AMOUNT)
    title = f'天机所示·命格详解·{name}'
    pay_result = _create_payment(order_id, title, amount, row['access_token'])
    payurl     = pay_result.get('payurl', '') or pay_result.get('qrcode', '')
    is_wechat  = 'MicroMessenger' in request.headers.get('User-Agent', '')
    # 恢复微信自动跳转，但在前端使用 target="_blank" 避免当前页面被关闭
    if is_wechat and payurl:
        return jsonify({'wechat_redirect': payurl})
    return jsonify({
        "qr_code":  payurl,
        "pay_code": pay_result.get("code", 0),
        "pay_msg":  pay_result.get("msg", ""),
    })


@oracle_bp.route("/api/oracle/generate", methods=["POST"])
def oracle_generate():
    data     = request.get_json(silent=True) or {}
    order_id = data.get("order_id", "")
    if not order_id:
        return jsonify({"error": "缺少订单号"}), 400

    db  = get_db()
    row = _private_order(order_id, data)
    if not row:
        return jsonify({"error": "订单不存在"}), 404

    if not row["paid"] and row["contact"] not in VIP_PHONES:
        return jsonify({"error": "请先完成支付"}), 403

    cached = row["report_text"] if row["report_text"] else ""
    generate_status = 0
    try:
        generate_status = int(row["generate_status"])
    except:
        pass

    if cached and generate_status == 2:
        def stream_cached():
            yield "data: " + json.dumps({"cached": True}, ensure_ascii=False) + "\n\n"
            for seg in cached.splitlines(keepends=True):
                if seg:
                    yield "data: " + json.dumps({"text": seg}, ensure_ascii=False) + "\n\n"
                    time.sleep(0.02)
            yield "data: [DONE]\n\n"
        return Response(stream_with_context(stream_cached()),
                        mimetype="text/event-stream",
                        headers={"Cache-Control":"no-cache","X-Accel-Buffering":"no"})

    if generate_status == 1 and not cached:
        def stream_wait():
            yield "data: " + json.dumps({"text": "您的专属天机正在量子演算中，已完成部分排盘...\n"}, ensure_ascii=False) + "\n\n"
            for _ in range(60):
                time.sleep(2)
                db_check = get_db()
                row_check = db_check.execute("SELECT generate_status, report_text FROM oracle_orders WHERE order_id=?", (order_id,)).fetchone()
                if row_check and row_check["generate_status"] == 2 and row_check["report_text"]:
                    yield "data: " + json.dumps({"text": "\n演算完成，正在载入最终报告...\n\n"}, ensure_ascii=False) + "\n\n"
                    for seg in row_check["report_text"].splitlines(keepends=True):
                        if seg:
                            yield "data: " + json.dumps({"text": seg}, ensure_ascii=False) + "\n\n"
                            time.sleep(0.01)
                    break
                elif row_check and row_check["generate_status"] == -1:
                    yield "data: " + json.dumps({"text": "\n后台生成异常，请点击「重新生成」。\n"}, ensure_ascii=False) + "\n\n"
                    break
                else:
                    yield "data: " + json.dumps({"text": " ☯ "}, ensure_ascii=False) + "\n\n"
            yield "data: [DONE]\n\n"
        return Response(stream_with_context(stream_wait()),
                        mimetype="text/event-stream",
                        headers={"Cache-Control":"no-cache","X-Accel-Buffering":"no"})

    fd = json.loads(row["form_data"])
    fd["order_id"] = order_id
    year     = int(fd.get('birth_year', 1990))
    month    = int(fd.get('birth_month', 6))
    day      = int(fd.get('birth_day', 15))
    hour_idx = int(fd.get('birth_hour_idx', 6))
    gender   = fd.get('gender', '男')

    try:
        bazi_str = solar_to_bazi(year, month, day, hour_idx)
        az       = analyze(bazi_str)
        _yst = az['pillars'][0][0] or '甲'
        _mst = az['pillars'][1][0] or '甲'
        _mbr = az['pillars'][1][1] or '子'
        _dst = az['ds'] or '甲'
        _dy_gen = calc_dayun(year, month, day, hour_idx, gender, _yst, _mst, _mbr, _dst)

        from bazi_engine import get_lunar_date
        lm, ld, lys, lyz = get_lunar_date(year, month, day)

        data_dict = {
            'gender':          gender,
            'lunar_month':     lm,
            'lunar_day':       ld,
            'lunar_year_stem': lys,
            'lunar_year_zhi':  lyz,
            'hour_zhi':        BRANCHES[hour_idx % 12],
            '_dayun':          _dy_gen,
        }
        prompt1 = _build_oracle_prompt_part1(fd, bazi_str, az, data_dict)
    except Exception:
        prompt1 = None

    def generate():
        full_text = ''
        ai_ok = False
        db2 = get_db()
        db2.execute("UPDATE oracle_orders SET generate_status = 1 WHERE order_id=?", (order_id,))
        db2.commit()

        if prompt1 is not None:
            for attempt in range(2):
                if ai_ok:
                    break
                try:
                    part1_buf = ''
                    for chunk in _call_sf_stream(prompt1):
                        part1_buf += chunk
                        yield "data: " + json.dumps({"text": chunk}, ensure_ascii=False) + "\n\n"
                        
                    yield "data: " + json.dumps({"text": "\n\n"}, ensure_ascii=False) + "\n\n"
                    
                    prompt2 = _build_oracle_prompt_part2(fd, bazi_str, az, data_dict, part1_buf)
                    part2_buf = ''
                    for chunk in _call_sf_stream(prompt2):
                        part2_buf += chunk
                        yield "data: " + json.dumps({"text": chunk}, ensure_ascii=False) + "\n\n"

                    full_text = part1_buf + "\n\n" + part2_buf
                    ai_ok = True
                except Exception:
                    full_text = ''
                    ai_ok = False
                    if attempt == 0:
                        time.sleep(2)
                        yield "data: " + json.dumps({"text": "\n\n"}, ensure_ascii=False) + "\n\n"

        if not ai_ok:
            notice = "《温馨提示》\n当前 AI 推演服务繁忙，系统已自动切换至算法引擎为您生成报告。\n如需重新生成 AI 版本，请点击页面上方的「重新生成」按钮。\n\n"
            try:
                fallback = gen_oracle_report(fd)
            except Exception:
                fallback = '报告生成异常，请联系客服并提供天机编号。'
            full_text = notice + fallback
            for seg in full_text.splitlines(keepends=True):
                if seg:
                    yield "data: " + json.dumps({"text": seg}, ensure_ascii=False) + "\n\n"
                    time.sleep(0.02)
                    
        total_chars = len(full_text.replace('\n', '').replace(' ', '')) if (ai_ok and full_text) else 0
        is_complete = ai_ok and '大师寄语' in full_text and total_chars >= 8000
        
        if ai_ok and not is_complete:
            short_reason = "内容偏短" if '大师寄语' in full_text else "内容被截断"
            notice = f"\n\n⚠ 本次推演因{short_reason}（已生成{total_chars}字），为保证报告质量暂未存档。点击「重新生成」可获取完整版万字报告。"
            full_text += notice
            yield "data: " + json.dumps({"text": notice}, ensure_ascii=False) + "\n\n"

        if full_text and (is_complete or not ai_ok):
            try:
                db3 = get_db()
                row3 = db3.execute("SELECT contact, paid FROM oracle_orders WHERE order_id=?", (order_id,)).fetchone()
                is_test = row3 and row3["contact"] in TEST_PHONES
                is_vip_now = row3 and row3["contact"] in VIP_PHONES
                actually_paid = row3 and (row3["paid"] or is_vip_now)
                if not is_test and (is_complete or actually_paid):
                    db3.execute("UPDATE oracle_orders SET report_text=?, generate_status=2 WHERE order_id=?", (full_text, order_id))
                    db3.commit()
                else:
                    db3.execute("UPDATE oracle_orders SET generate_status=-1 WHERE order_id=?", (order_id,))
                    db3.commit()
            except Exception:
                pass
        else:
            try:
                db3 = get_db()
                db3.execute("UPDATE oracle_orders SET generate_status=-1 WHERE order_id=?", (order_id,))
                db3.commit()
            except Exception:
                pass
                
        yield "data: [DONE]\n\n"

    return Response(stream_with_context(generate()),
                    mimetype="text/event-stream",
                    headers={"Cache-Control":"no-cache","X-Accel-Buffering":"no"})

@oracle_bp.route("/api/oracle/regenerate", methods=["POST"])
def oracle_regenerate():
    data     = request.get_json(silent=True) or {}
    order_id = data.get("order_id", "")
    if not order_id:
        return jsonify({"error": "缺少订单号"}), 400
    db  = get_db()
    row = _private_order(order_id, data)
    if not row or not row["paid"]:
        return jsonify({"error": "订单不存在或未付款"}), 404
    db.execute("UPDATE oracle_orders SET report_text=NULL WHERE order_id=?", (order_id,))
    db.commit()
    return jsonify({"ok": True})


@oracle_bp.route("/api/oracle/preview", methods=["POST"])
def oracle_preview():
    data     = request.get_json(silent=True) or {}
    order_id = data.get("order_id", "")
    if not order_id:
        return jsonify({"error": "缺少订单号"}), 400

    row = _private_order(order_id, data)
    if not row:
        return jsonify({"error": "订单不存在"}), 404

    fd       = json.loads(row["form_data"])
    name     = fd.get('name', '命主')
    gender   = fd.get('gender', '男')
    year     = int(fd.get('birth_year', 1990))
    month    = int(fd.get('birth_month', 6))
    day      = int(fd.get('birth_day', 15))
    hour_idx = int(fd.get('birth_hour_idx', 6))

    bazi_str = solar_to_bazi(year, month, day, hour_idx)
    az       = analyze(bazi_str)
    sd       = seed(bazi_str, 'preview')
    ds       = az['ds'] or '甲'
    de       = az['de']
    dom, weak, useful = az['dom'], az['weak'], az['useful']
    strength  = '身强' if az['pct'].get(de, 0) >= 0.25 else '身弱'
    trait_name, _ = STEM_TRAIT.get(ds, ('', ''))

    hour_names   = ['子','丑','寅','卯','辰','巳','午','未','申','酉','戌','亥']
    hour_display = hour_names[hour_idx % 12] + '时'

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
    }.get(main_tg, '中正格')

    all_b = [b for _, b in pillars if b]
    sha_hooks = []
    if any(b in SHEN_SHA_GUIREN.get(ds, []) for b in all_b):
        sha_hooks.append(('天乙贵人入命', '一生逢凶化吉，贵人相助的时机与领域', '你的贵人从哪个方向来、什么时候出现'))
    if WENCHANGSTAR.get(ds) in all_b:
        sha_hooks.append(('文昌星临命', '学业与智识层面有先天加持，但存在一处隐性消耗', '文昌的完整影响与激活方法'))
    first_b = pillars[0][1] if pillars[0][1] else '子'
    if TAOHUA.get(first_b) in all_b:
        sha_hooks.append(('桃花入命', '感情线比同龄人更为复杂，存在一个关键转折点', '桃花的正负影响与感情走势详解'))
    if not sha_hooks:
        sha_hooks.append(('命局清净', '五行较为均衡，但日元与时柱之间存在一处值得关注的冲克', '此冲克对你人生哪个阶段影响最大'))

    hook = sha_hooks[sd % len(sha_hooks)]

    y_stem_p = pillars[0][0] if pillars[0][0] else '甲'
    m_stem_p = pillars[1][0] if pillars[1][0] else '甲'
    m_bran_p = pillars[1][1] if pillars[1][1] else '子'
    dy_data  = calc_dayun(year, month, day, hour_idx, gender,
                          y_stem_p, m_stem_p, m_bran_p, ds)
    dayun_list_calc = dy_data['dayun']
    dy_idx   = dy_data['current_idx']
    dy_now   = dayun_list_calc[dy_idx]['gz']   if dy_idx >= 0 else (dayun_list_calc[0]['gz'] if dayun_list_calc else '甲子')
    dy_next_item = dayun_list_calc[min(dy_idx+1, len(dayun_list_calc)-1)] if dayun_list_calc else None
    dy_next  = dy_next_item['gz']         if dy_next_item else '甲子'
    dy_next_year = dy_next_item['start_year'] if dy_next_item else year + 10
    liunian_data = calc_liunian(year, month, day, hour_idx, gender,
                                y_stem_p, m_stem_p, m_bran_p, ds)

    base_score = 58 + (sd % 28)
    score_str  = f"{base_score}分"
    grade      = '上乘' if base_score >= 78 else ('中上' if base_score >= 68 else '中正')

    cai_tg = ['正财','偏财']
    has_cai = any(ten_god(ds, s) in cai_tg for s, _ in pillars if s)
    cai_hint = '财星入命，具备生财之象' if has_cai else '命局无财星，财运另有玄机'
    cai_shadow = '但财星受克，存在一个漏财的结构性隐患' if has_cai else '，需借助特定格局方可破局，顺势而为可逐步化解'

    # ── 日元文言起句 ──
    _DS_WY = {
        '甲':('参天乔木','木气刚阳，生发条达'),
        '乙':('委柔藤木','木性阴柔，随势曲伸'),
        '丙':('赫赫烈日','火势猛烈，光明磊落'),
        '丁':('炉中柔火','火德温润，内秀外和'),
        '戊':('巍巍大岳','土德固重，中正持衡'),
        '己':('肥田沃土','土性阴湿，滋育万物'),
        '庚':('秋金刚锐','金气肃杀，刚断明决'),
        '辛':('珠玉温润','金质清秀，光洁自持'),
        '壬':('天河奔涌','水势浩瀚，变化无穷'),
        '癸':('春露微濛','水性至阴，柔中有韧'),
    }
    _PAT_WY = {
        '正官格':'官星当令，秉性端方，',
        '七杀格':'七杀入格，威猛赫赫，',
        '食神格':'食神显秀，福禄绵绵，',
        '伤官格':'伤官吐秀，才华灵动，',
        '正财格':'正财透干，诚信积财，',
        '偏财格':'偏财当令，疏财好义，',
        '正印格':'正印护身，学识渊博，',
        '偏印格':'偏印入命，机变通达，',
        '建禄格':'月建临禄，日元自旺，',
        '羊刃格':'阳刃锋锐，气骨刚猛，',
    }
    _DOM_WY = {'木':'木气条畅，','火':'火性炎上，','土':'土德敦厚，','金':'金气肃杀，','水':'水势流动，'}
    _USE_WY = {'木':'东方木气为援','火':'南方火势为助','土':'中宫土德承接','金':'西方金气相生','水':'北方水势相济'}
    _ROOT_WY = {
        '正官':'年柱官星透出，出身端正，祖荫庇护；',
        '七杀':'年柱七杀当头，祖业多变，自立方显本色；',
        '正印':'年柱印绶临年，学识根深，长辈荫庇；',
        '偏印':'年柱枭神居年，幼年早慧，机变自开；',
        '正财':'年柱正财入根，家境务实，祖上薄有积蓄；',
        '偏财':'年柱偏财透干，广结人缘，祖业流动性强；',
        '食神':'年柱食神当位，先天禀赋厚实，幼年多福；',
        '伤官':'年柱伤官临年，天赋异禀，少年多才而性烈；',
        '比肩':'年柱比肩当头，少年有志，竞争意识早生；',
        '劫财':'年柱劫财居年，幼年磨砺，历练成坚；',
    }
    _DY_WY = {
        '甲':'甲木生发','乙':'乙木滋荣','丙':'丙火光明','丁':'丁火温煦',
        '戊':'戊土固守','己':'己土蓄藏','庚':'庚金刚断','辛':'辛金清秀',
        '壬':'壬水奔流','癸':'癸水润泽',
    }

    ds_name, ds_trait  = _DS_WY.get(ds, (f'{ds}元', '命格中正'))
    pat_wen  = _PAT_WY.get(pattern_name, '命局中正，')
    dom_wen  = _DOM_WY.get(dom, '')
    str_wen  = ('日元有力，财官可受，宜泄宜克' if strength == '身强'
                else '日元失势，印比为援，宜生宜助')
    use_wen  = _USE_WY.get(useful, f'{useful}为用')
    y_tg     = ten_god(ds, pillars[0][0]) if pillars[0][0] else ''
    root_wen = _ROOT_WY.get(y_tg, '年根清正')
    dy_now_wen  = _DY_WY.get(dy_now[0]  if dy_now  else '', dy_now  or '当前大运')
    dy_next_wen = _DY_WY.get(dy_next[0] if dy_next else '', dy_next or '下一大运')
    _CUR_RUN    = ['宜积极进取，乘势而为','宜守成蓄势，不可轻动','财运有气，当顺势而行','须防暗耗，居安思危']

    # ── 紫微斗数 ──────────────────────────────────────────────────────────────
    y_stem = pillars[0][0] if pillars[0][0] else '甲'
    kui_bi, yue_bi = KUIYUE_TABLE.get(y_stem, (1, 7))
    lu_bi = LUCUN_TABLE.get(y_stem, 2)
    kui_branch = BRANCHES[kui_bi]
    yue_branch = BRANCHES[yue_bi]
    lu_branch  = BRANCHES[lu_bi]
    _LU_DIR = {
        '子':'北方', '丑':'东北', '寅':'东方', '卯':'东方', '辰':'东南',
        '巳':'南方', '午':'南方', '未':'西南', '申':'西方', '酉':'西方',
        '戌':'西北', '亥':'北方',
    }
    lu_dir = _LU_DIR.get(lu_branch, '中宫')

    # ── 称骨算命 ──────────────────────────────────────────────────────────────
    cg_year_zhi = pillars[0][1] if pillars[0][1] else '子'
    cg_hour_zhi = BRANCHES[hour_idx % 12]
    cg_w_year   = CHENGGU_YEAR.get(cg_year_zhi, 16)
    cg_w_month  = CHENGGU_MONTH[min(month, 12)]
    cg_w_day    = CHENGGU_DAY[min(day, 30)]
    cg_w_hour   = CHENGGU_HOUR.get(cg_hour_zhi, 13)
    cg_total    = cg_w_year + cg_w_month + cg_w_day + cg_w_hour
    cg_liang    = cg_total // 10
    cg_qian     = cg_total % 10
    _CG_GRADE   = [(60,'天赋异禀，气场强旺，福禄自来'),
                   (50,'先天禀赋丰厚，贵人多助'),
                   (40,'命格中正，勤能补拙，后天可期'),
                   (30,'早年略有磨砺，积德可转运'),
                   (0, '先天基薄，德行积累可改命')]
    cg_grade_str = next(g for lo, g in sorted(_CG_GRADE, reverse=True) if cg_total >= lo)

    # ── 纳音五行 ──────────────────────────────────────────────────────────────
    _NAYIN_NAMES_30 = [
        '海中金','炉中火','大林木','路旁土','剑锋金','山头火',
        '涧下水','城头土','白蜡金','杨柳木','泉中水','屋上土',
        '霹雳火','松柏木','长流水','沙中金','山下火','平地木',
        '壁上土','金箔金','覆灯火','天河水','大驿土','钗钏金',
        '桑柘木','大溪水','沙中土','天上火','石榴木','大海水',
    ]
    _NAYIN_ELEM_30 = [
        '金','火','木','土','金','火','水','土','金','木',
        '水','土','火','木','水','金','火','木','土','金',
        '火','水','土','金','木','水','土','火','木','水',
    ]
    d_stem   = pillars[2][0] if pillars[2][0] else '甲'
    d_branch = pillars[2][1] if pillars[2][1] else '子'
    nayin_name = '海中金'; nayin_elem = '金'
    if d_stem in STEMS and d_branch in BRANCHES:
        d_si = STEMS.index(d_stem); d_bi = BRANCHES.index(d_branch)
        if d_si % 2 == d_bi % 2:
            k = ((d_si - d_bi) // 2) % 6
            jz_idx = d_si + 10 * k
            ny_i = jz_idx // 2
            nayin_name = _NAYIN_NAMES_30[ny_i % 30]
            nayin_elem = _NAYIN_ELEM_30[ny_i % 30]
    _NY_REL = {
        ('木','木'):'同气相聚，木性倍旺',  ('木','火'):'日元生纳音，吐秀之象',
        ('木','土'):'纳音受制，略有消耗',  ('木','金'):'金克木，纳音为官',
        ('木','水'):'水生木，纳音护身',    ('火','木'):'木生火，纳音护身',
        ('火','火'):'同气叠旺，炎上之势',  ('火','土'):'火生土，泄秀之象',
        ('火','金'):'火克金，纳音受压',    ('火','水'):'水克火，纳音为官',
        ('土','木'):'木克土，纳音受制',    ('土','火'):'火生土，纳音得护',
        ('土','土'):'同气固守，厚重之象',  ('土','金'):'土生金，吐秀流通',
        ('土','水'):'土克水，纳音制财',    ('金','木'):'金克木，纳音为官',
        ('金','火'):'火克金，纳音受压',    ('金','土'):'土生金，纳音得护',
        ('金','金'):'同气叠聚，金性愈强',  ('金','水'):'金生水，吐秀之象',
        ('水','木'):'水生木，纳音吐秀',    ('水','火'):'水克火，纳音制官',
        ('水','土'):'土克水，纳音受制',    ('水','金'):'金生水，纳音得护',
        ('水','水'):'同气相合，水势浩荡',
    }
    ny_rel = _NY_REL.get((de, nayin_elem), f'{de}与{nayin_elem}音交织')

    # ── 奇门遁甲 ──────────────────────────────────────────────────────────────
    _QIMEN_DIR = {'木':'东方震宫','火':'南方离宫','土':'中宫坤艮','金':'西方兑宫','水':'北方坎宫'}
    _QIMEN_ACT = {'木':'开拓进取，顺势出击','火':'展示才华，广结贵人',
                  '土':'稳守中道，厚积薄发','金':'果断决断，收割成果','水':'韬光养晦，蓄势而发'}
    _QIMEN_AVD = {'木':'固守保守','火':'急于求成','土':'轻举妄动','金':'犹豫不决','水':'贸然出击'}
    qimen_dir = _QIMEN_DIR.get(useful, f'{useful}方')
    qimen_act = _QIMEN_ACT.get(useful, '顺势而为')
    qimen_avd = _QIMEN_AVD.get(useful, '逆势妄动')

    # ── 神煞体系 ──────────────────────────────────────────────────────────────
    _SHA_CLASSICAL = {
        '天乙贵人入命': '天乙贵人入命，阴阳两界皆有护持，遇险必有转机，逢难必有贵人相助',
        '文昌星临命':   '文昌星临命垣，笔墨有灵，才智超群，学业与事业皆有先天加持',
        '桃花入命':     '桃花入命局，情缘深厚，异性缘重，感情线较同龄人更为复杂多变',
        '命局清净':     '命局五行相对均衡，无明显神煞偏颇，然日时之间另藏一处隐冲之象',
    }
    sha_classical = _SHA_CLASSICAL.get(hook[0], f'{hook[0]}，{hook[1]}')
    _SHA_AREA = {'天乙贵人入命':'贵人缘与危机转化','文昌星临命':'学业与才华发挥',
                 '桃花入命':'感情与婚姻走势','命局清净':'日时冲克的人生影响'}
    sha_area = _SHA_AREA.get(hook[0], '命局运势')

    # ── 六维文言文 section 文本 ────────────────────────────────────────────────
    sec_sizhu = (
        f'{ds}日元，{ds_name}之质，{pattern_name}入格，命局{grade}。\n'
        f'{pat_wen}{dom_wen}{str_wen}。\n'
        f'{root_wen}，{use_wen}为用，顺天应时，格局可大可小，关键在时机把握。'
    )
    sec_ziwei = (
        f'{y_stem}年生人，天魁临{kui_branch}宫，天钺守{yue_branch}宫，贵人星垣清晰。\n'
        f'禄存居{lu_branch}，{lu_dir}为命主财禄汇聚之所，贵气自此而来。\n'
        f'综合紫微斗数十二宫推演，命主当前{p(["贵人缘较旺，逢事多有贵人相助","财帛宫星气旺盛，财运渐入佳境","事业宫顺遂，进取之机已现","感情宫有波动，需用心经营感情"], sd, 2)}，把握当下宫位运势。'
    )
    sec_chenggu = (
        f'袁天罡称骨法推算，命主骨重{cg_liang}两{cg_qian}钱——{cg_grade_str}。\n'
        f'四柱骨重：年{cg_w_year}钱 · 月{cg_w_month}钱 · 日{cg_w_day}钱 · 时{cg_w_hour}钱，合计{cg_total}钱。\n'
        f'称骨{cg_total}钱，命主先天禀赋{cg_grade_str.split("，")[0]}，骨重格局宽广，后天积德勤勉可进一步拓展命局上限。'
    )
    sec_qimen = (
        f'命主用神归{useful}，奇门推算贵人方位在{qimen_dir}，此宫为吉气汇聚之处。\n'
        f'当前大运时段宜{qimen_act}，忌{qimen_avd}，顺时而动方可事半功倍。\n'
        f'综合奇门推演，命主当前{p(["宜主动出击，把握机遇窗口","宜蓄势待发，静候时机成熟","宜广结贵人，借势而行","宜稳守阵地，防止无谓破耗"], sd, 3)}，{qimen_dir}方位尤为关键。'
    )
    sec_nayin = (
        f'日柱纳音属{nayin_name}（{nayin_elem}），与日元{de}性——{ny_rel}。\n'
        f'纳音五行为命主五行维度的二次修正，揭示表象之下的隐性能量格局。\n'
        f'纳音五行与日元{de}性{ny_rel}，命主外在行事风格与内在性情之间存在微妙落差，知此可更准确地认知自身优劣。'
    )
    sec_shensha = (
        f'{sha_classical}。\n'
        f'此象对{sha_area}影响深远，命局神煞分布显示：{hook[1]}。\n'
        f'神煞体系综合显示：命主{p(["此生逢凶化吉之机多于常人","贵人护持力强，危难时刻尤为明显","命局神煞吉凶相抵，关键在个人选择","隐性神煞暗护命主，平时难以察觉"], sd, 4)}。'
    )

    # ── 姓名学五格剖象 ────────────────────────────────────────────────────────
    _name_res = analyze_name(name, ds, useful, strength)
    _wuge = _name_res.get('wuge') or {}
    if _wuge:
        _ren_wx = _wuge['人格五行']
        _useful_match = _name_res.get('useful_match', False)
        _match_hint = '与用神相辅' if _useful_match else '与用神异气，宜以行运弥补'
        # text结构: "五格数理...。\n三才配置...。\n关系描述。"
        _parts = [p.strip() for p in _name_res['text'].split('。') if p.strip()]
        _sancai_line = _parts[1] if len(_parts) > 1 else ''
        _rel_line    = _parts[2] if len(_parts) > 2 else ''
        sec_xingming = (
            f'{name}，五格数理：天{_wuge["天格"]}({_wuge["天格五行"]}) 人{_wuge["人格"]}({_wuge["人格五行"]}) '
            f'地{_wuge["地格"]}({_wuge["地格五行"]}) 外{_wuge["外格"]}({_wuge["外格五行"]}) 总{_wuge["总格"]}({_wuge["总格五行"]})。\n'
            f'{_sancai_line}。\n'
            f'人格五行{_ren_wx}{_match_hint}，姓名对命主整体运势的加持或消耗，可结合以上七维推演综合研判。'
        )
    else:
        sec_xingming = (
            f'姓名玄机深藏五格之中，天格主根基，人格主运势，地格主晚年，外格主社交，总格主全局。\n'
            f'姓名五格数理为命格之外衣，与八字五行相辅相成，命主可结合以上七维推演综合审视姓名对运势的影响。'
        )

    # ── 白话总结 ──────────────────────────────────────────────────────────────
    _STR_SUMMARY = {
        '身强': f'日元气旺，{de}性充盈，财官皆可承受，具备主动创造财富的先天格局',
        '身弱': f'日元偏弱，{de}性需补，一旦逢得贵人印比扶持，爆发力与韧性极强',
    }
    _TEASERS = [
        f'三命合参显示，命中存在一处关于{p(["财运转折","感情机缘","事业峰值","健康隐患"], sd, 3)}的关键节点',
        f'六维推演结论指向：你的{p(["贵人方位","财禄走势","感情运势","事业格局"], sd, 5)}在未来三年内将出现一次重要变化',
        f'命格中藏有一处{p(["隐性优势","潜在风险","人生机遇","命运转折"], sd, 7)}，表象不显但对整体走向影响深远',
    ]
    str_summary = _STR_SUMMARY.get(strength, f'命格{grade}，具备稳健发展的先天基础')
    teaser = p(_TEASERS, sd, 9)
    cur_run_desc = p(_CUR_RUN, sd, 7)

    # ── 财运批断 ─────────────────────────────────────────────────────────────
    _CAI_LINES = {
        True: [
            f'财星入命，{pattern_name}格局之下具备主动生财之象，{de}性充足时财路较为顺畅',
            f'命局财星有根，守财能力{p(["较强，宜积累勿轻易挥霍","尚可，需防冲动消费破财","偏弱，财来财去，流动性强"], sd, 5)}',
        ],
        False: [
            f'命局财星不显，以偏财为主，{p(["机遇性收入多于固定收入","善借势生财，正财需后天积累","财运起伏较大，需以德养财"], sd, 5)}',
            f'无财星入命并非无财，而是{p(["需特定大运触发财库","依赖贵人引路方能打开财路","以才华技能换取财富为宜"], sd, 3)}',
        ],
    }
    cai_batch = p(_CAI_LINES[has_cai], sd, 11)

    # ── 感情批断 ─────────────────────────────────────────────────────────────
    _QIN_LINES = [
        f'感情线{p(["较为顺畅，姻缘缘分较早显现","起伏有致，需经磨合方能稳定","略有延迟，但一旦确定则较为稳固","复杂多变，桃花运重但需辨别真情"], sd, 13)}',
        f'{p(["配偶缘多来自事业圈或贵人引荐","姻缘节点多现于大运转换期","感情宜主动出击，等待缘分效果有限","感情需多加经营，防止因忙碌疏远伴侣"], sd, 7)}',
    ]
    qin_batch = p(_QIN_LINES, sd, 9)

    # ── 事业批断 ─────────────────────────────────────────────────────────────
    _YE_MAP = {
        '食神格': f'食神格局利于餐饮、艺术、服务类行业，才华型事业发展更顺',
        '伤官格': f'伤官格局才华横溢，适合创意、技术、自由职业，需防与上级产生冲突',
        '正财格': f'正财格局适合稳健型事业，金融、贸易、实体经营均有发展空间',
        '偏财格': f'偏财格局适合流通型事业，销售、投资、商贸机遇丰富，善于把握风口',
        '正官格': f'正官格局适合体制内或大型机构，循规蹈矩反而仕途顺遂',
        '七杀格': f'七杀格局魄力强悍，适合竞争激烈的行业，军政商均可一展身手',
        '正印格': f'正印格局适合学术、教育、文化领域，以知识和口碑立足',
        '偏印格': f'偏印格局思维独特，适合研究、玄学、创业等非主流路径',
        '建禄格': f'建禄格局自力更生，适合独立创业或专业技能型工作',
        '羊刃格': f'羊刃格局锋芒毕露，适合法律、军事、外科、竞技等需要果断决策的领域',
    }
    ye_batch = _YE_MAP.get(pattern_name, f'{pattern_name}之命，事业宜顺势而为，勿强求')

    # ── 健康提示 ─────────────────────────────────────────────────────────────
    _HEALTH_MAP = {
        '木': f'木主肝胆，命主需注意肝胆系统及筋骨保养，{p(["忌过度劳累压抑情绪","忌饮食油腻损伤肝脏","宜多活动筋骨，舒缓肝气"], sd, 5)}',
        '火': f'火主心脏血管，命主需关注心血管健康，{p(["忌情绪激动伤心","忌过度劳心耗神","宜保持心态平和，午时小憩"], sd, 5)}',
        '土': f'土主脾胃，命主需注意消化系统，{p(["忌饮食不规律损伤脾胃","忌思虑过重郁结脾土","宜饮食清淡，作息规律"], sd, 5)}',
        '金': f'金主肺与大肠，命主需关注呼吸系统，{p(["忌悲忧过度伤肺","忌寒凉刺激损伤肺气","宜多做有氧运动，强化肺活量"], sd, 5)}',
        '水': f'水主肾与膀胱，命主需注意肾气保养，{p(["忌过度耗费精力伤肾","忌长期处于寒湿环境","宜作息规律，早睡以养肾气"], sd, 5)}',
    }
    health_batch = _HEALTH_MAP.get(de, f'命主五行以{de}为主，注意对应脏腑的日常保养')

    # ── 开运建议 ─────────────────────────────────────────────────────────────
    _KAIYUN_MAP = {
        '木': ['东方或东南方为吉位，办公居住宜选此方向', '绿色、青色为命主吉色，可多加运用', '春季为命主旺季，重要决策宜在春季推进'],
        '火': ['南方为吉位，光线充足的环境有助运势', '红色、橙色为命主吉色', '夏季运势偏旺，宜把握夏季关键机遇'],
        '土': ['中宫或西南方为吉位，地气稳固之处宜居', '黄色、米色为命主吉色', '季末往往是命主运势节点，宜留意变化'],
        '金': ['西方或西北方为吉位', '白色、金色为命主吉色', '秋季金气旺盛，命主精力与运势均处高峰'],
        '水': ['北方为吉位，靠近水源的环境有助运势', '黑色、深蓝色为命主吉色', '冬季肾水旺盛，适合深度谋划与积累'],
    }
    kaiyun = _KAIYUN_MAP.get(useful, ['顺应自然节律行事', '积德行善可改善命格', '把握大运转折时机'])

    summary = (
        f'命主{name}，八字{bazi_str}，{strength}之格，{pattern_name}，命局{grade}。\n'
        f'{str_summary}。\n\n'
        f'【财运】{cai_batch}。\n\n'
        f'【感情】{qin_batch}。\n\n'
        f'【事业】{ye_batch}。\n\n'
        f'【健康】{health_batch}。\n\n'
        f'【大运】当前行{dy_now_wen}之局，{cur_run_desc}。{dy_next_year}年后入{dy_next_wen}运，命局将迎来新一轮调整，宜提前布局。\n\n'
        f'【开运】{kaiyun[sd % len(kaiyun)]}；{kaiyun[(sd+1) % len(kaiyun)]}。\n\n'
        f'七大命理体系合参至此，命主命格脉络已基本呈现。命理知天命，行动改人事，愿命主顺势而为，把握人生关键节点。'
    )

    # ── 每节关键词标签 ────────────────────────────────────────────────────────
    tags_sizhu    = [pattern_name, strength, '财星' + ('入命' if has_cai else '未现')]
    tags_ziwei    = [f'天魁·{kui_branch}', f'禄存·{lu_branch}', '命宫主星待批']
    tags_chenggu  = [f'骨重{cg_liang}两{cg_qian}钱', cg_grade_str.split('，')[0], '命诗断语锁藏']
    tags_qimen    = [f'用神·{useful}', qimen_dir.replace('宫','').replace('方',''), '吉时窗口待断']
    tags_nayin    = [nayin_name, f'{de}×{nayin_elem}', ny_rel.split('，')[0]]
    tags_shensha  = [hook[0], sha_area, f'{dy_next_year}年神煞同步']
    _wuge_ren     = _wuge.get('人格五行', '未知') if _wuge else '未知'
    tags_xingming = [f'人格·{_wuge_ren}', '三才配置待解', '五格命格互参']

    # ── 年份钩子 ──────────────────────────────────────────────────────────────
    _evt = p(['财运暗动', '感情转折', '贵人出现', '事业拐点'], sd, 11)
    year_hook = (
        f'◆ {dy_next_year} 年——命局将进入{dy_next_wen}之运，此为命主人生下一个关键转折窗口。' + chr(10) +
        f'◆ 命局中存在一处{_evt}之象，此象在{dy_next_year}年前后尤为明显，命主宜早作准备。'
    )

    return jsonify({
        "ok": True,
        "name": name,
        "bazi": bazi_str,
        "year_hook": year_hook,
        "sections": [
            {"icon": "☰", "title": "四柱推命", "text": sec_sizhu, "tags": tags_sizhu},
            {"icon": "☲", "title": "紫微斗数", "text": sec_ziwei, "tags": tags_ziwei},
            {"icon": "☵", "title": "称骨算命", "text": sec_chenggu, "tags": tags_chenggu},
            {"icon": "☶", "title": "奇门遁甲", "text": sec_qimen, "tags": tags_qimen},
            {"icon": "☴", "title": "纳音五行", "text": sec_nayin, "tags": tags_nayin},
            {"icon": "☷", "title": "神煞体系", "text": sec_shensha, "tags": tags_shensha},
            {"icon": "☳", "title": "姓名玄机", "text": sec_xingming, "tags": tags_xingming},
        ],
        "summary": summary,
        "dayun": {
            "start_age": dy_data['start_age_str'],
            "start_year": dy_data['start_year'],
            "start_month": dy_data['start_month'],
            "is_forward": dy_data['is_forward'],
            "list": dayun_list_calc,
        },
        "liunian": liunian_data,
    })


@oracle_bp.route("/api/oracle/webhook", methods=["POST", "GET"])
def oracle_webhook():
    params = dict(request.form) if request.method == 'POST' else dict(request.args)
    params = {k: (v[0] if isinstance(v, list) else v) for k, v in params.items()}

    order_id     = params.get('out_trade_no', '')
    trade_no     = params.get('trade_no', '')
    trade_status = params.get('trade_status', '')
    money_recv   = params.get('money', '')
    sign_recv    = params.get('sign', '')

    sign_calc = _epay_sign(params)
    if sign_recv != sign_calc:
        return 'sign error', 400

    if trade_status != 'TRADE_SUCCESS':
        return 'success'

    if order_id:
        # 验证实际付款金额与订单金额一致
        row = get_db().execute(
            "SELECT form_data FROM oracle_orders WHERE order_id=?", (order_id,)
        ).fetchone()
        if row:
            try:
                fd = json.loads(row['form_data'])
                expected = fd.get('_amount', PAY_AMOUNT)
                if money_recv and abs(float(money_recv) - float(expected)) > 0.01:
                    return 'amount mismatch', 400
            except (ValueError, TypeError):
                pass
        try:
            db = get_db()
            db.execute(
                "UPDATE oracle_orders SET paid=1, pay_ref=? WHERE order_id=?",
                (trade_no, order_id)
            )
            db.commit()
        except Exception:
            return 'db error', 500

    return 'success'


@oracle_bp.route("/api/oracle/status/<order_id>", methods=["GET"])
def oracle_status(order_id):
    row = _private_order(order_id)
    if not row:
        return jsonify({"error": "not found"}), 404
    try:
        fd = json.loads(row["form_data"])
        name = fd.get("name", "命主")
    except Exception:
        name = "命主"
    return jsonify(_private_payload(row, paid=bool(row["paid"]), name=name))


@oracle_bp.route("/api/admin/oracle/orders", methods=["GET"])
def oracle_orders_list():
    from routes_misc import check_admin
    if not check_admin(request): return jsonify({"error":"forbidden"}), 403
    rows = get_db().execute(
        "SELECT order_id, contact, paid, pay_ref, created_at FROM oracle_orders ORDER BY created_at DESC LIMIT 100"
    ).fetchall()
    return jsonify({"orders": [dict(r) for r in rows]})


@oracle_bp.route("/api/admin/oracle/mark-paid", methods=["POST"])
def oracle_mark_paid():
    from routes_misc import check_admin
    if not check_admin(request): return jsonify({"error":"forbidden"}), 403
    d = request.get_json(silent=True) or {}
    db = get_db()
    db.execute("UPDATE oracle_orders SET paid=1 WHERE order_id=?", (d.get("order_id",""),))
    db.commit()
    return jsonify({"status": "ok"})


@oracle_bp.route('/s/<order_id>/<share_token>')
def share_page(order_id, share_token):
    db  = get_db()
    row = db.execute('SELECT form_data, COALESCE(report_text,\"\") AS report_text, share_token FROM oracle_orders WHERE order_id=?', (order_id,)).fetchone()
    if not row or not row['share_token'] or not hmac.compare_digest(row['share_token'], share_token):
        from flask import redirect
        return redirect('/')
    if not row['report_text']:
        from flask import redirect
        return redirect('/')
    fd       = json.loads(row['form_data'])
    name     = fd.get('name', '命主')
    year     = int(fd.get('birth_year',  1990))
    month    = int(fd.get('birth_month', 6))
    day      = int(fd.get('birth_day',   15))
    hour_idx = int(fd.get('birth_hour_idx', 6))
    gender   = fd.get('gender', '男')

    bazi_str = solar_to_bazi(year, month, day, hour_idx)
    az       = analyze(bazi_str)
    sd       = seed(bazi_str, 'share')
    ds       = az['ds'] or '甲'
    de       = az['de']
    pillars  = az['pillars']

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
    }.get(main_tg, '中正格')
    strength = '身强' if az['pct'].get(de, 0) >= 0.25 else '身弱'

    y_stem_p = pillars[0][0] if pillars[0][0] else '甲'
    m_stem_p = pillars[1][0] if pillars[1][0] else '甲'
    m_bran_p = pillars[1][1] if pillars[1][1] else '子'
    dy_data      = calc_dayun(year, month, day, hour_idx, gender, y_stem_p, m_stem_p, m_bran_p, ds)
    dayun_list   = dy_data['dayun']
    dy_idx       = dy_data['current_idx']
    dy_next_item = dayun_list[min(dy_idx+1, len(dayun_list)-1)] if dayun_list else None
    dy_next_year = dy_next_item['start_year'] if dy_next_item else year + 10

    cai_tg  = ['正财','偏财']
    has_cai = any(ten_god(ds, s) in cai_tg for s, _ in pillars if s)
    hooks = [
        '财星' + ('入命，生财之象已现' if has_cai else '待引，财路另有玄机'),
        str(dy_next_year) + '年前后，命局将迎来关键转折',
        '命局中藏有一处常人难以察觉的隐性优势',
    ]
    hook1 = hooks[sd % 3]
    hook2 = hooks[(sd + 1) % 3]

    def esc(s):
        return str(s).replace('&','&amp;').replace('<','&lt;').replace('>','&gt;').replace('"','&quot;')

    ne = esc(name); pe = esc(pattern_name)
    h1 = esc(hook1); h2 = esc(hook2)

    og_title = esc(name + '已完成命格推演，诚邀你一同测算天机')
    og_desc  = esc('七大命理体系合参，' + pattern_name + '·' + strength + '，' + str(dy_next_year) + '年命局将有重大变局——你的天机如何？')
    og_image = 'https://example.com/og-cover.png'
    og_url   = 'https://example.com/s/' + order_id + '/' + share_token

    og_metas = (
        '<meta property="og:title" content="' + og_title + '">\n'
        '<meta property="og:description" content="' + og_desc + '">\n'
        '<meta property="og:image" content="' + og_image + '">\n'
        '<meta property="og:url" content="' + og_url + '">\n'
    )
    html = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1">
<title>""" + ne + """ · 天机所示</title>
""" + og_metas + """
<meta property="og:type" content="website">
<style>
*{box-sizing:border-box;margin:0;padding:0}
html,body{min-height:100%;background:#f5f4f0;font-family:'STSong','宋体','SimSun',Georgia,serif;color:#111}
.wrap{min-height:100vh;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:32px 20px}
.card{background:#fff;border-radius:10px;width:100%;max-width:380px;overflow:hidden;box-shadow:0 2px 20px rgba(0,0,0,.1)}
.ctop{background:#000;padding:18px 24px 14px;text-align:center}
.brand{color:#888;font-size:10px;letter-spacing:4px;font-family:sans-serif;margin-bottom:6px}
.tri{color:#555;font-size:16px;letter-spacing:6px}
.cbody{padding:28px 24px 20px}
.inv{font-size:12px;color:#999;letter-spacing:2px;margin-bottom:12px;font-family:sans-serif}
.uname{font-size:30px;letter-spacing:5px;color:#000;margin-bottom:4px}
.done{font-size:12px;color:#999;letter-spacing:2px;font-family:sans-serif;margin-bottom:22px}
.divl{border:none;border-top:1px solid #eee;margin-bottom:18px}
.badges{display:flex;gap:8px;margin-bottom:16px}
.b1{background:#000;color:#fff;font-size:11px;letter-spacing:2px;padding:4px 12px;border-radius:2px;font-family:sans-serif}
.b2{border:1px solid #000;color:#000;font-size:11px;letter-spacing:2px;padding:3px 10px;border-radius:2px;font-family:sans-serif}
.hitem{font-size:13px;color:#555;line-height:2;padding-left:14px;position:relative}
.hitem+.hitem{margin-top:4px}
.hitem::before{content:'◆';position:absolute;left:0;color:#ccc;font-size:9px;top:7px}
.cfoot{background:#f8f8f8;border-top:1px solid #eee;padding:20px 24px}
.ftxt{font-size:12px;color:#aaa;text-align:center;letter-spacing:1px;margin-bottom:14px;font-family:sans-serif}
.cta{display:block;width:100%;background:#000;color:#fff;text-align:center;padding:15px;font-size:15px;letter-spacing:3px;border-radius:4px;text-decoration:none;font-family:sans-serif}
.cta:active{opacity:.8}
.hint{text-align:center;font-size:10px;color:#ccc;margin-top:10px;letter-spacing:1px;font-family:sans-serif}
</style>
</head>
<body>
<div class="wrap">
  <div class="card">
    <div class="ctop">
      <div class="brand">天机所示 · TIANJI ORACLE</div>
      <div class="tri">☰ ☱ ☲ ☳ ☴ ☵ ☶ ☷</div>
    </div>
    <div class="cbody">
      <div class="inv">诚邀你一同测算天机</div>
      <div class="uname">""" + ne + """</div>
      <div class="done">已完成七维命格推演</div>
      <hr class="divl">
      <div class="badges">
        <span class="b1">""" + pe + """</span>
        <span class="b2">""" + esc(strength) + """</span>
      </div>
      <div class="hitem">""" + h1 + """</div>
      <div class="hitem">""" + h2 + """</div>
    </div>
    <div class="cfoot">
      <div class="ftxt">你的命格，天机尚未揭晓</div>
      <a class="cta" href="https://example.com/">测算我的天机命格</a>
      <div class="hint">example.com · 七大命理体系合参</div>
    </div>
  </div>
</div>
</body>
</html>"""
    return Response(html, content_type='text/html; charset=utf-8')
