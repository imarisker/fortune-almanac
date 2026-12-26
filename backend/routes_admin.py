import json, datetime
from flask import Blueprint, request, Response, abort, jsonify, session, redirect, url_for
from database import get_db
from config import ADMIN_SECRET

admin_bp = Blueprint('admin', __name__)

LOGIN_CSS = (
    '*{box-sizing:border-box;margin:0;padding:0}'
    'body{background:#f5f5f5;display:flex;align-items:center;justify-content:center;'
    'min-height:100vh;font-family:-apple-system,system-ui,sans-serif}'
    '.box{background:#fff;border:1px solid #e0e0e0;border-radius:8px;padding:40px;width:320px}'
    'h1{color:#000;font-size:15px;letter-spacing:3px;text-align:center;margin-bottom:32px}'
    'input{width:100%;background:#f8f8f8;border:1px solid #ddd;color:#000;padding:12px 14px;'
    'border-radius:4px;font-size:14px;outline:none;margin-bottom:16px}'
    'input:focus{border-color:#999}'
    'button{width:100%;background:#000;color:#fff;border:none;padding:12px;border-radius:4px;'
    'font-size:14px;font-weight:600;cursor:pointer;letter-spacing:1px}'
    'button:hover{background:#333}'
    '.err{color:#dc2626;font-size:13px;text-align:center;margin-top:12px}'
)

def _auth():
    if not session.get('admin_ok'):
        abort(403)

def _fmt_time(ts):
    if not ts: return '-'
    try: return datetime.datetime.fromtimestamp(int(ts)).strftime('%m-%d %H:%M')
    except: return str(ts)

def _fd(row):
    try: return json.loads(row['form_data'])
    except: return {}

def _escape(s):
    return str(s).replace('&','&amp;').replace('<','&lt;').replace('>','&gt;').replace('"','&quot;')


@admin_bp.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        pw = request.form.get('password', '')
        if pw == ADMIN_SECRET:
            session['admin_ok'] = True
            session.permanent = True
            return redirect('/admin')
        err = '<div class="err">密码错误</div>'
    else:
        err = ''
    html = (
        '<!DOCTYPE html><html lang="zh-CN"><head>'
        '<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>天机所示 · 登录</title>'
        '<style>' + LOGIN_CSS + '</style></head><body>'
        '<div class="box">'
        '<h1>天机所示 · 后台</h1>'
        '<form method="POST">'
        '<input type="password" name="password" placeholder="管理密码" autofocus>'
        '<button type="submit">登录</button>'
        '</form>' + err +
        '</div></body></html>'
    )
    return Response(html, content_type='text/html; charset=utf-8')


@admin_bp.route('/admin/logout')
def admin_logout():
    session.clear()
    return redirect('/admin/login')


