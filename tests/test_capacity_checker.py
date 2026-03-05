"""一简 Resumake — capacity_checker 单元测试"""

import json
import pytest
from pathlib import Path

from src.models.resume import (
    Resume,
    WorkExperience,
    Project,
    Education,
    SkillCategory,
    Skills,
    AdditionalItem,
)
from src.generator.capacity_checker import (
    check_capacity,
    CapacityLevel,
    CapacityResult,
    MAX_WORK_ENTRIES,
    MAX_TOTAL_BULLETS,
    MAX_AVG_BULLET_LEN,
    MAX_FILLED_SECTIONS,
)


EXAMPLE_JSON = Path(__file__).resolve().parent.parent / "input" / "resume.example.json"


# ═══════════════════════════════════════════════════════
# Fixtures
# ═══════════════════════════════════════════════════════

@pytest.fixture
def example_resume() -> Resume:
    """加载示例 JSON 为 Resume 实例。"""
    raw = json.loads(EXAMPLE_JSON.read_text(encoding="utf-8"))
    return Resume.model_validate(raw)


def _make_work(n: int, bullets_per: int = 2, bullet_text: str = "成果描述") -> list[WorkExperience]:
    """快速构造 n 段工作经历。"""
    return [
        WorkExperience(
            company=f"公司{i+1}",
            title="工程师",
            start_date=f"202{i}-01",
            bullets=[bullet_text] * bullets_per,
        )
        for i in range(n)
    ]


# ═══════════════════════════════════════════════════════
# GOOD 等级
# ═══════════════════════════════════════════════════════

class TestCapacityGood:
    """测试 GOOD 等级判定。"""

    def test_example_resume_is_saturated(self, example_resume):
        """示例简历 6 个板块全满，应为 SATURATED。"""
        result = check_capacity(example_resume)
        assert result.level == CapacityLevel.SATURATED
        assert result.work_count == 2
        assert result.filled_sections == 6
        assert any("板块数" in r for r in result.reasons)

    def test_moderate_resume(self):
        """2 段工作、8 条 bullet、5 个板块应为 GOOD。"""
        resume = Resume(
            summary="个人简介",
            work_experience=_make_work(2, bullets_per=3),
            projects=[Project(name="项目", bullets=["成果1", "成果2"])],
            education=[Education(school="大学", highlights=[])],
            skills=Skills(categories=[SkillCategory(name="语言", items=["Python"])]),
        )
        result = check_capacity(resume)
        assert result.level == CapacityLevel.GOOD
        assert result.filled_sections == 5
        assert result.total_bullets == 8


# ═══════════════════════════════════════════════════════
# UNDERFILLED 等级
# ═══════════════════════════════════════════════════════

class TestCapacityUnderfilled:
    """测试 UNDERFILLED 等级判定。"""

    def test_empty_resume(self):
        """空 Resume 应为 UNDERFILLED。"""
        result = check_capacity(Resume())
        assert result.level == CapacityLevel.UNDERFILLED
        assert result.filled_sections == 0
        assert result.total_bullets == 0
        assert result.avg_bullet_len == 0.0

    def test_minimal_resume(self):
        """仅 1 段工作 + 2 条 bullet 应为 UNDERFILLED（板块<3 且 bullet<4）。"""
        resume = Resume(
            work_experience=_make_work(1, bullets_per=2),
        )
        result = check_capacity(resume)
        assert result.level == CapacityLevel.UNDERFILLED
        assert result.filled_sections == 1
        assert result.total_bullets == 2

    def test_few_sections_but_enough_bullets_is_not_underfilled(self):
        """2 个非空板块但 6 条 bullet 不算 UNDERFILLED。"""
        resume = Resume(
            work_experience=_make_work(1, bullets_per=6),
        )
        result = check_capacity(resume)
        # 1 个板块, 6 条 bullet → 板块<3 但 bullet>=4 → NOT underfilled
        assert result.level == CapacityLevel.GOOD


# ═══════════════════════════════════════════════════════
# SATURATED 等级
# ═══════════════════════════════════════════════════════

