# CDP PDF 渲染引擎

## 背景

原方案依赖 WeasyPrint + Docker 生成 PDF，但用户所在公司禁止安装 Docker 和额外依赖。需要一种零依赖方案，仅利用系统已有的 Edge/Chrome 浏览器完成 HTML → PDF 渲染。

## 问题

1. Chromium `--print-to-pdf` CLI 方式无法精确控制边距（忽略 CSS `@page` 规则）
2. 生成的 PDF 左右无间距，内容被裁切
3. 需要在无 Docker、无 pip install 的环境下工作

## 方案

使用 **Chrome DevTools Protocol (CDP)** 直接与 headless 浏览器通信：

- 纯 Python 标准库实现 WebSocket 客户端（`socket` + `struct`）
- 通过 CDP `Page.printToPDF` 精确指定 A4 尺寸和毫米级边距
- 流程：启动 headless Edge → CDP 连接 → Page.navigate → 等待 loadEventFired → printToPDF

## 关键技术决策

| 决策 | 选择 | 理由 |
|------|------|------|
| PDF 引擎 | CDP over WebSocket | 零依赖、精确控制边距 |
| WebSocket 库 | 标准库 socket | 公司限制无法 pip install |
| 浏览器 | 系统 Edge/Chrome | 无需额外安装 |
| 页面加载同步 | Page.loadEventFired | 防止空白 PDF |

## 验收标准

- [x] PDF 生成非空白内容
- [x] 左右边距 ≈ 18mm，上下边距 ≈ 14mm
- [x] 零额外依赖（仅系统浏览器 + Python 标准库）
- [x] 布局不溢出、不裁切
