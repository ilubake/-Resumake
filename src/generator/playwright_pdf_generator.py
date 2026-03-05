"""Chrome/Edge Headless PDF 生成器 (CDP 版)

通过 Chrome DevTools Protocol 调用 Page.printToPDF，
精确控制边距、页面尺寸等参数。零额外依赖（仅用系统浏览器 + 标准库）。

流程:
1. 启动 Edge/Chrome headless + remote-debugging-port
2. 通过 CDP WebSocket 连接到目标页面
3. Page.enable → 等待 Page.loadEventFired
4. Page.printToPDF (带精确边距参数)
5. 解码 base64 → 写入 PDF 文件
"""

from __future__ import annotations

import base64
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import tempfile
import time
from pathlib import Path

import urllib.request


# ── 浏览器查找 ──────────────────────────────────────────
_BROWSER_PATHS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
]


def _find_browser() -> str:
    for path in _BROWSER_PATHS:
        if Path(path).exists():
            return path
    raise RuntimeError("未找到 Chrome 或 Edge 浏览器。")


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("", 0))
        return s.getsockname()[1]


# ── PDF 边距配置 (单位: 英寸) ────────────────────────────
MARGIN_TOP = 0.55     # ≈ 14mm
MARGIN_BOTTOM = 0.55  # ≈ 14mm
MARGIN_LEFT = 0.71    # ≈ 18mm
MARGIN_RIGHT = 0.71   # ≈ 18mm


# ═══════════════════════════════════════════════════════
# 极简 WebSocket 客户端 (纯标准库)
# ═══════════════════════════════════════════════════════

class SimpleWebSocket:
    """最小化 WebSocket 客户端，仅支持 CDP 通信所需功能。"""

    def __init__(self, url: str, timeout: int = 30):
        url_body = url.replace("ws://", "")
        host_port, self._path = url_body.split("/", 1)
        self._host, port_str = host_port.split(":")
        self._port = int(port_str)
        self._timeout = timeout
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.settimeout(timeout)
        self._msg_id = 0

    def connect(self) -> None:
        self._sock.connect((self._host, self._port))
        key = base64.b64encode(os.urandom(16)).decode()
        handshake = (
            f"GET /{self._path} HTTP/1.1\r\n"
            f"Host: {self._host}:{self._port}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n"
            f"\r\n"
        )
        self._sock.sendall(handshake.encode())
        # 读取握手响应
        resp = b""
        while b"\r\n\r\n" not in resp:
            resp += self._sock.recv(4096)
        if b"101" not in resp:
            raise RuntimeError(f"WebSocket 握手失败: {resp[:200]}")

    def send_command(self, method: str, params: dict | None = None) -> int:
        """发送 CDP 命令，返回消息 ID。"""
        self._msg_id += 1
        msg = {"id": self._msg_id, "method": method}
        if params:
            msg["params"] = params
        self._send_frame(json.dumps(msg).encode())
        return self._msg_id

    def recv_message(self) -> dict:
        """接收一条 WebSocket 消息并解析为 JSON。"""
        data = self._recv_frame()
        return json.loads(data)

    def wait_for_response(self, msg_id: int, max_messages: int = 50) -> dict:
        """持续读取消息，直到收到指定 ID 的响应。"""
        for _ in range(max_messages):
            msg = self.recv_message()
            if msg.get("id") == msg_id:
                return msg
        raise RuntimeError(f"等待 CDP 响应 id={msg_id} 超时")

    def wait_for_event(self, event_name: str, timeout: float = 10) -> dict:
        """等待指定 CDP 事件。"""
        deadline = time.time() + timeout
        while time.time() < deadline:
            msg = self.recv_message()
            if msg.get("method") == event_name:
                return msg
        raise RuntimeError(f"等待事件 {event_name} 超时")

    def close(self) -> None:
        try:
            self._sock.close()
        except Exception:
            pass

    def _send_frame(self, payload: bytes) -> None:
        """发送 WebSocket 帧 (masked, text)。"""
        frame = bytearray()
        frame.append(0x81)  # FIN + text opcode
        mask_key = os.urandom(4)
        plen = len(payload)
        if plen < 126:
            frame.append(0x80 | plen)
        elif plen < 65536:
            frame.append(0x80 | 126)
            frame.extend(struct.pack("!H", plen))
        else:
            frame.append(0x80 | 127)
            frame.extend(struct.pack("!Q", plen))
        frame.extend(mask_key)
        frame.extend(b ^ mask_key[i % 4] for i, b in enumerate(payload))
        self._sock.sendall(bytes(frame))

    def _recv_frame(self) -> bytes:
        """接收一个完整的 WebSocket 消息（处理分片和大帧）。"""
        fragments = []
        while True:
            header = self._recv_exact(2)
            fin = (header[0] >> 7) & 1
            masked = (header[1] >> 7) & 1
            plen = header[1] & 0x7F

            if plen == 126:
                plen = struct.unpack("!H", self._recv_exact(2))[0]
            elif plen == 127:
                plen = struct.unpack("!Q", self._recv_exact(8))[0]

            if masked:
                mask_key = self._recv_exact(4)

            payload = self._recv_exact(plen)

            if masked:
                payload = bytes(b ^ mask_key[i % 4] for i, b in enumerate(payload))

            fragments.append(payload)
            if fin:
                break

        return b"".join(fragments)

    def _recv_exact(self, n: int) -> bytes:
        buf = bytearray()
        while len(buf) < n:
            chunk = self._sock.recv(min(n - len(buf), 65536))
            if not chunk:
                raise ConnectionError("WebSocket 连接意外关闭")
            buf.extend(chunk)
        return bytes(buf)


