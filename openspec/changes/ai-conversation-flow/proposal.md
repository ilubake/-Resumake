## Why

当前项目有完整的渲染流水线（JSON → HTML → PDF），但缺少"内容生成"环节。用户必须手动编写 `resume.json`，这对非技术用户不友好，也无法发挥 AI 在内容优化、岗位匹配方面的能力。

需要一个 AI 对话流程，在 CodeMaker 会话窗口中引导用户完成简历内容的收集、整理和优化，最终生成符合项目数据模型的 `resume.json`。

## What Changes

- **新增 AI 对话协议**：定义 AI 如何引导用户完成简历信息收集的标准流程
- **新增任务状态追踪**：记录哪些模块已完成、哪些待补充，支持中断后继续
- **新增 AI Rules 文件**：在 `.codemaker/rules/` 下添加对话流程规则，让 AI 知道如何启动和执行简历生成任务
- **支持三种工作模式**：
  - 从零开始：引导用户填写所有信息
  - 基于已有 JSON：加载现有文件，优化或补充内容
  - 快速模式：用户一次性提供信息，AI 整理成 JSON
- **对话结束后自动调用渲染流程**：生成 HTML 预览，用户确认后生成 PDF

## Capabilities

### New Capabilities

- `conversation-protocol`: AI 对话协议——定义对话启动方式（指令/关键词）、对话阶段划分、每阶段的引导策略、追问逻辑
- `task-state-tracking`: 任务状态追踪——记录各模块（basic_info/work/projects/skills 等）的完成状态，支持断点续做
- `content-optimization`: 内容优化能力——根据目标岗位智能筛选、润色 bullet points，确保符合一页限制

### Modified Capabilities

（无现有 spec 需要修改）

## Impact

- **新增文件**：
  - `.codemaker/rules/conversation.mdc` — AI 对话规则
  - `input/resume.json` 作为默认输出路径（用户可自定义）
- **依赖现有组件**：
  - `src/models/resume.py` — 数据模型定义（AI 生成的 JSON 必须符合此 schema）
  - `src/generator/capacity_checker.py` — AI 需要在生成过程中评估内容容量
  - `src/generate.py` — 对话完成后调用此入口生成 PDF
- **无代码改动**：本功能完全通过 AI Rules 实现，不修改 Python 代码