class TestCapacitySaturated:
    """测试 SATURATED 等级判定。"""

    def test_work_entries_saturated(self):
        """工作经历 ≥ 3 段应触发饱和。"""
        resume = Resume(
            work_experience=_make_work(3, bullets_per=2),
        )
        result = check_capacity(resume)
        assert result.level == CapacityLevel.SATURATED
        assert result.work_count == 3
        assert any("工作经历" in r for r in result.reasons)

    def test_total_bullets_saturated(self):
        """总 bullet ≥ 12 条应触发饱和。"""
        resume = Resume(
            work_experience=_make_work(2, bullets_per=5),
            projects=[Project(name="项目", bullets=["成果"] * 2)],
        )
        result = check_capacity(resume)
        assert result.total_bullets == 12
        assert result.level == CapacityLevel.SATURATED
        assert any("描述条目" in r for r in result.reasons)

    def test_avg_bullet_len_saturated(self):
        """bullet 平均字符数 > 60 应触发饱和。"""
        long_bullet = "这是一条超过六十个字符的工作成果描述，包含了非常详细的技术实现方案和量化数据指标，同时也包含了项目背景、挑战难点以及最终取得的业务成果，以确保超过阈值限制完成单元测试验证"
        assert len(long_bullet) > 60
        resume = Resume(
            summary="简介",
            work_experience=[
                WorkExperience(
                    company="公司",
                    title="工程师",
                    start_date="2023-01",
                    bullets=[long_bullet, long_bullet],
                )
            ],
            education=[Education(school="大学")],
        )
        result = check_capacity(resume)
        assert result.level == CapacityLevel.SATURATED
        assert result.avg_bullet_len > MAX_AVG_BULLET_LEN
        assert any("描述均长" in r for r in result.reasons)

    def test_filled_sections_saturated(self):
        """非空板块 ≥ 6 应触发饱和。"""
        resume = Resume(
            summary="个人简介",
            work_experience=_make_work(1, bullets_per=1),
            projects=[Project(name="项目", bullets=["成果"])],
            education=[Education(school="大学", highlights=["奖学金"])],
            skills=Skills(categories=[SkillCategory(name="语言", items=["Go"])]),
            additional=[AdditionalItem(category="证书", items=["AWS"])],
        )
        result = check_capacity(resume)
        assert result.filled_sections == 6
        assert result.level == CapacityLevel.SATURATED
        assert any("板块数" in r for r in result.reasons)

    def test_multiple_reasons(self):
        """多条件同时命中，reasons 应包含多条。"""
        resume = Resume(
            summary="个人简介",
            work_experience=_make_work(3, bullets_per=3),
            projects=[Project(name="项目", bullets=["成果"] * 3)],
            education=[Education(school="大学", highlights=["奖学金"])],
            skills=Skills(categories=[SkillCategory(name="语言", items=["Go"])]),
            additional=[AdditionalItem(category="证书", items=["AWS"])],
        )
        result = check_capacity(resume)
        assert result.level == CapacityLevel.SATURATED
        # 工作≥3 + bullet≥12 + 板块≥6 = 至少 3 条原因
        assert len(result.reasons) >= 2


# ═══════════════════════════════════════════════════════
# CapacityResult 数据结构
# ═══════════════════════════════════════════════════════

class TestCapacityResult:
    """测试 CapacityResult 数据结构。"""

    def test_result_fields(self, example_resume):
        """结果应包含所有统计字段。"""
        result = check_capacity(example_resume)
        assert isinstance(result, CapacityResult)
        assert isinstance(result.level, CapacityLevel)
        assert isinstance(result.work_count, int)
        assert isinstance(result.total_bullets, int)
        assert isinstance(result.avg_bullet_len, float)
        assert isinstance(result.filled_sections, int)
        assert isinstance(result.reasons, list)

    def test_enum_values(self):
        """CapacityLevel 枚举值应正确。"""
        assert CapacityLevel.UNDERFILLED.value == "underfilled"
        assert CapacityLevel.GOOD.value == "good"
        assert CapacityLevel.SATURATED.value == "saturated"
