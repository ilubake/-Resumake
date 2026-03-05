"""一简 Resumake — HTML 渲染器单元测试"""

import json
import pytest
from pathlib import Path

from src.models.resume import Resume, LayoutMode
from src.generator.renderer import render_html, TEMPLATES_DIR


EXAMPLE_JSON = Path(__file__).resolve().parent.parent / "input" / "resume.example.json"


@pytest.fixture
def example_resume() -> Resume:
    raw = json.loads(EXAMPLE_JSON.read_text(encoding="utf-8"))
    return Resume.model_validate(raw)


@pytest.fixture
def minimal_resume() -> Resume:
    """一个仅有最少数据的 Resume。"""
    return Resume()


# ═══════════════════════════════════════════════════════
# 模板目录
# ═══════════════════════════════════════════════════════

class TestTemplatesDir:
    def test_templates_dir_exists(self):
        assert TEMPLATES_DIR.exists()
        assert TEMPLATES_DIR.is_dir()

    def test_classic_template_exists(self):
        classic = TEMPLATES_DIR / "classic"
        assert classic.exists()
        assert (classic / "template.html").exists()
        assert (classic / "style.css").exists()


# ═══════════════════════════════════════════════════════
# render_html
# ═══════════════════════════════════════════════════════

class TestRenderHtml:
    def test_returns_string(self, example_resume):
        html = render_html(example_resume)
        assert isinstance(html, str)
        assert len(html) > 0

    def test_contains_html_tags(self, example_resume):
        html = render_html(example_resume)
        assert "<html" in html.lower() or "<!doctype" in html.lower() or "<head" in html.lower()

    def test_contains_name(self, example_resume):
        html = render_html(example_resume)
        assert "张三" in html

    def test_contains_company(self, example_resume):
        html = render_html(example_resume)
        assert "字节跳动" in html
        assert "美团" in html

    def test_contains_css(self, example_resume):
        html = render_html(example_resume)
        # CSS 应该被内联到 HTML 中
        assert "<style" in html.lower() or "style" in html.lower()

    def test_contains_summary(self, example_resume):
        html = render_html(example_resume)
        assert "6 年后端开发经验" in html

    def test_contains_skills(self, example_resume):
        html = render_html(example_resume)
        assert "Go" in html
        assert "Redis" in html

    def test_contains_education(self, example_resume):
        html = render_html(example_resume)
        assert "北京大学" in html

    def test_contains_project(self, example_resume):
        html = render_html(example_resume)
        assert "统一网关平台" in html

    def test_contains_layout_mode_class(self, example_resume):
        """HTML 中应包含 layout_mode 相关的 class 或标记。"""
        html = render_html(example_resume)
        assert "comfortable" in html

    def test_different_layout_modes_produce_different_html(self, example_resume):
        """不同的 layout_mode 应该生成不同的 HTML。"""
        example_resume.meta.layout_mode = LayoutMode.COMFORTABLE
        html_comfortable = render_html(example_resume)

        example_resume.meta.layout_mode = LayoutMode.COMPACT
        html_compact = render_html(example_resume)

        assert html_comfortable != html_compact

    def test_minimal_resume_renders(self, minimal_resume):
        """即使是空白 Resume 也应该能成功渲染。"""
        html = render_html(minimal_resume)
        assert isinstance(html, str)
        assert len(html) > 0

    def test_nonexistent_template_raises(self):
        """引用不存在的模板应该抛出 FileNotFoundError。"""
        resume = Resume()
        resume.meta.template = "nonexistent_template_xyz"
        with pytest.raises(FileNotFoundError):
            render_html(resume)

    def test_contains_contact_info(self, example_resume):
        html = render_html(example_resume)
        assert "138-0000-0000" in html
        assert "zhangsan@example.com" in html

    def test_contains_links(self, example_resume):
        html = render_html(example_resume)
        assert "GitHub" in html
        assert "https://github.com/zhangsan" in html
