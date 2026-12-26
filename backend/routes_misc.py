import json, os, re, secrets, time, datetime, threading
from collections import defaultdict
from flask import Blueprint, request, Response, stream_with_context, jsonify

from database import get_db, auth_user
from bazi_engine import analyze, seed, GEN_MAP, SERVICE_CREDITS

misc_bp = Blueprint('misc', __name__)


def check_admin(req):
    from config import ADMIN_SECRET
    d      = req.get_json(silent=True) or {}
    user   = req.headers.get("X-Admin-User") or d.get("admin_user") or ""
    secret = req.headers.get("X-Admin")      or d.get("secret")     or ""
    return (user   == os.environ.get("ADMIN_USER", "tianji") and
            secret == ADMIN_SECRET)


def _user_dict(u):
    return {
        'id': u['id'], 'phone': u['phone'], 'nickname': u['nickname'] or '',
        'bazi_year': u['bazi_year'], 'bazi_month': u['bazi_month'],
        'bazi_day': u['bazi_day'], 'bazi_hour': u['bazi_hour'],
        'year': u['bazi_year'], 'month': u['bazi_month'],
        'day': u['bazi_day'], 'hour': u['bazi_hour'],
        'credits': u['credits']
    }


# ── Login rate limiter ────────────────────────────────────────────────────────
_login_rl_lock = threading.Lock()
_login_attempts = defaultdict(list)  # ip → [unix_ts, ...]  window=300s max=10


@misc_bp.route("/api/login", methods=["POST"])
def login():
    d        = request.get_json(silent=True) or {}
    phone    = (d.get("phone") or "").strip()
    birthday = (d.get("birthday") or "").strip()
    if not phone or not birthday:
        return jsonify({"error": "请填写手机号和生日"}), 400
    if not re.match(r'^1[3-9]\d{9}$', phone):
        return jsonify({"error": "请输入正确的11位手机号"}), 400

    # 生日格式校验
    try:
        datetime.datetime.strptime(birthday, "%Y-%m-%d")
    except ValueError:
        return jsonify({"error": "生日格式不正确，请使用YYYY-MM-DD格式"}), 400

    # IP 限流：每 5 分钟最多 10 次登录
    ip = request.headers.get('X-Real-IP') or request.remote_addr
    now = time.time()
    with _login_rl_lock:
        _login_attempts[ip] = [t for t in _login_attempts[ip] if now - t < 300]
        if len(_login_attempts[ip]) >= 10:
            return jsonify({"error": "操作频繁，请稍后再试"}), 429
        _login_attempts[ip].append(now)

    db   = get_db()
    user = db.execute("SELECT * FROM users WHERE phone=?", (phone,)).fetchone()
    if user:
        if user["birthday"] != birthday:
            return jsonify({"error": "生日验证失败"}), 401
    else:
        db.execute("INSERT INTO users (phone,birthday) VALUES (?,?)", (phone, birthday))
        db.commit()
        user = db.execute("SELECT * FROM users WHERE phone=?", (phone,)).fetchone()
    tok = secrets.token_hex(20)
    db.execute("INSERT INTO tokens (token,user_id,expires) VALUES (?,?,?)",
               (tok, user["id"], int(time.time()) + 86400*30))
    db.commit()
    return jsonify({"token": tok, "user": _user_dict(user)})


@misc_bp.route("/api/user", methods=["GET"])
def get_user():
    user = auth_user(request.headers.get("X-Token"))
    if not user: return jsonify({"error":"未登录"}), 401
    return jsonify({"user": _user_dict(user)})


@misc_bp.route("/api/user/bazi", methods=["POST"])
def save_bazi():
    user = auth_user(request.headers.get("X-Token"))
    if not user: return jsonify({"error":"未登录"}), 401
    d = request.get_json(silent=True) or {}
    db = get_db()
    db.execute("UPDATE users SET bazi_year=?,bazi_month=?,bazi_day=?,bazi_hour=?,nickname=? WHERE id=?",
               (d.get("year"),d.get("month"),d.get("day"),d.get("hour",-1),d.get("nickname",""),user["id"]))
    db.commit()
    user = db.execute("SELECT * FROM users WHERE id=?", (user["id"],)).fetchone()
    return jsonify({"user": _user_dict(user)})


@misc_bp.route("/api/history", methods=["GET"])
def get_history():
    user = auth_user(request.headers.get("X-Token"))
    if not user: return jsonify({"error":"未登录"}), 401
    rows = get_db().execute(
        "SELECT * FROM history WHERE user_id=? ORDER BY created_at DESC LIMIT 50",
        (user["id"],)
    ).fetchall()
    return jsonify({"history": [dict(r) for r in rows]})


