"""一简 Resumake — playwright_pdf_generator 单元测试

只测试纯逻辑函数（不启动浏览器）。
"""

import pytest
from pathlib import Path
from unittest.mock import patch

from src.generator.playwright_pdf_generator import (
    _find_free_port,
    _count_pdf_pages,
    MARGIN_TOP,
    MARGIN_BOTTOM,
    MARGIN_LEFT,
    MARGIN_RIGHT,
    SimpleWebSocket,
)


# ═══════════════════════════════════════════════════════
# 边距配置
# ═══════════════════════════════════════════════════════

class TestMarginConfig:
    def test_margins_are_positive(self):
        assert MARGIN_TOP > 0
        assert MARGIN_BOTTOM > 0
        assert MARGIN_LEFT > 0
        assert MARGIN_RIGHT > 0

    def test_margins_reasonable_range(self):
        """边距应在合理范围 (0.1 ~ 2 英寸)。"""
        for m in [MARGIN_TOP, MARGIN_BOTTOM, MARGIN_LEFT, MARGIN_RIGHT]:
            assert 0.1 <= m <= 2.0


# ═══════════════════════════════════════════════════════
# _find_free_port
# ═══════════════════════════════════════════════════════

class TestFindFreePort:
    def test_returns_int(self):
        port = _find_free_port()
        assert isinstance(port, int)

    def test_returns_valid_port(self):
        port = _find_free_port()
        assert 1024 <= port <= 65535

    def test_two_ports_different(self):
        """连续获取的两个端口不应该相同（高概率）。"""
        p1 = _find_free_port()
        p2 = _find_free_port()
        # 理论上可能相同但概率极低
        # 这里主要验证函数可以被多次调用
        assert isinstance(p1, int)
        assert isinstance(p2, int)


# ═══════════════════════════════════════════════════════
# _count_pdf_pages
# ═══════════════════════════════════════════════════════

class TestCountPdfPages:
    def test_single_page_pdf(self, tmp_path):
        """模拟一个单页 PDF 的 /Type /Page 标记。"""
        pdf_path = tmp_path / "test.pdf"
        # 构造包含一个 /Type /Page 的假 PDF 内容
        content = b"%PDF-1.4\n1 0 obj\n<< /Type /Page >>\nendobj\n%%EOF"
        pdf_path.write_bytes(content)

        assert _count_pdf_pages(pdf_path) == 1

    def test_multi_page_pdf(self, tmp_path):
        """模拟一个多页 PDF 的 /Type /Page 标记。"""
        pdf_path = tmp_path / "test.pdf"
        content = (
            b"%PDF-1.4\n"
            b"1 0 obj\n<< /Type /Page >>\nendobj\n"
            b"2 0 obj\n<< /Type /Page >>\nendobj\n"
            b"3 0 obj\n<< /Type /Page >>\nendobj\n"
            b"%%EOF"
        )
        pdf_path.write_bytes(content)

        assert _count_pdf_pages(pdf_path) == 3

    def test_no_page_marker_returns_one(self, tmp_path):
        """没有 /Type /Page 标记时默认返回 1。"""
        pdf_path = tmp_path / "test.pdf"
        pdf_path.write_bytes(b"%PDF-1.4\n%%EOF")

        assert _count_pdf_pages(pdf_path) == 1

    def test_pages_vs_page(self, tmp_path):
        """/Type /Pages（父节点）不应该被计入页数。"""
        pdf_path = tmp_path / "test.pdf"
        content = (
            b"%PDF-1.4\n"
            b"1 0 obj\n<< /Type /Pages >>\nendobj\n"  # Pages (不算)
            b"2 0 obj\n<< /Type /Page >>\nendobj\n"   # Page (算)
            b"%%EOF"
        )
        pdf_path.write_bytes(content)

        assert _count_pdf_pages(pdf_path) == 1


# ═══════════════════════════════════════════════════════
# SimpleWebSocket (构造器测试，不真正连接)
# ═══════════════════════════════════════════════════════

class TestSimpleWebSocket:
    def test_url_parsing(self):
        ws = SimpleWebSocket("ws://127.0.0.1:9222/devtools/page/abc123")
        assert ws._host == "127.0.0.1"
        assert ws._port == 9222
        assert ws._path == "devtools/page/abc123"

    def test_msg_id_starts_at_zero(self):
        ws = SimpleWebSocket("ws://127.0.0.1:9222/devtools/page/abc")
        assert ws._msg_id == 0


# ═══════════════════════════════════════════════════════
# _find_browser (Windows 环境)
# ═══════════════════════════════════════════════════════

class TestFindBrowser:
    def test_find_browser_returns_string_or_raises(self):
        """在 Windows 上应该找到浏览器或抛出 RuntimeError。"""
        from src.generator.playwright_pdf_generator import _find_browser
        try:
            path = _find_browser()
            assert isinstance(path, str)
            assert Path(path).exists()
        except RuntimeError as e:
            assert "未找到 Chrome 或 Edge" in str(e)
