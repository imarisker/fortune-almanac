// ── State ──────────────────────────────────────────────────────────────────
const state = {
  step: 1,
  orderId: null,
  accessToken: null,
  shareToken: null,
  isVip: false,
  reportText: ''
};
const _pageLoadTime = Date.now(); // 用于后端时间戳校验

const API_BASE = '';
const SITE_BASE = window.location.origin;
function escHtml(value) {
  return String(value == null ? '' : value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}
function privateBody(extra) {
  return Object.assign({order_id: state.orderId, access_token: state.accessToken}, extra || {});
}
function privateStatusUrl(orderId) {
  return API_BASE + '/api/oracle/status/' + encodeURIComponent(orderId) + '?access_token=' + encodeURIComponent(state.accessToken || '');
}
function shareUrl() {
  return SITE_BASE + '/s/' + encodeURIComponent(state.orderId || '') + '/' + encodeURIComponent(state.shareToken || '');
}

// ── Date helpers ───────────────────────────────────────────────────────────
function maxDayInMonth(year, month) {
  return new Date(year, month, 0).getDate(); // month is 1-based; Date handles it
}
function updateMonthSelect() {
  const now = new Date();
  const year = parseInt(document.getElementById('f-year').value);
  const ms = document.getElementById('f-month');
  const names = ['一月', '二月', '三月', '四月', '五月', '六月', '七月', '八月', '九月', '十月', '十一月', '十二月'];
  const maxM = year === now.getFullYear() ? now.getMonth() + 1 : 12;
  const curM = parseInt(ms.value) || 6;
  ms.innerHTML = '';
  for (let m = 1; m <= maxM; m++) {
    const o = document.createElement('option');
    o.value = m;
    o.textContent = names[m - 1];
    if (m === Math.min(curM, maxM)) o.selected = true;
    ms.appendChild(o);
  }
  updateDaySelect();
}
function updateDaySelect() {
  const now = new Date();
  const year = parseInt(document.getElementById('f-year').value);
  const month = parseInt(document.getElementById('f-month').value);
  const ds = document.getElementById('f-day');
  const isCurrentYM = year === now.getFullYear() && month === now.getMonth() + 1;
  const maxD = isCurrentYM ? now.getDate() : maxDayInMonth(year, month);
  const curD = parseInt(ds.value) || 1;
  ds.innerHTML = '';
  for (let d = 1; d <= maxD; d++) {
    const o = document.createElement('option');
    o.value = d;
    o.textContent = d + '日';
    if (d === Math.min(curD, maxD)) o.selected = true;
    ds.appendChild(o);
  }
}

// ── Init ───────────────────────────────────────────────────────────────────
(function init() {
  const now = new Date();
  const ys = document.getElementById('f-year');
  if (ys) {
    for (let y = now.getFullYear(); y >= 1900; y--) {
      const o = document.createElement('option');
      o.value = y;
      o.textContent = y + '年';
      if (y === 1990) o.selected = true;
      ys.appendChild(o);
    }
    ys.addEventListener('change', updateMonthSelect);
    const ms = document.getElementById('f-month');
    for (let m = 1; m <= 12; m++) {
      const o = document.createElement('option');
      o.value = m;
      const names = ['一月', '二月', '三月', '四月', '五月', '六月', '七月', '八月', '九月', '十月', '十一月', '十二月'];
      o.textContent = names[m - 1];
      if (m === 6) o.selected = true;
      ms.appendChild(o);
    }
    ms.addEventListener('change', updateDaySelect);
    updateDaySelect();
  }
  initStars();
  const COUNTER_BASE = 18700;
  const COUNTER_REF = new Date('2026-06-24T02:00:00Z').getTime();
  window._counterBonus = 0;
  window.getLiveCount = function () {
    const minElapsed = Math.floor((Date.now() - COUNTER_REF) / 60000);
    return COUNTER_BASE + Math.max(0, minElapsed) + window._counterBonus;
  };
  window.updateCounterDisplay = function () {
    const el = document.getElementById('cnt-users');
    if (el) el.textContent = getLiveCount().toLocaleString();
  };
  animateCounter('cnt-users', 18432, getLiveCount(), 3000);
  setInterval(updateCounterDisplay, 60000);
})();
function getZodiac(month, day) {
  const signs = [[1, 19, '摩羯座'], [2, 18, '水瓶座'], [3, 20, '双鱼座'], [4, 19, '白羊座'], [5, 20, '金牛座'], [6, 21, '双子座'], [7, 22, '巨蟹座'], [8, 22, '狮子座'], [9, 22, '处女座'], [10, 23, '天秤座'], [11, 22, '天蝎座'], [12, 21, '射手座'], [12, 31, '摩羯座']];
  for (const [m, d, name] of signs) {
    if (month < m || month === m && day <= d) return name;
  }
  return '摩羯座';
}
function animateCounter(id, from, to, ms) {
  const el = document.getElementById(id);
  const step = (to - from) / (ms / 50);
  let cur = from;
  const t = setInterval(() => {
    cur = Math.min(cur + step, to);
    el.textContent = Math.floor(cur).toLocaleString();
    if (cur >= to) clearInterval(t);
  }, 50);
}

// ── Navigation ─────────────────────────────────────────────────────────────
function showSection(id, pushHistory) {
  // 离开支付页时停止轮询，防止泄漏
  if (id !== 'payment' && window.pollTimer) {
    clearInterval(window.pollTimer);
    window.pollTimer = null;
  }
  document.querySelectorAll('.sec').forEach(s => s.classList.remove('active'));
  document.getElementById(id).classList.add('active');
  window.scrollTo(0, 0);

  // 刷新时保持状态
  if (state.orderId) sessionStorage.setItem('tk_state_orderId', state.orderId);
  if (state.accessToken) sessionStorage.setItem('tk_state_accessToken', state.accessToken);
  if (state.shareToken) sessionStorage.setItem('tk_state_shareToken', state.shareToken);
  if (state.isVip) sessionStorage.setItem('tk_state_isVip', '1');

  if (pushHistory !== false) {
    history.pushState({ section: id }, '', '#' + id);
  }
}
window.addEventListener('popstate', function (e) {
  const section = (e.state && e.state.section) || location.hash.replace('#', '') || 'hero';
  if (document.getElementById(section) && document.getElementById(section).classList.contains('sec')) {
    showSection(section, false);
  } else {
    showSection('hero', false);
  }
});

// 页面初始化时恢复状态与历史条目
(function restoreStateAndRoute() {
  const savedOrderId = sessionStorage.getItem('tk_state_orderId');
  if (savedOrderId) state.orderId = savedOrderId;
  state.accessToken = sessionStorage.getItem('tk_state_accessToken');
  state.shareToken = sessionStorage.getItem('tk_state_shareToken');
  if (sessionStorage.getItem('tk_state_isVip')) state.isVip = true;

  const initialSec = location.hash ? location.hash.replace('#', '') : 'hero';
  if (document.getElementById(initialSec) && document.getElementById(initialSec).classList.contains('sec')) {
    history.replaceState({ section: initialSec }, '', '#' + initialSec);
    showSection(initialSec, false);
    // 恢复拉取或轮询
    if (initialSec === 'report' && state.orderId && typeof fetchReport === 'function') {
      setTimeout(() => { if (!state.reportText) fetchReport(); }, 500);
    }
  } else {
    history.replaceState({ section: 'hero' }, '', '#hero');
    showSection('hero', false);
  }
})();
function goStep(n) {
  if (n === 1 && !validateStep1()) return;
  if (n > 2 && !validateStep1()) return;
  document.querySelectorAll('.step').forEach(s => s.classList.remove('active'));
  document.getElementById('s' + n).classList.add('active');
  // Progress bar
  for (let i = 0; i < 3; i++) {
    const seg = document.getElementById('pg' + i);
    seg.classList.remove('active', 'done');
    if (i < n - 1) seg.classList.add('done');else if (i === n - 1) seg.classList.add('active');
  }
  state.step = n;
  if (n === 3) buildSummary();
  window.scrollTo(0, 0);
}
function validateStep1() {
  const name = document.getElementById('f-name').value.trim();
  if (!name) {
    alert('请输入姓名');
    return false;
  }
  return true;
}
function buildSummary() {
  const name = document.getElementById('f-name').value;
  const gender = document.getElementById('f-gender').value;
  const year = document.getElementById('f-year').value;
  const month = document.getElementById('f-month').value;
  const day = document.getElementById('f-day').value;
  const hour = document.getElementById('f-hour');
  const summary = document.getElementById('confirm-summary');
  summary.textContent = `姓名：${name} | ${gender}\n生辰：${year}年${month}月${day}日 ${hour.options[hour.selectedIndex].text}`;
  summary.style.whiteSpace = 'pre-line';
}

// ── 移除原有的 checkExistingReport，改为按姓名八字无感恢复 ──────────────────────────────────────────────────
function loadExistingReport(orderId, name, accessToken, shareToken) {
  if (!orderId) return;
  state.orderId = orderId;
  state.accessToken = accessToken || state.accessToken;
  state.shareToken = shareToken || state.shareToken;
  const displayName = name || '命主';
  document.getElementById('rpt-name').textContent = displayName;
  document.getElementById('rpt-id').textContent = '天机编号 ' + orderId;
  sessionStorage.setItem('last_order_id', orderId);
  sessionStorage.setItem('last_order_name', displayName);
  showSection('report');
  fetchReport();
}
async function sendReportEmail() {
  const emailInput = document.getElementById('email-input');
  const statusEl = document.getElementById('email-status');
  const btn = document.getElementById('email-btn');
  const email = emailInput.value.trim();
  if (!email || !email.includes('@')) {
    statusEl.textContent = '请输入有效的邮箱地址';
    return;
  }
  btn.disabled = true;
  btn.textContent = '发送中...';
  statusEl.textContent = '';
  try {
    const res = await fetch(API_BASE + '/api/oracle/send-email', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(privateBody({email}))
    });
    const data = await res.json();
    if (data.ok) {
      statusEl.style.color = '#4caf50';
      statusEl.textContent = '✓ 报告已发送至 ' + email + '，请查收（可能在垃圾邮件）';
      btn.textContent = '已发送';
    } else {
      statusEl.style.color = '#e53935';
      statusEl.textContent = '发送失败：' + (data.error || '请稍后重试');
      btn.disabled = false;
      btn.textContent = '发送';
    }
  } catch (e) {
    statusEl.style.color = '#e53935';
    statusEl.textContent = '网络错误，请重试';
    btn.disabled = false;
    btn.textContent = '发送';
  }
}

