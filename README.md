# 天机所示 (Fortune Almanac / BaZi Oracle)

一套完整可自托管的**传统命理排盘 + AI 深度流式解读 Web 应用**，包含四柱八字排盘、大运流年推演、姓名五格数理测算、七大命理体系合参与现代中式极简前端界面。

---

## 核心功能

- **四柱八字精密排盘**（`backend/bazi_engine.py`）：真太阳时/节气交节、十神、藏干、神煞、五行旺衰与用神喜忌计算。
- **大运流年推演**（`backend/dayun_calc.py`）：起运岁数、大运排布与流年吉凶推演。
- **姓名测算与多维合参**（`backend/name_fortune.py` + `backend/oracle_engine.py`）：姓名笔画五行、多维度命格结构化计算。
- **AI 流式长报告生成**（`backend/ai_service.py`）：兼容 OpenAI / DeepSeek / 硅基流动等任意流式大模型接口，实时打字机输出命格详批，支持生成分享海报与邮件投递。
- **开箱即用**：内置完整前端静态资源（`frontend/` + `static/`）与本地 SQLite 持久层，无需配置 Nginx 即可本地一键启动。

---

## 快速启动

```bash
git clone https://github.com/imarisker/fortune-almanac.git
cd fortune-almanac

python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
# source .venv/bin/activate

pip install -r backend/requirements.txt
cp .env.example .env
# 在 .env 中填入你的大模型 SF_API_KEY（支持 SiliconFlow / DeepSeek / OpenAI 兼容接口）

python backend/app.py
```

启动后浏览器访问：`http://127.0.0.1:5003`

---

## 目录结构

```text
├── backend/
│   ├── app.py              # Flask 主入口（含本地静态托管）
│   ├── bazi_engine.py      # 四柱八字排盘与五行十神核心引擎
│   ├── dayun_calc.py       # 节气与大运流年推演
│   ├── name_fortune.py     # 姓名数理与五行分析
│   ├── oracle_engine.py    # 综合命理推演引擎
│   ├── ai_service.py       # OpenAI 兼容大模型流式推理客户端
│   ├── routes_oracle.py    # 测算、订单、分享与报告接口
│   ├── routes_admin.py     # 管理后台路由
│   ├── payment.py          # 可选易支付接口封装
│   ├── email_service.py    # 可选 Resend 报告邮件投递
│   └── config.py           # 环境变量配置
├── frontend/               # 主站前端 (HTML / CSS / JS)
├── static/                 # 静态样式与图片素材
└── .env.example            # 环境变量配置模板
```

---

## 免责声明

本项目仅供传统文化研究、算法学习与娱乐体验，不构成任何人生、医疗、法律或投资决策建议。请合理合法使用。
