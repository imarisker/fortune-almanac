import json, urllib.request
from config import SF_API_KEY, SF_MODEL, SF_URL


def _call_sf_stream(prompt):
    """调用大模型，流式yield文本chunk，失败抛异常"""
    payload_dict = {
        'model':           SF_MODEL,
        'messages':        [{'role': 'user', 'content': prompt}],
        'stream':          True,
        'temperature':     0.75,
    }
    if 'deepseek' in SF_URL or 'deepseek' in SF_MODEL:
        payload_dict['max_tokens'] = 8192
    else:
        payload_dict['max_tokens'] = 32768
        payload_dict['enable_thinking'] = False

    payload = json.dumps(payload_dict, ensure_ascii=False).encode('utf-8')
    req = urllib.request.Request(SF_URL, data=payload, method='POST', headers={
        'Content-Type':  'application/json',
        'Authorization': f'Bearer {SF_API_KEY}',
    })
    with urllib.request.urlopen(req, timeout=360) as resp:
        buf = b''
        while True:
            chunk = resp.read(512)
            if not chunk:
                break
            buf += chunk
            while b'\n' in buf:
                line, buf = buf.split(b'\n', 1)
                line = line.decode('utf-8', errors='ignore').strip()
                if not line.startswith('data:'):
                    continue
                raw = line[5:].strip()
                if raw == '[DONE]':
                    return
                try:
                    d    = json.loads(raw)
                    text = d['choices'][0]['delta'].get('content', '')
                    if text:
                        yield text
                except Exception:
                    pass