// ── Submit cooldown ────────────────────────────────────────────────────────
let _submitCooldownTimer = null;
function _startSubmitCooldown(btn, seconds) {
  let left = seconds;
  btn.disabled = true;
  btn.textContent = `请稍候 ${left}s`;
  _submitCooldownTimer = setInterval(() => {
    left--;
    if (left <= 0) {
      clearInterval(_submitCooldownTimer);
      btn.disabled = false;
      btn.textContent = '查看我的命格推演';
    } else {
      btn.textContent = `请稍候 ${left}s`;
    }
  }, 1000);
}

// ── Submit Order ───────────────────────────────────────────────────────────
async function submitOrder() {

  // 蜜罐检测
  if (document.getElementById('f-hp').value) {
    return;
  }

  // 最短停留时间（防止脚本直接提交）
  if (Date.now() - _pageLoadTime < 3000) {
    return;
  }
  const btn = document.getElementById('btn-submit');
  if (btn.disabled) return;
  btn.disabled = true;
  btn.textContent = '正在推演中...';
  const startTime = Date.now();
  const payload = {
    name: document.getElementById('f-name').value.trim(),
    gender: document.getElementById('f-gender').value,
    birth_year: parseInt(document.getElementById('f-year').value),
    birth_month: parseInt(document.getElementById('f-month').value),
    birth_day: parseInt(document.getElementById('f-day').value),
    birth_hour_idx: parseInt(document.getElementById('f-hour').value),
    _hp: document.getElementById('f-hp').value,
    _ts: Math.floor(_pageLoadTime / 1000)
  };
  try {
    const res = await fetch(API_BASE + '/api/oracle/order', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(payload)
    });
    const data = await res.json();
    if (data.error) {
      alert(data.error);
      _startSubmitCooldown(btn, 30);
      return;
    }
    state.orderId = data.order_id;
    state.accessToken = data.access_token;
    state.shareToken = data.share_token;
    state.isVip = !!data.vip;
    document.getElementById('rpt-name').textContent = payload.name;
    document.getElementById('rpt-id').textContent = '天机编号 ' + data.order_id;

    // Minimum delay of 5 seconds
    const elapsed = Date.now() - startTime;
    const delay = Math.max(0, 5000 - elapsed);
    await new Promise(function (resolve) {
      setTimeout(resolve, delay);
    });
    btn.disabled = false;
    btn.textContent = '查看我的命格推演';

    // 已有完整报告（同手机+同生日历史订单）→ 直接展示
    if (data.existing && (data.status === 'complete' || data.status === 'paid')) {
      showSection('report');
      if (data.status === 'complete') {
        fetchReport();
      } else {
        startGenerate(payload.name);
      }
      return;
    }

    // 先看免费命格，禁用解锁按钮直到内容加载完
    document.getElementById('prev-name').textContent = payload.name + ' · 命格速览';
    const unlockBtn = document.querySelector('.btn-unlock');
    unlockBtn.disabled = true;
    unlockBtn.textContent = '命格推演中，请稍候…';
    document.getElementById('prev-sections').innerHTML = '<div style="color:var(--text-muted);font-size:13px;text-align:center;padding:24px;grid-column:1/-1">正在推演命格，请稍候…</div>';
    document.getElementById('prev-summary-text').textContent = '';
    document.getElementById('pay-name').textContent = payload.name;
    document.getElementById('pay-orderid').textContent = data.order_id;
    document.getElementById('pay-orderid2').textContent = data.order_id;
    showSection('preview');
    fetchPreview(data.order_id);
    window._counterBonus = (window._counterBonus || 0) + 1;
    if (window.updateCounterDisplay) updateCounterDisplay();
  } catch (e) {
    btn.disabled = false;
    btn.textContent = '查看我的命格推演';
    alert('网络错误，请稍后重试');
  }
}
function typewriteBlock(el, text, speed) {
  speed = speed || 5;
  return new Promise(function (resolve) {
    var parts = text.split('\n');
    el.innerHTML = '';
    var spans = parts.map(function (_, i) {
      if (i > 0) el.appendChild(document.createElement('br'));
      var sp = document.createElement('span');
      el.appendChild(sp);
      return sp;
    });
    var pi = 0,
      ci = 0;
    function tick() {
      if (pi >= parts.length) {
        resolve();
        return;
      }
      var part = parts[pi];
      if (ci < part.length) {
        spans[pi].textContent += part[ci++];
        setTimeout(tick, speed);
      } else {
        pi++;
        ci = 0;
        setTimeout(tick, speed);
      }
    }
    tick();
  });
}

