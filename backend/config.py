import os, secrets

DB_PATH = os.path.join(os.path.dirname(__file__), "users.db")

# 支付配置 —— 必须在 .env 中设置，不允许源码硬编码
PAY_PID   = os.environ.get('PAY_PID',  '')
PAY_KEY   = os.environ.get('PAY_KEY',  '')
PAY_BASE  = os.environ.get('PAY_BASE', '')
PAY_TYPE  = 'wxpay'
SITE_URL  = os.environ.get('SITE_URL', 'http://127.0.0.1:5003')
PAY_AMOUNT       = 99
PAY_AMOUNT_MINOR = 999

VIP_PHONES  = set(filter(None, os.environ.get('VIP_PHONES',  '').split(',')))
TEST_PHONES = set(filter(None, os.environ.get('TEST_PHONES', 'test001,test002').split(',')))

RESEND_API_KEY = os.environ.get('RESEND_API_KEY', '')
RESEND_FROM    = os.environ.get('RESEND_FROM',    'noreply@example.com')

SF_API_KEY = os.environ.get('SF_API_KEY', '')
SF_MODEL   = os.environ.get('SF_MODEL',   'Qwen/Qwen3.5-397B-A17B')
SF_URL     = os.environ.get('SF_URL',     'https://api.siliconflow.cn/v1/chat/completions')

# Admin / Session 安全 —— 无 .env 时自动生成随机值，杜绝空密码
ADMIN_TOKEN  = os.environ.get("ADMIN_TOKEN",  secrets.token_hex(32))
ADMIN_SECRET = os.environ.get("ADMIN_SECRET", secrets.token_hex(32))
SECRET_KEY   = os.environ.get('SECRET_KEY',   secrets.token_hex(32))

CF_TURNSTILE_SECRET = os.environ.get('CF_TURNSTILE_SECRET', '')
