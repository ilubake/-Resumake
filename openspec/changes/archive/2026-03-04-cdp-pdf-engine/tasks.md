# CDP PDF 渲染引擎 — 任务清单

## 已完成

- [x] 实现 SimpleWebSocket 纯标准库 WebSocket 客户端
- [x] 实现 CDP 浏览器发现与启动逻辑
- [x] 实现 Page.navigate → loadEventFired → printToPDF 流程
- [x] 配置精确 A4 边距参数（上下14mm、左右18mm）
- [x] 修复空白 PDF 问题（等待页面加载完成）
- [x] 修复 CDP target 过滤（跳过扩展页面）
- [x] 修复 CSS 布局溢出（overflow:hidden, text-overflow:ellipsis）
- [x] 端到端验证：生成 145KB 非空 PDF，边距正确
