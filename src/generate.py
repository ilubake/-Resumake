"""一简 Resumake — CLI 入口

用法:
    python -m src.generate --input resume.json --output ./output
    python -m src.generate --input resume.json --output ./output --html-only
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from src.models.resume import Resume
from src.generator.renderer import render_html
from src.generator.page_fitter import fit_one_page


def main() -> None:
    parser = argparse.ArgumentParser(description="一简 Resumake — 一页简历生成器")
    parser.add_argument("--input", "-i", required=True, help="resume.json 文件路径")
    parser.add_argument("--output", "-o", default="./output", help="输出目录")
    parser.add_argument("--html-only", action="store_true", help="仅生成 HTML 预览，不生成 PDF")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_dir = Path(args.output)

    if not input_path.exists():
        print(f"[错误] 文件不存在: {input_path}", file=sys.stderr)
        sys.exit(1)

    # 加载并校验数据
    raw = json.loads(input_path.read_text(encoding="utf-8"))
    resume = Resume.model_validate(raw)

    output_dir.mkdir(parents=True, exist_ok=True)

    if args.html_only:
        html = render_html(resume)
        html_path = output_dir / "resume.html"
        html_path.write_text(html, encoding="utf-8")
        print(f"[OK] HTML 预览已生成: {html_path}")
    else:
        html, pdf_path, final_mode = fit_one_page(resume, output_dir)
        print(f"[OK] PDF 已生成: {pdf_path} (排版: {final_mode.value})")

    # 保存最终 JSON（可能 layout_mode 被自动调整过）
    json_path = output_dir / "resume.json"
    json_path.write_text(
        resume.model_dump_json(indent=2, by_alias=True),
        encoding="utf-8",
    )
    print(f"[OK] JSON 已保存: {json_path}")


if __name__ == "__main__":
    main()