// ── Free Preview ───────────────────────────────────────────────────────────
async function fetchPreview(orderId) {
  const sectionsEl = document.getElementById('prev-sections');
  const summaryEl = document.getElementById('prev-summary-text');
  const hookEl = document.getElementById('prev-year-hook');
  const codaEl = document.getElementById('prev-coda');
  const unlockBtn = document.querySelector('.btn-unlock');
  const CODA = '命理自有定数，这你知道了。\n\n其实大多数人，到这里就够了。\n\n只有极少数人——心里还压着一件事，还没想清楚某一处——\n\n天机详解，替你说透。不多留，就这一句。';
  try {
    const res = await fetch(API_BASE + '/api/oracle/preview', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(privateBody({order_id: orderId}))
    });
    const data = await res.json();
    if (!data.sections) throw new Error('no sections');
    sectionsEl.innerHTML = '';
    // 逐张卡片淡入 + 逐字打出
    for (let i = 0; i < data.sections.length; i++) {
      const s = data.sections[i];
      const card = document.createElement('div');
      card.className = 'prev-sec-card';
      card.id = 'psc' + i;
      const tagsHtml = (s.tags || []).map(t => `<span class="prev-sec-tag">${escHtml(t)}</span>`).join('');
      card.innerHTML = `<div class="prev-sec-head">
        <span class="prev-sec-icon">${escHtml(s.icon)}</span>
        <span class="prev-sec-title">${escHtml(s.title)}</span>
      </div>
      <div class="prev-sec-text" id="pst${i}"></div>
      <div class="prev-sec-tags" id="pstags${i}">${tagsHtml}</div>`;
      sectionsEl.appendChild(card);
      await new Promise(r => setTimeout(r, 60));
      card.classList.add('visible');
      await typewriteBlock(document.getElementById('pst' + i), s.text, 22);
      // tags 淡入
      document.querySelectorAll('#pstags' + i + ' .prev-sec-tag').forEach(function (t, j) {
        setTimeout(function () {
          t.style.opacity = '1';
        }, j * 80);
      });
      await new Promise(r => setTimeout(r, 100));
    }

    // 白话总结
    if (data.summary) {
      await new Promise(r => setTimeout(r, 200));
      await typewriteBlock(summaryEl, data.summary, 22);
    }

    // 大运时间轴
    if (data.dayun && data.dayun.list) {
      await new Promise(r => setTimeout(r, 150));
      renderDayun(data.dayun, data.liunian);
    }

    // 年份钩子
    if (data.year_hook) {
      await new Promise(r => setTimeout(r, 300));
      hookEl.style.display = 'block';
      await typewriteBlock(hookEl, data.year_hook, 22);
    }

    // 高冷劝退
    await new Promise(r => setTimeout(r, 400));
    codaEl.style.display = 'block';
    await typewriteBlock(codaEl, CODA, 22);
    await new Promise(r => setTimeout(r, 200));
    document.getElementById('prev-fade-lock').style.display = 'block';
    document.getElementById('prev-pay-cta').style.display = 'block';

    // 分享按钮
    await new Promise(r => setTimeout(r, 300));
    document.getElementById('prev-share').style.display = 'block';
  } catch (e) {
    sectionsEl.innerHTML = '<div style="color:var(--text-muted);font-size:13px;text-align:center;padding:20px;grid-column:1/-1">命格推演完成，请点击下方按钮查看天机详解。</div>';
  } finally {
    unlockBtn.disabled = false;
    unlockBtn.textContent = '查看天机详解';
  }
}
function renderDayun(dayun, liunian) {
  const block = document.getElementById('dayun-block');
  const rowsEl = document.getElementById('dayun-rows');
  const startEl = document.getElementById('dayun-start-info');
  const lnEl = document.getElementById('liunian-row');
  startEl.textContent = `${dayun.start_age}起运 · ${dayun.start_year}年${dayun.start_month}月`;
  let html = '';
  dayun.list.forEach(dy => {
    const cur = dy.is_current ? 'current' : '';
    const left = dy.is_current && dy.years_left != null ? `<span style="font-size:11px;color:var(--gold);margin-left:4px">余${dy.years_left}年</span>` : '';
    html += `<div class="dayun-row ${cur}">
      <span class="dayun-gz">${escHtml(dy.gz)}</span>
      <span class="dayun-years">${escHtml(dy.start_year)}—${escHtml(dy.end_year)}年${left}</span>
      <span class="dayun-tg">${escHtml(dy.tg)}</span>
    </div>`;
  });
  rowsEl.innerHTML = html;

  // 流年太岁
  if (liunian && liunian.length) {
    lnEl.innerHTML = liunian.map(ln => `<span class="liunian-item${ln.is_current ? ' cur' : ''}">${escHtml(ln.year)} ${escHtml(ln.gz)}</span>`).join('');
  }
  block.style.display = 'block';
}
function wxCopyShareUrl() {
  const url = document.getElementById('wx-share-url').textContent;
  const btn = document.getElementById('wx-copy-btn');
  const copy = function (text) {
    if (navigator.clipboard) {
      return navigator.clipboard.writeText(text);
    }
    var ta = document.createElement('textarea');
    ta.value = text;
    ta.style.cssText = 'position:fixed;opacity:0';
    document.body.appendChild(ta);
    ta.select();
    document.execCommand('copy');
    document.body.removeChild(ta);
    return Promise.resolve();
  };
  copy(url).then(function () {
    btn.textContent = '✓ 已复制';
    setTimeout(function () {
      btn.textContent = '复制链接';
    }, 2500);
  }).catch(function () {
    btn.textContent = '复制失败，请手动选中';
  });
}

