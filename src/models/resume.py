"""一简 Resumake — Pydantic 数据模型

resume.json 的 Single Source of Truth，所有字段定义在此。
"""

from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


# ── Enums ──────────────────────────────────────────────

class LayoutMode(str, Enum):
    COMFORTABLE = "comfortable"
    STANDARD = "standard"
    COMPACT = "compact"


# ── 子模型 ─────────────────────────────────────────────

class Link(BaseModel):
    """联系方式 / 链接"""
    label: str = Field(..., description="显示文本，如 GitHub / 博客")
    url: str = Field(..., description="链接地址")


class Meta(BaseModel):
    """简历元信息"""
    target_position: str = Field("", description="目标岗位")
    template: str = Field("classic", description="模板名称")
    layout_mode: LayoutMode = Field(LayoutMode.COMFORTABLE, description="排版密度档位")


class BasicInfo(BaseModel):
    """基本信息"""
    name: str = Field("", description="姓名")
    phone: Optional[str] = Field(None, description="电话")
    email: Optional[str] = Field(None, description="邮箱")
    location: Optional[str] = Field(None, description="所在城市")
    links: list[Link] = Field(default_factory=list, description="链接列表")


class WorkExperience(BaseModel):
    """工作经历"""
    company: str = Field(..., description="公司名称")
    title: str = Field(..., description="职位")
    start_date: str = Field(..., description="开始时间，如 2021-06")
    end_date: str = Field("至今", description="结束时间")
    bullets: list[str] = Field(default_factory=list, description="工作成果 (STAR)")


class Project(BaseModel):
    """项目经历"""
    name: str = Field(..., description="项目名称")
    role: Optional[str] = Field(None, description="担任角色")
    tech_stack: list[str] = Field(default_factory=list, description="技术栈标签")
    bullets: list[str] = Field(default_factory=list, description="项目成果")


class Education(BaseModel):
    """教育背景"""
    school: str = Field(..., description="学校名称")
    degree: str = Field("", description="学位，如 本科 / 硕士")
    major: str = Field("", description="专业")
    start_date: str = Field("", description="入学时间")
    end_date: str = Field("", description="毕业时间")
    highlights: list[str] = Field(default_factory=list, description="亮点，如 GPA / 奖学金")


class SkillCategory(BaseModel):
    """技能分类"""
    name: str = Field(..., description="分类名，如 编程语言 / 框架")
    items: list[str] = Field(default_factory=list, description="技能列表")


class Skills(BaseModel):
    """技能"""
    categories: list[SkillCategory] = Field(default_factory=list)


class AdditionalItem(BaseModel):
    """附加信息"""
    category: str = Field(..., description="分类，如 证书 / 语言 / 开源贡献")
    items: list[str] = Field(default_factory=list)


# ── 根模型 ─────────────────────────────────────────────

class Resume(BaseModel):
    """简历根模型 — resume.json 的完整结构"""
    meta: Meta = Field(default_factory=Meta)
    basic_info: BasicInfo = Field(default_factory=BasicInfo)
    summary: str = Field("", description="个人简介 / 求职意向，2-3 句话")
    work_experience: list[WorkExperience] = Field(default_factory=list)
    projects: list[Project] = Field(default_factory=list)
    education: list[Education] = Field(default_factory=list)
    skills: Skills = Field(default_factory=Skills)
    additional: list[AdditionalItem] = Field(default_factory=list)