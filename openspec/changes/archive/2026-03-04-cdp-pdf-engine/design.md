# CDP PDF 渲染引擎 — 技术设计

## 架构

```
generate_pdf(html, output_path)
  │
  ├── _find_browser()          # 定位系统 Edge/Chrome
  ├── _find_free_port()        # 随机端口避免冲突
  ├── subprocess.Popen(...)    # 启动 headless 浏览器
  ├── _wait_for_page_target()  # HTTP 轮询 /json 端点
  │
  ├── SimpleWebSocket          # 纯标准库 WebSocket 客户端
  │     ├── connect()          # TCP + HTTP Upgrade 握手
  │     ├── send_command()     # CDP JSON-RPC 发送
  │     ├── wait_for_response()# 按 ID 匹配响应
  │     └── wait_for_event()   # 等待异步事件
  │
  ├── CDP 流程:
  │     ├── Page.enable
  │     ├── Page.navigate → html_url
  │     ├── 等待 Page.loadEventFired
  │     ├── sleep(0.5)  # CSS 渲染缓冲
  │     └── Page.printToPDF (带精确边距参数)
  │
  └── base64 decode → 写入 PDF 文件
```

## 核心文件

- `src/generator/playwright_pdf_generator.py` — CDP PDF 生成器（主要修改）
- `src/templates/classic/style.css` — 布局修复（overflow/text-overflow）

## 边距参数 (英寸)

| 参数 | 值 | 毫米等值 |
|------|-----|---------|
| marginTop | 0.55 | ~14mm |
| marginBottom | 0.55 | ~14mm |
| marginLeft | 0.71 | ~18mm |
| marginRight | 0.71 | ~18mm |

## 关键问题与解决

1. **空白 PDF** — 原因：printToPDF 在页面渲染前调用。解决：先 navigate 再等待 loadEventFired
2. **连接到扩展页** — 原因：CDP targets 包含浏览器扩展。解决：过滤 `type="page"`
3. **CLI 边距无效** — 原因：`--print-to-pdf` 忽略 CSS @page。解决：改用 CDP API
