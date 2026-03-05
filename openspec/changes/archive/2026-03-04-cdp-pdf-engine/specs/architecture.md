# architecture — Delta Spec

## 变更: cdp-pdf-engine

### 修改: 架构总览

原方案中 Docker + WeasyPrint 的渲染层替换为本地 CDP 方案：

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

### 修改: 设计决策表

| # | 决策项 | 原选择 | 新选择 |
|---|--------|--------|--------|
| 5 | PDF 生成 | WeasyPrint | CDP Page.printToPDF (系统浏览器) |
| 19 | 运行环境 | Docker 容器化 | 本地 Python + 系统浏览器 |
| 20 | 中文字体 | Noto Sans CJK (思源黑体) | 系统字体 |

### 修改: 一页保障策略

第 3 层兜底机制更新：

> 3. **渲染验证 (兜底)** — CDP printToPDF 渲染后检查页数，超出则逐级压缩，最多循环3次

### 修改: 项目结构

`pdf_generator.py` 替换为 `playwright_pdf_generator.py` (CDP 实现)：

```
src/generator/
  ├─ renderer.py                # Jinja2 HTML 渲染
  ├─ playwright_pdf_generator.py # CDP PDF 生成 (系统浏览器)
  └─ page_fitter.py             # 一页适配逻辑
```

移除 `Dockerfile` 和 `docker-compose.yml`（不再需要）。
