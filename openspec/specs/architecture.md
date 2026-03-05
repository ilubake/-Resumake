# 一简 Resumake — 架构设计

## 产品定位

AI 驱动的一页简历生成器。在 CodeMaker 对话窗口中通过 AI 收集信息、智能追问、优化内容，调用 Python 渲染层生成严格一页的 PDF 简历。

## 架构总览

```
CodeMaker 对话 (AI 层)
  ├─ 信息收集 & 追问
  ├─ 内容优化 & JD 匹配筛选
  ├─ 生成/修改 JSON
  └─ 调用 python → 渲染 PDF

本地渲染层 (零依赖)
  ├─ Python 3.11
  ├─ Pydantic 数据校验
  ├─ Jinja2 HTML 渲染
  ├─ CDP PDF 生成 (系统 Edge/Chrome headless)
  │   ├─ 纯标准库 WebSocket 客户端
  │   ├─ Page.navigate → loadEventFired → printToPDF
  │   └─ 精确边距控制 (A4, 上下14mm 左右18mm)
  └─ 系统字体

磁盘 (数据层)
  └─ output/{name}_{position}/
      ├─ resume.json
      ├─ resume.html (预览)
      └─ resume.pdf
```

## 21 项设计决策

| # | 决策项 | 选择 |
|---|--------|------|
| 1 | 输入方式 | 混合式 (自由输入 + AI 追问) |
| 2 | 对话引擎 | CodeMaker AI 会话 |
| 3 | 编程语言 | Python 3.11 |
| 4 | 输出格式 | PDF (严格一页) |
| 5 | PDF 生成 | CDP Page.printToPDF (系统 Edge/Chrome) |
| 6 | 模板系统 | Jinja2 + HTML/CSS |
| 7 | 语言支持 | 中文为主，兼顾英文 |
| 8 | 模板风格 | 先做经典模板 |
| 9 | 内容筛选 | AI 根据目标岗位智能筛选 |
| 10 | 一页保障 | 三层混合策略 (AI控量 + CSS弹性 + 渲染验证) |
| 11 | 数据结构 | 固定字段 JSON |
| 12 | 数据持久化 | JSON 文件写入磁盘 |
| 13 | 迭代架构 | MVVM (数据驱动, 预览→确认→渲染) |
| 14 | 内容修改预览 | JSON Diff 文本展示 |
| 15 | 样式修改预览 | HTML 浏览器预览 |
| 16 | AI 追问策略 | 分阶段 (锚定→扫描→深挖→收敛) |
| 17 | 量化引导 | STAR 法则 |
| 18 | 追问温度 | 每轮 2-3 问，最多 3-4 轮 |
| 19 | 运行环境 | 本地 Python + 系统浏览器 |
| 20 | 中文字体 | 系统字体 |
| 21 | AI 问答风格 | 务实直接，不啰嗦 |

## 用户旅程

1. **目标锚定** — 用户提供目标岗位/JD
2. **语料倾倒** — 用户自由输入经历信息
3. **智能追问** — AI 分阶段追问补充细节 (2-4 轮)
4. **生成预览** — AI 生成 JSON → HTML 预览
5. **确认渲染** — 用户确认 → Docker 生成 PDF
6. **迭代优化** — 修改内容/样式 → 预览 → 确认 → 重新渲染

## 一页保障策略

三层混合防线：

1. **AI 层 (主动控制)** — 内容容量约束：工作经历最多3段/每段最多3条bullet/每条最多80字
2. **CSS 弹性 (自动适配)** — 三档排版：comfortable/standard/compact，渐进压缩字号、行高、间距
3. **渲染验证 (兜底)** — CDP printToPDF 渲染后检查页数，超出则逐级压缩，最多循环3次

## MVVM 迭代架构

- **Model**: resume.json (Single Source of Truth)
- **ViewModel**: AI 层 (数据处理) + Jinja2 (HTML 渲染)
- **View**: HTML 预览 (Virtual DOM，轻量快速) / PDF 输出 (Real DOM，最终产物)

修改流程：
- 内容修改 → AI 修改 JSON → 展示 Diff 预览 → 确认 → 渲染 PDF
- 样式修改 → AI 修改 meta → 生成 HTML 预览 (浏览器打开) → 确认 → 渲染 PDF

## 项目结构

```
-Resumake/
├── README.md
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── src/
│   ├── __init__.py
│   ├── models/
│   │   ├── __init__.py
│   │   └── resume.py            # Pydantic 数据模型
│   ├── generator/
│   │   ├── __init__.py
│   │   ├── renderer.py                # Jinja2 HTML 渲染
│   │   ├── playwright_pdf_generator.py # CDP PDF 生成 (系统浏览器)
│   │   └── page_fitter.py             # 一页适配逻辑
│   ├── templates/
│   │   └── classic/
│   │       ├── template.html
│   │       └── style.css
│   └── generate.py              # CLI 入口
├── output/
│   └── .gitkeep
└── openspec/
    ├── config.yaml
    └── specs/
        ├── architecture.md
        └── data-model.md
```

## AI 追问策略

四阶段模型，务实风格：

1. **Phase 0 — 目标锚定**: "投什么岗位？有 JD 直接贴"
2. **Phase 1 — 广度扫描**: "把经历都告诉我，什么形式都行"，AI 构建信息地图 (已有/模糊/缺失)
3. **Phase 2 — 深度挖掘**: 按优先级追问——缺失必要信息 → JD 相关但模糊的经历 → 潜在亮点。用 STAR 法则引导量化
4. **Phase 3 — 收敛确认**: "信息够了，生成第一版"