# ═══════════════════════════════════════════════════════
# 主入口
# ═══════════════════════════════════════════════════════

def generate_pdf(html: str, output_path: Path) -> int:
    """通过 CDP 精确控制 PDF 生成。"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    browser = _find_browser()

    # 写入临时 HTML
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".html", encoding="utf-8", delete=False
    ) as f:
        f.write(html)
        html_tmp = f.name

    html_url = f"file:///{Path(html_tmp).resolve().as_posix()}"
    user_data_dir = tempfile.mkdtemp(prefix="resumake_browser_")
    port = _find_free_port()

    # 启动浏览器 (headless + remote debugging)
    # 注意: 先打开 about:blank，然后通过 CDP 导航到目标页面
    cmd = [
        browser,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--disable-extensions",
        "--disable-software-rasterizer",
        f"--remote-debugging-port={port}",
        f"--user-data-dir={user_data_dir}",
        "about:blank",
    ]

    print(f"[PDF] 使用浏览器: {Path(browser).name} (CDP port={port})")
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    try:
        # 1. 等待 CDP 端口就绪，获取页面 WebSocket URL
        ws_url = _wait_for_page_target(port, timeout=15)
        print(f"[PDF] CDP 已连接")

        # 2. 通过 CDP 完成：导航 → 等待加载 → 打印 PDF
        ws = SimpleWebSocket(ws_url, timeout=30)
        ws.connect()

        try:
            # 启用 Page 域
            mid = ws.send_command("Page.enable")
            ws.wait_for_response(mid)

            # 导航到 HTML 文件
            mid = ws.send_command("Page.navigate", {"url": html_url})
            ws.wait_for_response(mid)

            # 等待页面加载完成
            ws.wait_for_event("Page.loadEventFired", timeout=15)
            print(f"[PDF] 页面加载完成")

            # 额外等待一小段时间确保 CSS 渲染完毕
            time.sleep(0.5)

            # 打印 PDF（精确边距）
            mid = ws.send_command("Page.printToPDF", {
                "landscape": False,
                "displayHeaderFooter": False,
                "printBackground": True,
                "paperWidth": 8.27,    # A4 宽度 (英寸)
                "paperHeight": 11.69,  # A4 高度 (英寸)
                "marginTop": MARGIN_TOP,
                "marginBottom": MARGIN_BOTTOM,
                "marginLeft": MARGIN_LEFT,
                "marginRight": MARGIN_RIGHT,
                "preferCSSPageSize": False,
            })
            resp = ws.wait_for_response(mid, max_messages=50)

            if "error" in resp:
                raise RuntimeError(f"CDP printToPDF 错误: {resp['error']}")

            pdf_b64 = resp["result"]["data"]
            output_path.write_bytes(base64.b64decode(pdf_b64))
            print(f"[PDF] 生成成功: {output_path}")

        finally:
            ws.close()

    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
        Path(html_tmp).unlink(missing_ok=True)
        try:
            shutil.rmtree(user_data_dir, ignore_errors=True)
        except Exception:
            pass

    return _count_pdf_pages(output_path)


def _wait_for_page_target(port: int, timeout: int = 15) -> str:
    """等待 CDP 就绪，返回 type=page 目标的 WebSocket URL。"""
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            resp = urllib.request.urlopen(f"http://127.0.0.1:{port}/json")
            targets = json.loads(resp.read())
            pages = [t for t in targets if t.get("type") == "page"]
            if pages:
                ws_url = pages[0].get("webSocketDebuggerUrl", "")
                if ws_url:
                    return ws_url
        except Exception:
            pass
        time.sleep(0.3)
    raise RuntimeError(f"浏览器 CDP 端口 {port} 启动超时 ({timeout}s)")


def _count_pdf_pages(pdf_path: Path) -> int:
    """读取 PDF 二进制内容，统计页数。"""
    content = pdf_path.read_bytes()
    pages = re.findall(rb"/Type\s*/Page(?!s)", content)
    return len(pages) if pages else 1