@misc_bp.route("/api/reading", methods=["POST"])
def reading():
    data    = request.get_json(silent=True) or {}
    service = data.get("service", "mahjong")
    user    = auth_user(request.headers.get("X-Token"))
    cost    = SERVICE_CREDITS.get(service, 1)

    if user and user["credits"] < cost:
        return jsonify({"error": "积分不足，请充值"}), 402

    # 先扣积分，计算失败则退还（保证一致性）
    if user:
        db = get_db()
        db.execute("UPDATE users SET credits=credits-? WHERE id=?", (cost, user["id"]))
        db.commit()

    bazi_str = data.get("bazi", "")
    try:
        az       = analyze(bazi_str)
        sd       = seed(bazi_str, service)
        gen      = GEN_MAP.get(service, GEN_MAP['mahjong'])
        text     = gen(data, az, sd)
    except Exception as e:
        if user:
            db = get_db()
            db.execute("UPDATE users SET credits=credits+? WHERE id=?", (cost, user["id"]))
            db.commit()
        return jsonify({"error": f"推演计算失败: {str(e)}"}), 500

    def generate():
        for seg in text.splitlines(keepends=True):
            if seg:
                yield "data: " + json.dumps({"text": seg}, ensure_ascii=False) + "\n\n"
                time.sleep(0.04)
        if user:
            try:
                db = get_db()
                db.execute("INSERT INTO history (user_id,service,summary) VALUES (?,?,?)",
                           (user["id"], service, text[:100]))
                db.commit()
            except Exception:
                pass
        yield "data: [DONE]\n\n"

    return Response(stream_with_context(generate()),
                    mimetype="text/event-stream",
                    headers={"Cache-Control":"no-cache","X-Accel-Buffering":"no"})


@misc_bp.route("/api/admin/stats", methods=["GET"])
def admin_stats():
    if not check_admin(request): return jsonify({"error":"forbidden"}), 403
    db = get_db()
    return jsonify({
        "total_users":     db.execute("SELECT COUNT(*) FROM users").fetchone()[0],
        "total_readings":  db.execute("SELECT COUNT(*) FROM history").fetchone()[0],
        "today_new_users": db.execute("SELECT COUNT(*) FROM users WHERE created_at>strftime('%s','now','-1 day')").fetchone()[0],
        "today_readings":  db.execute("SELECT COUNT(*) FROM history WHERE created_at>strftime('%s','now','-1 day')").fetchone()[0],
        "by_service": [{"service":r[0],"count":r[1]} for r in
                       db.execute("SELECT service,COUNT(*) FROM history GROUP BY service ORDER BY 2 DESC").fetchall()],
    })


@misc_bp.route("/api/admin/users", methods=["GET"])
def admin_users():
    if not check_admin(request): return jsonify({"error":"forbidden"}), 403
    db   = get_db()
    page = int(request.args.get("page", 1))
    per  = int(request.args.get("per", 20))
    q    = request.args.get("q", "")
    off  = (page-1)*per
    if q:
        rows  = db.execute("SELECT u.*,(SELECT COUNT(*) FROM history h WHERE h.user_id=u.id) as readings FROM users u WHERE u.phone LIKE ? ORDER BY u.id DESC LIMIT ? OFFSET ?", (f"%{q}%",per,off)).fetchall()
        total = db.execute("SELECT COUNT(*) FROM users WHERE phone LIKE ?", (f"%{q}%",)).fetchone()[0]
    else:
        rows  = db.execute("SELECT u.*,(SELECT COUNT(*) FROM history h WHERE h.user_id=u.id) as readings FROM users u ORDER BY u.id DESC LIMIT ? OFFSET ?", (per,off)).fetchall()
        total = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    return jsonify({"total":total,"users":[{"id":r["id"],"phone":r["phone"],"nickname":r["nickname"] or "","credits":r["credits"],"readings":r["readings"],"created_at":r["created_at"]} for r in rows]})


@misc_bp.route("/api/admin/topup", methods=["POST"])
def topup():
    if not check_admin(request): return jsonify({"error":"forbidden"}), 403
    d  = request.get_json(silent=True) or {}
    db = get_db()
    db.execute("UPDATE users SET credits=credits+? WHERE phone=?",
               (int(d.get("credits",10)), d.get("phone")))
    db.commit()
    user = db.execute("SELECT * FROM users WHERE phone=?", (d.get("phone"),)).fetchone()
    return jsonify({"credits": user["credits"] if user else 0})


@misc_bp.route("/health")
def health():
    return {"status":"ok","engine":"rule-based"}
