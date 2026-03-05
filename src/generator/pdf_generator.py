"""WeasyPrint PDF 生成器

HTML → PDF，并返回页数信息。
"""

from __future__ import annotations

from pathlib import Path

from weasyprint import HTML


def generate_pdf(html: str, output_path: Path) -> int:
    """将 HTML 字符串渲染为 PDF 并写入磁盘。

    Args:
        html: 完整 HTML 字符串。
        output_path: PDF 输出路径。

    Returns:
        PDF 页数。
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)

    doc = HTML(string=html).render()
    page_count = len(doc.pages)
    doc.write_pdf(str(output_path))

    return page_count