"""一简 Resumake — CLI 入口

用法:
    python -m src.generate --input resume.json --output ./output
    python -m src.generate --input resume.json --output ./output --html-only
    python -m src.generate --input resume.json --output ./output --yes  (跳过预览确认)
"""

from __future__ import annotations

import argparse
import json
import sys
import webbrowser
from pathlib import Path

from src.models.resume import Resume
from src.generator.renderer import render_html
from src.generator.page_fitter import fit_one_page
from src.generator.capacity_checker import check_capacity, CapacityLevel, CapacityResult


def _open_preview(html_path: Path) -> None:
    """在默认浏览器中打开 HTML 预览"""
    try:
        webbrowser.open(html_path.resolve().as_uri())
    except Exception:
        print(f"[提示] 自动打开失败，请手动打开预览: {html_path}")


def _confirm_preview(html_path: Path) -> bool:
    """交互式确认预览效果，返回 True 表示用户接受，False 表示取消。

    支持的输入:
        y / yes / 是  → 确认，继续生成 PDF
        n / no  / 否  → 取消
        r / reopen    → 重新在浏览器中打开预览
    """
    print()
    print("=" * 54)
    print("  📄 HTML 预览已在浏览器中打开，请检查内容与排版")
    print("=" * 54)
    print()

    while True:
        try:
            answer = input(
                "是否满意预览效果？\n"
                "  [y] 确认，继续生成 PDF\n"
                "  [n] 取消\n"
                "  [r] 重新打开预览\n"
                "请输入 (y/n/r): "
            ).strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\n[取消] 用户中断操作")
            return False

        if answer in ("y", "yes", "是"):
            return True
        elif answer in ("n", "no", "否"):
            return False
        elif answer in ("r", "reopen", "重新打开"):
            _open_preview(html_path)
            print("[OK] 已重新打开预览\n")
        else:
            print("[提示] 无效输入，请输入 y / n / r\n")


def _confirm_capacity(result: CapacityResult) -> bool:
    """根据容量评估结果进行交互确认。

    - UNDERFILLED: 打印提示，自动继续（返回 True）
    - GOOD: 交互询问用户是否信息完整
    - SATURATED: 打印饱和提示，自动继续（返回 True）

    Returns:
        True 表示继续流程，False 表示用户选择退出补充。
    """
    if result.level == CapacityLevel.UNDERFILLED:
        print(
            f"[提示] 简历内容较少"
            f"（{result.filled_sections} 个板块 / {result.total_bullets} 条描述），"
            f"建议补充更多经历"
        )
        return True

    if result.level == CapacityLevel.SATURATED:
        reasons_str = "；".join(result.reasons)
        print(f"[提示] 简历内容已达一页上限（{reasons_str}），将直接进入渲染")
        return True

    # GOOD: 交互确认
    print(
        f"\n[OK] 内容容量评估：适中"
        f"（{result.filled_sections} 个板块 / "
        f"{result.total_bullets} 条描述 / "
        f"{result.work_count} 段工作经历）"
    )

    while True:
        try:
            answer = input(
                "信息是否已完整？\n"
                "  [y] 已完整，继续生成\n"
                "  [n] 还需补充，退出修改\n"
                "请输入 (y/n): "
            ).strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\n[取消] 用户中断操作")
            return False

        if answer in ("y", "yes", "是"):
            return True
        elif answer in ("n", "no", "否"):
            return False
        else:
            print("[提示] 无效输入，请输入 y / n\n")


def _save_json(resume: Resume, output_dir: Path) -> None:
    """保存最终 JSON（layout_mode 可能被自动调整过）"""
    json_path = output_dir / "resume.json"
    json_path.write_text(
        resume.model_dump_json(indent=2, by_alias=True),
        encoding="utf-8",
    )
    print(f"[OK] JSON 已保存: {json_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="一简 Resumake — 一页简历生成器")
    parser.add_argument("--input", "-i", required=True, help="resume.json 文件路径")
    parser.add_argument("--output", "-o", default="./output", help="输出目录")
    parser.add_argument("--html-only", action="store_true", help="仅生成 HTML 预览，不生成 PDF")
    parser.add_argument("--yes", "-y", action="store_true", help="跳过预览确认，直接生成 PDF")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_dir = Path(args.output)

    if not input_path.exists():
        print(f"[错误] 文件不存在: {input_path}", file=sys.stderr)
        sys.exit(1)

    # ── 第 1 步：加载并校验数据 ──────────────────────────
    raw = json.loads(input_path.read_text(encoding="utf-8"))
    resume = Resume.model_validate(raw)
    output_dir.mkdir(parents=True, exist_ok=True)

    # ── 第 2 步：容量检查 ────────────────────────────────
    capacity = check_capacity(resume)
    if not args.yes:
        if not _confirm_capacity(capacity):
            print("[取消] 请补充信息后重新运行")
            sys.exit(0)
    else:
        # --yes 模式：仅打印容量摘要，不交互
        if capacity.level == CapacityLevel.SATURATED:
            reasons_str = "；".join(capacity.reasons)
            print(f"[提示] 简历内容已达一页上限（{reasons_str}）")
        elif capacity.level == CapacityLevel.UNDERFILLED:
            print(
                f"[提示] 简历内容较少"
                f"（{capacity.filled_sections} 个板块 / "
                f"{capacity.total_bullets} 条描述）"
            )

    # ── 第 3 步：生成 HTML 预览 ──────────────────────────
    html = render_html(resume)
    html_path = output_dir / "resume.html"
    html_path.write_text(html, encoding="utf-8")
    print(f"[OK] HTML 预览已生成: {html_path}")

    # 仅 HTML 模式：打开预览后结束
    if args.html_only:
        _open_preview(html_path)
        _save_json(resume, output_dir)
        return

    # ── 第 4 步：预览确认 ────────────────────────────────
    _open_preview(html_path)

    if not args.yes:
        confirmed = _confirm_preview(html_path)
        if not confirmed:
            print("[取消] 已取消 PDF 生成，你可以修改 JSON 后重新运行")
            _save_json(resume, output_dir)
            sys.exit(0)

    # ── 第 5 步：生成 PDF ────────────────────────────────
    print("\n[PDF] 开始生成 PDF ...")
    html, pdf_path, final_mode = fit_one_page(resume, output_dir)
    print(f"[OK] PDF 已生成: {pdf_path} (排版: {final_mode.value})")

    # ── 第 6 步：保存最终 JSON ───────────────────────────
    _save_json(resume, output_dir)


if __name__ == "__main__":
    main()