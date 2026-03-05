## ADDED Requirements

### Requirement: 通过 JSON 字段判断模块完成状态

AI SHALL 通过检查 `resume.json` 中各字段的值来判断模块是否完成：

| 模块 | 完成条件 |
|------|----------|
| `meta` | `target_position` 非空字符串 |
| `basic_info` | `name` 非空字符串 |
| `summary` | 非空字符串 |
| `work_experience` | 数组长度 ≥ 1 且第一条有 `bullets` |
| `projects` | 数组长度 ≥ 1（可选模块，空数组不阻塞流程） |
| `education` | 数组长度 ≥ 1 |
| `skills` | `categories` 数组长度 ≥ 1 |
| `additional` | （可选模块，不纳入完成度计算） |

#### Scenario: 检测到基本信息已填写
- **WHEN** JSON 中 `basic_info.name` 为 "张三"
- **THEN** AI 判定基本信息模块已完成

#### Scenario: 检测到工作经历未完成
- **WHEN** JSON 中 `work_experience` 为空数组 `[]`
- **THEN** AI 判定工作经历模块未完成

#### Scenario: 工作经历存在但无 bullet
- **WHEN** JSON 中 `work_experience[0].bullets` 为空数组
- **THEN** AI 判定工作经历模块未完成，提示补充描述

### Requirement: 显示进度摘要

AI SHALL 在以下时机显示进度摘要：
- 对话启动时
- 用户发送 `/resume status` 时
- 完成一个模块后

进度摘要 MUST 包含：
- 各必填模块的完成状态（✓ / ✗）
- 已完成模块数 / 总必填模块数
- 下一步建议

#### Scenario: 显示进度表格
- **WHEN** 用户发送 `/resume status`
- **THEN** AI 输出类似以下格式：
  ```
  简历进度：4/6 模块完成
  ✓ 目标岗位   ✓ 基本信息   ✓ 个人简介
  ✗ 工作经历   ✓ 教育背景   ✗ 技能
  
  下一步：补充工作经历
  ```

#### Scenario: 完成模块后自动更新
- **WHEN** 用户完成工作经历填写
- **THEN** AI 确认保存，并显示"✓ 工作经历已完成，进度 5/6"

### Requirement: 支持断点续做

AI SHALL 在对话启动时自动加载现有 `input/resume.json`，恢复上次进度。

AI MUST 在加载后告知用户当前状态和可选操作：
- 继续未完成的模块
- 修改已完成的模块
- 重新开始

#### Scenario: 恢复上次进度
- **WHEN** 用户重新打开对话，JSON 中已有 3 个模块完成
- **THEN** AI 提示"检测到已有进度（3/6），是否继续？"

#### Scenario: 修改已完成模块
- **WHEN** 用户说"我想修改工作经历"
- **THEN** AI 显示当前工作经历内容，允许编辑

### Requirement: 每次交互后保存 JSON

AI SHALL 在用户提供有效信息后立即保存到 `input/resume.json`。

保存 MUST 遵循以下规则：
- 仅更新用户明确提供的字段
- 保留其他字段的现有值
- 使用 UTF-8 编码
- 使用 2 空格缩进

#### Scenario: 增量保存不覆盖
- **WHEN** 用户提供基本信息后，JSON 中已有 `meta.target_position`
- **THEN** AI 保存时保留 `meta.target_position`，仅更新 `basic_info`

#### Scenario: 保存后确认
- **WHEN** AI 成功保存 JSON
- **THEN** AI 简短确认"已保存"并继续下一步