// ── Share Poster ───────────────────────────────────────────────────────────
function _qrToCanvas(url, size) {
  return new Promise(function (resolve) {
    var wrap = document.createElement('div');
    wrap.style.cssText = 'position:fixed;left:-9999px;top:-9999px;width:' + size + 'px';
    document.body.appendChild(wrap);
    new QRCode(wrap, {
      text: url,
      width: size,
      height: size,
      colorDark: '#111',
      colorLight: '#fff',
      correctLevel: QRCode.CorrectLevel.M
    });
    setTimeout(function () {
      var el = wrap.querySelector('canvas') || wrap.querySelector('img');
      var tmp = document.createElement('canvas');
      tmp.width = size;
      tmp.height = size;
      var tc = tmp.getContext('2d');
      if (el) {
        tc.drawImage(el, 0, 0, size, size);
      }
      document.body.removeChild(wrap);
      resolve(tmp);
    }, 250);
  });
}
function _wrapText(ctx, text, x, y, maxW, lineH) {
  var chars = text.split('');
  var line = '';
  for (var i = 0; i < chars.length; i++) {
    var test = line + chars[i];
    if (ctx.measureText(test).width > maxW && line) {
      ctx.fillText(line, x, y);
      line = chars[i];
      y += lineH;
    } else {
      line = test;
    }
  }
  if (line) ctx.fillText(line, x, y);
  return y;
}
async function generatePoster() {
  var name = (document.getElementById('f-name').value || (document.getElementById('prev-name').textContent || '').replace(/·.*$/, '')).trim() || '命主';
  var hookEl = document.getElementById('prev-year-hook');
  var hookLines = (hookEl ? hookEl.textContent.trim() : '').split('\n').map(function (l) {
    return l.trim();
  }).filter(Boolean);
  var url = shareUrl();
  var W = 630,
    H = 1120;
  var dpr = Math.min(window.devicePixelRatio || 1, 2);
  var cv = document.createElement('canvas');
  cv.width = W * dpr;
  cv.height = H * dpr;
  var ctx = cv.getContext('2d');
  ctx.scale(dpr, dpr);

  // 白色背景
  ctx.fillStyle = '#ffffff';
  ctx.fillRect(0, 0, W, H);

  // 顶部黑线
  ctx.fillStyle = '#000000';
  ctx.fillRect(0, 0, W, 4);

  // 品牌区
  ctx.textAlign = 'center';
  ctx.font = 'bold 42px STSong,宋体,SimSun,serif';
  ctx.fillStyle = '#000000';
  ctx.fillText('天 机 所 示', W / 2, 86);
  ctx.font = '15px Arial,sans-serif';
  ctx.fillStyle = '#999999';
  ctx.fillText('TIANJI ORACLE  ·  七维命理体系', W / 2, 116);
  ctx.font = '24px serif';
  ctx.fillStyle = '#cccccc';
  ctx.fillText('☰  ☱  ☲  ☳  ☴  ☵  ☶  ☷', W / 2, 156);

  // 分割线
  ctx.strokeStyle = '#e8e8e8';
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(50, 186);
  ctx.lineTo(W - 50, 186);
  ctx.stroke();

  // 命主姓名
  ctx.font = 'bold 72px STSong,宋体,SimSun,serif';
  ctx.fillStyle = '#000000';
  ctx.fillText(name, W / 2, 276);
  ctx.font = '20px STSong,宋体,SimSun,serif';
  ctx.fillStyle = '#999999';
  ctx.fillText('紫微八字奇门合参  ·  专属命格详批已出炉', W / 2, 316);

  // 分割线
  ctx.strokeStyle = '#e8e8e8';
  ctx.beginPath();
  ctx.moveTo(100, 350);
  ctx.lineTo(W - 100, 350);
  ctx.stroke();

  // 钩子文案
  var hookY = 400;
  ctx.fillStyle = '#1a1a1a';
  ctx.textAlign = 'center';
  hookLines.slice(0, 4).forEach(function (line) {
    ctx.font = '24px STSong,宋体,SimSun,serif';
    hookY = _wrapText(ctx, line, W / 2, hookY, W - 100, 40) + 48;
  });

  // QR 码区域
  var qrSize = 240;
  var qrCanvas = await _qrToCanvas(url, qrSize);
  var qrX = (W - qrSize) / 2,
    qrY = Math.max(hookY + 30, 600);

  // QR 浅灰边框
  var pad = 14;
  ctx.fillStyle = '#f5f5f5';
  ctx.strokeStyle = '#e0e0e0';
  ctx.lineWidth = 1;
  ctx.beginPath();
  var rx = qrX - pad,
    ry = qrY - pad,
    rw = qrSize + pad * 2,
    rh = qrSize + pad * 2,
    r = 8;
  ctx.moveTo(rx + r, ry);
  ctx.lineTo(rx + rw - r, ry);
  ctx.arcTo(rx + rw, ry, rx + rw, ry + r, r);
  ctx.lineTo(rx + rw, ry + rh - r);
  ctx.arcTo(rx + rw, ry + rh, rx + rw - r, ry + rh, r);
  ctx.lineTo(rx + r, ry + rh);
  ctx.arcTo(rx, ry + rh, rx, ry + rh - r, r);
  ctx.lineTo(rx, ry + r);
  ctx.arcTo(rx, ry, rx + r, ry, r);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();
  ctx.drawImage(qrCanvas, qrX, qrY, qrSize, qrSize);
  ctx.font = '18px STSong,宋体,SimSun,serif';
  ctx.fillStyle = '#999999';
  ctx.textAlign = 'center';
  ctx.fillText('长按扫码 · 测算你的专属天机', W / 2, qrY + qrSize + pad + 32);

  // 底部分割线
  var footY = qrY + qrSize + pad + 90;
  ctx.strokeStyle = '#e8e8e8';
  ctx.beginPath();
  ctx.moveTo(80, footY);
  ctx.lineTo(W - 80, footY);
  ctx.stroke();

  // 邀请语
  ctx.font = '26px STSong,宋体,SimSun,serif';
  ctx.fillStyle = '#000000';
  ctx.textAlign = 'center';
  ctx.fillText('洞察一生财运与姻缘 · 把握命运关键转折', W / 2, footY + 54);
  ctx.font = '15px Arial,sans-serif';
  ctx.fillStyle = '#aaaaaa';
  ctx.fillText('tianji-oracle', W / 2, footY + 86);

  // 底部黑线
  ctx.fillStyle = '#000000';
  ctx.fillRect(0, H - 4, W, 4);
  return cv;
}
function doShare() {
  const url = shareUrl();
  const hint = document.getElementById('share-hint');
  const isWeChat = /MicroMessenger/i.test(navigator.userAgent);
  if (isWeChat) {
    if (state.orderId) {
      var btn = document.getElementById('btn-share');
      var orig = btn.textContent;
      btn.textContent = '生成海报中...';
      btn.disabled = true;
      generatePoster().then(function (cv) {
        document.getElementById('poster-img').src = cv.toDataURL('image/jpeg', 0.92);
        document.getElementById('poster-modal').style.display = 'block';
        btn.textContent = orig;
        btn.disabled = false;
      }).catch(function () {
        btn.textContent = orig;
        btn.disabled = false;
      });
      return;
    }
    document.getElementById('wx-share-url').textContent = url;
    document.getElementById('wx-copy-btn').textContent = '复制链接';
    document.getElementById('wx-share-guide').style.display = 'block';
  } else if (navigator.share) {
    navigator.share({
      title: '我的天机命格 · 天机所示',
      url: url
    });
  } else if (navigator.clipboard) {
    navigator.clipboard.writeText(url).then(function () {
      hint.textContent = '✓ 链接已复制，粘贴到微信即可分享';
      setTimeout(function () {
        hint.textContent = '复制链接，发送至微信好友或朋友圈';
      }, 3000);
    });
  } else {
    var ta = document.createElement('textarea');
    ta.value = url;
    ta.style.position = 'fixed';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    ta.select();
    document.execCommand('copy');
    document.body.removeChild(ta);
    hint.textContent = '✓ 链接已复制，粘贴到微信即可分享';
    setTimeout(function () {
      hint.textContent = '复制链接，发送至微信好友或朋友圈';
    }, 3000);
  }
}

