# content-capacity-check Specification

## Purpose
TBD - created by archiving change add-info-confirmation-gate. Update Purpose after archive.
## Requirements
### Requirement: 容量检查函数返回结构化结果

系统 SHALL 提供 `check_capacity(resume: Resume) -> CapacityResult` 纯函数，输入 Resume 模型实例，返回包含容量等级和详细统计的结构化结果。

`CapacityResult` 数据类 SHALL 包含以下字段：
- `level: CapacityLevel` — 容量等级枚举
- `work_count: int` — 工作经历段数
- `total_bullets: int` — 所有板块 bullet 总数（work_experience.bullets + projects.bullets + education.highlights）
- `avg_bullet_len: float` — bullet 平均字符数
- `filled_sections: int` — 非空板块数
- `reasons: list[str]` — 命中的饱和原因列表（仅 SATURATED 时非空）

#### Scenario: 正常简历返回 GOOD
- **WHEN** 传入一份包含 2 段工作经历、8 条 bullet、5 个非空板块的 Resume
- **THEN** 返回 `CapacityResult` 且 `level == CapacityLevel.GOOD`，`reasons` 为空列表

#### Scenario: 空简历返回 UNDERFILLED
- **WHEN** 传入一份仅有姓名的 Resume（非空板块 < 3）
- **THEN** 返回 `CapacityResult` 且 `level == CapacityLevel.UNDERFILLED`

---

### Requirement: 饱和判定规则

系统 SHALL 按以下阈值判定内容饱和（`SATURATED`），任一条件命中即判定：

| 条件 | 阈值 | 常量名 |
|------|------|--------|
| 工作经历段数 | ≥ 3 | `MAX_WORK_ENTRIES` |
| 总 bullet 数 | ≥ 12 | `MAX_TOTAL_BULLETS` |
| bullet 平均字符数 | > 60 | `MAX_AVG_BULLET_LEN` |
| 非空板块数 | ≥ 6 | `MAX_FILLED_SECTIONS` |

非空板块的判定方式：`summary` 非空算 1 个，`work_experience` 列表非空算 1 个，以此类推，共 6 个可能的板块（summary, work_experience, projects, education, skills.categories, additional）。

#### Scenario: 工作经历达到 3 段触发饱和
- **WHEN** Resume 包含 3 段工作经历，其余指标未超限
- **THEN** `level == CapacityLevel.SATURATED`，`reasons` 包含工作经历饱和的说明

#### Scenario: 总 bullet 达到 12 条触发饱和
- **WHEN** Resume 的 work_experience + projects + education 的 bullets/highlights 总数为 12
- **THEN** `level == CapacityLevel.SATURATED`

#### Scenario: bullet 平均字符数超过 60 触发饱和
- **WHEN** Resume 所有 bullet 的平均长度为 65 个字符
- **THEN** `level == CapacityLevel.SATURATED`

#### Scenario: 非空板块达到 6 个触发饱和
- **WHEN** Resume 的 summary、work_experience、projects、education、skills、additional 全部非空
- **THEN** `level == CapacityLevel.SATURATED`

#### Scenario: 多条件同时命中
- **WHEN** Resume 同时满足工作经历 ≥ 3 和 bullet ≥ 12
- **THEN** `level == CapacityLevel.SATURATED`，`reasons` 包含两条饱和原因

---

### Requirement: 不足判定规则

系统 SHALL 按以下条件判定内容不足（`UNDERFILLED`），全部满足才判定：
- 非空板块数 < 3
- 且总 bullet 数 < 4

#### Scenario: 极简简历判定为不足
- **WHEN** Resume 仅有 basic_info 和 1 段 work_experience（2 条 bullet），其余板块为空
- **THEN** `level == CapacityLevel.UNDERFILLED`

#### Scenario: 板块少但 bullet 够不算不足
- **WHEN** Resume 仅有 2 个非空板块，但总 bullet 数为 6
- **THEN** `level == CapacityLevel.GOOD`（不是 UNDERFILLED）

---

### Requirement: CLI 容量确认交互

`main()` 流程 SHALL 在加载 JSON 之后、渲染 HTML 之前调用 `check_capacity()`，并根据容量等级执行不同行为：

- `UNDERFILLED`: 打印 `[提示] 简历内容较少（N 个板块 / M 条描述），建议补充更多经历` 后继续，不阻断
- `GOOD`: 打印容量统计，交互询问 `"信息是否已完整？(y=继续生成 / n=退出去补充)"`
- `SATURATED`: 打印 `[提示] 简历内容已达一页上限（原因: ...），将直接进入渲染` 后自动继续，不询问

`--yes` 参数 SHALL 跳过 `GOOD` 等级的交互确认。

#### Scenario: GOOD 等级用户确认继续
- **WHEN** 容量等级为 GOOD 且用户输入 y
- **THEN** 流程继续进入 HTML 渲染

#### Scenario: GOOD 等级用户选择退出
- **WHEN** 容量等级为 GOOD 且用户输入 n
- **THEN** 打印 `[取消] 请补充信息后重新运行`，退出码 0

#### Scenario: SATURATED 等级自动继续
- **WHEN** 容量等级为 SATURATED
- **THEN** 不弹出交互询问，打印饱和提示后自动继续渲染

#### Scenario: --yes 跳过确认
- **WHEN** 使用 `--yes` 参数且容量等级为 GOOD
- **THEN** 不弹出交互询问，自动继续

