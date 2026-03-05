## Context

当前项目架构已有完整的渲染层（JSON → HTML → PDF），但"对话层"仅在架构图中存在，缺乏实际的 AI 行为定义。用户必须手动编写 `resume.json`，无法享受 AI 驱动的信息收集和内容优化。

**现状**：
- 渲染层：`src/generate.py` CLI 入口，接收 `resume.json` → 生成 PDF
- AI 层：仅有 `rules.mdc` 定义代码风格，无对话流程规则
- 数据模型：`src/models/resume.py` 定义了 `Resume` Pydantic 模型（8 个主要板块）

**约束**：
- AI Rules 是 CodeMaker 的配置文件，放在 `.codemaker/rules/` 目录
- 对话流程完全在 AI 层实现，不修改 Python 代码
- 输出必须符合 `Resume` Pydantic schema

## Goals / Non-Goals

**Goals:**
- 定义 AI 对话协议，让 AI 知道如何启动和执行简历生成任务
- 支持三种工作模式：从零开始、基于已有 JSON 优化、快速模式
- 追踪任务状态，支持中断后继续
- 对话结束后自动调用渲染流程

**Non-Goals:**
- 不修改现有 Python 代码（渲染层已完善）
- 不创建新的 UI 界面（使用 CodeMaker 对话窗口）
- 不支持多语言（以中文为主，英文简历内容由用户提供）

## Decisions

### Decision 1: 对话流程通过 AI Rules 文件实现

**选择**：新增 `.codemaker/rules/conversation.mdc`，定义对话流程规则

**理由**：
- CodeMaker 自动加载 `.codemaker/rules/` 下的 `.mdc` 文件作为 AI 行为指引
- 无需修改 Python 代码，完全在 AI 层实现
- 规则文件可版本控制，易于迭代

**替代方案**：
- Python 实现交互式 CLI → 增加代码复杂度，且无法利用 AI 的自然语言能力
- 使用 prompt 模板文件 → CodeMaker 不支持这种方式

### Decision 2: 任务状态追踪通过 JSON 文件实现

**选择**：在 `input/` 目录下维护 `resume.json`，通过字段是否为空判断模块完成状态

**状态判断逻辑**：
| 模块 | 完成条件 |
|------|----------|
| `meta` | `target_position` 非空 |
| `basic_info` | `name` 非空 |
| `summary` | 非空字符串 |
| `work_experience` | 至少 1 条且有 bullets |
| `projects` | 至少 1 条（可选模块） |
| `education` | 至少 1 条 |
| `skills` | 至少 1 个分类 |
| `additional` | （可选模块，不影响完成状态） |

**理由**：
- 复用现有 `Resume` 模型，无需额外状态文件
- JSON 文件本身就是"中间状态"，随时可继续
- 用户可直接编辑 JSON 补充信息

**替代方案**：
- 新增独立状态文件 `resume.state.json` → 增加复杂度，需要同步两个文件
- 内存状态 → 会话断开后丢失

### Decision 3: 对话阶段划分为 5 个阶段

```
[启动] → [信息收集] → [内容优化] → [容量检查] → [渲染]
```

| 阶段 | AI 行为 |
|------|---------|
| **启动** | 识别触发指令（`/resume`、"帮我做简历"等），检查是否存在 `input/resume.json`，决定工作模式 |
| **信息收集** | 按模块引导用户提供信息，每次聚焦 1-2 个模块，支持用户主动跳转 |
| **内容优化** | 根据目标岗位润色 bullet points，确保 STAR 格式，控制字数 |
| **容量检查** | 调用 `capacity_checker` 逻辑评估一页适配，建议删减或补充 |
| **渲染** | 保存 JSON，执行 `python -m src.generate` 生成预览和 PDF |

### Decision 4: 触发指令设计

**主触发**：
- `/resume` — 启动对话流程
- "帮我做简历"、"生成简历"、"一简" — 自然语言触发

**子指令**：
- `/resume status` — 查看当前进度
- `/resume preview` — 立即生成预览（跳过未完成检查）
- `/resume reset` — 清空重新开始

### Decision 5: 内容约束规则（一页保障）

AI 在收集和优化阶段需遵守以下约束：

| 约束项 | 上限 |
|--------|------|
| 工作经历段数 | ≤ 3 段 |
| 每段 bullet 数 | ≤ 3 条 |
| bullet 平均字数 | ≤ 60 字 |
| 项目经历段数 | ≤ 2 段 |

超出时 AI 应主动建议删减，而非等待渲染失败。

## Risks / Trade-offs

| 风险 | 缓解措施 |
|------|----------|
| **AI 可能忽略 Rules 文件** | 在 `rules.mdc` 中添加交叉引用，确保 `conversation.mdc` 被加载 |
| **JSON 格式错误导致 Pydantic 校验失败** | AI 在保存前用 `Resume.model_validate()` 逻辑验证，给出友好错误提示 |
| **用户信息不足导致内容过少** | 容量检查阶段提示 UNDERFILLED，建议补充 |
| **多轮对话中状态丢失** | JSON 文件持久化，每次保存最新状态 |
| **自然语言触发误识别** | 限定关键词组合，避免单个词触发 |

## File Structure

```
.codemaker/
└── rules/
    ├── rules.mdc              # 现有：代码风格规则
    └── conversation.mdc       # 新增：对话流程规则
input/
└── resume.json                # 默认输出/输入路径
```

## Open Questions

1. **是否需要支持多份简历？** — 当前设计假设单份简历（`input/resume.json`），多份需要路径参数
2. **对话历史是否需要持久化？** — 当前依赖 CodeMaker 会话，断开后重新加载 JSON 继续
