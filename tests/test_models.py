"""一简 Resumake — Resume 数据模型单元测试"""

import json
import pytest
from pathlib import Path
from pydantic import ValidationError

from src.models.resume import (
    Resume,
    Meta,
    BasicInfo,
    Link,
    WorkExperience,
    Project,
    Education,
    SkillCategory,
    Skills,
    AdditionalItem,
    LayoutMode,
)


# ═══════════════════════════════════════════════════════
# Fixtures
# ═══════════════════════════════════════════════════════

EXAMPLE_JSON = Path(__file__).resolve().parent.parent / "input" / "resume.example.json"


@pytest.fixture
def example_data() -> dict:
    """加载示例 resume.json 原始字典。"""
    return json.loads(EXAMPLE_JSON.read_text(encoding="utf-8"))


@pytest.fixture
def example_resume(example_data) -> Resume:
    """解析示例 JSON 为 Resume 实例。"""
    return Resume.model_validate(example_data)


# ═══════════════════════════════════════════════════════
# LayoutMode 枚举
# ═══════════════════════════════════════════════════════

class TestLayoutMode:
    def test_values(self):
        assert LayoutMode.COMFORTABLE.value == "comfortable"
        assert LayoutMode.STANDARD.value == "standard"
        assert LayoutMode.COMPACT.value == "compact"

    def test_from_string(self):
        assert LayoutMode("comfortable") is LayoutMode.COMFORTABLE
        assert LayoutMode("standard") is LayoutMode.STANDARD
        assert LayoutMode("compact") is LayoutMode.COMPACT

    def test_invalid_value(self):
        with pytest.raises(ValueError):
            LayoutMode("invalid")


# ═══════════════════════════════════════════════════════
# Link 子模型
# ═══════════════════════════════════════════════════════

class TestLink:
    def test_basic_creation(self):
        link = Link(label="GitHub", url="https://github.com/test")
        assert link.label == "GitHub"
        assert link.url == "https://github.com/test"

    def test_missing_label_raises(self):
        with pytest.raises(ValidationError):
            Link(url="https://example.com")

    def test_missing_url_raises(self):
        with pytest.raises(ValidationError):
            Link(label="test")


# ═══════════════════════════════════════════════════════
# Meta 子模型
# ═══════════════════════════════════════════════════════

class TestMeta:
    def test_defaults(self):
        meta = Meta()
        assert meta.target_position == ""
        assert meta.template == "classic"
        assert meta.layout_mode == LayoutMode.COMFORTABLE

    def test_custom_values(self):
        meta = Meta(target_position="前端工程师", template="modern", layout_mode=LayoutMode.COMPACT)
        assert meta.target_position == "前端工程师"
        assert meta.template == "modern"
        assert meta.layout_mode == LayoutMode.COMPACT

    def test_layout_mode_from_string(self):
        meta = Meta(layout_mode="standard")
        assert meta.layout_mode == LayoutMode.STANDARD


# ═══════════════════════════════════════════════════════
# BasicInfo 子模型
# ═══════════════════════════════════════════════════════

class TestBasicInfo:
    def test_defaults(self):
        info = BasicInfo()
        assert info.name == ""
        assert info.phone is None
        assert info.email is None
        assert info.location is None
        assert info.links == []

    def test_full_info(self):
        info = BasicInfo(
            name="张三",
            phone="138-0000-0000",
            email="test@example.com",
            location="北京",
            links=[Link(label="GitHub", url="https://github.com/test")],
        )
        assert info.name == "张三"
        assert info.phone == "138-0000-0000"
        assert info.email == "test@example.com"
        assert info.location == "北京"
        assert len(info.links) == 1
        assert info.links[0].label == "GitHub"


# ═══════════════════════════════════════════════════════
# WorkExperience 子模型
# ═══════════════════════════════════════════════════════

class TestWorkExperience:
    def test_required_fields(self):
        exp = WorkExperience(company="字节跳动", title="工程师", start_date="2021-03")
        assert exp.company == "字节跳动"
        assert exp.title == "工程师"
        assert exp.start_date == "2021-03"
        assert exp.end_date == "至今"
        assert exp.bullets == []

    def test_missing_company_raises(self):
        with pytest.raises(ValidationError):
            WorkExperience(title="工程师", start_date="2021-03")

    def test_missing_title_raises(self):
        with pytest.raises(ValidationError):
            WorkExperience(company="公司", start_date="2021-03")

    def test_missing_start_date_raises(self):
        with pytest.raises(ValidationError):
            WorkExperience(company="公司", title="工程师")

    def test_with_bullets(self):
        exp = WorkExperience(
            company="美团",
            title="后端工程师",
            start_date="2018-07",
            end_date="2021-02",
            bullets=["成果1", "成果2"],
        )
        assert exp.end_date == "2021-02"
        assert len(exp.bullets) == 2


# ═══════════════════════════════════════════════════════
# Project 子模型
# ═══════════════════════════════════════════════════════

class TestProject:
    def test_required_fields(self):
        proj = Project(name="网关平台")
        assert proj.name == "网关平台"
        assert proj.role is None
        assert proj.tech_stack == []
        assert proj.bullets == []

    def test_missing_name_raises(self):
        with pytest.raises(ValidationError):
            Project()

    def test_full_project(self):
        proj = Project(
            name="统一网关",
            role="技术负责人",
            tech_stack=["Go", "gRPC"],
            bullets=["成果1"],
        )
        assert proj.role == "技术负责人"
        assert len(proj.tech_stack) == 2
        assert proj.bullets[0] == "成果1"


