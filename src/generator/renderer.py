"""Jinja2 HTML 渲染器

将 resume.json 数据 + 模板 → HTML 字符串。
"""

from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from src.models.resume import Resume

# 模板根目录
TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"


def render_html(resume: Resume) -> str:
    """将 Resume 模型渲染为完整 HTML 字符串。

    Args:
        resume: 已校验的 Resume 实例。

    Returns:
        完整 HTML 字符串（含 <html>、内联 CSS）。
    """
    template_name = resume.meta.template  # e.g. "classic"
    template_dir = TEMPLATES_DIR / template_name

    if not template_dir.exists():
        raise FileNotFoundError(f"模板目录不存在: {template_dir}")

    # 读取 CSS
    css_path = template_dir / "style.css"
    css_content = css_path.read_text(encoding="utf-8") if css_path.exists() else ""

    # Jinja2 渲染
    env = Environment(
        loader=FileSystemLoader(str(template_dir)),
        autoescape=False,
    )
    template = env.get_template("template.html")

    html = template.render(
        resume=resume,
        css=css_content,
        layout_mode=resume.meta.layout_mode.value,
    )
    return html