// 预览区防复制
(function () {
  function _guard(e) {
    e.preventDefault();
    return false;
  }
  ['contextmenu', 'copy', 'cut', 'selectstart'].forEach(function (ev) {
    document.addEventListener(ev, function (e) {
      if (e.target.closest('#prev-sections') || e.target.closest('#prev-summary-text')) _guard(e);
    }, true);
  });
})();
function typewrite(el, text) {
  return new Promise(resolve => {
    let i = 0;
    el.textContent = '';
    function tick() {
      if (i < text.length) {
        el.textContent += text[i++];
        setTimeout(tick, 6);
      } else {
        resolve();
      }
    }
    tick();
  });
}
async function showPaymentFromPreview() {
  if (!state.orderId) {
    showSection('wizard');
    return;
  }
  // VIP用户直接生成报告，不需要支付
  if (state.isVip) {
    showSection('report');
    document.getElementById('rpt-name').textContent = document.getElementById('prev-name').textContent;
    document.getElementById('rpt-id').textContent = '天机编号 ' + state.orderId;
    startGenerate();
    return;
  }
  showSection('payment');
  const _pname = (document.getElementById('f-name').value || '').trim() || (document.getElementById('prev-name').textContent || '').replace(/·.*$/, '').trim() || '命主';
  document.getElementById('pay-name').textContent = _pname;
  document.getElementById('pay-orderid').textContent = state.orderId;
  document.getElementById('pay-orderid2').textContent = state.orderId;
  const qrBox = document.getElementById('qr-box');
  const ph = document.getElementById('qr-placeholder');
  ph.style.display = 'flex';
  ph.innerHTML = '正在生成支付码...<br><span style="font-size:12px;color:var(--text-muted)">请稍候</span>';
  qrBox.innerHTML = '';
  qrBox.appendChild(ph);
  try {
    const res = await fetch(API_BASE + '/api/oracle/pay', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(privateBody())
    });
    const data = await res.json();
    if (data.wechat_redirect) {
      // 强制缓存订单，避免页面关闭后丢失
      localStorage.setItem('tk_resume_id', state.orderId);
      localStorage.setItem('tk_resume_access', state.accessToken || '');
localStorage.setItem('tk_resume_name', document.getElementById('f-name').value || document.getElementById('prev-name').textContent || '命主');
saveToHistory(state.orderId, document.getElementById('f-name').value || document.getElementById('prev-name').textContent || '命主');
      
      document.getElementById('qr-box').style.display = 'none';
      document.getElementById('pay-methods').style.display = 'none';
      document.getElementById('poll-status').style.display = 'block';
      startPolling();
      
      // 直接唤起支付
      window.location.href = data.wechat_redirect;
    } else if (data.qr_code) {
      // 非微信端或没有重定向链接时，显示二维码
      localStorage.setItem('tk_resume_id', state.orderId);
      localStorage.setItem('tk_resume_access', state.accessToken || '');
localStorage.setItem('tk_resume_name', document.getElementById('f-name').value || document.getElementById('prev-name').textContent || '命主');
saveToHistory(state.orderId, document.getElementById('f-name').value || document.getElementById('prev-name').textContent || '命主');
      
      ph.style.display = 'none';
      new QRCode(qrBox, {
        text: data.qr_code,
        width: 180,
        height: 180,
        colorDark: '#000',
        colorLight: '#fff'
      });
      document.getElementById('pay-methods').style.display = 'block';
      document.getElementById('poll-status').style.display = 'block';
      startPolling();
    } else {
      ph.textContent = '⚠️ 支付通道异常：' + (data.pay_msg || '请点击下方按钮手动确认');
      document.getElementById('btn-paid').style.display = 'block';
    }
  } catch (e) {
    ph.innerHTML = '⚠️ 网络错误，请刷新重试';
    document.getElementById('btn-paid').style.display = 'block';
  }
}

// ── Payment Polling ────────────────────────────────────────────────────────
let pollTimer = null;
function startPolling() {
  if (pollTimer) clearInterval(pollTimer);
  let ticks = 0;
  pollTimer = setInterval(async () => {
    ticks++;
    if (ticks > 600) {
      clearInterval(pollTimer);
      return;
    } // 10min timeout
    try {
      const res = await fetch(privateStatusUrl(state.orderId));
      const data = await res.json();
      if (data.paid) {
        clearInterval(pollTimer);
        document.getElementById('poll-status').textContent = '✓ 支付已确认，正在启动推演...';
        setTimeout(function () {
          startGenerate(data.name);
        }, 800);
      }
    } catch (e) {}
  }, 3000);
}