# ═══════════════════════════════════════════════════════
# Education 子模型
# ═══════════════════════════════════════════════════════

class TestEducation:
    def test_required_fields(self):
        edu = Education(school="北京大学")
        assert edu.school == "北京大学"
        assert edu.degree == ""
        assert edu.major == ""
        assert edu.start_date == ""
        assert edu.end_date == ""
        assert edu.highlights == []

    def test_missing_school_raises(self):
        with pytest.raises(ValidationError):
            Education()

    def test_full_education(self):
        edu = Education(
            school="清华大学",
            degree="硕士",
            major="计算机",
            start_date="2015-09",
            end_date="2018-06",
            highlights=["奖学金"],
        )
        assert edu.degree == "硕士"
        assert len(edu.highlights) == 1


# ═══════════════════════════════════════════════════════
# SkillCategory / Skills 子模型
# ═══════════════════════════════════════════════════════

class TestSkills:
    def test_skill_category(self):
        cat = SkillCategory(name="编程语言", items=["Go", "Python"])
        assert cat.name == "编程语言"
        assert len(cat.items) == 2

    def test_skill_category_missing_name(self):
        with pytest.raises(ValidationError):
            SkillCategory()

    def test_skills_default(self):
        skills = Skills()
        assert skills.categories == []

    def test_skills_with_categories(self):
        skills = Skills(categories=[
            SkillCategory(name="语言", items=["Go"]),
            SkillCategory(name="框架", items=["Gin", "Echo"]),
        ])
        assert len(skills.categories) == 2


# ═══════════════════════════════════════════════════════
# AdditionalItem 子模型
# ═══════════════════════════════════════════════════════

class TestAdditionalItem:
    def test_basic(self):
        item = AdditionalItem(category="证书", items=["AWS"])
        assert item.category == "证书"
        assert item.items == ["AWS"]

    def test_missing_category_raises(self):
        with pytest.raises(ValidationError):
            AdditionalItem()


# ═══════════════════════════════════════════════════════
# Resume 根模型
# ═══════════════════════════════════════════════════════

class TestResume:
    def test_empty_resume(self):
        """空 Resume 应该使用所有默认值。"""
        r = Resume()
        assert r.meta.template == "classic"
        assert r.basic_info.name == ""
        assert r.summary == ""
        assert r.work_experience == []
        assert r.projects == []
        assert r.education == []
        assert r.skills.categories == []
        assert r.additional == []

    def test_parse_example_json(self, example_resume):
        """示例 JSON 应该被完整正确解析。"""
        r = example_resume
        assert r.meta.target_position == "高级后端工程师"
        assert r.meta.template == "classic"
        assert r.meta.layout_mode == LayoutMode.COMFORTABLE
        assert r.basic_info.name == "张三"
        assert r.basic_info.phone == "138-0000-0000"
        assert r.basic_info.email == "zhangsan@example.com"
        assert r.basic_info.location == "北京"
        assert len(r.basic_info.links) == 2
        assert r.basic_info.links[0].label == "GitHub"

    def test_work_experience_from_example(self, example_resume):
        r = example_resume
        assert len(r.work_experience) == 2
        assert r.work_experience[0].company == "字节跳动"
        assert r.work_experience[0].title == "高级后端工程师"
        assert len(r.work_experience[0].bullets) == 3
        assert r.work_experience[1].company == "美团"

    def test_projects_from_example(self, example_resume):
        r = example_resume
        assert len(r.projects) == 1
        assert r.projects[0].name == "统一网关平台"
        assert r.projects[0].role == "技术负责人"
        assert "Go" in r.projects[0].tech_stack

    def test_education_from_example(self, example_resume):
        r = example_resume
        assert len(r.education) == 1
        assert r.education[0].school == "北京大学"
        assert r.education[0].degree == "硕士"

    def test_skills_from_example(self, example_resume):
        r = example_resume
        assert len(r.skills.categories) == 3
        assert r.skills.categories[0].name == "编程语言"
        assert "Go" in r.skills.categories[0].items

    def test_additional_from_example(self, example_resume):
        r = example_resume
        assert len(r.additional) == 2
        assert r.additional[0].category == "证书"

    def test_summary_from_example(self, example_resume):
        r = example_resume
        assert "6 年后端开发经验" in r.summary

    def test_model_dump_json_roundtrip(self, example_data):
        """JSON → Resume → JSON 往返序列化。"""
        r = Resume.model_validate(example_data)
        dumped = json.loads(r.model_dump_json())
        r2 = Resume.model_validate(dumped)
        assert r2.basic_info.name == r.basic_info.name
        assert r2.meta.layout_mode == r.meta.layout_mode
        assert len(r2.work_experience) == len(r.work_experience)
        assert len(r2.projects) == len(r.projects)

    def test_layout_mode_mutable(self, example_resume):
        """layout_mode 应该可以被程序修改（page_fitter 需要此能力）。"""
        r = example_resume
        assert r.meta.layout_mode == LayoutMode.COMFORTABLE
        r.meta.layout_mode = LayoutMode.COMPACT
        assert r.meta.layout_mode == LayoutMode.COMPACT
