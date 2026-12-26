import hashlib, json, datetime, urllib.request, urllib.parse
from config import PAY_PID, PAY_KEY, PAY_BASE, PAY_TYPE, SITE_URL, PAY_AMOUNT, PAY_AMOUNT_MINOR


def _calc_amount(fd):
    """根据生日判断是否未成年，返回应付金额"""
    try:
        by = int(fd.get('birth_year', 1990))
        bm = int(fd.get('birth_month', 1))
        bd = int(fd.get('birth_day', 1))
        today = datetime.date.today()
        age   = today.year - by - (1 if (today.month, today.day) < (bm, bd) else 0)
        return PAY_AMOUNT_MINOR if age < 18 else PAY_AMOUNT
    except Exception:
        return PAY_AMOUNT


def _epay_sign(params):
    """易支付签名：字母排序后MD5(k=v&...+密钥)"""
    filtered = sorted(
        (k, v) for k, v in params.items()
        if k not in ('sign', 'sign_type') and str(v) != ''
    )
    raw = '&'.join(f'{k}={v}' for k, v in filtered) + PAY_KEY
    return hashlib.md5(raw.encode('utf-8')).hexdigest()


def _create_payment(order_id, name, amount, access_token=''):
    """调支付FM mapi.php创建微信订单，返回qr_code图片URL"""

    params = {
        'pid':          PAY_PID,
        'type':         PAY_TYPE,
        'out_trade_no': order_id,
        'notify_url':   SITE_URL + '/api/oracle/webhook',
        'return_url':   SITE_URL + '/?resume=' + urllib.parse.quote(order_id) + '&access=' + urllib.parse.quote(access_token),
        'name':         name,
        'money':        f'{amount:.2f}',
    }
    params['sign']      = _epay_sign(params)
    params['sign_type'] = 'MD5'
    url  = PAY_BASE + '/mapi.php'
    data = urllib.parse.urlencode(params).encode('utf-8')
    req  = urllib.request.Request(url, data=data, method='POST',
                                  headers={'Content-Type': 'application/x-www-form-urlencoded'})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode('utf-8'))
    except Exception as e:
        return {"code": 0, "msg": str(e)}


def _wechat_pay_url(order_id, name, amount, access_token=''):
    params = {
        'pid':          PAY_PID,
        'type':         PAY_TYPE,
        'out_trade_no': order_id,
        'notify_url':   SITE_URL + '/api/oracle/webhook',
        'return_url':   SITE_URL + '/?resume=' + urllib.parse.quote(order_id) + '&access=' + urllib.parse.quote(access_token),
        'name':         name,
        'money':        f'{amount:.2f}',
    }
    params['sign']      = _epay_sign(params)
    params['sign_type'] = 'MD5'
    # submit.php 在 PAY_BASE 上级目录
    base = PAY_BASE.rstrip('/').rsplit('/api', 1)[0]
    return base + '/submit.php?' + urllib.parse.urlencode(params)