// ── Generate Report ────────────────────────────────────────────────────────
function startGenerate(name) {
  if (!state.orderId) {
    alert('订单异常，请刷新重试');
    return;
  }
  document.getElementById('btn-paid').disabled = true;
  document.getElementById('btn-paid').textContent = '正在验证支付...';

  // 直接跳转到万字详解界面 (report 节)
  showSection('report');
  window.scrollTo(0, 0);

  // Set report header
  var displayName = name || document.getElementById('f-name').value || '命主';
  document.getElementById('rpt-name').textContent = displayName;
  document.getElementById('rpt-id').textContent = '天机编号 ' + state.orderId;

  // 在报告主体区域显示一个居中的加载动画提示
  const rptBody = document.getElementById('report-body');
  rptBody.innerHTML = '<div id="gen-loader" style="text-align:center;padding:100px 20px;color:var(--text-muted);font-size:16px;">' + '<span id="gen-loading-sym" style="font-size:36px;display:block;margin-bottom:16px;">☯</span>' + '天机所示正在为您深度推演万字详批报告...<br><span style="font-size:12px;color:#999;display:block;margin-top:8px;">可能需要 30 秒至 1 分钟，请勿关闭或刷新网页</span></div>';

  // 简易符号轮转
  let bi = 0;
  const bagua = ['☰', '☱', '☲', '☳', '☴', '☵', '☶', '☷'];
  const symTimer = setInterval(() => {
    const symEl = document.getElementById('gen-loading-sym');
    if (symEl) {
      symEl.textContent = bagua[bi % bagua.length];
      bi++;
    } else {
      clearInterval(symTimer);
    }
  }, 600);
  fetchReport(symTimer);
}
let _loadingTimers = [];
function _clearLoadingTimers() {
  _loadingTimers.forEach(clearInterval);
  _loadingTimers = [];
}
function runLoadingAnim() {
  _clearLoadingTimers();

  // 八卦符号轮转
  const bagua = ['☰', '☱', '☲', '☳', '☴', '☵', '☶', '☷'];
  const symEl = document.getElementById('loading-sym');
  let bi = 0;
  const symT = setInterval(() => {
    if (symEl) {
      symEl.textContent = bagua[bi % bagua.length];
      bi++;
    }
  }, 600);
  _loadingTimers.push(symT);

  // 步骤推进：10步，每18秒一步，覆盖约3分钟生成时间
  const steps = document.querySelectorAll('.lstep');
  const fill = document.getElementById('lfill');
  let i = 0;
  const stepT = setInterval(() => {
    if (i < steps.length) {
      if (i > 0) {
        steps[i - 1].classList.remove('active');
        steps[i - 1].classList.add('done');
      }
      steps[i].classList.add('active');
      fill.style.width = (i + 1) / steps.length * 100 + '%';
      i++;
    } else {
      clearInterval(stepT);
    }
  }, 18000);
  _loadingTimers.push(stepT);

  // 正计时：从 0 往上数
  const cdEl = document.getElementById('loading-countdown');
  let elapsed = 0;
  const cdT = setInterval(() => {
    elapsed++;
    const m = Math.floor(elapsed / 60),
      s = elapsed % 60;
    if (cdEl) cdEl.textContent = m > 0 ? `已推演 ${m} 分 ${s.toString().padStart(2, '0')} 秒` : `已推演 ${s} 秒`;
  }, 1000);
  _loadingTimers.push(cdT);
}
async function fetchReport(symTimer) {
  const rptBody = document.getElementById('report-body');
  let reportText = '';
  let streaming = false;
  const reqBody = JSON.stringify(privateBody());
  try {
    const res = await fetch(API_BASE + '/api/oracle/generate', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: reqBody
    });
    if (!res.ok) {
      throw new Error('HTTP ' + res.status);
    }

    // ── Stream Fallback for WeChat / older WebViews ──────────────────────────
    if (!res.body || !res.body.getReader) {
      const fullRawText = await res.text();
      const lines = fullRawText.split('\n');
      for (const line of lines) {
        if (!line.startsWith('data:')) continue;
        const raw = line.slice(5).trim();
        if (raw === '[DONE]') {
          if (symTimer) clearInterval(symTimer);
          _clearLoadingTimers();
          state.reportText = reportText;
          renderReport(reportText);
          localStorage.setItem('last_order_id', state.orderId);
          localStorage.setItem('last_order_name', document.getElementById('rpt-name').textContent);
          return;
        }
        try {
          const d = JSON.parse(raw);
          if (d.error) throw new Error(d.error);
          if (d.cached === true) {
            if (symTimer) clearInterval(symTimer);
            _clearLoadingTimers();
          }
          if (d.text) {
            if (!streaming) {
              streaming = true;
              if (symTimer) clearInterval(symTimer);
              rptBody.innerHTML = ''; // 清空加载提示
              showSection('report');
              window.scrollTo(0, 0);
            }
            reportText += d.text;
            rptBody.textContent = reportText;
          }
        } catch (e) {}
      }
      if (symTimer) clearInterval(symTimer);
      if (reportText) {
        state.reportText = reportText;
        renderReport(reportText);
      }
      return;
    }
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';
    while (true) {
      const {
        done,
        value
      } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, {
        stream: true
      });
      const lines = buffer.split('\n');
      buffer = lines.pop();
      for (const line of lines) {
        if (!line.startsWith('data:')) continue;
        const raw = line.slice(5).trim();
        if (raw === '[DONE]') {
          if (symTimer) clearInterval(symTimer);
          _clearLoadingTimers();
          state.reportText = reportText;
          renderReport(reportText);
          localStorage.setItem('last_order_id', state.orderId);
          localStorage.setItem('last_order_name', document.getElementById('rpt-name').textContent);
          return;
        }
        try {
          const d = JSON.parse(raw);
          if (d.error) throw new Error(d.error);
          if (d.cached === true) {
            if (symTimer) clearInterval(symTimer);
            _clearLoadingTimers();
            const cdEl = document.getElementById('loading-countdown');
            if (cdEl) cdEl.textContent = '正在读取已存档的推演结果...';
          }
          if (d.text) {
            if (!streaming) {
              streaming = true;
              if (symTimer) clearInterval(symTimer);
              rptBody.innerHTML = ''; // 清空加载提示
              showSection('report'); // 确保切页
              window.scrollTo(0, 0);
            }
            reportText += d.text;
            // 流式追加：纯文本 + 光标
            rptBody.textContent = reportText;
            rptBody.scrollIntoView({
              block: 'end',
              behavior: 'smooth'
            });
          }
        } catch (e) {}
      }
    }
    // stream 结束 but no [DONE]
    if (symTimer) clearInterval(symTimer);
    if (reportText) {
      state.reportText = reportText;
      renderReport(reportText);
    }
  } catch (e) {
    if (symTimer) clearInterval(symTimer);
    console.error(e);
    setTimeout(() => {
      alert('报告生成失败，请联系客服，提供您的天机编号：' + state.orderId);
      showSection('payment');
    }, 1500);
  }
}
function renderReport(text) {
  const body = document.getElementById('report-body');
  const formatted = escHtml(text).replace(/【([^】]+)】/g, '<span class="section-head">【$1】</span>').replace(/\n/g, '<br>');
  body.innerHTML = formatted;
  // 检测是否为降级报告
  const notice = document.getElementById('fallback-notice');
  if (notice) notice.style.display = text.startsWith('【温馨提示】') ? 'block' : 'none';
}
function retryGenerate() {
  if (!state.orderId) return;
  document.getElementById('fallback-notice').style.display = 'none';
  showSection('loading');
  runLoadingAnim();
  fetchReport();
}

