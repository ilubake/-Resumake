## 1. 数据模型 & 枚举

- [x] 1.1 在 `src/generator/capacity_checker.py` 中定义 `CapacityLevel` 枚举（`UNDERFILLED` / `GOOD` / `SATURATED`），继承 `(str, Enum)`
- [x] 1.2 在 `src/generator/capacity_checker.py` 中定义 `CapacityResult` 数据类（`level`, `work_count`, `total_bullets`, `avg_bullet_len`, `filled_sections`, `reasons`）
- [x] 1.3 定义饱和阈值常量：`MAX_WORK_ENTRIES=3`, `MAX_TOTAL_BULLETS=12`, `MAX_AVG_BULLET_LEN=60`, `MAX_FILLED_SECTIONS=6`

## 2. 容量检查核心逻辑

- [x] 2.1 实现 `check_capacity(resume: Resume) -> CapacityResult` 纯函数
- [x] 2.2 实现非空板块计数逻辑（summary, work_experience, projects, education, skills.categories, additional 共 6 个）
- [x] 2.3 实现总 bullet 统计（work_experience.bullets + projects.bullets + education.highlights）
- [x] 2.4 实现 bullet 平均字符数计算（总字符 / 总条数，无 bullet 时为 0）
- [x] 2.5 实现饱和判定：任一阈值命中即 SATURATED，收集所有命中原因到 `reasons`
- [x] 2.6 实现不足判定：非空板块 < 3 且总 bullet < 4 时为 UNDERFILLED
- [x] 2.7 其余情况返回 GOOD

## 3. CLI 集成

- [x] 3.1 在 `src/generate.py` 中导入 `check_capacity` 和相关类型
- [x] 3.2 在 `main()` 的第 1 步（加载 JSON）和第 2 步（渲染 HTML）之间插入容量检查调用
- [x] 3.3 实现 `_confirm_capacity(result: CapacityResult) -> bool` 交互函数
- [x] 3.4 UNDERFILLED: 打印 `[提示]` 提示后自动继续
- [x] 3.5 GOOD: 交互询问"信息是否已完整？(y=继续 / n=退出补充)"
- [x] 3.6 SATURATED: 打印 `[提示]` 饱和提示 + 原因后自动继续
- [x] 3.7 `--yes` 参数跳过 GOOD 等级的交互确认

## 4. 单元测试

- [x] 4.1 创建 `tests/test_capacity_checker.py`，GOOD 等级测试（正常简历）
- [x] 4.2 UNDERFILLED 等级测试（极简简历）
- [x] 4.3 SATURATED 等级测试 — 工作经历 ≥ 3 段
- [x] 4.4 SATURATED 等级测试 — 总 bullet ≥ 12 条
- [x] 4.5 SATURATED 等级测试 — bullet 均值 > 60 字
- [x] 4.6 SATURATED 等级测试 — 非空板块 ≥ 6
- [x] 4.7 SATURATED 等级测试 — 多条件同时命中，reasons 含多条
- [x] 4.8 边界测试 — 板块少但 bullet 够不算 UNDERFILLED
- [x] 4.9 边界测试 — 空 Resume 返回 UNDERFILLED
- [x] 4.10 更新 `tests/test_generate.py`，mock `check_capacity` 测试 CLI 集成

## 5. 文档 & 规则更新

- [x] 5.1 更新 `.codemaker/rules/rules.mdc`：流水线从 5 步扩展为 6 步，新增 `check_capacity` 签名
- [x] 5.2 将 `capacity_checker.py` 加入项目结构说明

## 6. 验收

- [x] 6.1 `py -3 -m pytest tests/ -v` 全部通过 (106 passed)
- [x] 6.2 用 `input/resume.example.json` 跑完整流程，确认容量提示正常显示
