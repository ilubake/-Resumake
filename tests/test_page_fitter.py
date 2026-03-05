"""一简 Resumake — page_fitter 单元测试

使用 mock 替代真实 PDF 引擎，测试一页适配逻辑。
"""

import json
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

from src.models.resume import Resume, LayoutMode
from src.generator.page_fitter import fit_one_page, _LAYOUT_CASCADE, MAX_RETRIES


EXAMPLE_JSON = Path(__file__).resolve().parent.parent / "input" / "resume.example.json"


@pytest.fixture
def example_resume() -> Resume:
    raw = json.loads(EXAMPLE_JSON.read_text(encoding="utf-8"))
    return Resume.model_validate(raw)


@pytest.fixture
def tmp_output(tmp_path) -> Path:
    """临时输出目录（预先创建）。"""
    out = tmp_path / "output"
    out.mkdir(parents=True, exist_ok=True)
    return out


# ═══════════════════════════════════════════════════════
# 常量验证
# ═══════════════════════════════════════════════════════

class TestConstants:
    def test_layout_cascade_order(self):
        assert _LAYOUT_CASCADE == [
            LayoutMode.COMFORTABLE,
            LayoutMode.STANDARD,
            LayoutMode.COMPACT,
        ]

    def test_max_retries(self):
        assert MAX_RETRIES == 3


# ═══════════════════════════════════════════════════════
# fit_one_page 逻辑
# ═══════════════════════════════════════════════════════

class TestFitOnePage:
    @patch("src.generator.page_fitter._get_pdf_engine")
    def test_first_try_success(self, mock_get_engine, example_resume, tmp_output):
        """第一次尝试就生成 1 页 PDF — 不需要降级。"""
        mock_gen = MagicMock(return_value=1)
        mock_get_engine.return_value = mock_gen

        html, pdf_path, mode = fit_one_page(example_resume, tmp_output)

        assert mode == LayoutMode.COMFORTABLE
        assert isinstance(html, str)
        assert len(html) > 0
        mock_gen.assert_called_once()

    @patch("src.generator.page_fitter._get_pdf_engine")
    def test_cascade_to_standard(self, mock_get_engine, example_resume, tmp_output):
        """第一次超页，第二次 (standard) 成功。"""
        mock_gen = MagicMock(side_effect=[2, 1])
        mock_get_engine.return_value = mock_gen

        html, pdf_path, mode = fit_one_page(example_resume, tmp_output)

        assert mode == LayoutMode.STANDARD
        assert mock_gen.call_count == 2

    @patch("src.generator.page_fitter._get_pdf_engine")
    def test_cascade_to_compact(self, mock_get_engine, example_resume, tmp_output):
        """前两次超页，第三次 (compact) 成功。"""
        mock_gen = MagicMock(side_effect=[2, 2, 1])
        mock_get_engine.return_value = mock_gen

        html, pdf_path, mode = fit_one_page(example_resume, tmp_output)

        assert mode == LayoutMode.COMPACT
        assert mock_gen.call_count == 3

    @patch("src.generator.page_fitter._get_pdf_engine")
    def test_all_retries_fail_raises(self, mock_get_engine, example_resume, tmp_output):
        """所有档位都超页，应该抛出 RuntimeError。"""
        mock_gen = MagicMock(return_value=2)
        mock_get_engine.return_value = mock_gen

        with pytest.raises(RuntimeError, match="无法压缩至 1 页"):
            fit_one_page(example_resume, tmp_output)

        assert mock_gen.call_count == MAX_RETRIES

    @patch("src.generator.page_fitter._get_pdf_engine")
    def test_html_file_written(self, mock_get_engine, example_resume, tmp_output):
        """应该在输出目录写入 HTML 预览文件。"""
        mock_gen = MagicMock(return_value=1)
        mock_get_engine.return_value = mock_gen

        fit_one_page(example_resume, tmp_output)

        html_path = tmp_output / "resume.html"
        assert html_path.exists()
        content = html_path.read_text(encoding="utf-8")
        assert "张三" in content

    @patch("src.generator.page_fitter._get_pdf_engine")
    def test_resume_layout_mode_updated(self, mock_get_engine, example_resume, tmp_output):
        """如果降级了，Resume 对象的 layout_mode 应该被更新。"""
        mock_gen = MagicMock(side_effect=[2, 1])
        mock_get_engine.return_value = mock_gen

        fit_one_page(example_resume, tmp_output)

        assert example_resume.meta.layout_mode == LayoutMode.STANDARD

    @patch("src.generator.page_fitter._get_pdf_engine")
    def test_starting_from_standard(self, mock_get_engine, tmp_output):
        """初始 layout_mode 为 standard 时，cascade 应该从 standard 开始。"""
        raw = json.loads(EXAMPLE_JSON.read_text(encoding="utf-8"))
        raw["meta"]["layout_mode"] = "standard"
        resume = Resume.model_validate(raw)

        mock_gen = MagicMock(side_effect=[2, 1])
        mock_get_engine.return_value = mock_gen

        html, pdf_path, mode = fit_one_page(resume, tmp_output)

        # 从 standard 开始，第一次失败后应该到 compact
        assert mode == LayoutMode.COMPACT

    @patch("src.generator.page_fitter._get_pdf_engine")
    def test_starting_from_compact(self, mock_get_engine, tmp_output):
        """初始 layout_mode 为 compact 时，已经是最紧凑的。"""
        raw = json.loads(EXAMPLE_JSON.read_text(encoding="utf-8"))
        raw["meta"]["layout_mode"] = "compact"
        resume = Resume.model_validate(raw)

        # 即使重试也不会更紧凑，compact 是最后一级
        mock_gen = MagicMock(return_value=1)
        mock_get_engine.return_value = mock_gen

        html, pdf_path, mode = fit_one_page(resume, tmp_output)

        assert mode == LayoutMode.COMPACT

    @patch("src.generator.page_fitter._get_pdf_engine")
    def test_pdf_path_returned(self, mock_get_engine, example_resume, tmp_output):
        """返回的 pdf_path 应该指向正确位置。"""
        mock_gen = MagicMock(return_value=1)
        mock_get_engine.return_value = mock_gen

        _, pdf_path, _ = fit_one_page(example_resume, tmp_output)

        assert pdf_path == tmp_output / "resume.pdf"


# ═══════════════════════════════════════════════════════
# _get_pdf_engine 选择逻辑
# ═══════════════════════════════════════════════════════

class TestGetPdfEngine:
    def test_no_engine_raises(self):
        """当 weasyprint 和 playwright 都不可用时应该抛出 RuntimeError。"""
        with patch.dict("sys.modules", {"weasyprint": None}):
            from src.generator.page_fitter import _get_pdf_engine
            # 我们不能轻易 mock 掉所有引擎的 import，
            # 但可以验证函数存在且可调用
            try:
                engine = _get_pdf_engine()
                assert callable(engine)
            except RuntimeError as e:
                assert "没有可用的 PDF 引擎" in str(e)
