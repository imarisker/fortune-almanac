import json, re, urllib.request, urllib.error
from config import RESEND_API_KEY, RESEND_FROM


def _format_report_html(name, report_text):
    """将纯文本报告转换为美观的 HTML 邮件正文"""
    def esc(s):
        return s.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')

    lines = report_text.split('\n')
    html_parts = []
    for line in lines:
        line = line.rstrip()
        if not line:
            html_parts.append('<div style="height:8px"></div>')
            continue
        # 【章节标题】
        m = re.match(r'^【(.+?)】(.*)$', line)
        if m:
            title = esc(m.group(1))
            rest  = esc(m.group(2).strip())
            html_parts.append(
                f'<h2 style="font-size:17px;font-weight:700;color:#111;margin:32px 0 10px;'
                f'padding-bottom:6px;border-bottom:2px solid #000;letter-spacing:2px">'
                f'【{title}】</h2>'
            )
            if rest:
                html_parts.append(f'<p style="margin:0 0 10px;line-height:1.9">{rest}</p>')
            continue
        # ▸ 小标题行
        if line.startswith('▸') or line.startswith('•') or line.startswith('·'):
            html_parts.append(
                f'<p style="margin:12px 0 4px;font-weight:600;color:#333;line-height:1.8">'
                f'{esc(line)}</p>'
            )
            continue
        # 普通段落
        html_parts.append(f'<p style="margin:0 0 10px;line-height:1.9">{esc(line)}</p>')

    return '\n'.join(html_parts)


def _generate_pdf_b64(name, report_text):
    import io, base64
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    try:
        pdfmetrics.registerFont(TTFont('SimHei', '/opt/fortune_almanac/fonts/SimHei.ttf'))
    except:
        pass # If font fails, it might fallback or crash, but we rely on it being there

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
    
    styles = getSampleStyleSheet()
    styleN = ParagraphStyle(
        'Normal_SimHei',
        parent=styles['Normal'],
        fontName='SimHei',
        fontSize=12,
        leading=18,
    )
    styleH = ParagraphStyle(
        'Heading_SimHei',
        parent=styles['Heading2'],
        fontName='SimHei',
        fontSize=16,
        leading=24,
        spaceAfter=12
    )
    
    story = []
    # Title
    story.append(Paragraph(f"天机所示 · {name}命格详批", styleH))
    story.append(Spacer(1, 20))

    for line in report_text.split('\n'):
        line = line.strip()
        if not line:
            story.append(Spacer(1, 10))
            continue
        if line.startswith('【') and '】' in line:
            story.append(Paragraph(line, styleH))
        else:
            story.append(Paragraph(line, styleN))
            
    doc.build(story)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    
    return base64.b64encode(pdf_bytes).decode('utf-8')


def _send_resend_email(to_email, name, report_text):
    body_inner = _format_report_html(name, report_text)
    html_body = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head>
<body style="margin:0;padding:0;background:#f5f5f5;font-family:'Noto Serif SC',Georgia,serif;color:#111">
  <table width="100%" cellpadding="0" cellspacing="0" style="background:#f5f5f5;padding:32px 16px">
    <tr><td align="center">
      <table width="100%" style="max-width:680px;background:#fff;border-radius:4px;overflow:hidden">

        <!-- 顶部品牌 -->
        <tr><td style="border-bottom:2px solid #000;padding:28px 40px;text-align:center;background:#fff">
          <div style="font-size:11px;letter-spacing:4px;color:#888;margin-bottom:6px">推天命 · 知人事 · 晓乾坤</div>
          <div style="font-size:28px;letter-spacing:8px;color:#000;font-weight:700">天机所示</div>
        </td></tr>

        <!-- 副标题 -->
        <tr><td style="background:#f8f8f8;border-bottom:1px solid #eee;padding:14px 40px;text-align:center">
          <div style="font-size:13px;color:#555;letter-spacing:2px">{name} 的完整命格报告</div>
        </td></tr>

        <!-- 正文 -->
        <tr><td style="padding:36px 40px 28px;font-size:15px;line-height:1.9">
          {body_inner}
        </td></tr>

        <!-- 分隔线 -->
        <tr><td style="padding:0 40px"><div style="border-top:1px solid #eee"></div></td></tr>

        <!-- 底部 -->
        <tr><td style="padding:24px 40px;text-align:center">
          <div style="font-size:12px;color:#999;letter-spacing:1px;line-height:2">
            此报告由天机所示命理引擎生成，仅供参考<br>
            <a href="https://example.com" style="color:#666;text-decoration:none">tianji-oracle</a>
          </div>
        </td></tr>

      </table>
    </td></tr>
  </table>
</body>
</html>"""

    pdf_b64 = None
    try:
        pdf_b64 = _generate_pdf_b64(name, report_text)
    except Exception as e:
        print("PDF Gen Error:", e)

    payload_dict = {
        "from":    RESEND_FROM,
        "to":      [to_email],
        "subject": f"[天机所示] {name} 的完整命格报告",
        "html":    html_body,
    }
    if pdf_b64:
        payload_dict["attachments"] = [
            {
                "filename": f"天机所示_{name}命格详解.pdf",
                "content": pdf_b64
            }
        ]

    payload = json.dumps(payload_dict, ensure_ascii=False).encode('utf-8')
    req = urllib.request.Request(
        'https://api.resend.com/emails',
        data=payload,
        headers={
            'Content-Type':  'application/json; charset=utf-8',
            'Authorization': f'Bearer {RESEND_API_KEY}',
            'User-Agent':    'Mozilla/5.0 (compatible; TianjiOracle/1.0)',
        },
        method='POST'
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        body = e.read().decode('utf-8', errors='replace')
        return {"error": f"HTTP {e.code}: {body}"}
    except Exception as e:
        return {"error": str(e)}