@admin_bp.route('/admin')
def admin_index():
    if not session.get('admin_ok'):
        return redirect('/admin/login')
    db = get_db()

    stats = db.execute("""
        SELECT
          COUNT(*) total,
          SUM(paid) paid_cnt,
          SUM(CASE WHEN report_text IS NOT NULL THEN 1 ELSE 0 END) report_cnt,
          SUM(CASE WHEN date(created_at,'unixepoch') = date('now') THEN 1 ELSE 0 END) today
        FROM oracle_orders
    """).fetchone()

    orders = db.execute("""
        SELECT id, order_id, form_data, paid, contact, created_at,
               CASE WHEN report_text IS NOT NULL THEN 1 ELSE 0 END has_report,
               LENGTH(report_text) report_len
        FROM oracle_orders ORDER BY id DESC
    """).fetchall()

    rows = []
    for o in orders:
        fd = _fd(o)
        name   = _escape(fd.get('name', '?'))
        gender = _escape(fd.get('gender', '?'))
        by, bm, bd = fd.get('birth_year','?'), fd.get('birth_month','?'), fd.get('birth_day','?')
        try:    birth = str(int(by)) + '-' + str(int(bm)).zfill(2) + '-' + str(int(bd)).zfill(2)
        except: birth = '-'
        paid_tag = ('<span style="color:#16a34a;font-weight:600">已付</span>'
                    if o['paid'] else '<span style="color:#999">未付</span>')
        rlen = o['report_len'] or 0
        if o['has_report']:
            rpt_tag = '<a href="/admin/report?id=' + str(o['id']) + '" style="color:#000;text-decoration:underline">查看(' + str(rlen // 100) + '百字)</a>'
        else:
            rpt_tag = '<span style="color:#ccc">-</span>'
        contact = _escape(o['contact'] or fd.get('contact', '-'))
        sid = str(o['id'])
        rows.append(
            '<tr data-id="' + sid + '">'
            '<td style="width:36px"><input type="checkbox" class="row-cb" value="' + sid + '"></td>'
            '<td>' + sid + '</td>'
            '<td><b>' + name + '</b> ' + gender + '</td>'
            '<td>' + birth + '</td>'
            '<td>' + contact + '</td>'
            '<td>' + paid_tag + '</td>'
            '<td>' + rpt_tag + '</td>'
            '<td>' + _fmt_time(o['created_at']) + '</td>'
            '</tr>'
        )

    css = (
        '*{box-sizing:border-box;margin:0;padding:0}'
        'body{font-family:-apple-system,system-ui,sans-serif;background:#f5f5f5;color:#111;font-size:14px}'
        '.top{background:#fff;color:#000;border-bottom:1px solid #e0e0e0;padding:16px 24px;display:flex;align-items:center;gap:16px}'
        '.top h1{font-size:16px;font-weight:600;letter-spacing:2px}'
        '.top span{color:#888;font-size:13px}'
        '.top a{color:#666;font-size:12px;margin-left:auto;text-decoration:none;border-bottom:1px solid #ccc}'
        '.stats{display:flex;gap:16px;padding:20px 24px}'
        '.stat{background:#fff;border:1px solid #e5e5e5;border-radius:6px;padding:16px 24px;flex:1;text-align:center}'
        '.stat .n{font-size:32px;font-weight:700;line-height:1}'
        '.stat .l{color:#888;font-size:12px;margin-top:6px}'
        '.content{padding:0 24px 24px}'
        '.toolbar{display:flex;align-items:center;gap:12px;margin-bottom:12px;min-height:32px}'
        '#sel-count{font-size:13px;color:#666}'
        '#del-btn{display:none;background:#dc2626;color:#fff;border:none;border-radius:4px;'
        'padding:7px 18px;font-size:13px;cursor:pointer;font-weight:500}'
        '#del-btn:hover{background:#b91c1c}'
        'table{width:100%;background:#fff;border:1px solid #e5e5e5;border-radius:6px;border-collapse:collapse}'
        'th{background:#f8f8f8;padding:10px 14px;text-align:left;font-size:12px;color:#666;font-weight:500;border-bottom:1px solid #e5e5e5}'
        'td{padding:10px 14px;border-bottom:1px solid #f0f0f0;vertical-align:middle}'
        'tr:last-child td{border-bottom:none}'
        'tr:hover td{background:#fafafa}'
        'tr.selected td{background:#fef2f2}'
        'input[type=checkbox]{width:15px;height:15px;cursor:pointer;accent-color:#dc2626}'
    )

    js = (
        'function updateBar(){'
        'var cbs=document.querySelectorAll(".row-cb:checked");'
        'document.getElementById("sel-count").textContent="已选 "+cbs.length+" 条";'
        'document.getElementById("del-btn").style.display=cbs.length?"inline-block":"none";'
        'document.querySelectorAll("tbody tr").forEach(function(tr){'
        'var cb=tr.querySelector(".row-cb");tr.classList.toggle("selected",cb&&cb.checked);});}'
        'function toggleAll(el){'
        'document.querySelectorAll(".row-cb").forEach(function(cb){cb.checked=el.checked;});updateBar();}'
        'document.querySelectorAll(".row-cb").forEach(function(cb){cb.addEventListener("change",updateBar);});'
        'function batchDelete(){'
        'var ids=Array.from(document.querySelectorAll(".row-cb:checked")).map(function(c){return+c.value;});'
        'if(!ids.length)return;'
        'if(!confirm("确认删除选中的 "+ids.length+" 条记录？此操作不可撤销。"))return;'
        'fetch("/admin/delete",{method:"POST",'
        'headers:{"Content-Type":"application/json"},body:JSON.stringify({ids:ids})})'
        '.then(function(r){return r.json();})'
        '.then(function(d){'
        'if(d.ok){'
        'ids.forEach(function(id){var tr=document.querySelector("tr[data-id=\'"+id+"\']");if(tr)tr.remove();});'
        'document.getElementById("chk-all").checked=false;updateBar();'
        'alert("已删除 "+d.deleted+" 条");location.reload();'
        '}else{alert("删除失败: "+(d.error||"未知错误"));}});}'
    )

    stat_total  = str(stats['total'] or 0)
    stat_paid   = str(stats['paid_cnt'] or 0)
    stat_report = str(stats['report_cnt'] or 0)
    stat_today  = str(stats['today'] or 0)

    html = (
        '<!DOCTYPE html><html lang="zh-CN"><head>'
        '<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>天机所示 \xb7 后台</title>'
        '<style>' + css + '</style></head><body>'
        '<div class="top">'
        '<h1>天机所示 \xb7 管理后台</h1><span>tianji-oracle</span>'
        '<a href="/admin/logout">退出</a>'
        '</div>'
        '<div class="stats">'
        '<div class="stat"><div class="n">' + stat_total + '</div><div class="l">总订单</div></div>'
        '<div class="stat"><div class="n" style="color:#16a34a">' + stat_paid + '</div><div class="l">已付款</div></div>'
        '<div class="stat"><div class="n">' + stat_report + '</div><div class="l">已生成报告</div></div>'
        '<div class="stat"><div class="n">' + stat_today + '</div><div class="l">今日新增</div></div>'
        '</div>'
        '<div class="content">'
        '<div class="toolbar">'
        '<span id="sel-count">已选 0 条</span>'
        '<button id="del-btn" onclick="batchDelete()">删除所选</button>'
        '</div>'
        '<table><thead><tr>'
        '<th><input type="checkbox" id="chk-all" onclick="toggleAll(this)"></th>'
        '<th>ID</th><th>姓名/性别</th><th>出生年月日</th>'
        '<th>联系方式</th><th>付款</th><th>报告</th><th>时间</th>'
        '</tr></thead><tbody>' + ''.join(rows) + '</tbody></table>'
        '</div>'
        '<script>' + js + '</script>'
        '</body></html>'
    )
    return Response(html, content_type='text/html; charset=utf-8')


@admin_bp.route('/admin/delete', methods=['POST'])
def admin_delete():
    _auth()
    data = request.get_json(silent=True) or {}
    ids  = [int(i) for i in data.get('ids', []) if str(i).isdigit()]
    if not ids:
        return jsonify({'ok': False, 'error': 'no valid IDs'})
    db = get_db()
    placeholders = ','.join('?' * len(ids))
    db.execute('DELETE FROM oracle_orders WHERE id IN (' + placeholders + ')', ids)
    db.commit()
    return jsonify({'ok': True, 'deleted': len(ids)})


@admin_bp.route('/admin/report')
def admin_report():
    _auth()
    row_id = request.args.get('id', '')
    db     = get_db()
    row    = db.execute('SELECT form_data, report_text FROM oracle_orders WHERE id=?', (row_id,)).fetchone()
    if not row or not row['report_text']:
        return '无报告', 404
    fd   = json.loads(row['form_data'])
    name = _escape(fd.get('name', '命主'))
    rpt  = (row['report_text']
            .replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')
            .replace('\n','<br>'))
    html = (
        '<!DOCTYPE html><html lang="zh-CN"><head>'
        '<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>' + name + ' \xb7 报告</title>'
        '<style>'
        'body{font-family:serif;max-width:800px;margin:40px auto;padding:0 20px;line-height:1.9;color:#111;font-size:15px}'
        '.back{font-family:sans-serif;font-size:13px;margin-bottom:24px}'
        '.back a{color:#000;text-decoration:none;border-bottom:1px solid #000}'
        'h2{font-size:17px;margin-bottom:16px;padding-bottom:8px;border-bottom:2px solid #000}'
        '</style></head><body>'
        '<div class="back"><a href="/admin">← 返回列表</a></div>'
        '<h2>' + name + ' 的命格报告</h2>'
        '<div>' + rpt + '</div>'
        '</body></html>'
    )
    return Response(html, content_type='text/html; charset=utf-8')
