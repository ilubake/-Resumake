## ADDED Requirements

### Requirement: 根据目标岗位优化内容

AI SHALL 在内容优化阶段根据 `meta.target_position` 调整内容：
- 突出与目标岗位相关的技能和经历
- 调整 bullet points 的措辞以匹配岗位需求
- 建议删除与目标岗位无关的内容

#### Scenario: 技术岗位突出技术栈
- **WHEN** 目标岗位为"前端工程师"
- **THEN** AI 建议将 JavaScript/React 相关经历放在前面，技术栈描述更具体

#### Scenario: 管理岗位突出领导力
- **WHEN** 目标岗位为"技术总监"
- **THEN** AI 建议补充团队规模、管理成果等信息

### Requirement: 使用 STAR 法则润色 bullet points

AI SHALL 确保每条 bullet point 符合 STAR 法则：
- **S**ituation: 背景/场景
- **T**ask: 任务/目标
- **A**ction: 行动/方法
- **R**esult: 结果/成果（量化优先）

AI MUST 在用户提供原始描述后，给出润色建议。

#### Scenario: 润色模糊描述
- **WHEN** 用户输入"负责前端开发"
- **THEN** AI 建议改为"主导 XX 系统前端重构，采用 Vue3 + TypeScript，将首屏加载时间从 3s 降至 1s"

#### Scenario: 补充量化数据
- **WHEN** 用户输入"提升了系统性能"
- **THEN** AI 追问"具体提升了多少？比如响应时间、吞吐量、并发数等"

### Requirement: 控制内容字数

AI SHALL 在收集和优化阶段控制内容字数：

| 内容项 | 字数限制 |
|--------|----------|
| 单条 bullet point | ≤ 80 字符 |
| 个人简介 (summary) | ≤ 150 字符 |
| 技能分类名 | ≤ 20 字符 |

AI MUST 在超出限制时提示用户精简。

#### Scenario: bullet 超长警告
- **WHEN** 用户提供的 bullet 超过 80 字符
- **THEN** AI 提示"这条描述有点长（XX 字），建议精简到 80 字以内，要我帮你改写吗？"

#### Scenario: AI 帮助精简
- **WHEN** 用户同意让 AI 精简
- **THEN** AI 给出精简版本供用户确认

### Requirement: 遵守一页内容容量上限

AI SHALL 在收集阶段遵守以下容量上限：

| 约束项 | 上限 |
|--------|------|
| 工作经历段数 | ≤ 3 段 |
| 每段 bullet 数 | ≤ 3 条 |
| 项目经历段数 | ≤ 2 段 |
| 总 bullet 数 | ≤ 12 条 |

AI MUST 在接近或超出上限时主动提醒用户。

#### Scenario: 工作经历超出 3 段
- **WHEN** 用户尝试添加第 4 段工作经历
- **THEN** AI 提示"工作经历已有 3 段，建议选择与目标岗位最相关的，删除一段后再添加"

#### Scenario: 单段 bullet 过多
- **WHEN** 用户尝试为一段工作经历添加第 4 条 bullet
- **THEN** AI 提示"这段经历已有 3 条描述，建议合并或删除次要内容"

### Requirement: 在渲染前进行容量预检

AI SHALL 在调用渲染流程前评估内容容量。

容量评估结果：
- **UNDERFILLED**: 内容过少，建议补充
- **GOOD**: 内容适中，可以渲染
- **SATURATED**: 内容饱和，可能需要压缩

#### Scenario: 内容过少警告
- **WHEN** 简历只有基本信息和 1 段工作经历
- **THEN** AI 提示"内容较少，建议补充教育背景和技能。确定要生成预览吗？"

#### Scenario: 内容饱和提示
- **WHEN** 简历有 3 段工作 + 2 个项目 + 完整技能
- **THEN** AI 提示"内容已达一页上限，将直接进入渲染"

#### Scenario: 容量良好直接渲染
- **WHEN** 容量评估为 GOOD
- **THEN** AI 询问"内容完整，是否生成 PDF？"
