"""一页适配逻辑

渲染验证层 — 如果 PDF 超过 1 页，自动逐级压缩 layout_mode 并重试。
支持 WeasyPrint (Docker) 和 Playwright (Windows) 两种 PDF 引擎。
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from src.models.resume import LayoutMode, Resume
from src.generator.renderer import render_html

# 压缩梯度
_LAYOUT_CASCADE: list[LayoutMode] = [
    LayoutMode.COMFORTABLE,
    LayoutMode.STANDARD,
    LayoutMode.COMPACT,
]

MAX_RETRIES = 3


def _get_pdf_engine() -> Callable[[str, Path], int]:
    """自动选择可用的 PDF 引擎。优先 WeasyPrint，回退到 Playwright。"""
    try:
        from src.generator.pdf_generator import generate_pdf
        # 尝试导入 weasyprint 确认可用
        import weasyprint  # noqa: F401
        return generate_pdf
    except (ImportError, OSError):
        pass

    try:
        from src.generator.playwright_pdf_generator import generate_pdf
        return generate_pdf
    except ImportError:
        pass

    raise RuntimeError(
        "没有可用的 PDF 引擎。请安装 weasyprint 或 playwright:\n"
        "  pip install weasyprint   (需要 GTK3 系统依赖)\n"
        "  pip install playwright && playwright install chromium"
    )


def fit_one_page(resume: Resume, output_dir: Path) -> tuple[str, Path, LayoutMode]:
    """尝试生成严格一页的 PDF。

    如果当前 layout_mode 渲染后超过 1 页，自动升级到更紧凑的档位重试。
    最多重试 MAX_RETRIES 次。

    Args:
        resume: Resume 模型实例。
        output_dir: 输出目录。

    Returns:
        (html, pdf_path, final_layout_mode) 三元组。

    Raises:
        RuntimeError: 所有档位尝试完仍超过 1 页。
    """
    generate_pdf = _get_pdf_engine()

    # 找到当前档位在梯度中的起始位置
    current_idx = 0
    for i, mode in enumerate(_LAYOUT_CASCADE):
        if mode == resume.meta.layout_mode:
            current_idx = i
            break

    pdf_path = output_dir / "resume.pdf"
    html_path = output_dir / "resume.html"

    for attempt in range(MAX_RETRIES):
        target_mode = _LAYOUT_CASCADE[min(current_idx + attempt, len(_LAYOUT_CASCADE) - 1)]
        resume.meta.layout_mode = target_mode

        html = render_html(resume)

        # 保存 HTML 预览
        html_path.write_text(html, encoding="utf-8")

        page_count = generate_pdf(html, pdf_path)

        if page_count == 1:
            return html, pdf_path, target_mode

    raise RuntimeError(
        f"尝试 {MAX_RETRIES} 次仍无法压缩至 1 页 (当前 {page_count} 页)。"
        f"请减少内容后重试。"
    )