"""一简 Resumake — CLI 入口 (generate.py) 单元测试"""

import json
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

from src.models.resume import LayoutMode
from src.generator.capacity_checker import CapacityLevel, CapacityResult


EXAMPLE_JSON = Path(__file__).resolve().parent.parent / "input" / "resume.example.json"


class TestMainHtmlOnly:
    """测试 --html-only 模式（不需要 PDF 引擎）。"""

    @patch("src.generate.webbrowser.open")
    def test_html_only_generates_html(self, mock_wb_open, tmp_path):
        """--html-only 应该生成 HTML 文件和 JSON 文件。"""
        output_dir = tmp_path / "output"
        test_args = [
            "prog",
            "--input", str(EXAMPLE_JSON),
            "--output", str(output_dir),
            "--html-only",
        ]
        with patch("sys.argv", test_args):
            from src.generate import main
            main()

        assert (output_dir / "resume.html").exists()
        assert (output_dir / "resume.json").exists()

        # 验证 HTML 内容
        html = (output_dir / "resume.html").read_text(encoding="utf-8")
        assert "张三" in html

        # 验证输出 JSON 可被重新解析
        output_json = json.loads((output_dir / "resume.json").read_text(encoding="utf-8"))
        assert output_json["basic_info"]["name"] == "张三"

        # 验证浏览器预览被调用
        mock_wb_open.assert_called_once()

    def test_html_only_nonexistent_input(self, tmp_path):
        """输入文件不存在应该退出。"""
        output_dir = tmp_path / "output"
        test_args = [
            "prog",
            "--input", str(tmp_path / "nonexistent.json"),
            "--output", str(output_dir),
            "--html-only",
        ]
        with patch("sys.argv", test_args):
            from src.generate import main
            with pytest.raises(SystemExit):
                main()


class TestMainFullPdf:
    """测试完整 PDF 生成模式（使用 mock PDF 引擎）。"""

    @patch("src.generator.page_fitter._get_pdf_engine")
    @patch("src.generate.webbrowser.open")
    def test_full_mode_with_yes_flag(self, mock_wb_open, mock_get_engine, tmp_path):
        """--yes 模式应跳过确认，直接生成 PDF。"""
        output_dir = tmp_path / "output"
        mock_gen = MagicMock(return_value=1)
        mock_get_engine.return_value = mock_gen

        test_args = [
            "prog",
            "--input", str(EXAMPLE_JSON),
            "--output", str(output_dir),
            "--yes",
        ]
        with patch("sys.argv", test_args):
            from src.generate import main
            main()

        assert (output_dir / "resume.html").exists()
        assert (output_dir / "resume.json").exists()
        mock_wb_open.assert_called_once()

    @patch("src.generator.page_fitter._get_pdf_engine")
    @patch("src.generate._confirm_preview", return_value=True)
    @patch("src.generate._confirm_capacity", return_value=True)
    @patch("src.generate.webbrowser.open")
    def test_full_mode_user_confirms(self, mock_wb_open, mock_cap, mock_confirm, mock_get_engine, tmp_path):
        """用户确认预览后应继续生成 PDF。"""
        output_dir = tmp_path / "output"
        mock_gen = MagicMock(return_value=1)
        mock_get_engine.return_value = mock_gen

        test_args = [
            "prog",
            "--input", str(EXAMPLE_JSON),
            "--output", str(output_dir),
        ]
        with patch("sys.argv", test_args):
            from src.generate import main
            main()

        assert (output_dir / "resume.html").exists()
        assert (output_dir / "resume.json").exists()
        mock_cap.assert_called_once()
        mock_confirm.assert_called_once()

    @patch("src.generate._confirm_capacity", return_value=False)
    @patch("src.generate.webbrowser.open")
    def test_capacity_user_cancels(self, mock_wb_open, mock_cap, tmp_path):
        """用户在容量确认环节选择退出应 exit(0)。"""
        output_dir = tmp_path / "output"
        test_args = [
            "prog",
            "--input", str(EXAMPLE_JSON),
            "--output", str(output_dir),
        ]
        with patch("sys.argv", test_args):
            from src.generate import main
            with pytest.raises(SystemExit) as exc_info:
                main()
            assert exc_info.value.code == 0

    @patch("src.generate._confirm_capacity", return_value=True)
    @patch("src.generate._confirm_preview", return_value=False)
    @patch("src.generate.webbrowser.open")
    def test_full_mode_user_cancels(self, mock_wb_open, mock_confirm, mock_cap, tmp_path):
        """用户拒绝预览后应取消 PDF 生成。"""
        output_dir = tmp_path / "output"
        test_args = [
            "prog",
            "--input", str(EXAMPLE_JSON),
            "--output", str(output_dir),
        ]
        with patch("sys.argv", test_args):
            from src.generate import main
            with pytest.raises(SystemExit) as exc_info:
                main()
            assert exc_info.value.code == 0  # 正常退出，非错误

        # HTML 和 JSON 仍应生成（预览阶段已产出）
        assert (output_dir / "resume.html").exists()
        assert (output_dir / "resume.json").exists()


