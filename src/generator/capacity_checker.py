"""一简 Resumake — 内容容量检查器

基于一页 A4 物理上限，评估 Resume 内容容量是否充足/适中/饱和。
纯函数设计，不耦合 CLI 交互逻辑。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from src.models.resume import Resume


# ── 容量等级枚举 ────────────────────────────────────────

class CapacityLevel(str, Enum):
    """内容容量等级"""
    UNDERFILLED = "underfilled"
    GOOD = "good"
    SATURATED = "saturated"


# ── 饱和阈值常量 ────────────────────────────────────────

MAX_WORK_ENTRIES = 3       # 工作经历段数上限
MAX_TOTAL_BULLETS = 12     # 总 bullet 数上限
MAX_AVG_BULLET_LEN = 60   # bullet 平均字符数上限
MAX_FILLED_SECTIONS = 6   # 非空板块数上限

# ── 不足阈值常量 ────────────────────────────────────────

MIN_FILLED_SECTIONS = 3   # 非空板块数下限
MIN_TOTAL_BULLETS = 4     # 总 bullet 数下限


# ── 容量检查结果 ────────────────────────────────────────

@dataclass
class CapacityResult:
    """容量检查结果数据类"""
    level: CapacityLevel
    work_count: int
    total_bullets: int
    avg_bullet_len: float
    filled_sections: int
    reasons: list[str] = field(default_factory=list)


# ── 核心检查函数 ────────────────────────────────────────

def check_capacity(resume: Resume) -> CapacityResult:
    """评估 Resume 内容容量等级。

    基于一页 A4 的物理承载上限，通过字段计数判定容量是否
    充足(UNDERFILLED)、适中(GOOD)、饱和(SATURATED)。

    Args:
        resume: Pydantic Resume 模型实例。

    Returns:
        CapacityResult 包含容量等级和详细统计。
    """
    # ── 统计指标 ──
    work_count = len(resume.work_experience)
    filled_sections = _count_filled_sections(resume)
    all_bullets = _collect_all_bullets(resume)
    total_bullets = len(all_bullets)
    avg_bullet_len = (
        sum(len(b) for b in all_bullets) / total_bullets
        if total_bullets > 0
        else 0.0
    )

    # ── 饱和判定 (任一命中即 SATURATED) ──
    reasons: list[str] = []

    if work_count >= MAX_WORK_ENTRIES:
        reasons.append(f"工作经历已达 {work_count} 段 (上限 {MAX_WORK_ENTRIES})")

    if total_bullets >= MAX_TOTAL_BULLETS:
        reasons.append(f"描述条目已达 {total_bullets} 条 (上限 {MAX_TOTAL_BULLETS})")

    if total_bullets > 0 and avg_bullet_len > MAX_AVG_BULLET_LEN:
        reasons.append(
            f"描述均长 {avg_bullet_len:.0f} 字 (上限 {MAX_AVG_BULLET_LEN})"
        )

    if filled_sections >= MAX_FILLED_SECTIONS:
        reasons.append(f"板块数已达 {filled_sections} 个 (上限 {MAX_FILLED_SECTIONS})")

    if reasons:
        level = CapacityLevel.SATURATED
    elif filled_sections < MIN_FILLED_SECTIONS and total_bullets < MIN_TOTAL_BULLETS:
        level = CapacityLevel.UNDERFILLED
    else:
        level = CapacityLevel.GOOD

    return CapacityResult(
        level=level,
        work_count=work_count,
        total_bullets=total_bullets,
        avg_bullet_len=avg_bullet_len,
        filled_sections=filled_sections,
        reasons=reasons,
    )


# ── 内部辅助函数 ────────────────────────────────────────

def _count_filled_sections(resume: Resume) -> int:
    """统计非空板块数（共 6 个可能的板块）。"""
    count = 0
    if resume.summary:
        count += 1
    if resume.work_experience:
        count += 1
    if resume.projects:
        count += 1
    if resume.education:
        count += 1
    if resume.skills.categories:
        count += 1
    if resume.additional:
        count += 1
    return count


def _collect_all_bullets(resume: Resume) -> list[str]:
    """收集所有板块的 bullet / highlight 文本。"""
    bullets: list[str] = []
    for job in resume.work_experience:
        bullets.extend(job.bullets)
    for proj in resume.projects:
        bullets.extend(proj.bullets)
    for edu in resume.education:
        bullets.extend(edu.highlights)
    return bullets
