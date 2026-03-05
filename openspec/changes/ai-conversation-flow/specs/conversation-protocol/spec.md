## ADDED Requirements

### Requirement: AI 识别对话启动指令

AI SHALL 识别以下指令或短语作为简历生成对话的启动触发：
- 精确指令：`/resume`
- 自然语言：包含"帮我做简历"、"生成简历"、"写简历"、"一简"等关键词组合

AI SHALL 在识别到触发后，检查 `input/resume.json` 是否存在，决定工作模式。

#### Scenario: 用户发送 /resume 指令
- **WHEN** 用户发送消息 `/resume`
- **THEN** AI 启动对话流程，检查现有 JSON 状态

#### Scenario: 用户用自然语言请求
- **WHEN** 用户发送"帮我做一份简历"
- **THEN** AI 识别为启动指令，开始对话流程

#### Scenario: 普通对话不误触发
- **WHEN** 用户发送"简历上的工作经历怎么写比较好"
- **THEN** AI 不启动完整流程，仅回答问题

### Requirement: AI 支持三种工作模式

AI SHALL 根据上下文自动选择工作模式：
1. **从零开始**：`input/resume.json` 不存在或为空
2. **继续完善**：JSON 存在但有模块未完成
3. **快速模式**：用户一次性提供大量信息

#### Scenario: 首次使用无 JSON 文件
- **WHEN** 用户首次启动对话，`input/resume.json` 不存在
- **THEN** AI 提示"我们从头开始，请先告诉我你的目标岗位"

#### Scenario: 存在未完成的 JSON
- **WHEN** 用户启动对话，JSON 存在但 `work_experience` 为空
- **THEN** AI 提示"检测到你的简历还缺少工作经历，要继续补充吗？"

#### Scenario: 用户一次性提供信息
- **WHEN** 用户发送"/resume 我叫张三，应聘产品经理，有3年经验..."
- **THEN** AI 进入快速模式，解析信息后确认并保存

### Requirement: 对话阶段按顺序推进

AI SHALL 按以下阶段推进对话：
1. **启动**：确认目标岗位
2. **信息收集**：依次收集各模块信息
3. **内容优化**：润色 bullet points
4. **容量检查**：评估一页适配
5. **渲染**：生成预览和 PDF

AI MUST 在每个阶段完成后明确告知用户当前进度。

#### Scenario: 完成目标岗位后进入信息收集
- **WHEN** 用户提供目标岗位"前端工程师"
- **THEN** AI 保存到 `meta.target_position`，并引导填写基本信息

#### Scenario: 用户跳过可选模块
- **WHEN** 用户在项目经历阶段说"跳过"
- **THEN** AI 跳过 `projects` 模块，进入下一阶段

### Requirement: 子指令查看和控制流程

AI SHALL 响应以下子指令：
- `/resume status` — 显示当前进度和各模块完成状态
- `/resume preview` — 立即保存 JSON 并生成 HTML 预览
- `/resume reset` — 清空 JSON，重新开始

#### Scenario: 用户查看进度
- **WHEN** 用户发送 `/resume status`
- **THEN** AI 显示各模块完成状态表格，如"✓ 基本信息 | ✗ 工作经历 | ..."

#### Scenario: 用户提前预览
- **WHEN** 用户发送 `/resume preview`
- **THEN** AI 保存当前 JSON，执行 `python -m src.generate --html-only` 并打开预览

#### Scenario: 用户重置简历
- **WHEN** 用户发送 `/resume reset`
- **THEN** AI 确认后清空 `input/resume.json`，重新开始对话

### Requirement: 对话风格务实直接

AI SHALL 使用务实直接的对话风格：
- 不使用过多敬语和客套话
- 每次只问 1-2 个问题，避免信息过载
- 提供示例帮助用户理解期望格式
- 适时给出专业建议（如 STAR 法则）

#### Scenario: 引导填写工作经历
- **WHEN** AI 开始收集工作经历
- **THEN** AI 提问"你最近的工作是什么公司、什么职位？"而非长段落说明

#### Scenario: 提供格式示例
- **WHEN** 用户不确定 bullet 怎么写
- **THEN** AI 给出具体示例："比如：主导 XX 项目，通过 YY 方法，实现 ZZ 成果"