class TestConfirmPreview:
    """测试交互式确认函数。"""

    def test_confirm_yes(self, tmp_path):
        """输入 y 应返回 True。"""
        from src.generate import _confirm_preview
        html_path = tmp_path / "test.html"
        html_path.write_text("<html></html>", encoding="utf-8")

        with patch("builtins.input", return_value="y"):
            assert _confirm_preview(html_path) is True

    def test_confirm_no(self, tmp_path):
        """输入 n 应返回 False。"""
        from src.generate import _confirm_preview
        html_path = tmp_path / "test.html"
        html_path.write_text("<html></html>", encoding="utf-8")

        with patch("builtins.input", return_value="n"):
            assert _confirm_preview(html_path) is False

    def test_confirm_chinese_yes(self, tmp_path):
        """输入 '是' 应返回 True。"""
        from src.generate import _confirm_preview
        html_path = tmp_path / "test.html"
        html_path.write_text("<html></html>", encoding="utf-8")

        with patch("builtins.input", return_value="是"):
            assert _confirm_preview(html_path) is True

    @patch("src.generate.webbrowser.open")
    def test_confirm_reopen_then_yes(self, mock_wb_open, tmp_path):
        """输入 r 后再输入 y，应重新打开预览后返回 True。"""
        from src.generate import _confirm_preview
        html_path = tmp_path / "test.html"
        html_path.write_text("<html></html>", encoding="utf-8")

        with patch("builtins.input", side_effect=["r", "y"]):
            assert _confirm_preview(html_path) is True
        mock_wb_open.assert_called_once()

    def test_confirm_invalid_then_yes(self, tmp_path):
        """输入无效字符后再输入 y，应继续询问并最终返回 True。"""
        from src.generate import _confirm_preview
        html_path = tmp_path / "test.html"
        html_path.write_text("<html></html>", encoding="utf-8")

        with patch("builtins.input", side_effect=["xyz", "y"]):
            assert _confirm_preview(html_path) is True

    def test_confirm_keyboard_interrupt(self, tmp_path):
        """Ctrl+C 应返回 False。"""
        from src.generate import _confirm_preview
        html_path = tmp_path / "test.html"
        html_path.write_text("<html></html>", encoding="utf-8")

        with patch("builtins.input", side_effect=KeyboardInterrupt):
            assert _confirm_preview(html_path) is False

    def test_confirm_eof(self, tmp_path):
        """EOF (管道模式) 应返回 False。"""
        from src.generate import _confirm_preview
        html_path = tmp_path / "test.html"
        html_path.write_text("<html></html>", encoding="utf-8")

        with patch("builtins.input", side_effect=EOFError):
            assert _confirm_preview(html_path) is False


class TestMainArgParsing:
    """测试命令行参数解析。"""

    def test_missing_input_raises(self):
        """缺少 --input 应该报错退出。"""
        test_args = ["prog", "--output", "./output"]
        with patch("sys.argv", test_args):
            from src.generate import main
            with pytest.raises(SystemExit):
                main()

    def test_yes_shorthand(self, tmp_path):
        """测试 -y 简写参数能被正确解析。"""
        output_dir = tmp_path / "output"
        test_args = [
            "prog",
            "-i", str(EXAMPLE_JSON),
            "-o", str(output_dir),
            "-y",
            "--html-only",
        ]
        with patch("sys.argv", test_args), \
             patch("src.generate.webbrowser.open"):
            from src.generate import main
            main()

        assert (output_dir / "resume.html").exists()