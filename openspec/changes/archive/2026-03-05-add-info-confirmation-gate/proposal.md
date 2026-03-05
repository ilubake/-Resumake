## Why

当前流程在 AI 收集完用户信息后直接生成 JSON 并渲染，没有给用户明确的"信息是否齐全"确认点。用户可能还有补充，也可能已经提供了超出一页 A4 承载量的内容却不自知。需要一个基于物理容量的信息确认关卡：用户确认无补充则继续，内容已达一页上限则强制截止。

## What Changes

- **新增信息完整性确认环节**：HTML 预览前，对用户收集到的信息进行容量评估，明确告知用户当前信息状态（充足 / 有余量 / 已饱和），由用户决定是否继续补充
- **新增内容容量检查器**：基于 Pydantic Resume 模型，按一页 A4 物理上限计算内容容量占比，输出容量等级（`underfilled` / `good` / `saturated`）
- **强制截止条件**：当容量达到 `saturated` 时，不再接受补充，直接进入渲染流程。具体阈值：
  - 工作经历 ≥ 3 段 → 饱和
  - 总 bullet 数 ≥ 12 条 → 饱和
  - 任意 bullet 均值 > 60 字 → 饱和
  - 板块数 ≥ 6 个非空板块 → 饱和
  - 以上任一命中即判定 `saturated`
- **容量等级定义**：
  - `underfilled`：非空板块 < 3 或总 bullet < 4，提示用户补充
  - `good`：未触发 saturated 且不 underfilled，询问用户是否还有补充
  - `saturated`：命中任一饱和条件，告知用户已达上限，强制继续

## Capabilities

### New Capabilities
- `content-capacity-check`: 基于一页 A4 物理上限的内容容量检查器，输入 Resume 模型，输出容量等级与详细统计

### Modified Capabilities
_无。此变更不修改现有 spec 的行为约束，仅在现有流水线中插入新环节。_

## Impact

- **新增模块**: `src/generator/capacity_checker.py` — 容量检查逻辑
- **修改模块**: `src/generate.py` — `main()` 流程中插入确认环节（第 2 步预览前）
- **新增测试**: `tests/test_capacity_checker.py`
- **规则更新**: `.codemaker/rules/rules.mdc` — 流水线步骤从 5 步扩展为 6 步
- **依赖**: 无新依赖，仅使用 Pydantic 模型字段计数