// ── Actions ────────────────────────────────────────────────────────────────
async function regenReport() {
  if (!state.orderId) return;
  if (!confirm('确认重新生成？将重新调用 AI 推演，需要等待 2～3 分钟。')) return;
  const btn = event.target;
  btn.disabled = true;
  btn.textContent = '推演中...';
  try {
    await fetch(API_BASE + '/api/oracle/regenerate', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(privateBody())
    });
    document.getElementById('report-body').innerHTML = '';
    state.reportText = '';
    showSection('loading');
    startGenerate();
  } catch (e) {
    btn.disabled = false;
    btn.textContent = '重新生成';
  }
}
function copyReport() {
    if (!state.reportText) return;
    navigator.clipboard.writeText(state.reportText).then(() => {
        alert('报告已成功复制到剪贴板，您可以粘贴保存到微信或备忘录中。');
    }).catch(err => {
        alert('复制失败，请尝试手动长按文本全选复制。');
    });
}

async function generateReportPoster() {
  var cv = document.createElement('canvas');
  var W = 750, H = 1000, dpr = 2;
  cv.width = W * dpr;
  cv.height = H * dpr;
  cv.style.width = W + 'px';
  cv.style.height = H + 'px';
  var ctx = cv.getContext('2d');
  ctx.scale(dpr, dpr);

  // Background
  ctx.fillStyle = '#ffffff';
  ctx.fillRect(0, 0, W, H);
  ctx.fillStyle = '#000000';
  ctx.fillRect(0, 0, W, 4);

  // Header
  ctx.textAlign = 'center';
  ctx.font = 'bold 42px STSong,宋体,SimSun,serif';
  ctx.fillStyle = '#000000';
  ctx.fillText('天 机 所 示', W / 2, 86);
  ctx.font = '15px Arial,sans-serif';
  ctx.fillStyle = '#999999';
  ctx.fillText('TIANJI ORACLE  ·  七维命理体系', W / 2, 116);
  ctx.font = '24px serif';
  ctx.fillStyle = '#cccccc';
  ctx.fillText('☰  ☱  ☲  ☳  ☴  ☵  ☶  ☷', W / 2, 156);

  ctx.strokeStyle = '#e8e8e8';
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(50, 186);
  ctx.lineTo(W - 50, 186);
  ctx.stroke();

  // Name & Title
  var name = document.getElementById('f-name').value || localStorage.getItem('tk_resume_name') || '命主';
  ctx.font = 'bold 72px STSong,宋体,SimSun,serif';
  ctx.fillStyle = '#000000';
  ctx.fillText(name, W / 2, 276);
  ctx.font = '20px STSong,宋体,SimSun,serif';
  ctx.fillStyle = '#999999';
  ctx.fillText('万字深度命格详批 · 专属报告已解锁', W / 2, 316);

  ctx.strokeStyle = '#e8e8e8';
  ctx.beginPath();
  ctx.moveTo(100, 350);
  ctx.lineTo(W - 100, 350);
  ctx.stroke();

  // Snippet extraction
  var snippetLines = ["深谙易理，洞悉天机", "已解锁一生财运、事业与姻缘走向"];
  if (state.reportText) {
    var rawText = state.reportText.replace(/【.*?】/g, '').replace(/[\n\r]+/g, '');
    var m = rawText.match(/[^。！？]{15,40}[。！？]/g);
    if (m && m.length > 0) {
      // Pick a good sounding sentence or the first one
      var chosen = m[0];
      if (chosen.length > 40) chosen = chosen.substring(0, 40) + '...';
      snippetLines = [chosen.substring(0, Math.ceil(chosen.length/2)), chosen.substring(Math.ceil(chosen.length/2))];
    }
  }

  var hookY = 410;
  ctx.fillStyle = '#1a1a1a';
  snippetLines.forEach(function (line) {
    ctx.font = 'bold 24px STSong,宋体,SimSun,serif';
    hookY = _wrapText(ctx, line, W / 2, hookY, W - 100, 40) + 48;
  });

  // QR
  var url = 'https://example.com'; 
  var qrSize = 240;
  var qrCanvas = await _qrToCanvas(url, qrSize);
  var qrX = (W - qrSize) / 2, qrY = Math.max(hookY + 40, 600);

  var pad = 14;
  ctx.fillStyle = '#f5f5f5';
  ctx.strokeStyle = '#e0e0e0';
  ctx.lineWidth = 1;
  ctx.beginPath();
  var rx = qrX - pad, ry = qrY - pad, rw = qrSize + pad * 2, rh = qrSize + pad * 2, r = 8;
  ctx.moveTo(rx + r, ry); ctx.lineTo(rx + rw - r, ry); ctx.arcTo(rx + rw, ry, rx + rw, ry + r, r);
  ctx.lineTo(rx + rw, ry + rh - r); ctx.arcTo(rx + rw, ry + rh, rx + rw - r, ry + rh, r);
  ctx.lineTo(rx + r, ry + rh); ctx.arcTo(rx, ry + rh, rx, ry + rh - r, r);
  ctx.lineTo(rx, ry + r); ctx.arcTo(rx, ry, rx + r, ry, r); ctx.closePath();
  ctx.fill(); ctx.stroke();
  ctx.drawImage(qrCanvas, qrX, qrY, qrSize, qrSize);
  
  ctx.font = '18px STSong,宋体,SimSun,serif';
  ctx.fillStyle = '#999999';
  ctx.fillText('长按扫码 · 解锁你的专属天机', W / 2, qrY + qrSize + pad + 32);

  var footY = qrY + qrSize + pad + 90;
  ctx.strokeStyle = '#e8e8e8';
  ctx.beginPath();
  ctx.moveTo(80, footY);
  ctx.lineTo(W - 80, footY);
  ctx.stroke();

  ctx.font = '26px STSong,宋体,SimSun,serif';
  ctx.fillStyle = '#000000';
  ctx.fillText('紫微斗数 · 四柱八字 · 奇门遁甲', W / 2, footY + 54);
  ctx.font = '15px Arial,sans-serif';
  ctx.fillStyle = '#aaaaaa';
  ctx.fillText('tianji-oracle', W / 2, footY + 86);

  ctx.fillStyle = '#000000';
  ctx.fillRect(0, H - 4, W, 4);
  return cv;
}

function shareReport() {
  const url = shareUrl();
  const isWeChat = /MicroMessenger/i.test(navigator.userAgent);
  if (isWeChat) {
    var btn = document.querySelector('.report-actions .btn-share');
    if (!btn) btn = document.querySelector('.btn-share');
    var orig = btn.textContent;
    btn.textContent = '生成海报中...';
    btn.disabled = true;
    generateReportPoster().then(function (cv) {
      document.getElementById('poster-img').src = cv.toDataURL('image/jpeg', 0.92);
      document.getElementById('poster-modal').style.display = 'block';
      btn.textContent = orig;
      btn.disabled = false;
    }).catch(function (e) {
      console.error(e);
      btn.textContent = orig;
      btn.disabled = false;
    });
  } else if (navigator.share) {
    navigator.share({
      title: '我的天机命格 · 天机所示',
      url: url
    });
  } else {
    navigator.clipboard.writeText(url).then(() => alert('✓ 分享链接已复制'));
  }
}


// ── Stars ──────────────────────────────────────────────────────────────────
function initStars() {
  const canvas = document.getElementById('stars');
  const ctx = canvas.getContext('2d');
  let W,
    H,
    stars = [];
  function resize() {
    W = canvas.width = window.innerWidth;
    H = canvas.height = window.innerHeight;
    stars = Array.from({
      length: 120
    }, () => ({
      x: Math.random() * W,
      y: Math.random() * H,
      r: Math.random() * 1.2 + 0.2,
      a: Math.random(),
      da: (Math.random() - .5) * 0.004,
      gold: Math.random() < 0.15
    }));
  }
  function draw() {
    ctx.clearRect(0, 0, W, H);
    stars.forEach(s => {
      s.a = Math.max(0.05, Math.min(1, s.a + s.da));
      if (s.a <= 0.05 || s.a >= 1) s.da *= -1;
      ctx.beginPath();
      ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(0,0,0,${s.a * 0.12})`;
      ctx.fill();
    });
    requestAnimationFrame(draw);
  }
  window.addEventListener('resize', resize);
  resize();
  draw();
}

// 报告区防复制：复制时加水印文字
document.addEventListener('copy', function (e) {
  var sel = window.getSelection();
  if (!sel || !sel.toString()) return;
  var node = sel.anchorNode;
  while (node && node.nodeType !== 1) node = node.parentNode;
  if (node && node.closest && node.closest('#report-body')) {
    e.preventDefault();
    var text = sel.toString();
    e.clipboardData.setData('text/plain', text + '\n\n—— 摘自天机所示命格报告 tianji-oracle');
  }
});

// ── 微信支付回调 resume ────────────────────────────────────────────────────────
(function checkResume() {
  var urlParams = new URLSearchParams(window.location.search);
  var rid = urlParams.get('resume') || localStorage.getItem('tk_resume_id');
  var access = urlParams.get('access') || localStorage.getItem('tk_resume_access');
  if (!rid) return;
  localStorage.removeItem('tk_resume_id');
  if (window.history && window.history.replaceState) {
    window.history.replaceState({
      section: 'hero'
    }, '', '/');
  }
  state.orderId = rid;
  state.accessToken = access || state.accessToken;
  var savedName = localStorage.getItem('tk_resume_name') || '';
  localStorage.removeItem('tk_resume_name');
  fetch(privateStatusUrl(rid)).then(function (r) {
    return r.json();
  }).then(function (d) {
    if (!d.access_token) throw new Error('unauthorized');
    state.accessToken = d.access_token;
    state.shareToken = d.share_token;
    var name = savedName || d.name || '命主';
    document.getElementById('rpt-name').textContent = name;
    document.getElementById('rpt-id').textContent = '天机编号 ' + rid;
    document.getElementById('prev-name').textContent = name + ' · 命格速览';
    if (d.paid) {
      showSection('report');
      window.scrollTo(0, 0);
      startGenerate(name);
    } else {
      showSection('payment');
      document.getElementById('pay-name').textContent = name;
      document.getElementById('qr-placeholder').style.display = 'flex';
      document.getElementById('qr-placeholder').innerHTML = '支付处理中...<br><span style="font-size:12px;color:var(--text-muted)">若已完成支付，点击下方确认</span>';
      document.getElementById('btn-paid').style.display = 'block';
      startPolling();
    }
  }).catch(function () {});
})();

// ── Anti-Copy ──────────────────────────────────────────────────────────────
document.addEventListener('contextmenu', function(e) {
  e.preventDefault();
});
document.addEventListener('copy', function(e) {
  e.preventDefault();
  alert('为保护命理隐私，系统已禁用长按或快捷键复制。在完整详批页面底部，已为您提供了一键【复制全文】的专属按钮。');
});

function saveToHistory(orderId, name) {
    if (!orderId) return;
    let history = [];
    try {
        history = JSON.parse(localStorage.getItem('tk_my_orders')) || [];
    } catch(e){}
    // Remove if exists
    history = history.filter(item => item.id !== orderId);
    // Add to front
    history.unshift({id: orderId, access: state.accessToken, share: state.shareToken, name: name || '命主', time: new Date().toLocaleDateString()});
    localStorage.setItem('tk_my_orders', JSON.stringify(history));
}

function showHistoryModal() {
    const history = JSON.parse(localStorage.getItem('tk_my_orders') || '[]');
    if (history.length === 0) {
        alert("暂无历史测算记录，购买成功后会自动保存到此设备中。");
        return;
    }
    
    // Create or show modal
    let modal = document.getElementById('history-modal');
    if (!modal) {
        modal = document.createElement('div');
        modal.id = 'history-modal';
        modal.style.cssText = 'position:fixed; top:50%; left:50%; transform:translate(-50%,-50%); width:90%; max-width:400px; background:#1a1a1a; border: 1px solid #d4af37; border-radius:12px; padding:20px; z-index:10000; color:#fff; box-shadow: 0 4px 20px rgba(0,0,0,0.8); display:none;';
        
        let closeBtn = document.createElement('button');
        closeBtn.textContent = '关闭';
        closeBtn.style.cssText = 'margin-top:15px; width:100%; padding:10px; background:#333; color:#fff; border:none; border-radius:8px; cursor:pointer;';
        closeBtn.onclick = () => { modal.style.display = 'none'; };
        
        let contentDiv = document.createElement('div');
        contentDiv.id = 'history-modal-content';
        
        let title = document.createElement('h3');
        title.textContent = '📜 我的历史测算';
        title.style.cssText = 'margin-top:0; color:#d4af37; text-align:center; border-bottom:1px solid #333; padding-bottom:10px;';
        
        modal.appendChild(title);
        modal.appendChild(contentDiv);
        modal.appendChild(closeBtn);
        document.body.appendChild(modal);
    }
    
    const content = document.getElementById('history-modal-content');
    content.textContent = '';
    const list = document.createElement('div');
    list.className = 'history-list';
    list.style.cssText = 'max-height:300px;overflow-y:auto;text-align:left;';
    history.forEach(item => {
      const row = document.createElement('div');
      row.className = 'history-item';
      row.style.cssText = 'padding:10px;border-bottom:1px solid #333;cursor:pointer;';
      const strong = document.createElement('strong'); strong.style.color='#d4af37'; strong.textContent=(item.name||'命主')+' 的万字详批';
      const meta = document.createElement('div'); meta.style.cssText='font-size:12px;color:#888;margin-top:4px'; meta.textContent='单号: '+item.id+' | 日期: '+item.time;
      row.append(strong,meta); row.onclick=()=>loadHistoryOrder(item.id,item.access,item.share); list.appendChild(row);
    });
    content.appendChild(list);
    modal.style.display = 'block';
}

function loadHistoryOrder(orderId, accessToken, shareToken) {
    document.getElementById('history-modal').style.display = 'none';
    state.orderId = orderId;
    state.accessToken = accessToken;
    state.shareToken = shareToken;
    localStorage.setItem('tk_resume_id', orderId);
    showSection('loading');
    runLoadingAnim();
    fetchReport();
}
